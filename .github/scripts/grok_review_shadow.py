#!/usr/bin/env python3
"""Shadow Grok review: collect on main's script, evaluate with the xAI key, publish statuses.

The workflow listens for CI's requested run. Collection is read-only. The evaluator
checks out main and reads one pack file from a directory outside that checkout. The
publisher posts Principled Engineering Review (next) and Security Review (next) on
the triggering head after it re-reads the pull request. Production readiness and the
OpenBot notice stay on the existing workflows; the consumer command only logs the
decision it would have made.
"""

from __future__ import annotations

import base64
import json
import os
import re
import stat
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import grok_review as review  # noqa: E402
from groomed_issue_contract import STATUS_ACCEPTANCE_REVIEW, STATUS_GROOMED_ISSUE  # noqa: E402

SHADOW_WORKFLOW = "Grok review shadow"
SHADOW_WORKFLOW_PATH = ".github/workflows/grok-review-shadow.yml"
CONSUMER_WORKFLOW_PATH = ".github/workflows/grok-review-shadow-consumers.yml"
PACK_MEMBER = "pack.txt"
HANDOFF_MEMBER = "handoff.json"
MAX_ZIP_MEMBERS = 1
ENGINEERING_CONTEXT = "Principled Engineering Review (next)"
SECURITY_CONTEXT = "Security Review (next)"
PRODUCTION_CONTEXTS = ("Principled Engineering Review", "Security Review")
CHECKOUT_SHA = "fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09"
UPLOAD_SHA = "ea165f8d65b6e75b540449e92b4886f43607fa02"
JOB_TIMEOUTS = {"pending": 10, "collect": 15, "evaluate": 90, "publish": 10}
HANDOFF_NAME = "shadow-handoff"
ROOT = Path(__file__).resolve().parents[2]


