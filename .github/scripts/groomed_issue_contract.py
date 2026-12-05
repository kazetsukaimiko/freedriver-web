#!/usr/bin/env python3
"""Groomed-issue contract: parser, digest, records, generation, shared names.

The HTE plugin is the parsing source at commit PLUGIN_COMMIT
(hte_board/markdown_brief.py). This module copies that rule so a runner can
import it. Expected parser values are frozen under fixtures/groomed_issue/.

grooming_revision is the 16-hex fingerprint in the signed brief marker, the
revision the reviewer saw. approval_still_current is true only when that
marker is present and equals both the stored revision and the fingerprint of
the current freeform text. A missing marker attests nothing. A difference
means a fresh approval is required.

Change detection compares the result, the reason and the input key.
changed_reason returns the current reason when any of the three differs, and
None when all three match. Identical inputs that still fail with a new reason
return that reason so the consumer publishes it.

Usage:
  python3 .github/scripts/groomed_issue_contract.py --self-test
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

PLUGIN_COMMIT = "1cba7a300802cd2ef373303e24001ec184f47bc8"
DIGEST_LABEL = "criteria-digest v1"
ISSUE_894_MARKER = "c27436577e0b9570"
ISSUE_894_CRITERIA = 31
ISSUE_894_DIGEST = "99f70b4736f7b57554196674956e6bfb927210c626127b2d478b831ba0ce480f"

APPROVAL_VERSION = "grooming-approval-v1"
APPROVAL_MEMBER = "approval.json"
EVALUATION_VERSION = "grooming-evaluation-v1"
EVALUATION_MEMBER = "evaluation.json"
TRUSTED_REF = "refs/heads/main"
REVIEW_UPSTREAM_WORKFLOW = ".github/workflows/ci.yml"
REVIEW_UPSTREAM_ACTION = "requested"

STATUS_GROOMED_ISSUE = "Groomed Issue"
STATUS_ACCEPTANCE_REVIEW = "Acceptance Criteria Review"
PASSING_ELIGIBILITY = ("Todo", "In progress", "In review")
INELIGIBLE_ELIGIBILITY = ("Other", "Grooming", "Waiting", "Running epics", "Done")

# Publication concurrency group for one pull request.
# groomed-issue.yml and groomed-issue-scan.yml join publication_group.
# Every writer in the group sets cancel-in-progress: false and queue: max.
# The approval workflow has no pull request number and stays outside the group.
# GitHub queue max holds 100 pending runs; further runs are cancelled; FIFO is not guaranteed.
CANCEL_IN_PROGRESS = False
QUEUE = "max"
QUEUE_PENDING_LIMIT = 100

APPROVAL_FIELDS = (
    "version",
    "repository",
    "issue_node_id",
    "issue_number",
    "criteria_digest",
    "grooming_revision",
)
EVALUATION_FIELDS = (
    "version",
    "repository",
    "pr_number",
    "head_sha",
    "issue_repository",
    "issue_node_id",
    "issue_number",
    "eligibility",
    "criteria_digest",
    "grooming_revision",
    "result",
    "reason",
    "run_id",
    "run_attempt",
)
ISSUE_ID_FIELDS = ("issue_repository", "issue_node_id", "issue_number")

_HEADING = re.compile(r"^## HTE brief[ \t]*$", re.MULTILINE)
_MARKER = re.compile(r"<!--\s*hte-brief v1 freeform:(?P<sha>[0-9a-f]+)\s*-->")
_SECTION_LABELS = (
    ("goal", "Goal", False),
    ("criteria", "Acceptance criteria", True),
    ("scope", "Scope", False),
    ("out_of_scope", "Out of scope", False),
    ("design_notes", "Design notes", False),
    ("open_questions", "Open questions", True),
)
_LABEL = re.compile(
    r"^\*\*(?P<label>%s):\*\*[ \t]*(?P<rest>.*)$"
    % "|".join(re.escape(label) for _, label, _ in _SECTION_LABELS)
)
_NONE = {"", "none", "n/a", "-"}
_REPO = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9_.-]+$")
_NODE = re.compile(r"^I_[A-Za-z0-9_-]+$")
_LEGACY_NODE = re.compile(r"^05:Issue[0-9]+$")
_HEX = re.compile(r"^[0-9a-f]+$")

FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "groomed_issue"


class ContractError(ValueError):
    """A record or argument breaks the groomed-issue contract."""


@dataclass(frozen=True)
class ParsedBody:
    """One issue body split the way the pinned plugin splits it."""

    freeform: str
    brief_present: bool
    marker: str | None
    stale: bool
    criteria: tuple[str, ...]


@dataclass(frozen=True)
class Producer:
    """The one workflow file and event allowed to produce a record kind."""

    kind: str
    workflow: str
    event: str


PRODUCERS = (
    Producer("approval", ".github/workflows/grooming-approval.yml", "workflow_dispatch"),
    Producer("review", ".github/workflows/groomed-issue.yml", "workflow_run"),
    Producer("scan", ".github/workflows/groomed-issue-scan.yml", "schedule"),
    Producer("manual", ".github/workflows/groomed-issue-scan.yml", "workflow_dispatch"),
)


@dataclass(frozen=True)
class ReasonRule:
    """Which evaluation fields a failure or success reason carries.

    identity is present, absent, or group (all of the issue id set, or none).
    eligibility, criteria_digest and grooming_revision are null, present,
    passing, ineligible, known, or optional. optional allows null or a value
    of the right form. known is a passing or ineligible Status.
    """

    result: str
    identity: str
    eligibility: str
    criteria_digest: str
    grooming_revision: str


# "null digests" and "null eligibility/digests" in the brief cover both hash fields.
# A present brief with no usable marker (none, or not 16 lowercase hex) is
# stale_brief with a null grooming_revision. missing_brief stays the absent brief.
REASON_RULES: dict[str, ReasonRule] = {
    "ok": ReasonRule("success", "present", "passing", "present", "present"),
    "no_reference": ReasonRule("failure", "absent", "null", "null", "null"),
    "multiple_references": ReasonRule("failure", "absent", "null", "null", "null"),
    "pr_lookup_failed": ReasonRule("failure", "absent", "null", "null", "null"),
    "unreadable_issue": ReasonRule("failure", "absent", "null", "null", "null"),
    "cross_repository": ReasonRule("failure", "present", "null", "null", "null"),
    "closed_issue": ReasonRule("failure", "present", "null", "null", "null"),
    "board_lookup_failed": ReasonRule("failure", "present", "null", "null", "null"),
    "missing_token": ReasonRule("failure", "present", "null", "null", "null"),
    "off_board": ReasonRule("failure", "present", "null", "null", "null"),
    "ineligible_status": ReasonRule("failure", "present", "ineligible", "null", "null"),
    "missing_brief": ReasonRule("failure", "present", "passing", "null", "null"),
    "stale_brief": ReasonRule("failure", "present", "passing", "null", "optional"),
    "empty_criteria": ReasonRule("failure", "present", "passing", "null", "present"),
    "missing_approval": ReasonRule("failure", "present", "known", "present", "present"),
    "approval_mismatch": ReasonRule("failure", "present", "known", "present", "present"),
    "self_approval": ReasonRule("failure", "present", "known", "present", "present"),
    "approval_lookup_failed": ReasonRule("failure", "present", "known", "present", "present"),
    "inputs_changed": ReasonRule("failure", "group", "optional", "optional", "optional"),
}


def fingerprint(freeform: str) -> str:
    """First 16 hex digits of SHA-256 over the normalized freeform text."""
    lines = freeform.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    normalized = "\n".join(line.rstrip() for line in lines).strip()
    return hashlib.sha256(normalized.encode()).hexdigest()[:16]


def _parse_list(text: str) -> tuple[str, ...]:
    if text.strip().lower() in _NONE:
        return ()
    items: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith(("- ", "* ")):
            items.append(line[2:].strip())
        elif line and items:
            items[-1] += " " + line
        elif line:
            items.append(line)
    return tuple(item for item in items if item.lower() not in _NONE)


def parse_body(body: str) -> ParsedBody:
    """Split an issue body. A CRLF heading yields no brief, matching the plugin."""
    text = body or ""
    match = _HEADING.search(text)
    if not match:
        return ParsedBody(
            freeform=text.rstrip(),
            brief_present=False,
            marker=None,
            stale=False,
            criteria=(),
        )
    freeform = text[: match.start()].rstrip()
    section = text[match.end() :]
    marker_match = _MARKER.search(section)
    marker = marker_match["sha"] if marker_match else None
    stale = bool(marker_match) and marker != fingerprint(freeform)
    values: dict[str, list[str]] = {}
    current: tuple[str, str, bool] | None = None
    for line in _MARKER.sub("", section).splitlines():
        label = _LABEL.match(line)
        if label:
            current = next(row for row in _SECTION_LABELS if row[1] == label["label"])
            values[current[0]] = [label["rest"]]
        elif current:
            values[current[0]].append(line)
    criteria: tuple[str, ...] = ()
    for attr, _, is_list in _SECTION_LABELS:
        if attr != "criteria":
            continue
        joined = "\n".join(values.get(attr, [])).strip()
        criteria = _parse_list(joined) if is_list else ()
    return ParsedBody(
        freeform=freeform,
        brief_present=True,
        marker=marker,
        stale=stale,
        criteria=criteria,
    )


def criteria_digest(items: Sequence[str]) -> str | None:
    """Full SHA-256 hex of the criteria joined by one newline. Empty is None."""
    if not items:
        return None
    return hashlib.sha256("\n".join(items).encode()).hexdigest()


def marker_revision(parsed: ParsedBody) -> str | None:
    """16 lowercase hex from the marker, or None when it cannot attest a revision."""
    marker = parsed.marker
    if isinstance(marker, str) and len(marker) == 16 and _HEX.fullmatch(marker):
        return marker
    return None


def approval_still_current(stored_revision: str | None, parsed: ParsedBody) -> bool:
    """True when the stored marker still attests this issue's freeform text."""
    if not stored_revision or parsed.marker is None:
        return False
    if parsed.marker != stored_revision:
        return False
    return parsed.marker == fingerprint(parsed.freeform)


