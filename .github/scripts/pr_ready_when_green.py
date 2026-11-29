#!/usr/bin/env python3
"""Mark a draft PR ready when the required checks are green, then set manual-review.

Skip keep-draft, a non-default base, a missing or red required check, a Grok
request-changes verdict on this head, or a did-not-run Grok review. It requests
nobody: GitHub requests the code owners itself when the pull request is ready. It
then sets the manual-review label in the same run with manual_review_label.py,
because an event caused by the workflow token starts no workflow (#558).
"""

from __future__ import annotations

import inspect
import json
import os
import re
import sys
from pathlib import Path
import urllib.error
import urllib.request

GITHUB_API = "https://api.github.com"
KEEP_DRAFT = "keep-draft"
REQUIRED_CHECKS = (
    "test",
    "webui",
    "prod-image",
    "commitlint",
    "Security Review",
    "Principled Engineering Review",
)
DID_NOT_RUN = (
    "Security Review did not run",
    "Principled Engineering Review did not run",
)
REVIEW_CHECKS = (
    "Security Review",
    "Principled Engineering Review",
)
SHADOW_STATUS_FOR = {
    "Security Review (next)": "Security Review",
    "Principled Engineering Review (next)": "Principled Engineering Review",
}


def skip_reason(
    pr: dict,
    checks: list[dict],
    reviews: list[dict],
    head_sha: str,
    default_branch: str = "main",
) -> str | None:
    if not pr.get("draft"):
        return "not-draft"
    labels = {item.get("name") for item in pr.get("labels") or []}
    if KEEP_DRAFT in labels:
        return "keep-draft"
    base = ((pr.get("base") or {}).get("ref")) or ""
    if base != default_branch:
        return "stacked"
    latest = {}
    for run in checks:
        name = run.get("name")
        if name:
            latest[name] = run
    for name in REQUIRED_CHECKS:
        run = latest.get(name)
        if run is None:
            return f"missing:{name}"
        if run.get("status") != "completed":
            return f"pending:{name}"
        if run.get("conclusion") != "success":
            return f"red:{name}"
    on_head = [review for review in reviews if (review.get("commit_id") or "") == head_sha]
    if not on_head:
        return "missing-reviews"
    for review in on_head:
        body = review.get("body") or ""
        if any(marker in body for marker in DID_NOT_RUN):
            return "did-not-run"
        if re.search(r"(?im)^(?:\*\*)?verdict(?:\*\*)?:\s*`?request-changes`?\s*$", body):
            return "request-changes"
    return None


def status_as_check(status: dict) -> dict:
    state = status.get("state")
    name = status.get("context")
    if state == "success":
        return {"name": name, "status": "completed", "conclusion": "success"}
    if state == "pending":
        return {"name": name, "status": "pending", "conclusion": None}
    return {"name": name, "status": "completed", "conclusion": "failure"}


def merge_check_results(check_runs: list[dict], statuses: list[dict]) -> list[dict]:
    """Check runs win. A commit status fills a context that has no check run."""
    by_name: dict[str, dict] = {}
    for run in check_runs:
        name = run.get("name")
        if name:
            by_name[str(name)] = run
    filled: set[str] = set()
    for status in statuses:
        context = str(status.get("context") or "")
        if not context or context in by_name or context in filled:
            continue
        filled.add(context)
        by_name[context] = status_as_check(status)
    return list(by_name.values())


def shadow_decision(
    *,
    pr: dict,
    checks: list[dict],
    statuses: list[dict],
    head_sha: str,
    engineering_text: str,
    security_text: str,
) -> str:
    """Decide what the draft step would do if the next statuses were the required reviews.

    The result is a log line. The caller does not mark the pull request ready.
    """
    mapped = [run for run in checks if run.get("name") not in REVIEW_CHECKS]
    for context, production_name in SHADOW_STATUS_FOR.items():
        state = None
        for status in statuses:
            if status.get("context") == context and status.get("state"):
                state = str(status["state"])
                break
        if state is None:
            continue
        mapped.append(status_as_check({"context": production_name, "state": state}))
    reviews = [
        {"commit_id": head_sha, "body": engineering_text or ""},
        {"commit_id": head_sha, "body": security_text or ""},
    ]
    reason = skip_reason(pr, mapped, reviews, head_sha)
    if reason is None:
        return "would-ready"
    return reason