class ShadowStop(Exception):
    """The stage refuses the input. The message is a stable reason, not a secret."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def die(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        die(f"missing required environment variable {name}")
    return value


def write_outputs(pairs: dict[str, str]) -> None:
    path = os.environ.get("GITHUB_OUTPUT", "").strip()
    lines = []
    for key, value in pairs.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]+", key):
            die(f"refusing output name {key}")
        if "\n" in value or "\r" in value:
            die(f"refusing multiline output {key}")
        lines.append(f"{key}={value}")
    text = "\n".join(lines) + ("\n" if lines else "")
    if not path:
        print(text, end="")
        return
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(text)


def github_request(
    url: str,
    token: str,
    payload: dict | None = None,
    method: str | None = None,
    *,
    missing_ok: bool = False,
) -> object:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method=method or ("POST" if data is not None else "GET"),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "grok-review-shadow",
            "X-GitHub-Api-Version": "2022-11-28",
            **({"Content-Type": "application/json"} if data is not None else {}),
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:500]
        if missing_ok and error.code == 404:
            return None
        die(f"HTTP {error.code} from {url.split('?', 1)[0]}: {detail}")
    except urllib.error.URLError as error:
        die(f"request failed for {url.split('?', 1)[0]}: {error}")
    if not raw:
        return {}
    return json.loads(raw.decode("utf-8"))


def branch_problem(branch: str) -> str | None:
    if not branch or len(branch) > 200 or ".." in branch.split("/"):
        return "branch"
    if re.search(r"[\s\x00-\x1f$`;&|<>\\{}?#'\"]", branch):
        return "branch"
    return None


def fetch_pulls(repo: str, branch: str, token: str) -> list:
    owner = repo.split("/", 1)[0]
    quoted = urllib.parse.quote(branch, safe="/")
    url = f"{review.GITHUB_API}/repos/{repo}/pulls?state=all&per_page=20&head={urllib.parse.quote(owner, safe='')}:{quoted}"
    payload = github_request(url, token)
    if not isinstance(payload, list):
        die("pulls lookup returned an unexpected payload")
    return payload


def resolve_identity(token: str) -> tuple[dict | None, str | None]:
    """Return the live pull request, or a reason to publish nothing."""
    repository = require_env("REPO")
    event_name = require_env("UPSTREAM_EVENT")
    head_repo = require_env("HEAD_REPO")
    record_sha = require_env("HEAD_SHA")
    branch = require_env("HEAD_BRANCH")
    if branch_problem(branch):
        return None, "branch"
    if repository != review.ALLOWED_REPOSITORY or head_repo != review.ALLOWED_REPOSITORY:
        return None, "wrong-repository"
    if event_name != "pull_request":
        return None, "event"
    if not re.fullmatch(r"[0-9a-fA-F]{40}", record_sha):
        return None, "head-sha"
    pulls = fetch_pulls(repository, branch, token)
    live, problem = review.select_branch_pr(pulls)
    if problem:
        return None, problem
    identity = review.identity_problem(
        repository=repository,
        event_name=event_name,
        record_repository=head_repo,
        record_pr=live.get("number") if isinstance(live, dict) else None,
        record_sha=record_sha,
        live_pr=live,
    )
    if identity:
        return None, identity
    return live, None


def _zip_member_mode(info: zipfile.ZipInfo) -> int:
    return (info.external_attr >> 16) & 0o170000


def inspect_archive(
    blob: bytes,
    *,
    allowed_name: str,
    dest_dir: Path,
    trusted_dir: Path,
) -> bytes:
    """Extract the one allowlisted regular file outside the trusted checkout."""
    dest_resolved = dest_dir.resolve()
    trusted_resolved = trusted_dir.resolve()
    if dest_resolved == trusted_resolved or trusted_resolved in dest_resolved.parents:
        raise ShadowStop("dest-inside-trusted")
    if dest_resolved in trusted_resolved.parents:
        raise ShadowStop("dest-above-trusted")
    if len(blob) > review.MAX_COLLECTION_BYTES + 4096:
        raise ShadowStop("archive-bytes")
    try:
        archive = zipfile.ZipFile(BytesIO(blob))
    except zipfile.BadZipFile as error:
        raise ShadowStop("bad-zip") from error
    infos = archive.infolist()
    names = [info.filename for info in infos]
    if len(infos) != MAX_ZIP_MEMBERS or len(set(names)) != len(names):
        raise ShadowStop("member-count")
    info = infos[0]
    name = info.filename
    leaf = Path(name).name
    if leaf.endswith(".py") or leaf in {"grok_review.py", "grok_review_shadow.py"}:
        raise ShadowStop("reviewer-named")
    if name != allowed_name or name != leaf or ".." in Path(name).parts:
        raise ShadowStop("member-name")
    mode = _zip_member_mode(info)
    if stat.S_ISLNK(mode) or stat.S_ISDIR(mode) or info.is_dir():
        raise ShadowStop("member-kind")
    if info.file_size > review.MAX_COLLECTION_BYTES or info.compress_size > review.MAX_COLLECTION_BYTES:
        raise ShadowStop("member-bytes")
    data = archive.read(info)
    if len(data) > review.MAX_COLLECTION_BYTES:
        raise ShadowStop("member-bytes")
    if b"\0" in data:
        raise ShadowStop("member-binary")
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / allowed_name
    if target.is_symlink() or target.resolve().parent != dest_resolved:
        raise ShadowStop("extract-path")
    target.write_bytes(data)
    return data


def hold_to_byte_cap(pack: str) -> str:
    """The pack handed to the zip always fits the byte cap, marker included.

    Character truncation can still be over the byte cap, and so can a shorter
    pack of multi-byte text. This is the one place that cuts for transport.
    """
    cap = review.MAX_COLLECTION_BYTES
    raw = pack.encode("utf-8")
    if len(raw) <= cap:
        return pack
    marker = "\n\n[pack truncated]\n"
    marker_bytes = marker.encode("utf-8")
    budget = cap - len(marker_bytes)
    if budget < 1:
        die("byte cap is smaller than the truncation marker")
    # Drop a split code point at the cut. The marker then fits in the cap.
    text = raw[:budget].decode("utf-8", errors="ignore")
    held = text + marker
    while len(held.encode("utf-8")) > cap and text:
        text = text[:-1]
        held = text + marker
    if len(held.encode("utf-8")) > cap:
        die("could not hold the pack to the byte cap")
    return held


def build_pack_zip(pack: str) -> bytes:
    if len(pack.encode("utf-8")) > review.MAX_COLLECTION_BYTES:
        die("pack exceeds the byte cap")
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(PACK_MEMBER, pack.encode("utf-8"))
    return buffer.getvalue()


def run_git(cwd: Path, args: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or error.stdout or "").strip()
        die(f"git {' '.join(args[:2])} failed: {detail[:300]}")
    return result.stdout


def collect_pack(live: dict, work: Path) -> str:
    """Fetch the reviewed head into work and return the pack from main's collector."""
    head_sha = (live.get("head") or {}).get("sha") or ""
    base_sha = (live.get("base") or {}).get("sha") or ""
    if not re.fullmatch(r"[0-9a-fA-F]{40}", head_sha) or not re.fullmatch(r"[0-9a-fA-F]{40}", base_sha):
        die("pull request is missing a commit sha")
    checkout = work / "pr"
    checkout.mkdir(parents=True, exist_ok=True)
    run_git(checkout, ["init", "-q"])
    run_git(checkout, ["config", "core.symlinks", "false"])
    run_git(checkout, ["remote", "add", "origin", f"https://github.com/{review.ALLOWED_REPOSITORY}.git"])
    run_git(checkout, ["fetch", "-q", "--no-tags", "origin", head_sha, base_sha])
    run_git(checkout, ["-c", "advice.detachedHead=false", "checkout", "-q", head_sha])
    previous = Path.cwd()
    os.chdir(checkout)
    try:
        changed = review.changed_name_status(base_sha, head_sha)
        neighbors = review.collect_neighbors([path for _status, path in changed])
        pack, _truncated = review.build_pack(
            title=str(live.get("title") or ""),
            body=str(live.get("body") or ""),
            base_sha=base_sha,
            head_sha=head_sha,
            changed=changed,
        )
    finally:
        os.chdir(previous)
    # File-count caps stay hard stops. A pack already held to the character cap,
    # including one whose own source contains the truncation markers, is reviewed.
    refusal = collection_refusal(len(changed), len(neighbors))
    if refusal:
        die(f"collection stopped at {refusal}")
    return hold_to_byte_cap(pack)