def approval_artifact_name(owner: str, repo: str, issue_number: int, attempt: int) -> str:
    """Attempt-specific approval artifact. Each retry keeps its own name."""
    repository = f"{owner}/{repo}"
    if not _REPO.fullmatch(repository) or "/" in owner or "/" in repo:
        raise ContractError(f"repository {repository!r} is not owner/name")
    _positive_int(issue_number, "issue_number")
    _positive_int(attempt, "attempt")
    return f"{APPROVAL_VERSION}-{owner}-{repo}-{issue_number}-a{attempt}"


def evaluation_artifact_name(pr_number: int, run_attempt: int) -> str:
    """Attempt-specific evaluation artifact. Each retry keeps its own name."""
    _positive_int(pr_number, "pr_number")
    _positive_int(run_attempt, "run_attempt")
    return f"{EVALUATION_VERSION}-pr-{pr_number}-a{run_attempt}"


def publication_group(pr_number: int) -> str:
    """Concurrency group the two evaluation workflows join for one pull request."""
    _positive_int(pr_number, "pr_number")
    return f"groomed-issue-pr-{pr_number}"


def generation_after(left: tuple[int, int], right: tuple[int, int]) -> bool:
    """True when left is a later generation than right. Order is run id, then attempt."""
    left_key = (_positive_int(left[0], "run_id"), _positive_int(left[1], "run_attempt"))
    right_key = (_positive_int(right[0], "run_id"), _positive_int(right[1], "run_attempt"))
    return left_key > right_key


