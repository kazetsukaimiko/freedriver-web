#!/usr/bin/env python3
"""POST a signed OpenBot envelope after a workflow run completes.

The pull request is the open one whose head is this commit. A merged pull
request for the same commit is left out, so a main SHA is not reported as the
last merged pull request. The shadow review workflow is not in this listener.

One notice has one delivery id and one body. A transport failure or a 429, 502,
503 or 504 answer is retried a bounded number of times with that id and body and
a fresh timestamp and signature, so a notice the receiver already saved is
answered 200 and starts no second run. Certificates stay verified; a
certificate failure and every other answer are not retried.
"""

from __future__ import annotations

import hashlib
import hmac
import http.client
import io
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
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


def lookup_pr(repo: str, sha: str, token: str, opener=urllib.request.urlopen) -> tuple[dict | None, bool]:
    """Return the open pull request for this commit, and False when GitHub did not answer the question."""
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
        with opener(request, timeout=30) as response:
            pulls = json.load(response)
    except urllib.error.HTTPError as error:
        print(f"commit pulls {error.code}", file=sys.stderr)
        return None, False
    except (OSError, http.client.HTTPException, ValueError) as error:
        # The notice still goes out; it only loses the pull request fields.
        print(f"commit pulls {type(error).__name__}", file=sys.stderr)
        return None, False
    return select_open_pr(pulls, sha), True


ACCEPTED = (200, 202)  # 202: saved by the receiver. 200: it already had this delivery id.
TRANSIENT = (429, 502, 503, 504)
RETRY_DELAYS: tuple = (5, 15, 45)


def signed_request(url: str, secret: str, delivery: str, body: bytes, timestamp: str) -> urllib.request.Request:
    mac = hmac.new(
        secret.encode(),
        f"{timestamp}.{delivery}.".encode() + body,
        hashlib.sha256,
    ).hexdigest()
    return urllib.request.Request(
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


def delivery_id(repo: str, run_id: str, run_attempt: str, looked_up: bool = True) -> str:
    """One id for one notice: a re-run of the sender job repeats it, a re-run of the watched run does not.

    A notice sent without an answer to the pull request lookup has its own id, so a later
    sender re-run that finds the pull request is not dropped as already received.
    """
    if not (run_id.isdigit() and run_attempt.isdigit()):
        raise ValueError("RUN_ID and RUN_ATTEMPT must be numbers")
    suffix = "" if looked_up else ".nopr"
    return f"ci.{repo.split('/')[-1]}.{run_id}.{run_attempt}{suffix}"


def deliver(
    url: str,
    secret: str,
    delivery: str,
    body: bytes,
    opener=urllib.request.urlopen,
    sleep=time.sleep,
    clock=time.time,
    delays: tuple = RETRY_DELAYS,
) -> tuple[int | None, int]:
    """POST one notice. Return the accepting or final status (None: no answer) and the attempts used.

    Only status codes and error class names are logged, never the URL, secret or a response body.
    """
    attempts = len(delays) + 1
    status: int | None = None
    for attempt in range(1, attempts + 1):
        request = signed_request(url, secret, delivery, body, str(int(clock())))
        try:
            with opener(request, timeout=30) as response:
                status = response.status
        except urllib.error.HTTPError as error:
            status = error.code
        except (OSError, http.client.HTTPException) as error:
            status = None
            reason = getattr(error, "reason", error)
            if isinstance(reason, ssl.SSLCertVerificationError):
                print(f"attempt {attempt}: certificate verification failed", file=sys.stderr)
                return None, attempt
            print(f"attempt {attempt}: no answer ({type(reason).__name__})", file=sys.stderr)
        if status is not None:
            if status in ACCEPTED:
                return status, attempt
            print(f"attempt {attempt}: HTTP {status}", file=sys.stderr)
            if status not in TRANSIENT:
                return status, attempt
        if attempt < attempts:
            sleep(delays[attempt - 1])
    return status, attempts


class _Answer:
    def __init__(self, status: int) -> None:
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_exc) -> None:
        return None