def collection_refusal(changed_count: int, neighbor_count: int) -> str | None:
    """Hard stops only. Truncation is build_pack's bool, never a search of pack text."""
    if changed_count > review.MAX_CHANGED_FILES:
        return "file-count"
    if neighbor_count > review.MAX_NEIGHBOR_FILES:
        return "neighbor-count"
    return None


def cmd_pending() -> None:
    token = require_env("GITHUB_TOKEN")
    live, problem = resolve_identity(token)
    if problem or live is None:
        print(json.dumps({"pending": False, "reason": problem or "no-pr"}))
        return
    sha = live["head"]["sha"]
    for context in (ENGINEERING_CONTEXT, SECURITY_CONTEXT):
        post_status(token, sha, context, "pending", "Shadow review is running")
    print(json.dumps({"pending": True, "pr": live["number"], "sha": sha}))


def cmd_collect() -> None:
    token = require_env("GITHUB_TOKEN")
    live, problem = resolve_identity(token)
    if problem or live is None:
        write_outputs({"eligible": "false", "pack_b64": ""})
        print(json.dumps({"eligible": False, "reason": problem or "no-pr"}))
        return
    work = Path(require_env("COLLECT_DIR"))
    trusted = Path(require_env("GITHUB_WORKSPACE")).resolve()
    if work.resolve() == trusted or trusted in work.resolve().parents:
        die("collection directory is inside the trusted checkout")
    pack = collect_pack(live, work)
    blob = build_pack_zip(pack)
    encoded = base64.b64encode(blob).decode("ascii")
    write_outputs({"eligible": "true", "pack_b64": encoded})
    print(json.dumps({"eligible": True, "pr": live["number"], "bytes": len(blob)}))


def _one_review(mode: str, prompt: str, pack: str, api_key: str, model: str) -> str | None:
    try:
        return review.call_xai(prompt, pack, api_key, model)
    except SystemExit as error:
        print(f"{mode} model call stopped: {error}", file=sys.stderr)
        return None


def cmd_evaluate() -> None:
    encoded = require_env("PACK_B64")
    try:
        blob = base64.b64decode(encoded.encode("ascii"), validate=True)
    except (ValueError, UnicodeError):
        die("pack encoding is not base64")
    trusted = Path(require_env("GITHUB_WORKSPACE"))
    dest = Path(require_env("PACK_DIR"))
    try:
        pack_bytes = inspect_archive(blob, allowed_name=PACK_MEMBER, dest_dir=dest, trusted_dir=trusted)
    except ShadowStop as error:
        die(f"pack archive refused: {error.reason}")
    pack = pack_bytes.decode("utf-8", errors="replace")
    if review.collection_block(0, 0, len(pack_bytes)):
        die("pack exceeds the byte cap after extraction")
    token = require_env("GITHUB_TOKEN")
    live, problem = resolve_identity(token)
    if problem or live is None:
        die(f"evaluate identity refused: {problem or 'no-pr'}")
    api_key = require_env("XAI_API_KEY")
    model = os.environ.get("XAI_MODEL", review.DEFAULT_MODEL).strip() or review.DEFAULT_MODEL
    engineering_prompt = review.load_prompt_at(ROOT / ".github/grok-review-prompt.md", review.ENGINEERING_MODE)
    security_prompt = review.load_prompt_at(ROOT / ".github/grok-security-prompt.md", review.SECURITY_MODE)
    engineering_text = _one_review(review.ENGINEERING_MODE, engineering_prompt, pack, api_key, model) or ""
    security_text = _one_review(review.SECURITY_MODE, security_prompt, pack, api_key, model) or ""
    record = {
        "repository": review.ALLOWED_REPOSITORY,
        "pr_number": live["number"],
        "head_sha": live["head"]["sha"],
        "head_repository": review.ALLOWED_REPOSITORY,
        "engineering_text": engineering_text,
        "security_text": security_text,
    }
    raw = json.dumps(record, ensure_ascii=True).encode("utf-8")
    write_outputs({"verdict_b64": base64.b64encode(raw).decode("ascii")})
    print(json.dumps({
        "pr": live["number"],
        "sha": live["head"]["sha"],
        "engineering": review.status_for_text(review.ENGINEERING_MODE, engineering_text),
        "security": review.status_for_text(review.SECURITY_MODE, security_text),
    }))


