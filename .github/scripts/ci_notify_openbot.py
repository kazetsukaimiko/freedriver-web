#!/usr/bin/env python3
"""POST a signed OpenBot envelope after a workflow run completes.

The pull request is the open one whose head is this commit. A merged pull
request for the same commit is left out, so a main SHA is not reported as the
last merged pull request. The shadow review workflow is not in this listener.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone


def select_open_pr(pulls: object, sha: str) -> dict | None:
    if not isinstance(pulls, list):
        return None
    for pr in pulls:
        if not isinstance(pr, dict) or pr.get("state") != "open":
            continue
        head = ((pr.get("head") or {}).get("sha")) or ""
        if head == sha:
            return pr
    return None


def die(message: str, code: int = 2) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def lookup_pr(repo: str, sha: str, token: str) -> dict | None:
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/commits/{sha}/pulls",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "ci-notify-openbot",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            pulls = json.load(response)
    except urllib.error.HTTPError as error:
        print(f"commit pulls {error.code}", file=sys.stderr)
        return None
    return select_open_pr(pulls, sha)


def cmd_self_test() -> None:
    sha = "abc"
    merged = {"state": "closed", "number": 882, "head": {"sha": sha}, "user": {"login": "old"}}
    live = {"state": "open", "number": 883, "head": {"sha": sha}, "user": {"login": "kazetsukaiyuni"}}
    other = {"state": "open", "number": 884, "head": {"sha": "other"}, "user": {"login": "nope"}}
    chosen = select_open_pr([merged, other, live], sha)
    if chosen is None or chosen["number"] != 883:
        die("self-test: open head should win over a merged pull request")
    if select_open_pr([merged], sha) is not None:
        die("self-test: a merged pull request is not the notice target")
    if select_open_pr([], sha) is not None:
        die("self-test: empty lookup")
    print("self-test OK")


def cmd_run() -> None:
    url = os.environ.get("OPENBOT_WEBHOOK_URL", "")
    secret = os.environ.get("OPENBOT_SIGNING_SECRET", "")
    if not url or not secret:
        die("missing OPENBOT_WEBHOOK_URL or OPENBOT_SIGNING_SECRET")

    repo = os.environ["REPO"]
    sha = os.environ["SHA"]
    pr = lookup_pr(repo, sha, os.environ["GH_TOKEN"])
    pr_number = None if pr is None else pr.get("number")
    pr_url = None if pr is None else pr.get("html_url")
    user = {} if pr is None else (pr.get("user") or {})
    pr_author = user.get("login")
    payload = {
        "type": "ci-run-completed",
        "occurredAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "data": {
            "repo": repo,
            "workflow": os.environ.get("WORKFLOW") or "",
            "conclusion": os.environ.get("CONCLUSION") or "",
            "html_url": os.environ.get("HTML_URL") or "",
            "run_id": os.environ.get("RUN_ID") or "",
            "sha": sha,
            "event": os.environ.get("EVENT_NAME") or "",
            "actor": os.environ.get("ACTOR") or "",
            "head_branch": os.environ.get("HEAD_BRANCH") or "",
            "pr_number": pr_number,
            "pr_url": pr_url,
            "pr_author": pr_author,
        },
    }
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=True).encode()
    timestamp = str(int(time.time()))
    delivery = "d" + uuid.uuid4().hex
    mac = hmac.new(
        secret.encode(),
        f"{timestamp}.{delivery}.".encode() + body,
        hashlib.sha256,
    ).hexdigest()
    post = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-openbot-timestamp": timestamp,
            "x-openbot-delivery-id": delivery,
            "x-openbot-signature": f"sha256={mac}",
            "User-Agent": "ci-notify-openbot",
        },
    )
    try:
        with urllib.request.urlopen(post, timeout=30) as response:
            code = response.status
    except urllib.error.HTTPError as error:
        code = error.code
        print(error.read()[:500], file=sys.stderr)
    print(json.dumps({"status": code, "repo": repo, "conclusion": payload["data"]["conclusion"], "pr_author": pr_author}))
    sys.exit(0 if code in (200, 202) else 2)


def main() -> None:
    if "--self-test" in sys.argv:
        cmd_self_test()
        return
    cmd_run()


if __name__ == "__main__":
    main()