_INPUT_FIELDS = (
    "head_sha",
    "issue_node_id",
    "eligibility",
    "criteria_digest",
    "grooming_revision",
)


def input_key(
    record: Mapping[str, object],
) -> tuple[str | None, str | None, str | None, str | None, str | None]:
    """The five evaluation fields that make two inputs the same."""
    if not isinstance(record, Mapping):
        raise ContractError("input_key record is not an object")
    values: list[str | None] = []
    for name in _INPUT_FIELDS:
        value = record.get(name)
        if value is not None and not isinstance(value, str):
            raise ContractError(f"input_key {name} {value!r} is not a string")
        values.append(value)
    return (values[0], values[1], values[2], values[3], values[4])


def changed_reason(
    previous: Mapping[str, object],
    current: Mapping[str, object],
) -> str | None:
    """The current reason when result, reason, or input key differs.

    None when all three match. Identical inputs that still fail with a new
    reason return that reason for the consumer to publish.
    """
    if not isinstance(previous, Mapping) or not isinstance(current, Mapping):
        raise ContractError("changed_reason records are not objects")
    current_reason = current.get("reason")
    if (
        previous.get("result") == current.get("result")
        and previous.get("reason") == current_reason
        and input_key(previous) == input_key(current)
    ):
        return None
    if not isinstance(current_reason, str):
        raise ContractError("current reason is missing")
    return current_reason