def post_status(token: str, sha: str, context: str, state: str, description: str) -> None:
    if context not in {ENGINEERING_CONTEXT, SECURITY_CONTEXT}:
        die(f"refusing context {context}")
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    run_id = os.environ.get("GITHUB_RUN_ID", "").strip()
    target = None
    if re.fullmatch(r"\d+", run_id):
        target = f"{server}/{review.ALLOWED_REPOSITORY}/actions/runs/{run_id}"
    payload = {"state": state, "context": context, "description": description[:140]}
    if target:
        payload["target_url"] = target
    github_request(
        f"{review.GITHUB_API}/repos/{review.ALLOWED_REPOSITORY}/statuses/{sha}",
        token,
        payload,
        method="POST",
    )


def load_verdict(encoded: str) -> dict | None:
    if not encoded.strip():
        return None
    try:
        raw = base64.b64decode(encoded.encode("ascii"), validate=True)
        record = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(record, dict):
        return None
    return record


def cmd_publish() -> None:
    token = require_env("GITHUB_TOKEN")
    live, problem = resolve_identity(token)
    if problem or live is None:
        write_outputs({"handoff": "false"})
        print(json.dumps({"posted": False, "reason": problem or "no-pr"}))
        return
    record = load_verdict(os.environ.get("VERDICT_B64", ""))
    record_pr = live["number"]
    record_sha = live["head"]["sha"]
    engineering_text = ""
    security_text = ""
    if record is not None:
        try:
            record_pr_value = int(record.get("pr_number"))
        except (TypeError, ValueError):
            record_pr_value = None
        identity = review.identity_problem(
            repository=review.ALLOWED_REPOSITORY,
            event_name="pull_request",
            record_repository=str(record.get("repository") or ""),
            record_pr=record_pr_value,
            record_sha=str(record.get("head_sha") or ""),
            live_pr=live,
        )
        if identity:
            write_outputs({"handoff": "false"})
            print(json.dumps({"posted": False, "reason": identity}))
            return
        record_pr = record_pr_value
        record_sha = str(record.get("head_sha") or "")
        engineering_text = str(record.get("engineering_text") or "")
        security_text = str(record.get("security_text") or "")
        head_repo = str(record.get("head_repository") or "")
        if head_repo != review.ALLOWED_REPOSITORY:
            write_outputs({"handoff": "false"})
            print(json.dumps({"posted": False, "reason": "fork"}))
            return
    engineering_state = review.status_for_text(review.ENGINEERING_MODE, engineering_text)
    security_state = review.status_for_text(review.SECURITY_MODE, security_text)
    post_status(token, record_sha, ENGINEERING_CONTEXT, engineering_state, "Shadow engineering review recorded")
    post_status(token, record_sha, SECURITY_CONTEXT, security_state, "Shadow security review recorded")
    handoff = {
        "repository": review.ALLOWED_REPOSITORY,
        "pr_number": record_pr,
        "head_repository": review.ALLOWED_REPOSITORY,
        "head_sha": record_sha,
        "workflow": SHADOW_WORKFLOW,
        "workflow_path": SHADOW_WORKFLOW_PATH,
        "run_id": os.environ.get("GITHUB_RUN_ID", "").strip(),
        "engineering_text": engineering_text,
        "security_text": security_text,
        "engineering_state": engineering_state,
        "security_state": security_state,
    }
    dest = Path(require_env("HANDOFF_DIR"))
    trusted = Path(require_env("GITHUB_WORKSPACE")).resolve()
    if dest.resolve() == trusted or trusted in dest.resolve().parents:
        die("handoff directory is inside the trusted checkout")
    dest.mkdir(parents=True, exist_ok=True)
    (dest / HANDOFF_MEMBER).write_text(json.dumps(handoff, ensure_ascii=True), encoding="utf-8")
    write_outputs({"handoff": "true"})
    print(json.dumps({
        "posted": True,
        "pr": record_pr,
        "sha": record_sha,
        "engineering": engineering_state,
        "security": security_state,
    }))


def newest_state(statuses: list[dict], context: str) -> str | None:
    for status in statuses:
        if status.get("context") == context and status.get("state"):
            return str(status["state"])
    return None