def die(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        die(f"missing required environment variable {name}")
    return value


def http_json(url: str, token: str, payload: dict | None = None, method: str | None = None) -> object:
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(
        url,
        data=data,
        method=method or ("POST" if data is not None else "GET"),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "pr-ready-when-green",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        die(f"HTTP {error.code} from {url}: {detail}")
    except urllib.error.URLError as error:
        die(f"request failed for {url}: {error}")
    raise AssertionError("unreachable")


def paginate(url: str, token: str) -> list:
    items: list = []
    next_url: str | None = url
    while next_url:
        req = urllib.request.Request(
            next_url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "User-Agent": "pr-ready-when-green",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                chunk = json.loads(resp.read().decode())
                if isinstance(chunk, dict) and "check_runs" in chunk:
                    items.extend(chunk["check_runs"])
                elif isinstance(chunk, list):
                    items.extend(chunk)
                else:
                    die(f"unexpected page from {next_url}")
                link = resp.headers.get("Link") or ""
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            die(f"HTTP {error.code} from {next_url}: {detail}")
        next_url = None
        for part in link.split(","):
            if 'rel="next"' in part:
                next_url = part[part.find("<") + 1 : part.find(">")]
    return items


def cmd_self_test() -> None:
    sha = "abc"
    green = [{"name": name, "status": "completed", "conclusion": "success"} for name in REQUIRED_CHECKS]
    reviews = [
        {"commit_id": sha, "body": "> Security Review.\n\nVerdict: approve-as-is\n"},
        {"commit_id": sha, "body": "> Principled Engineering Review.\n\nVerdict: approve-as-is\n"},
    ]
    pr = {"draft": True, "labels": [], "base": {"ref": "main"}}
    if skip_reason(pr, green, reviews, sha) is not None:
        die("self-test: green draft should be ready")
    if skip_reason({**pr, "draft": False}, green, reviews, sha) != "not-draft":
        die("self-test: non-draft")
    if skip_reason({**pr, "labels": [{"name": KEEP_DRAFT}]}, green, reviews, sha) != "keep-draft":
        die("self-test: keep-draft")
    if skip_reason({**pr, "base": {"ref": "yuni/37-metrics-model"}}, green, reviews, sha) != "stacked":
        die("self-test: stacked")
    if skip_reason(pr, green[:-1], reviews, sha) != "missing:Principled Engineering Review":
        die("self-test: missing check")
    pending = green[:-1] + [{"name": "Principled Engineering Review", "status": "in_progress", "conclusion": None}]
    if skip_reason(pr, pending, reviews, sha) != "pending:Principled Engineering Review":
        die("self-test: pending check")
    red = green[:-1] + [{"name": "Principled Engineering Review", "status": "completed", "conclusion": "failure"}]
    if skip_reason(pr, red, reviews, sha) != "red:Principled Engineering Review":
        die("self-test: red check")
    if skip_reason(pr, green, [], sha) != "missing-reviews":
        die("self-test: missing reviews")
    blocked = [
        reviews[0],
        {"commit_id": sha, "body": "Verdict: request-changes\n"},
    ]
    if skip_reason(pr, green, blocked, sha) != "request-changes":
        die("self-test: request-changes")
    stale = [
        {"commit_id": "old", "body": "Verdict: request-changes\n"},
        *reviews,
    ]
    if skip_reason(pr, green, stale, sha) is not None:
        die("self-test: stale request-changes must not block")
    missing_run = [{"commit_id": sha, "body": "> Security Review did not run.\n"}]
    if skip_reason(pr, green, missing_run, sha) != "did-not-run":
        die("self-test: did-not-run")
    source = inspect.getsource(convert_ready)
    if "markPullRequestReadyForReview" not in source:
        die("self-test: markPullRequestReadyForReview mutation")
    if "convertPullRequestToReadyForReview" in source:
        die("self-test: old convertPullRequestToReadyForReview mutation")
    forbidden = [
        {
            "type": "FORBIDDEN",
            "path": ["markPullRequestReadyForReview"],
            "message": "Resource not accessible by integration",
        }
    ]
    if convert_skip_reason(forbidden) != "convert-forbidden":
        die("self-test: convert FORBIDDEN skip")
    if convert_skip_reason([{"type": "INTERNAL", "path": ["markPullRequestReadyForReview"]}]) is not None:
        die("self-test: other GraphQL errors must still fail")
    run_source = inspect.getsource(cmd_run)
    if "requested_reviewers" in run_source or "REVIEWER" in globals():
        die("self-test: pr-ready-when-green requests nobody")
    if "sync_label(repo, number, token" not in run_source:
        die("self-test: pr-ready-when-green sets manual-review in the same run")
    status_only = merge_check_results(
        [run for run in green if run["name"] != "Security Review"],
        [{"context": "Security Review", "state": "success"}],
    )
    if skip_reason(pr, status_only, reviews, sha) is not None:
        die("self-test: status-only Security Review")
    pending_status = merge_check_results(
        [run for run in green if run["name"] != "Security Review"],
        [{"context": "Security Review", "state": "pending"}],
    )
    if skip_reason(pr, pending_status, reviews, sha) != "pending:Security Review":
        die("self-test: pending status")
    shadow_gap = merge_check_results(
        [run for run in green if run["name"] != "Security Review"],
        [{"context": "Security Review (next)", "state": "success"}],
    )
    if skip_reason(pr, shadow_gap, reviews, sha) != "missing:Security Review":
        die("self-test: shadow status must leave the production check missing")
    shadow_statuses = [
        {"context": "Principled Engineering Review (next)", "state": "success"},
        {"context": "Security Review (next)", "state": "success"},
    ]
    other_checks = [run for run in green if run["name"] not in REVIEW_CHECKS]
    if shadow_decision(
        pr=pr,
        checks=other_checks,
        statuses=shadow_statuses,
        head_sha=sha,
        engineering_text="approve-as-is\n",
        security_text="Verdict: approve-as-is\n",
    ) != "would-ready":
        die("self-test: shadow dry-run would-ready")
    if shadow_decision(
        pr=pr,
        checks=other_checks,
        statuses=[
            {"context": "Principled Engineering Review (next)", "state": "success"},
            {"context": "Security Review (next)", "state": "failure"},
        ],
        head_sha=sha,
        engineering_text="approve-as-is\n",
        security_text="",
    ) != "red:Security Review":
        die("self-test: shadow dry-run failed security")
    if shadow_decision(
        pr=pr,
        checks=other_checks,
        statuses=shadow_statuses[:1],
        head_sha=sha,
        engineering_text="approve-as-is\n",
        security_text="",
    ) != "missing:Security Review":
        die("self-test: shadow dry-run missing verdict")
    if "shadow_decision" in run_source:
        die("self-test: production ready path ignores the shadow decision")
    print("self-test OK")


def find_pr(repo: str, sha: str, token: str) -> dict | None:
    pulls = http_json(f"{GITHUB_API}/repos/{repo}/commits/{sha}/pulls", token)
    if not isinstance(pulls, list):
        die(f"unexpected pulls payload for {sha}")
    for pr in pulls:
        head = ((pr.get("head") or {}).get("sha")) or ""
        if pr.get("state") == "open" and head == sha:
            return pr
    return None


def convert_skip_reason(errors: object) -> str | None:
    """Skip owner-blocked convert; other GraphQL errors still fail the job."""
    if not isinstance(errors, list):
        return None
    for error in errors:
        if not isinstance(error, dict):
            continue
        err_type = str(error.get("type") or "").upper()
        message = str(error.get("message") or "")
        path = error.get("path") or []
        path_hit = isinstance(path, list) and "markPullRequestReadyForReview" in path
        forbidden = err_type == "FORBIDDEN" or "Resource not accessible by integration" in message
        if forbidden and (path_hit or not path):
            return "convert-forbidden"
    return None


def convert_ready(node_id: str, token: str) -> str | None:
    payload = {
        "query": (
            "mutation($id:ID!){markPullRequestReadyForReview(input:{pullRequestId:$id})"
            "{pullRequest{isDraft}}}"
        ),
        "variables": {"id": node_id},
    }
    body = http_json(f"{GITHUB_API}/graphql", token, payload)
    errors = (body or {}).get("errors") if isinstance(body, dict) else None
    if errors:
        reason = convert_skip_reason(errors)
        if reason:
            return reason
        die(f"convert to ready failed: {errors}")
    return None


def cmd_run() -> None:
    token = require_env("GITHUB_TOKEN")
    repo = require_env("REPO")
    sha = require_env("SHA")
    event = os.environ.get("RUN_EVENT", "").strip()
    if event not in {"pull_request", "pull_request_target"}:
        print(json.dumps({"skip": "event", "event": event}))
        return
    pr = find_pr(repo, sha, token)
    if pr is None:
        print(json.dumps({"skip": "no-open-pr", "sha": sha}))
        return
    number = pr["number"]
    checks = paginate(f"{GITHUB_API}/repos/{repo}/commits/{sha}/check-runs?per_page=100", token)
    statuses = paginate(f"{GITHUB_API}/repos/{repo}/commits/{sha}/statuses?per_page=100", token)
    checks = merge_check_results(checks, statuses)
    reviews = paginate(f"{GITHUB_API}/repos/{repo}/pulls/{number}/reviews?per_page=100", token)
    reason = skip_reason(pr, checks, reviews, sha)
    if reason:
        print(json.dumps({"skip": reason, "pr": number, "sha": sha}))
        return
    convert_skip = convert_ready(pr["node_id"], token)
    if convert_skip:
        print(json.dumps({"skip": convert_skip, "pr": number, "sha": sha}))
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from manual_review_label import sync_label

    label = sync_label(repo, number, token, settle_tries=5)
    print(json.dumps({"ready": True, "pr": number, "sha": sha, "manual_review": label["label"]}))


def main() -> None:
    if "--self-test" in sys.argv:
        cmd_self_test()
        return
    cmd_run()


if __name__ == "__main__":
    main()