def validate_approval(record: Mapping[str, object]) -> None:
    """Raise ContractError unless record is one complete grooming-approval-v1 object."""
    errors = _object_keys(record, APPROVAL_FIELDS)
    if errors:
        raise ContractError("; ".join(errors))
    if record["version"] != APPROVAL_VERSION:
        errors.append(f"version {record['version']!r} is not {APPROVAL_VERSION}")
    errors.extend(_required_repo(record.get("repository")))
    errors.extend(_required_node(record.get("issue_node_id")))
    errors.extend(_required_positive(record.get("issue_number"), "issue_number"))
    errors.extend(_required_hex(record.get("criteria_digest"), 64, "criteria_digest"))
    errors.extend(_required_hex(record.get("grooming_revision"), 16, "grooming_revision"))
    if errors:
        raise ContractError("; ".join(errors))


def validate_evaluation(record: Mapping[str, object]) -> None:
    """Raise ContractError unless record is one grooming-evaluation-v1 object of a known reason."""
    errors = _object_keys(record, EVALUATION_FIELDS)
    if errors:
        raise ContractError("; ".join(errors))
    if record["version"] != EVALUATION_VERSION:
        errors.append(f"version {record['version']!r} is not {EVALUATION_VERSION}")
    errors.extend(_required_repo(record.get("repository")))
    errors.extend(_required_positive(record.get("pr_number"), "pr_number"))
    errors.extend(_required_hex(record.get("head_sha"), 40, "head_sha"))
    errors.extend(_required_positive(record.get("run_id"), "run_id"))
    errors.extend(_required_positive(record.get("run_attempt"), "run_attempt"))
    result = record.get("result")
    reason = record.get("reason")
    if result not in ("success", "failure"):
        errors.append(f"result {result!r} is outside success and failure")
    rule = REASON_RULES.get(reason) if isinstance(reason, str) else None
    if rule is None:
        errors.append(f"reason {reason!r} is outside the closed set")
    else:
        if result in ("success", "failure") and result != rule.result:
            errors.append(f"reason {reason} belongs with result {rule.result}")
        errors.extend(_apply_rule(record, rule))
    if errors:
        raise ContractError("; ".join(errors))


def _object_keys(record: Mapping[str, object], fields: Sequence[str]) -> list[str]:
    if not isinstance(record, Mapping):
        return ["record is not an object"]
    errors = []
    missing = [name for name in fields if name not in record]
    extra = [name for name in record if name not in fields]
    if missing:
        errors.append("missing " + ", ".join(missing))
    if extra:
        errors.append("unknown " + ", ".join(extra))
    return errors


def _apply_rule(record: Mapping[str, object], rule: ReasonRule) -> list[str]:
    errors: list[str] = []
    present = [name for name in ISSUE_ID_FIELDS if record.get(name) is not None]
    absent = [name for name in ISSUE_ID_FIELDS if record.get(name) is None]
    if rule.identity == "present" or (rule.identity == "group" and present):
        if absent:
            errors.append("issue identity is partial")
        else:
            errors.extend(_required_repo(record.get("issue_repository"), "issue_repository"))
            errors.extend(_required_node(record.get("issue_node_id")))
            errors.extend(_required_positive(record.get("issue_number"), "issue_number"))
    elif rule.identity == "absent" or (rule.identity == "group" and not present):
        if present:
            errors.append("issue identity must be null together")
    errors.extend(_eligibility(record.get("eligibility"), rule.eligibility))
    errors.extend(_hash_field(record.get("criteria_digest"), 64, "criteria_digest", rule.criteria_digest))
    errors.extend(
        _hash_field(record.get("grooming_revision"), 16, "grooming_revision", rule.grooming_revision)
    )
    return errors