def consumer_plan(
    run: dict | None,
    handoff: dict | None,
    live_pr: dict | None,
    checks: list[dict],
    statuses: list[dict],
) -> dict:
    """Dry-run decision. The caller logs it and leaves the pull request untouched."""
    from pr_ready_when_green import shadow_decision

    if not isinstance(run, dict) or not isinstance(handoff, dict) or not isinstance(live_pr, dict):
        return {"action": "none", "reason": "missing"}
    repo = ((run.get("repository") or {}).get("full_name")) or run.get("repository_full_name") or ""
    if run.get("name") != SHADOW_WORKFLOW or run.get("path") != SHADOW_WORKFLOW_PATH:
        return {"action": "none", "reason": "workflow"}
    if repo != review.ALLOWED_REPOSITORY or handoff.get("repository") != review.ALLOWED_REPOSITORY:
        return {"action": "none", "reason": "wrong-repository"}
    if str(run.get("id") or "") != str(handoff.get("run_id") or ""):
        return {"action": "none", "reason": "run"}
    try:
        record_pr = int(handoff.get("pr_number"))
    except (TypeError, ValueError):
        return {"action": "none", "reason": "record"}
    identity = review.identity_problem(
        repository=review.ALLOWED_REPOSITORY,
        event_name="pull_request",
        record_repository=str(handoff.get("head_repository") or ""),
        record_pr=record_pr,
        record_sha=str(handoff.get("head_sha") or ""),
        live_pr=live_pr,
    )
    if identity:
        return {"action": "none", "reason": identity}
    author = ((live_pr.get("user") or {}).get("login")) or ""
    decision = shadow_decision(
        pr=live_pr,
        checks=checks,
        statuses=statuses,
        head_sha=str(handoff.get("head_sha") or ""),
        engineering_text=str(handoff.get("engineering_text") or ""),
        security_text=str(handoff.get("security_text") or ""),
    )
    return {
        "action": "log",
        "decision": decision,
        "notice": {"dry_run": True, "pr_number": live_pr.get("number"), "pr_author": author},
    }


def cmd_consumers() -> None:
    """Log the shadow draft decision and the notice fields. Posts nothing."""
    token = require_env("GITHUB_TOKEN")
    repo = require_env("REPO")
    run_id = require_env("SHADOW_RUN_ID")
    if repo != review.ALLOWED_REPOSITORY or not re.fullmatch(r"\d+", run_id):
        print(json.dumps({"action": "none", "reason": "run"}))
        return
    run = github_request(f"{review.GITHUB_API}/repos/{repo}/actions/runs/{run_id}", token)
    if not isinstance(run, dict):
        print(json.dumps({"action": "none", "reason": "run"}))
        return
    run["repository_full_name"] = repo
    artifacts = github_request(
        f"{review.GITHUB_API}/repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100",
        token,
    )
    listed = artifacts.get("artifacts") if isinstance(artifacts, dict) else None
    matched = [item for item in listed or [] if isinstance(item, dict) and item.get("name") == HANDOFF_NAME]
    if len(matched) != 1 or matched[0].get("expired"):
        print(json.dumps({"action": "none", "reason": "handoff"}))
        return
    artifact_id = matched[0].get("id")
    blob = _download_zip(f"{review.GITHUB_API}/repos/{repo}/actions/artifacts/{artifact_id}/zip", token)
    trusted = Path(require_env("GITHUB_WORKSPACE"))
    dest = Path(require_env("HANDOFF_DIR"))
    try:
        raw = inspect_archive(blob, allowed_name=HANDOFF_MEMBER, dest_dir=dest, trusted_dir=trusted)
        handoff = json.loads(raw.decode("utf-8"))
    except (ShadowStop, json.JSONDecodeError) as error:
        reason = error.reason if isinstance(error, ShadowStop) else "handoff"
        print(json.dumps({"action": "none", "reason": reason}))
        return
    if not isinstance(handoff, dict):
        print(json.dumps({"action": "none", "reason": "handoff"}))
        return
    live, problem = _live_from_handoff(token, handoff)
    if problem or live is None:
        print(json.dumps({"action": "none", "reason": problem or "no-pr"}))
        return
    sha = str(handoff.get("head_sha") or "")
    checks_payload = github_request(
        f"{review.GITHUB_API}/repos/{repo}/commits/{sha}/check-runs?per_page=100",
        token,
    )
    checks = checks_payload.get("check_runs") if isinstance(checks_payload, dict) else []
    statuses = github_request(f"{review.GITHUB_API}/repos/{repo}/commits/{sha}/statuses?per_page=100", token)
    plan = consumer_plan(
        run,
        handoff,
        live,
        checks if isinstance(checks, list) else [],
        statuses if isinstance(statuses, list) else [],
    )
    print(json.dumps(plan, ensure_ascii=True))


def fetch_pr(repo: str, number: int, token: str) -> dict | None:
    payload = github_request(
        f"{review.GITHUB_API}/repos/{repo}/pulls/{number}",
        token,
        missing_ok=True,
    )
    if payload is None:
        return None
    if not isinstance(payload, dict):
        die("pull request lookup returned an unexpected payload")
    return payload