def _self_test_delivery() -> None:
    """The receiver below follows OpenBot's documented rule: one run per delivery id."""
    secret, url, body, delivery = "test-secret", "https://receiver.invalid/hook", b'{"a":1}', "dabc"

    def run(script: list[str]) -> tuple[tuple[int | None, int], list, set, list]:
        seen: list = []
        runs: set = set()
        waits: list = []
        ticks = iter(range(1000, 2000, 10))

        def opener(request, timeout):
            headers = {key.lower(): value for key, value in request.header_items()}
            seen.append((headers["x-openbot-delivery-id"], request.data, headers["x-openbot-timestamp"]))
            signed = f"{headers['x-openbot-timestamp']}.{headers['x-openbot-delivery-id']}.".encode() + request.data
            if headers["x-openbot-signature"] != "sha256=" + hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest():
                die("self-test: signature")
            step = script[min(len(seen), len(script)) - 1]
            if step == "eof-before":
                raise urllib.error.URLError(ssl.SSLEOFError("eof"))
            if step == "bad-certificate":
                raise urllib.error.URLError(ssl.SSLCertVerificationError("certificate"))
            if step in ("accept", "accept-then-lose"):
                status = 200 if headers["x-openbot-delivery-id"] in runs else 202
                runs.add(headers["x-openbot-delivery-id"])
                if step == "accept-then-lose":
                    raise http.client.RemoteDisconnected("closed")
                return _Answer(status)
            raise urllib.error.HTTPError(url, int(step), "no", None, None)

        result = deliver(url, secret, delivery, body, opener=opener, sleep=waits.append, clock=lambda: next(ticks))
        return result, seen, runs, waits

    result, seen, runs, waits = run(["eof-before", "accept"])
    if result != (202, 2) or len(runs) != 1 or waits != [5]:
        die("self-test: failure before acceptance")
    if {(entry[0], entry[1]) for entry in seen} != {(delivery, body)} or seen[0][2] == seen[1][2]:
        die("self-test: a retry keeps the id and body and signs a new timestamp")
    result, _, runs, _ = run(["accept-then-lose", "accept"])
    if result != (200, 2) or len(runs) != 1:
        die("self-test: lost response after acceptance")
    result, seen, _, waits = run(["401"])
    if result != (401, 1) or waits:
        die("self-test: permanent rejection")
    result, seen, _, waits = run(["503"])
    if result != (503, 4) or len(seen) != 4 or waits != [5, 15, 45]:
        die("self-test: retry budget")
    result, seen, _, _ = run(["eof-before"])
    if result != (None, 4):
        die("self-test: no answer exhausts the budget")
    result, seen, _, waits = run(["bad-certificate", "accept"])
    if result != (None, 1) or len(seen) != 1 or waits:
        die("self-test: certificate failure is not retried")


def _self_test_lookup() -> None:
    def unreachable(request, timeout):
        raise urllib.error.URLError(ssl.SSLEOFError("eof"))

    def refused(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 502, "no", None, None)

    for opener in (unreachable, refused):
        if lookup_pr("o/name", "abc", "token", opener=opener) != (None, False):
            die("self-test: a lookup without an answer")
    if lookup_pr("o/name", "abc", "token", opener=lambda request, timeout: io.BytesIO(b"[]")) != (None, True):
        die("self-test: a lookup that finds no pull request")
    if delivery_id("o/name", "12", "1", looked_up=False) != "ci.name.12.1.nopr":
        die("self-test: delivery id without a lookup answer")


def cmd_self_test() -> None:
    if delivery_id("o/name", "12", "1") != "ci.name.12.1" or delivery_id("o/name", "12", "2") == "ci.name.12.1":
        die("self-test: delivery id")
    for bad in (("", "1"), ("12", ""), ("12", "x")):
        try:
            delivery_id("o/name", *bad)
            die("self-test: delivery id accepted a missing number")
        except ValueError:
            pass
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
    _self_test_lookup()
    _self_test_delivery()
    print("self-test OK")


def cmd_run() -> None:
    url = os.environ.get("OPENBOT_WEBHOOK_URL", "")
    secret = os.environ.get("OPENBOT_SIGNING_SECRET", "")
    if not url or not secret:
        die("missing OPENBOT_WEBHOOK_URL or OPENBOT_SIGNING_SECRET")

    repo = os.environ["REPO"]
    sha = os.environ["SHA"]
    pr, looked_up = lookup_pr(repo, sha, os.environ["GH_TOKEN"])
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
    delivery = delivery_id(repo, os.environ.get("RUN_ID") or "", os.environ.get("RUN_ATTEMPT") or "", looked_up)
    # Neither value is secret. They match this send to the receiver's receipt, also when it fails.
    sent_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(json.dumps({"delivery": delivery, "sentAt": sent_at}), flush=True)
    status, attempts = deliver(url, secret, delivery, body)
    print(
        json.dumps(
            {
                "status": status,
                "delivery": delivery,
                "sentAt": sent_at,
                "attempts": attempts,
                "repo": repo,
                "conclusion": payload["data"]["conclusion"],
                "pr_author": pr_author,
            }
        )
    )
    if status not in ACCEPTED:
        print(f"::error::GitBot notice not delivered after {attempts} attempt(s)")
        sys.exit(2)


def main() -> None:
    if "--self-test" in sys.argv:
        cmd_self_test()
        return
    cmd_run()


if __name__ == "__main__":
    main()