def _eligibility(value: object, mode: str) -> list[str]:
    if mode == "null":
        return [] if value is None else [f"eligibility {value!r} must be null"]
    if mode == "optional" and value is None:
        return []
    if mode == "passing":
        allowed = PASSING_ELIGIBILITY
    elif mode == "ineligible":
        allowed = INELIGIBLE_ELIGIBILITY
    elif mode in ("known", "optional"):
        allowed = PASSING_ELIGIBILITY + INELIGIBLE_ELIGIBILITY
    else:
        return [f"eligibility mode {mode}"]
    if value not in allowed:
        return [f"eligibility {value!r} is outside {mode}"]
    return []


def _hash_field(value: object, length: int, name: str, mode: str) -> list[str]:
    if mode == "null":
        return [] if value is None else [f"{name} must be null"]
    if mode == "optional" and value is None:
        return []
    if mode in ("present", "optional"):
        return _required_hex(value, length, name)
    return [f"{name} mode {mode}"]


def _required_repo(value: object, name: str = "repository") -> list[str]:
    if not isinstance(value, str) or not _REPO.fullmatch(value):
        return [f"{name} {value!r} is not owner/name"]
    return []


def _required_node(value: object) -> list[str]:
    if isinstance(value, str) and (_NODE.fullmatch(value) or _legacy_node(value)):
        return []
    return [f"issue_node_id {value!r} matches neither I_ nor legacy 05:Issue"]


def _legacy_node(value: str) -> bool:
    """True for standard base64 of ASCII 05:Issue followed by digits."""
    padded = value + "=" * ((4 - len(value) % 4) % 4)
    try:
        raw = base64.b64decode(padded, validate=True)
        text = raw.decode("ascii")
    except (ValueError, UnicodeError):
        return False
    return bool(_LEGACY_NODE.fullmatch(text))


def _required_hex(value: object, length: int, name: str) -> list[str]:
    if isinstance(value, str) and len(value) == length and _HEX.fullmatch(value):
        return []
    return [f"{name} {value!r} is not {length} lowercase hex"]


def _required_positive(value: object, name: str) -> list[str]:
    try:
        number = _positive_int(value, name)
    except ContractError as exc:
        return [str(exc)]
    return [] if number else [f"{name} is empty"]


def _positive_int(value: object, name: str) -> int:
    if type(value) is not int or isinstance(value, bool) or value < 1:
        raise ContractError(f"{name} {value!r} is not a positive integer")
    return value


def _assert_imports(source: str) -> None:
    banned = ("urllib", "http", "socket", "subprocess", "grok_review", "grok_review_shadow")
    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith("import ") or stripped.startswith("from "):
            for name in banned:
                if re.search(rf"(^|\s|\.){name}(\.|\s|,|$)", stripped):
                    raise ContractError(f"import of {name}")
    for token in ("os" ".environ", "get" "env", "GITHUB_" "TOKEN"):
        if token in source:
            raise ContractError("source reads the environment")


def _load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _input_record(
    head_sha: str | None,
    issue_node_id: str | None,
    eligibility: str | None,
    criteria_digest_value: str | None,
    grooming_revision: str | None,
) -> dict[str, object]:
    """One evaluation record carrying the five input-key fields."""
    return {
        "version": EVALUATION_VERSION,
        "repository": "kazetsukaimiko/freedriver-web",
        "pr_number": 12,
        "head_sha": head_sha,
        "issue_repository": None,
        "issue_node_id": issue_node_id,
        "issue_number": None,
        "eligibility": eligibility,
        "criteria_digest": criteria_digest_value,
        "grooming_revision": grooming_revision,
        "result": "failure",
        "reason": "no_reference",
        "run_id": 10,
        "run_attempt": 1,
    }