def _live_from_handoff(token: str, handoff: dict) -> tuple[dict | None, str | None]:
    repo = str(handoff.get("repository") or "")
    try:
        number = int(handoff.get("pr_number"))
    except (TypeError, ValueError):
        return None, "record"
    if repo != review.ALLOWED_REPOSITORY:
        return None, "wrong-repository"
    live = fetch_pr(repo, number, token)
    if live is None:
        return None, "no-pr"
    return live, None


def _download_zip(url: str, token: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "grok-review-shadow",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            blob = response.read()
    except urllib.error.HTTPError as error:
        die(f"HTTP {error.code} downloading artifact")
    if len(blob) > review.MAX_COLLECTION_BYTES + 4096:
        die("artifact exceeds the byte cap")
    return blob


def _zip_with(members: list[tuple[str, bytes, int | None]]) -> bytes:
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data, mode in members:
            info = zipfile.ZipInfo(name)
            if mode is not None:
                info.external_attr = mode << 16
            archive.writestr(info, data)
    return buffer.getvalue()


def _workflow_text(name: str) -> str:
    return (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")


def _run_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        match = re.match(r"^(\s*)run:\s*\|?\s*$", line)
        inline = re.match(r"^\s*run:\s*(\S.*)$", line)
        if inline and "${{" in inline.group(1):
            blocks.append(inline.group(1))
        if match:
            indent = len(match.group(1))
            index += 1
            chunk: list[str] = []
            while index < len(lines):
                current = lines[index]
                if current.strip() and (len(current) - len(current.lstrip(" "))) <= indent:
                    break
                chunk.append(current)
                index += 1
            blocks.append("\n".join(chunk))
            continue
        index += 1
    return blocks


def _assert_workflow() -> None:
    shadow = _workflow_text("grok-review-shadow.yml")
    consumer = _workflow_text("grok-review-shadow-consumers.yml")
    production = _workflow_text("grok-review.yml")
    if "pull_request_target" in shadow or "pull_request_target" in consumer:
        die("shadow workflows must listen on workflow_run")
    if "pull_request_target" not in production:
        die("production grok-review.yml stays on its current trigger")
    if "name: Grok review\n" not in production:
        die("production workflow name changed")
    for label in PRODUCTION_CONTEXTS:
        if label in shadow:
            die(f"shadow workflow file contains the production context {label}")
    if "permissions: {}" not in shadow.split("jobs:", 1)[0]:
        die("shadow workflow permissions are not empty")
    if f"actions/checkout@{CHECKOUT_SHA}" not in shadow or f"actions/upload-artifact@{UPLOAD_SHA}" not in shadow:
        die("shadow actions are not pinned to a full commit")
    if re.search(r"uses:\s+\S+@v\d+", shadow):
        die("shadow workflow uses a floating action tag")
    for block in _run_blocks(shadow) + _run_blocks(consumer):
        if "${{" in block:
            die("a run script interpolates a GitHub expression")
    for job, minutes in JOB_TIMEOUTS.items():
        if f"{job}:" not in shadow or f"timeout-minutes: {minutes}" not in shadow:
            die(f"missing timeout for {job}")
    if JOB_TIMEOUTS["evaluate"] * 60 < 6 * 600:
        die("evaluate timeout is shorter than six model calls")
    collect = shadow.split("\n  collect:", 1)[1].split("\n  evaluate:", 1)[0]
    evaluate = shadow.split("\n  evaluate:", 1)[1].split("\n  publish:", 1)[0]
    publish = shadow.split("\n  publish:", 1)[1]
    if "environment: grok-review" not in evaluate:
        die("evaluate is missing the grok-review environment")
    if "environment:" in collect:
        die("collect declares an environment")
    if "XAI_API_KEY" in collect or "XAI_API_KEY" in publish:
        die("the model key is on the evaluator only")
    if re.search(r":\s*write", collect) or re.search(r":\s*write", evaluate):
        die("collect and evaluate have no write permission")
    if "statuses: write" not in publish:
        die("publisher is missing statuses: write")
    ready = _workflow_text("pr-ready-when-green.yml")
    notify = _workflow_text("ci-notify-openbot.yml")
    if "Grok review shadow" in ready or "Grok review shadow" in notify:
        die("production listeners include the shadow workflow")
    if "Grok review shadow" not in consumer:
        die("consumer workflow is not bound to the shadow workflow")


def run_self_tests() -> None:
    _assert_workflow()
    source = Path(__file__).read_text(encoding="utf-8")
    publish_source = source.split("def cmd_publish", 1)[1].split("\ndef ", 1)[0]
    for label in PRODUCTION_CONTEXTS:
        if label in publish_source:
            die("publisher source names a production context")
    consumer_source = source.split("def cmd_consumers", 1)[1].split("\ndef ", 1)[0]
    for banned in ("convert_ready", "markPullRequestReadyForReview", "OPENBOT", "sync_label"):
        if banned in consumer_source:
            die(f"consumer refers to {banned}")
    with __import__("tempfile").TemporaryDirectory() as tmp:
        root = Path(tmp)
        trusted = root / "checkout"
        trusted.mkdir()
        reviewer = trusted / "grok_review.py"
        reviewer.write_text("ORIGINAL", encoding="utf-8")
        dest = root / "outside"
        good = _zip_with([(PACK_MEMBER, b"pack-body\n", 0o100644)])
        data = inspect_archive(good, allowed_name=PACK_MEMBER, dest_dir=dest, trusted_dir=trusted)
        if data != b"pack-body\n":
            die("good archive bytes")
        if reviewer.read_text(encoding="utf-8") != "ORIGINAL":
            die("good archive touched the trusted reviewer")
        hostile = _zip_with([
            ("grok_review.py", b"OVERWRITE", 0o100644),
        ])
        try:
            inspect_archive(hostile, allowed_name=PACK_MEMBER, dest_dir=root / "hostile", trusted_dir=trusted)
        except ShadowStop as error:
            if error.reason != "reviewer-named":
                die(f"reviewer-named member reason {error.reason}")
        else:
            die("reviewer-named member was extracted")
        if reviewer.read_text(encoding="utf-8") != "ORIGINAL":
            die("reviewer-named member modified the trusted reviewer")
        linked = _zip_with([(PACK_MEMBER, b"link", 0o120777)])
        try:
            inspect_archive(linked, allowed_name=PACK_MEMBER, dest_dir=root / "link", trusted_dir=trusted)
        except ShadowStop as error:
            if error.reason != "member-kind":
                die(f"symlink member reason {error.reason}")
        else:
            die("symlink member was extracted")
        traversal = _zip_with([(f"../{PACK_MEMBER}", b"x", 0o100644)])
        try:
            inspect_archive(traversal, allowed_name=PACK_MEMBER, dest_dir=root / "traverse", trusted_dir=trusted)
        except ShadowStop:
            pass
        else:
            die("traversal member was extracted")
        duplicate = _zip_with([(PACK_MEMBER, b"a", 0o100644), (PACK_MEMBER, b"b", 0o100644)])
        try:
            inspect_archive(duplicate, allowed_name=PACK_MEMBER, dest_dir=root / "dup", trusted_dir=trusted)
        except ShadowStop as error:
            if error.reason != "member-count":
                die(f"duplicate member reason {error.reason}")
        else:
            die("duplicate member was extracted")
        try:
            inspect_archive(good, allowed_name=PACK_MEMBER, dest_dir=trusted / "nested", trusted_dir=trusted)
        except ShadowStop as error:
            if error.reason != "dest-inside-trusted":
                die(f"trusted dest reason {error.reason}")
        else:
            die("archive extracted inside the trusted checkout")
    passed = consumer_plan(
        {"id": 9, "name": SHADOW_WORKFLOW, "path": SHADOW_WORKFLOW_PATH, "repository_full_name": review.ALLOWED_REPOSITORY},
        {
            "repository": review.ALLOWED_REPOSITORY,
            "pr_number": 883,
            "head_repository": review.ALLOWED_REPOSITORY,
            "head_sha": "abc",
            "run_id": "9",
            "engineering_text": "approve-as-is\n",
            "security_text": "Verdict: approve-as-is\n",
        },
        {
            "number": 883,
            "state": "open",
            "draft": True,
            "labels": [],
            "base": {"ref": "main"},
            "head": {"sha": "abc", "repo": {"full_name": review.ALLOWED_REPOSITORY}},
            "user": {"login": "kazetsukaiyuni"},
        },
        [
            {"name": "test", "status": "completed", "conclusion": "success"},
            {"name": "webui", "status": "completed", "conclusion": "success"},
            {"name": "prod-image", "status": "completed", "conclusion": "success"},
            {"name": "commitlint", "status": "completed", "conclusion": "success"},
        ],
        [
            {"context": ENGINEERING_CONTEXT, "state": "success"},
            {"context": SECURITY_CONTEXT, "state": "success"},
            {"context": STATUS_GROOMED_ISSUE, "state": "success", "created_at": "2026-01-01T00:00:00Z"},
            {"context": STATUS_ACCEPTANCE_REVIEW, "state": "success", "created_at": "2026-01-01T00:00:00Z"},
        ],
    )
    if passed.get("decision") != "would-ready" or passed["notice"]["pr_number"] != 883:
        die(f"consumer would-ready plan {passed}")
    if passed["notice"]["pr_author"] != "kazetsukaiyuni" or passed["notice"]["dry_run"] is not True:
        die("consumer notice fields")
    failed = consumer_plan(
        {"id": 9, "name": SHADOW_WORKFLOW, "path": SHADOW_WORKFLOW_PATH, "repository_full_name": review.ALLOWED_REPOSITORY},
        {
            "repository": review.ALLOWED_REPOSITORY,
            "pr_number": 883,
            "head_repository": review.ALLOWED_REPOSITORY,
            "head_sha": "abc",
            "run_id": "9",
            "engineering_text": "approve-as-is\n",
            "security_text": "",
        },
        {
            "number": 883,
            "state": "open",
            "draft": True,
            "labels": [],
            "base": {"ref": "main"},
            "head": {"sha": "abc", "repo": {"full_name": review.ALLOWED_REPOSITORY}},
            "user": {"login": "kazetsukaiyuni"},
        },
        [
            {"name": "test", "status": "completed", "conclusion": "success"},
            {"name": "webui", "status": "completed", "conclusion": "success"},
            {"name": "prod-image", "status": "completed", "conclusion": "success"},
            {"name": "commitlint", "status": "completed", "conclusion": "success"},
        ],
        [
            {"context": ENGINEERING_CONTEXT, "state": "success"},
            {"context": SECURITY_CONTEXT, "state": "failure"},
            {"context": STATUS_GROOMED_ISSUE, "state": "success", "created_at": "2026-01-01T00:00:00Z"},
            {"context": STATUS_ACCEPTANCE_REVIEW, "state": "success", "created_at": "2026-01-01T00:00:00Z"},
        ],
    )
    if failed.get("decision") != "red:Security Review" or failed["notice"]["pr_author"] != "kazetsukaiyuni":
        die(f"consumer failed-verdict plan {failed}")
    absent = consumer_plan(None, None, None, [], [])
    if absent.get("action") != "none":
        die("missing handoff must take no action")
    marker_pack, marker_cut = review.finish_pack(
        "file content says [pack truncated] and [diff truncated]\n"
    )
    if marker_cut or "[pack truncated]" not in marker_pack or "[diff truncated]" not in marker_pack:
        die("marker strings in file content were treated as a cap")
    at_cap, at_cap_cut = review.finish_pack("y" * review.MAX_PACK_CHARS)
    if at_cap_cut or len(at_cap) != review.MAX_PACK_CHARS:
        die("pack at the cap was cut")
    over, over_cut = review.finish_pack("z" * (review.MAX_PACK_CHARS + 1))
    if not over_cut or not over.endswith("[pack truncated]\n") or len(over) <= review.MAX_PACK_CHARS:
        die("pack over the cap did not report truncation")
    if collection_refusal(1, 1) is not None:
        die("in-cap collection was refused")
    if collection_refusal(review.MAX_CHANGED_FILES + 1, 0) != "file-count":
        die("file-count cap was not a hard stop")
    if collection_refusal(0, review.MAX_NEIGHBOR_FILES + 1) != "neighbor-count":
        die("neighbor-count cap was not a hard stop")
    over_chars, _over_cut = review.finish_pack("z" * (review.MAX_PACK_CHARS + 1))
    multi = "é" * 150_000
    _multi_text, multi_cut = review.finish_pack(multi)
    if multi_cut or len(multi.encode("utf-8")) <= review.MAX_COLLECTION_BYTES:
        die("multi-byte sample was not under the character cap and over the byte cap")
    with __import__("tempfile").TemporaryDirectory() as transport_tmp:
        transport = Path(transport_tmp)
        for label, sample in (("character-cap", over_chars), ("multi-byte", multi)):
            held = hold_to_byte_cap(sample)
            raw = held.encode("utf-8")
            if len(raw) > review.MAX_COLLECTION_BYTES or not held.endswith("[pack truncated]\n"):
                die(f"{label} pack was not held to the byte cap")
            blob = build_pack_zip(held)
            trusted = transport / f"trusted-{label}"
            trusted.mkdir()
            data = inspect_archive(
                blob,
                allowed_name=PACK_MEMBER,
                dest_dir=transport / f"out-{label}",
                trusted_dir=trusted,
            )
            if data != raw or review.collection_block(0, 0, len(data)):
                die(f"{label} pack failed the evaluate byte check")
    print("shadow self-test OK")


def main() -> None:
    if "--self-test" in sys.argv:
        run_self_tests()
        return
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    commands = {
        "pending": cmd_pending,
        "collect": cmd_collect,
        "evaluate": cmd_evaluate,
        "publish": cmd_publish,
        "consumers": cmd_consumers,
    }
    if command not in commands:
        die("usage: grok_review_shadow.py pending|collect|evaluate|publish|consumers|--self-test")
    commands[command]()


if __name__ == "__main__":
    main()
