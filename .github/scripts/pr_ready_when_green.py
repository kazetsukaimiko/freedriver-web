#!/usr/bin/env python3
"""Mark a draft PR ready when the required checks are green, then set manual-review.

The required list is the six build and review checks plus the shared
Groomed Issue and Acceptance Criteria Review names. Those two count only
from the latest exact-name commit status on the live head. A schedule
reevaluates open drafts between publisher events. Skip keep-draft, a
non-default base, a missing or red required check, a Grok request-changes
verdict on this head, or a did-not-run Grok review. Acceptance Criteria
Review comments stay out of that verdict. It requests nobody: GitHub
requests the code owners itself when the pull request is ready. It then
sets the manual-review label in the same run with manual_review_label.py,
because an event caused by the workflow token starts no workflow (#558).
"""

from __future__ import annotations

import inspect
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from groomed_issue_contract import STATUS_ACCEPTANCE_REVIEW, STATUS_GROOMED_ISSUE

GITHUB_API = "https://api.github.com"
KEEP_DRAFT = "keep-draft"
REQUIRED_CHECKS = (
    "test",
    "webui",
    "prod-image",
    "commitlint",
    "Security Review",
    "Principled Engineering Review",
    STATUS_GROOMED_ISSUE,
    STATUS_ACCEPTANCE_REVIEW,
)
GROOMING_CONTEXTS = (
    STATUS_GROOMED_ISSUE,
    STATUS_ACCEPTANCE_REVIEW,
)
# Body mark shared with the acceptance publisher (#897). Readiness ignores
# that COMMENT before it reads verdicts or missing-review markers.
ACCEPTANCE_COMMENT_MARK = "> Acceptance Criteria Review."
WORKFLOW_PATH = Path(__file__).resolve().parents[1] / "workflows" / "pr-ready-when-green.yml"
READINESS_CRON = "7,17,27,37,47,57 * * * *"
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
    gated = [
        review
        for review in reviews
        if not (review.get("body") or "").startswith(ACCEPTANCE_COMMENT_MARK)
    ]
    on_head = [review for review in gated if (review.get("commit_id") or "") == head_sha]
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


def latest_exact_status(statuses: list[dict], name: str) -> dict | None:
    """Newest status whose context equals name. A `(next)` context stays separate."""
    matches = [status for status in statuses if status.get("context") == name]
    if not matches:
        return None

    def stamp(status: dict) -> str:
        return str(status.get("updated_at") or status.get("created_at") or "")

    if any(stamp(status) for status in matches):
        return max(matches, key=stamp)
    return matches[0]


def merge_check_results(check_runs: list[dict], statuses: list[dict]) -> list[dict]:
    """Check runs win, except the two grooming contexts.

    Groomed Issue and Acceptance Criteria Review come only from the latest
    exact-name commit status. A same-name check run is ignored for those two.
    Every other context still prefers its check run.
    """
    by_name: dict[str, dict] = {}
    for run in check_runs:
        name = run.get("name")
        if not name or str(name) in GROOMING_CONTEXTS:
            continue
        by_name[str(name)] = run
    filled: set[str] = set()
    for status in statuses:
        context = str(status.get("context") or "")
        if not context or context in GROOMING_CONTEXTS or context in by_name or context in filled:
            continue
        filled.add(context)
        by_name[context] = status_as_check(status)
    for name in GROOMING_CONTEXTS:
        status = latest_exact_status(statuses, name)
        if status is not None:
            by_name[name] = status_as_check(status)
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
    mapped = [
        run
        for run in checks
        if run.get("name") not in REVIEW_CHECKS and run.get("name") not in GROOMING_CONTEXTS
    ]
    for context, production_name in SHADOW_STATUS_FOR.items():
        status = latest_exact_status(statuses, context)
        if status is None or not status.get("state"):
            continue
        mapped.append(status_as_check({"context": production_name, "state": status.get("state")}))
    for name in GROOMING_CONTEXTS:
        status = latest_exact_status(statuses, name)
        if status is not None:
            mapped.append(status_as_check(status))
    reviews = [
        {"commit_id": head_sha, "body": engineering_text or ""},
        {"commit_id": head_sha, "body": security_text or ""},
    ]
    reason = skip_reason(pr, mapped, reviews, head_sha)
    if reason is None:
        return "would-ready"
    return reason


def hold_for_live_head(
    decided_sha: str,
    live: dict,
    checks: list[dict],
    reviews: list[dict],
) -> str | None:
    """Reread the pull request. A moved head or a fresh skip leaves the draft."""
    live_sha = ((live.get("head") or {}).get("sha")) or ""
    if live_sha != decided_sha:
        return "stale-head"
    return skip_reason(live, checks, reviews, decided_sha)