def _check_parser_fixture(path: Path, failures: list[str]) -> None:
    body = path.read_bytes().decode("utf-8")
    expected_path = path.with_suffix(".expected.json")
    expected = _load_json(expected_path)
    if not isinstance(expected, dict):
        failures.append(f"{path.name}: expected json is not an object")
        return
    parsed = parse_body(body)
    actual = {
        "freeform": parsed.freeform,
        "brief_present": parsed.brief_present,
        "marker": parsed.marker,
        "stale": parsed.stale,
        "criteria": list(parsed.criteria),
        "fingerprint": fingerprint(parsed.freeform),
        "criteria_digest": criteria_digest(parsed.criteria),
        "marker_revision": marker_revision(parsed),
    }
    for key, value in actual.items():
        if expected.get(key) != value:
            failures.append(f"{path.name}: {key}")
    if path.name == "issue-894.body":
        if parsed.marker != ISSUE_894_MARKER or len(parsed.criteria) != ISSUE_894_CRITERIA:
            failures.append("issue-894 marker or count")
        if criteria_digest(parsed.criteria) != ISSUE_894_DIGEST:
            failures.append("issue-894 digest")
        if expected.get("marker") != ISSUE_894_MARKER or expected.get("criteria_digest") != ISSUE_894_DIGEST:
            failures.append("issue-894 fixture drifted from the pinned constants")


def _check_record_dir(kind: str, directory: Path, accept: bool, failures: list[str]) -> None:
    validator = validate_approval if kind == "approval" else validate_evaluation
    for path in sorted(directory.glob("*.json")):
        payload = _load_json(path)
        if not isinstance(payload, dict) or "record" not in payload:
            failures.append(f"{path.name}: wrapper")
            continue
        try:
            validator(payload["record"])
            ok = True
        except ContractError:
            ok = False
        if ok != accept:
            failures.append(f"{path.name}: accept={ok}")