def sweep_plans(
    listed: list[dict],
    live_of,
    again_of,
    bundle_of,
) -> list[dict]:
    """Decide a schedule pass from listed drafts, a live reread, and one head's results.

    listed items are ``{"number", "sha"}`` from the open-draft page. ``live_of``
    and ``again_of`` reread that number. ``bundle_of(sha)`` returns checks,
    statuses and reviews for that live head. A listed sha that is no longer
    the head is stale and is not evaluated.
    """
    plans: list[dict] = []
    for item in listed:
        number = item["number"]
        listed_sha = item["sha"]
        live = live_of(number)
        live_sha = ((live.get("head") or {}).get("sha")) or ""
        if live_sha != listed_sha:
            plans.append({"pr": number, "skip": "stale-head", "sha": live_sha})
            continue
        checks, statuses, reviews = bundle_of(live_sha)
        merged = merge_check_results(checks, statuses)
        reason = skip_reason(live, merged, reviews, live_sha)
        if reason:
            plans.append({"pr": number, "skip": reason, "sha": live_sha})
            continue
        again = again_of(number)
        hold = hold_for_live_head(live_sha, again, merged, reviews)
        if hold:
            plans.append({"pr": number, "skip": hold, "sha": live_sha})
            continue
        plans.append({"pr": number, "ready": True, "sha": live_sha})
    return plans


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
    without_engineering = [
        run for run in green if run["name"] != "Principled Engineering Review"
    ]
    if skip_reason(pr, without_engineering, reviews, sha) != "missing:Principled Engineering Review":
        die("self-test: missing check")
    pending = [
        run
        for run in green
        if run["name"] != "Principled Engineering Review"
    ] + [{"name": "Principled Engineering Review", "status": "in_progress", "conclusion": None}]
    if skip_reason(pr, pending, reviews, sha) != "pending:Principled Engineering Review":
        die("self-test: pending check")
    red = [
        run
        for run in green
        if run["name"] != "Principled Engineering Review"
    ] + [{"name": "Principled Engineering Review", "status": "completed", "conclusion": "failure"}]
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
    mark_source = inspect.getsource(_mark)
    if "_mark(repo, number, token, sha)" not in run_source or "sync_label(repo, number, token" not in mark_source:
        die("self-test: pr-ready-when-green sets manual-review in the same run")
    grooming_rows = [
        {"context": name, "state": "success", "created_at": "2026-12-01T00:00:00Z"}
        for name in GROOMING_CONTEXTS
    ]
    status_only = merge_check_results(
        [run for run in green if run["name"] != "Security Review" and run["name"] not in GROOMING_CONTEXTS],
        [{"context": "Security Review", "state": "success"}, *grooming_rows],
    )
    if skip_reason(pr, status_only, reviews, sha) is not None:
        die("self-test: status-only Security Review")
    pending_status = merge_check_results(
        [run for run in green if run["name"] != "Security Review" and run["name"] not in GROOMING_CONTEXTS],
        [{"context": "Security Review", "state": "pending"}, *grooming_rows],
    )
    if skip_reason(pr, pending_status, reviews, sha) != "pending:Security Review":
        die("self-test: pending status")
    shadow_gap = merge_check_results(
        [run for run in green if run["name"] != "Security Review" and run["name"] not in GROOMING_CONTEXTS],
        [{"context": "Security Review (next)", "state": "success"}, *grooming_rows],
    )
    if skip_reason(pr, shadow_gap, reviews, sha) != "missing:Security Review":
        die("self-test: shadow status must leave the production check missing")
    shadow_statuses = [
        {"context": "Principled Engineering Review (next)", "state": "success"},
        {"context": "Security Review (next)", "state": "success"},
        *grooming_rows,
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
            *grooming_rows,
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
    _grooming_self_test(pr, reviews, sha, green)
    _sweep_self_test(reviews)
    print("self-test OK")


def _six_checks(green: list[dict]) -> list[dict]:
    return [run for run in green if run["name"] not in GROOMING_CONTEXTS]


def _grooming_self_test(pr: dict, reviews: list[dict], sha: str, green: list[dict]) -> None:
    if REQUIRED_CHECKS[:6] != (
        "test",
        "webui",
        "prod-image",
        "commitlint",
        "Security Review",
        "Principled Engineering Review",
    ):
        die("self-test: the six checks changed")
    if REQUIRED_CHECKS[6:] != GROOMING_CONTEXTS:
        die("self-test: grooming contexts are not the shared names")
    if GROOMING_CONTEXTS != (STATUS_GROOMED_ISSUE, STATUS_ACCEPTANCE_REVIEW):
        die("self-test: contract names")
    base = _six_checks(green)
    for target in GROOMING_CONTEXTS:
        others = [name for name in GROOMING_CONTEXTS if name != target]

        def rows(
            state: str | None,
            at: str = "2026-12-02T00:00:00Z",
            extra: list[dict] | None = None,
            _others: list[str] = others,
            _target: str = target,
        ) -> list[dict]:
            built = [
                {"context": name, "state": "success", "created_at": "2026-12-02T00:00:00Z"}
                for name in _others
            ]
            if state is not None:
                built.append({"context": _target, "state": state, "created_at": at})
            if extra:
                built.extend(extra)
            return built

        def expect(
            statuses: list[dict],
            reason: str | None,
            label: str,
            runs: list[dict] | None = None,
            _target: str = target,
        ) -> None:
            merged = merge_check_results(base if runs is None else runs, statuses)
            got = skip_reason(pr, merged, reviews, sha)
            if got != reason:
                die(f"self-test: {label} for {_target}: {got}")

        expect(rows(None), f"missing:{target}", "missing")
        expect(rows("pending"), f"pending:{target}", "pending")
        expect(rows("failure"), f"red:{target}", "failed")
        expect(rows("error"), f"red:{target}", "errored")
        expect(rows("success"), None, "status-only success")
        supplied = base + [{"name": target, "status": "completed", "conclusion": "success"}]
        expect(rows(None), f"missing:{target}", "check run ignored", supplied)
        expect(rows("pending"), f"pending:{target}", "pending overrides check run", supplied)
        expect(rows("failure"), f"red:{target}", "failure overrides check run", supplied)
        expect(rows("error"), f"red:{target}", "error overrides check run", supplied)
        expect(
            rows(
                "failure",
                "2026-12-03T00:00:00Z",
                [{"context": target, "state": "success", "created_at": "2026-12-01T00:00:00Z"}],
            ),
            f"red:{target}",
            "newer failure",
        )
        expect(
            [
                {"context": target, "state": "success", "created_at": "2026-12-01T00:00:00Z"},
                *rows("failure", "2026-12-03T00:00:00Z"),
            ],
            f"red:{target}",
            "older success listed first",
        )
        expect(
            rows(None, extra=[{"context": f"{target} (next)", "state": "success", "created_at": "2026-12-04T00:00:00Z"}]),
            f"missing:{target}",
            "shadow context",
        )
    both = [
        {"context": name, "state": "success", "created_at": "2026-12-02T00:00:00Z"}
        for name in GROOMING_CONTEXTS
    ]
    merged = merge_check_results(base, both)
    if skip_reason(pr, merged, reviews, sha) is not None:
        die("self-test: both grooming statuses leave the existing gates")
    if skip_reason({**pr, "labels": [{"name": KEEP_DRAFT}]}, merged, reviews, sha) != "keep-draft":
        die("self-test: keep-draft still holds")
    if skip_reason({**pr, "base": {"ref": "yuni/37-metrics-model"}}, merged, reviews, sha) != "stacked":
        die("self-test: stacked still holds")
    if skip_reason(pr, merged, [], sha) != "missing-reviews":
        die("self-test: missing reviews still hold")
    if skip_reason(pr, merged, [{"commit_id": sha, "body": "Verdict: request-changes\n"}], sha) != "request-changes":
        die("self-test: request-changes still holds")
    quoted = {
        "commit_id": sha,
        "body": (
            "The diff quotes the acceptance publisher:\n"
            "> Acceptance Criteria Review.\n\n"
            "Verdict: request-changes\n"
        ),
    }
    if skip_reason(pr, merged, [quoted], sha) != "request-changes":
        die("self-test: a quoted acceptance mark dropped a request-changes review")
    if skip_reason(pr, merged, [{"commit_id": sha, "body": "> Security Review did not run.\n"}], sha) != "did-not-run":
        die("self-test: did-not-run still holds")
    acceptance = {
        "commit_id": sha,
        "body": (
            "> Acceptance Criteria Review.\n\n"
            "Verdict: request-changes\n"
            "Security Review did not run.\n"
        ),
    }
    if skip_reason(pr, merged, [*reviews, acceptance], sha) is not None:
        die("self-test: acceptance comment changed an otherwise-ready head")
    if skip_reason(pr, merged, [acceptance], sha) != "missing-reviews":
        die("self-test: acceptance comment stood in for the engineering review")
    release = {
        "draft": False,
        "title": "chore(release): release 1.2.3",
        "labels": [],
        "base": {"ref": "main"},
        "head": {"ref": "release-please--branches--main"},
    }
    if skip_reason(release, green, reviews, sha) != "not-draft":
        die("self-test: a ready release pull request is not-draft")
    draft_release = {**pr, "title": release["title"], "head": release["head"]}
    bare = merge_check_results(base, [])
    if skip_reason(draft_release, bare, reviews, sha) != f"missing:{STATUS_GROOMED_ISSUE}":
        die("self-test: a draft release pull request follows the grooming statuses")
    for fn in (skip_reason, merge_check_results, cmd_run, cmd_sweep, sweep_plans):
        text = inspect.getsource(fn)
        if "release-please" in text or "dependabot" in text:
            die(f"self-test: {fn.__name__} carries an exemption")


def _pull(number: int, sha: str, **extra: object) -> dict:
    pull = {
        "number": number,
        "draft": True,
        "labels": [],
        "base": {"ref": "main"},
        "head": {"sha": sha},
        "node_id": f"PR_{number}",
    }
    pull.update(extra)
    return pull


def _sweep_self_test(reviews: list[dict]) -> None:
    checks = [
        {"name": name, "status": "completed", "conclusion": "success"}
        for name in REQUIRED_CHECKS
        if name not in GROOMING_CONTEXTS
    ]
    both = [
        {"context": name, "state": "success", "created_at": "2026-12-02T00:00:00Z"}
        for name in GROOMING_CONTEXTS
    ]
    groomed_only = [
        {"context": STATUS_GROOMED_ISSUE, "state": "success", "created_at": "2026-12-02T00:00:00Z"}
    ]

    def reviews_for(head: str) -> list[dict]:
        return [{**review, "commit_id": head} for review in reviews]

    def bundle(head: str) -> tuple[list[dict], list[dict], list[dict]]:
        if head == "aaa":
            return checks, both, reviews_for(head)
        if head == "bbb":
            return checks, groomed_only, reviews_for(head)
        if head == "old-green":
            die("self-test: sweep evaluated a replaced head")
        raise AssertionError(head)

    plans = sweep_plans(
        [{"number": 11, "sha": "aaa"}, {"number": 12, "sha": "bbb"}],
        lambda number: _pull(number, "aaa" if number == 11 else "bbb"),
        lambda number: _pull(number, "aaa" if number == 11 else "bbb"),
        bundle,
    )
    if plans[0].get("ready") is not True or plans[0]["sha"] != "aaa":
        die(f"self-test: late acceptance sweep {plans[0]}")
    if plans[1].get("skip") != f"missing:{STATUS_ACCEPTANCE_REVIEW}":
        die(f"self-test: second draft outcome {plans[1]}")
    stale = sweep_plans(
        [{"number": 13, "sha": "old-green"}],
        lambda number: _pull(number, "new-head"),
        lambda number: _pull(number, "new-head"),
        bundle,
    )
    if stale[0].get("skip") != "stale-head" or stale[0]["sha"] != "new-head":
        die(f"self-test: changed head {stale}")
    calls = {"n": 0}

    def restored(head: str) -> tuple[list[dict], list[dict], list[dict]]:
        calls["n"] += 1
        rows: list[dict] = []
        for name in GROOMING_CONTEXTS:
            rows.append({"context": name, "state": "failure", "created_at": "2026-12-01T00:00:00Z"})
            rows.append({"context": name, "state": "success", "created_at": "2026-12-03T00:00:00Z"})
        return checks, rows, reviews_for(head)

    recovered = sweep_plans(
        [{"number": 15, "sha": "same"}],
        lambda number: _pull(number, "same"),
        lambda number: _pull(number, "same"),
        restored,
    )
    if recovered[0].get("ready") is not True or calls["n"] != 1:
        die(f"self-test: same-head recovery {recovered}")
    moved = sweep_plans(
        [{"number": 14, "sha": "same"}],
        lambda number: _pull(number, "same"),
        lambda number: _pull(number, "moved"),
        lambda head: (checks, both, reviews_for(head)),
    )
    if moved[0].get("skip") != "stale-head":
        die(f"self-test: reread saw a new head {moved}")
    workflow = WORKFLOW_PATH.read_text(encoding="utf-8")
    if "schedule:" not in workflow or READINESS_CRON not in workflow:
        die("self-test: readiness schedule")
    if "workflow_run:" not in workflow:
        die("self-test: workflow_run entry")
    for name in ("CI", "Commitlint", "Grok review"):
        if name not in workflow:
            die(f"self-test: workflow_run lost {name}")
    for permission in ("actions: read", "contents: read", "pull-requests: write"):
        if permission not in workflow:
            die(f"self-test: missing permission {permission}")
    if "hold_for_live_head" not in inspect.getsource(cmd_run):
        die("self-test: workflow_run reread")
    sweep_source = inspect.getsource(cmd_sweep)
    plans_source = inspect.getsource(sweep_plans)
    if "sweep_plans(" not in sweep_source or "state=open" not in sweep_source:
        die("self-test: sweep reread and draft list")
    if "hold_for_live_head" not in plans_source:
        die("self-test: sweep reread and draft list")
    if "paginate" not in sweep_source or "convert_ready" not in sweep_source or "_mark(" not in sweep_source:
        die("self-test: sweep converts the current head")
    if "sync_label(repo, number, token" not in inspect.getsource(_mark):
        die("self-test: sweep sets manual-review in the same run")
    main_source = inspect.getsource(main)
    if "EVENT_NAME" not in main_source or "schedule" not in main_source:
        die("self-test: scheduled entry point")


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
    live = http_json(f"{GITHUB_API}/repos/{repo}/pulls/{number}", token)
    if not isinstance(live, dict):
        die(f"unexpected pull payload for {number}")
    hold = hold_for_live_head(sha, live, checks, reviews)
    if hold:
        print(json.dumps({"skip": hold, "pr": number, "sha": sha}))
        return
    convert_skip = convert_ready(str(live.get("node_id") or pr["node_id"]), token)
    if convert_skip:
        print(json.dumps({"skip": convert_skip, "pr": number, "sha": sha}))
        return
    _mark(repo, number, token, sha)


def _mark(repo: str, number: int, token: str, sha: str) -> None:
    from manual_review_label import sync_label

    label = sync_label(repo, number, token, settle_tries=5)
    print(json.dumps({"ready": True, "pr": number, "sha": sha, "manual_review": label["label"]}))


def cmd_sweep() -> None:
    """Reevaluate every open draft from its live head, then reread before converting."""
    token = require_env("GITHUB_TOKEN")
    repo = require_env("REPO")
    pulls = paginate(f"{GITHUB_API}/repos/{repo}/pulls?state=open&per_page=100", token)
    listed: list[dict] = []
    for item in pulls:
        if not isinstance(item, dict) or not item.get("draft"):
            continue
        number = item.get("number")
        sha = ((item.get("head") or {}).get("sha")) or ""
        if not isinstance(number, int) or not sha:
            continue
        listed.append({"number": number, "sha": sha})
    number_for_sha = {row["sha"]: row["number"] for row in listed}
    reread: dict[int, dict] = {}

    def read_pull(number: int) -> dict:
        live = http_json(f"{GITHUB_API}/repos/{repo}/pulls/{number}", token)
        if not isinstance(live, dict):
            die(f"unexpected pull payload for {number}")
        return live

    def again_of(number: int) -> dict:
        live = read_pull(number)
        reread[number] = live
        return live

    def bundle_of(sha: str) -> tuple[list[dict], list[dict], list[dict]]:
        number = number_for_sha[sha]
        checks = paginate(
            f"{GITHUB_API}/repos/{repo}/commits/{sha}/check-runs?per_page=100",
            token,
        )
        statuses = paginate(
            f"{GITHUB_API}/repos/{repo}/commits/{sha}/statuses?per_page=100",
            token,
        )
        reviews = paginate(f"{GITHUB_API}/repos/{repo}/pulls/{number}/reviews?per_page=100", token)
        return checks, statuses, reviews

    for plan in sweep_plans(listed, read_pull, again_of, bundle_of):
        if not plan.get("ready"):
            print(json.dumps(plan))
            continue
        number = int(plan["pr"])
        sha = str(plan["sha"])
        live = reread.get(number) or read_pull(number)
        convert_skip = convert_ready(str(live.get("node_id") or ""), token)
        if convert_skip:
            print(json.dumps({"skip": convert_skip, "pr": number, "sha": sha}))
            continue
        _mark(repo, number, token, sha)


def main() -> None:
    if "--self-test" in sys.argv:
        cmd_self_test()
        return
    if os.environ.get("EVENT_NAME", "").strip() == "schedule":
        cmd_sweep()
        return
    cmd_run()


if __name__ == "__main__":
    main()