def self_test() -> None:
    """Compare the module with the frozen fixtures. Exit non-zero on a difference."""
    failures: list[str] = []
    source = Path(__file__).read_text(encoding="utf-8")
    try:
        _assert_imports(source)
    except ContractError as exc:
        failures.append(str(exc))
    if "cancel-in-progress: false" not in source or "queue: max" not in source:
        failures.append("concurrency settings are missing beside the group")
    commit_file = (FIXTURE_DIR / "PLUGIN_COMMIT").read_text(encoding="utf-8").strip()
    if commit_file != PLUGIN_COMMIT:
        failures.append("PLUGIN_COMMIT file")
    for path in sorted((FIXTURE_DIR / "bodies").glob("*.body")):
        _check_parser_fixture(path, failures)
    _check_record_dir("approval", FIXTURE_DIR / "records" / "approval" / "accept", True, failures)
    _check_record_dir("approval", FIXTURE_DIR / "records" / "approval" / "reject", False, failures)
    _check_record_dir("evaluation", FIXTURE_DIR / "records" / "evaluation" / "accept", True, failures)
    _check_record_dir("evaluation", FIXTURE_DIR / "records" / "evaluation" / "reject", False, failures)
    seen = set()
    for path in (FIXTURE_DIR / "records" / "evaluation" / "accept").glob("*.json"):
        payload = _load_json(path)
        if isinstance(payload, dict):
            seen.add(payload["record"]["reason"])
    missing_reasons = [reason for reason in REASON_RULES if reason not in seen]
    if missing_reasons:
        failures.append("accept fixtures missing " + ", ".join(missing_reasons))
    if not generation_after((10, 1), (9, 9)):
        failures.append("generation 10 ranks before 9")
    if generation_after((9, 1), (9, 2)):
        failures.append("attempt order")
    if criteria_digest(()) is not None:
        failures.append("empty digest")
    if approval_artifact_name("kazetsukaimiko", "freedriver-web", 901, 2) != (
        "grooming-approval-v1-kazetsukaimiko-freedriver-web-901-a2"
    ):
        failures.append("approval artifact name")
    if evaluation_artifact_name(12, 3) != "grooming-evaluation-v1-pr-12-a3":
        failures.append("evaluation artifact name")
    if publication_group(12) != "groomed-issue-pr-12":
        failures.append("publication group")
    if CANCEL_IN_PROGRESS or QUEUE != "max" or QUEUE_PENDING_LIMIT != 100:
        failures.append("queue settings")
    left = input_key(_input_record("a", "b", "Todo", "c", "d"))
    right = input_key(_input_record("a", "b", "Todo", "c", "e"))
    bare = input_key(_input_record("a", None, None, None, None))
    if left == right or bare != ("a", None, None, None, None):
        failures.append("input key")
    for path in sorted((FIXTURE_DIR / "changes").glob("*.json")):
        payload = _load_json(path)
        if not isinstance(payload, dict):
            failures.append(f"{path.name}: wrapper")
            continue
        previous = payload["previous"]
        current = payload["current"]
        if "key" in previous or "key" in current:
            failures.append(f"{path.name}: loose key")
            continue
        got = changed_reason(previous, current)
        if got != payload["published_reason"]:
            failures.append(f"{path.name}: published_reason")
    readme = Path(__file__).resolve().parents[2] / "README.md"
    readme_text = readme.read_text(encoding="utf-8")
    required_readme = [
        "groomed_issue_contract.py",
        PLUGIN_COMMIT,
        APPROVAL_VERSION,
        EVALUATION_VERSION,
        APPROVAL_MEMBER,
        EVALUATION_MEMBER,
        DIGEST_LABEL,
        "groomed-issue-pr-{pr_number}",
        "cancel-in-progress: false",
        "queue: max",
        TRUSTED_REF,
        REVIEW_UPSTREAM_WORKFLOW,
        STATUS_GROOMED_ISSUE,
        STATUS_ACCEPTANCE_REVIEW,
        "05:Issue",
        "publishes the new reason",
        *REASON_RULES,
        *PASSING_ELIGIBILITY,
    ]
    for needle in required_readme:
        if needle not in readme_text:
            failures.append(f"README missing {needle}")
    producers = {(row.kind, row.workflow, row.event) for row in PRODUCERS}
    expected_producers = {
        ("approval", ".github/workflows/grooming-approval.yml", "workflow_dispatch"),
        ("review", ".github/workflows/groomed-issue.yml", "workflow_run"),
        ("scan", ".github/workflows/groomed-issue-scan.yml", "schedule"),
        ("manual", ".github/workflows/groomed-issue-scan.yml", "workflow_dispatch"),
    }
    if producers != expected_producers:
        failures.append("producer table")
    issue = parse_body((FIXTURE_DIR / "bodies" / "issue-894.body").read_bytes().decode("utf-8"))
    stale = parse_body((FIXTURE_DIR / "bodies" / "stale.body").read_bytes().decode("utf-8"))
    unmarked = parse_body((FIXTURE_DIR / "bodies" / "no-marker.body").read_bytes().decode("utf-8"))
    short = parse_body((FIXTURE_DIR / "bodies" / "short-marker.body").read_bytes().decode("utf-8"))
    if not approval_still_current(issue.marker, issue):
        failures.append("fresh marker should attest")
    if approval_still_current(stale.marker, stale) or marker_revision(unmarked) is not None:
        failures.append("stale or missing marker attested")
    if short.marker != "abc" or marker_revision(short) is not None:
        failures.append("short marker attested")
    if approval_still_current(ISSUE_894_MARKER, stale):
        failures.append("another issue's marker attested a stale body")
    try:
        generation_after((True, 1), (1, 1))  # type: ignore[arg-type]
        failures.append("bool generation was accepted")
    except ContractError:
        pass
    if failures:
        for item in failures:
            print(item, file=sys.stderr)
        raise SystemExit(1)
    print(f"groomed_issue_contract self-test: ok ({len(list((FIXTURE_DIR / 'bodies').glob('*.body')))} bodies)")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        print("usage: groomed_issue_contract.py --self-test", file=sys.stderr)
        raise SystemExit(2)
