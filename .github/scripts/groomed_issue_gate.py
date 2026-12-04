#!/usr/bin/env python3
"""Groomed-issue gate: decisions, records, workflow job graph, and GitHub calls.

The contract module owns names, digests and record validation. This module owns
the observation-mode gate that publishes ``Groomed Issue``. The workflow commands
perform the lookups, the artifact staging and the status writes.

Approver allowlist: accounts named on #896. The tuple is empty until that list
exists. An empty list refuses every approval. Evaluation then publishes
``missing_approval`` once the structural checks have passed.

Trusted artifact: this repository, a #901 producer, ``refs/heads/main`` with the
head commit on main's history, a successful attempt, the attempt-specific
artifact name, ``workflow_run.id`` equal to the run, one successful upload job
of the expected name, and ``created_at`` inside that job. Ambiguous and expired
artifacts are rejected. The current attempt is left out of historical comparison.

HTTP failures keep the operation and the status code. Response bodies stay out
of the exception text.

Usage:
  python3 .github/scripts/groomed_issue_gate.py --self-test
  python3 .github/scripts/groomed_issue_gate.py resolve|record-approval|fence|pending|lookup|upload|publish
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Callable, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import groomed_issue_contract as contract  # noqa: E402
import grok_review_shadow as shadow  # noqa: E402

HOME_REPOSITORY = "kazetsukaimiko/freedriver-web"
CHECKOUT_SHA = "fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09"
UPLOAD_SHA = "ea165f8d65b6e75b540449e92b4886f43607fa02"
JOB_TIMEOUT_MINUTES = 5
ARTIFACT_RETENTION_DAYS = 90
APPROVAL_UPLOAD_JOB = "approve"
EVALUATION_UPLOAD_JOB = "upload"

# Accounts named on #896. The implementation author still cannot approve, including a rerun.
APPROVER_ALLOWLIST: tuple[str, ...] = ("kazetsukaimiko", "lonewatt-product")

RUNTIME_COMMANDS = (
    "resolve",
    "record-approval",
    "fence",
    "pending",
    "lookup",
    "upload",
    "publish",
)

WRITE_NOTHING = "nothing"
WRITE_PENDING = "pending"
WRITE_FAILURE = "failure"
WRITE_SUCCESS = "success"

WORKFLOWS = (
    "grooming-approval.yml",
    "groomed-issue.yml",
    "groomed-issue-evaluate.yml",
)

_ISSUE_NUMBER = re.compile(r"^[1-9][0-9]*$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_HEX16 = re.compile(r"^[0-9a-f]{16}$")
_JOB_HEAD = re.compile(r"^  [A-Za-z0-9_-]+:\s*$")

STATUS_DESCRIPTIONS = {
    "ok": "The closing issue is groomed and the approval record matches.",
    "no_reference": "Add exactly one closing reference to an open Project 8 issue.",
    "multiple_references": "Leave exactly one closing issue reference on this pull request.",
    "pr_lookup_failed": "Pull request lookup failed. Re-run the gate after GitHub answers.",
    "unreadable_issue": "The closing issue is unreadable. Use an open issue in this repository.",
    "cross_repository": "The closing issue is in another repository. Close an issue here.",
    "closed_issue": "The closing issue is closed. Close an open issue in this repository.",
    "board_lookup_failed": "Project 8 lookup failed. Re-run the gate after the board answers.",
    "missing_token": "The board token is missing. Sysadmin restores BOARD_READ_TOKEN.",
    "off_board": "Add the closing issue to HTE Project 8.",
    "ineligible_status": "Move the issue to Todo, In progress, or In review.",
    "missing_brief": "Add an HTE brief with acceptance criteria to the closing issue.",
    "stale_brief": "The brief marker is stale. Record a fresh grooming approval.",
    "empty_criteria": "Add at least one acceptance criterion, then record approval again.",
    "missing_approval": "Record grooming approval for the current brief on this issue.",
    "approval_mismatch": "The approval record differs from the issue. Record grooming again.",
    "self_approval": "The pull request author recorded the approval. Another approver records it.",
    "approval_lookup_failed": "Approval lookup failed. Re-run the gate after Actions answers.",
    "inputs_changed": "The pull request changed after evaluation. The gate publishes this failure.",
}


class GateInputError(ValueError):
    """A dispatch value or record field is the wrong shape. The message is the field name."""


class GateHttpError(Exception):
    """A gate lookup failed. The message is the operation and the status code."""

    def __init__(self, operation: str, status: int):
        self.operation = operation
        self.status = status
        super().__init__(f"{operation} HTTP {status}")


def http_failure(operation: str, status: int, body: str) -> GateHttpError:
    """Build a body-free error. ``body`` is accepted so callers can drop it here."""
    del body
    if not operation or type(status) is not int:
        raise GateInputError("http")
    return GateHttpError(operation, status)


@dataclass(frozen=True)
class DispatchClaim:
    """The three values an approver supplies, after shape checks."""

    issue_number: int
    criteria_digest: str
    freeform_fingerprint: str


@dataclass(frozen=True)
class ApprovalIdentity:
    """Actors GitHub records for the approval attempt."""

    original_actor: str
    triggering_actor: str


@dataclass(frozen=True)
class IssueRef:
    """One closing reference. ``repository`` is None when GitHub named none."""

    repository: str | None
    number: int | None
    readable: bool
    state: str | None


@dataclass(frozen=True)
class LookupFacts:
    """What one lookup observed. Evaluation order is fixed in ``evaluate_reason``."""

    pr_lookup_failed: bool
    refs: tuple[IssueRef, ...]
    on_board: bool
    board_lookup_failed: bool
    token_present: bool
    status: str | None
    brief_present: bool
    stale: bool
    marker_revision: str | None
    criteria_digest: str | None
    approval: str | None
    pr_opener: str | None
    approval_identity: ApprovalIdentity | None
    allowlist_empty: bool


@dataclass(frozen=True)
class Provenance:
    """One candidate record and the run GitHub's API reported for it."""

    repository: str
    workflow_path: str
    event: str
    ref: str
    on_main_history: bool
    conclusion: str
    attempt: int
    run_id: int
    original_actor: str
    triggering_actor: str
    artifact_id: int
    artifact_name: str
    artifact_run_id: int
    expired: bool
    upload_job_name: str
    upload_job_conclusion: str | None
    created_at: str
    job_started_at: str
    job_completed_at: str
    ambiguous: bool
    owner: str
    repo: str
    subject_number: int


@dataclass(frozen=True)
class EvaluationSnapshot:
    """The lookup this run will publish, plus the generation of this attempt."""

    head_sha: str
    generation: tuple[int, int]
    closing_reference: str | None
    issue_state: str | None
    criteria_digest: str | None
    approval_key: tuple[object, ...] | None
    board_read: bool
    result: str
    reason: str


@dataclass(frozen=True)
class LiveSnapshot:
    """A fresh read taken under the publication group, before the status write."""

    head_sha: str
    newest_generation: tuple[int, int] | None
    closing_reference: str | None
    issue_state: str | None
    criteria_digest: str | None
    approval_key: tuple[object, ...] | None


def parse_dispatch(issue_number: str, criteria_digest: str, freeform_fingerprint: str) -> DispatchClaim:
    """Accept a positive decimal issue number, 64 lowercase hex, and 16 lowercase hex."""
    if not isinstance(issue_number, str) or not _ISSUE_NUMBER.fullmatch(issue_number):
        raise GateInputError("issue_number")
    if not isinstance(criteria_digest, str) or not _HEX64.fullmatch(criteria_digest):
        raise GateInputError("criteria_digest")
    if not isinstance(freeform_fingerprint, str) or not _HEX16.fullmatch(freeform_fingerprint):
        raise GateInputError("freeform_fingerprint")
    return DispatchClaim(int(issue_number), criteria_digest, freeform_fingerprint)


def record_refusal(
    *,
    actor: str,
    allowlist: Sequence[str],
    closing_pr_opener: str | None,
    claim: DispatchClaim,
    parsed: contract.ParsedBody,
) -> str | None:
    """None when this actor may upload an approval. Otherwise a refusal code and no record."""
    if actor not in allowlist:
        return "disallowed_actor"
    if closing_pr_opener is not None and closing_pr_opener == actor:
        return "implementation_opener"
    digest = contract.criteria_digest(parsed.criteria)
    if digest != claim.criteria_digest:
        return "digest_mismatch"
    if contract.fingerprint(parsed.freeform) != claim.freeform_fingerprint:
        return "fingerprint_mismatch"
    if not contract.approval_still_current(claim.freeform_fingerprint, parsed):
        return "stale_brief"
    return None


def is_self_approval(pr_opener: str, identity: ApprovalIdentity) -> bool:
    """True when the opener is the original actor or the triggering actor."""
    return pr_opener == identity.original_actor or pr_opener == identity.triggering_actor


def reference_reason(refs: Sequence[IssueRef], *, home: str = HOME_REPOSITORY) -> str | None:
    """The closing-reference failure, or None when exactly one open home issue remains."""
    if len(refs) == 0:
        return "no_reference"
    if len(refs) > 1:
        return "multiple_references"
    ref = refs[0]
    if ref.repository is not None and ref.repository != home:
        return "cross_repository"
    if not ref.readable:
        return "unreadable_issue"
    if ref.state == "closed":
        return "closed_issue"
    return None


def evaluate_reason(facts: LookupFacts) -> str:
    """Closed reason for one lookup. Earlier structural checks win over the allowlist."""
    if facts.pr_lookup_failed:
        return "pr_lookup_failed"
    ref_reason = reference_reason(facts.refs)
    if ref_reason:
        return ref_reason
    if facts.board_lookup_failed:
        return "board_lookup_failed"
    if not facts.token_present:
        return "missing_token"
    if not facts.on_board:
        return "off_board"
    if facts.status not in contract.PASSING_ELIGIBILITY:
        return "ineligible_status"
    if not facts.brief_present:
        return "missing_brief"
    if facts.stale or facts.marker_revision is None:
        return "stale_brief"
    if facts.criteria_digest is None:
        return "empty_criteria"
    if facts.allowlist_empty or facts.approval is None:
        return "missing_approval"
    if facts.approval == "lookup_failed":
        return "approval_lookup_failed"
    if facts.approval == "mismatch":
        return "approval_mismatch"
    if facts.approval_identity is None or facts.pr_opener is None:
        return "approval_lookup_failed"
    if is_self_approval(facts.pr_opener, facts.approval_identity):
        return "self_approval"
    if facts.approval == "match":
        return "ok"
    return "approval_lookup_failed"


def status_text(reason: str) -> str:
    """Status description for ``reason``. At most 140 characters, with no issue text."""
    text = STATUS_DESCRIPTIONS[reason]
    if len(text) > 140:
        raise GateInputError("description")
    return text


def build_approval(
    *,
    repository: str,
    issue_node_id: str,
    issue_number: int,
    criteria_digest: str,
    grooming_revision: str,
) -> dict[str, object]:
    """One approval record. ``validate_approval`` is the schema check."""
    record: dict[str, object] = {
        "version": contract.APPROVAL_VERSION,
        "repository": repository,
        "issue_node_id": issue_node_id,
        "issue_number": issue_number,
        "criteria_digest": criteria_digest,
        "grooming_revision": grooming_revision,
    }
    contract.validate_approval(record)
    return record


def build_evaluation(reason: str, **fields: object) -> dict[str, object]:
    """One evaluation record for ``reason``. Null modes drop caller values."""
    rule = contract.REASON_RULES[reason]
    record: dict[str, object] = {
        "version": contract.EVALUATION_VERSION,
        "repository": fields["repository"],
        "pr_number": fields["pr_number"],
        "head_sha": fields["head_sha"],
        "run_id": fields["run_id"],
        "run_attempt": fields["run_attempt"],
        "result": rule.result,
        "reason": reason,
    }
    if rule.identity == "absent":
        for name in contract.ISSUE_ID_FIELDS:
            record[name] = None
    elif rule.identity == "present":
        for name in contract.ISSUE_ID_FIELDS:
            if fields.get(name) is None:
                raise GateInputError(name)
            record[name] = fields[name]
    else:
        values = [fields.get(name) for name in contract.ISSUE_ID_FIELDS]
        if any(value is None for value in values) and any(value is not None for value in values):
            raise GateInputError("identity")
        for name in contract.ISSUE_ID_FIELDS:
            record[name] = fields.get(name)
    record["eligibility"] = None if rule.eligibility == "null" else fields.get("eligibility")
    record["criteria_digest"] = None if rule.criteria_digest == "null" else fields.get("criteria_digest")
    record["grooming_revision"] = None if rule.grooming_revision == "null" else fields.get("grooming_revision")
    contract.validate_evaluation(record)
    return record


def _stamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _producer_ok(row: Provenance, kind: str) -> bool:
    if kind == "approval":
        allowed = [item for item in contract.PRODUCERS if item.kind == "approval"]
    elif kind == "evaluation":
        allowed = [item for item in contract.PRODUCERS if item.kind in ("review", "scan", "manual")]
    else:
        return False
    return any(item.workflow == row.workflow_path and item.event == row.event for item in allowed)


def provenance_trusted(row: Provenance, *, kind: str, allowlist: Sequence[str]) -> bool:
    """True when the upload job succeeded on main. Approvals also need a successful run and an allowlisted actor."""
    if row.ambiguous or row.expired:
        return False
    if row.repository != HOME_REPOSITORY:
        return False
    if row.ref != contract.TRUSTED_REF or not row.on_main_history:
        return False
    if not _producer_ok(row, kind):
        return False
    if kind == "approval":
        if row.conclusion != "success":
            return False
        if row.original_actor not in allowlist or row.triggering_actor not in allowlist:
            return False
    elif kind != "evaluation":
        return False
    if row.artifact_run_id != row.run_id:
        return False
    expected_job = APPROVAL_UPLOAD_JOB if kind == "approval" else EVALUATION_UPLOAD_JOB
    if row.upload_job_name != expected_job or row.upload_job_conclusion != "success":
        return False
    if kind == "approval":
        expected_name = contract.approval_artifact_name(row.owner, row.repo, row.subject_number, row.attempt)
    elif kind == "evaluation":
        expected_name = contract.evaluation_artifact_name(row.subject_number, row.attempt)
    else:
        return False
    if row.artifact_name != expected_name:
        return False
    try:
        created = _stamp(row.created_at)
        started = _stamp(row.job_started_at)
        completed = _stamp(row.job_completed_at)
    except ValueError:
        return False
    return started <= created <= completed


def newest_trusted(
    rows: Sequence[Provenance],
    *,
    kind: str,
    allowlist: Sequence[str],
    current_run_id: int,
    current_attempt: int,
) -> Provenance | None:
    """Newest trusted row by run id, then attempt. The current attempt is excluded."""
    chosen: Provenance | None = None
    generation: tuple[int, int] | None = None
    for row in rows:
        if (row.run_id, row.attempt) == (current_run_id, current_attempt):
            continue
        if not provenance_trusted(row, kind=kind, allowlist=allowlist):
            continue
        key = (row.run_id, row.attempt)
        if generation is None or contract.generation_after(key, generation):
            chosen = row
            generation = key
    return chosen


def superseded(evaluated: tuple[int, int], newest: tuple[int, int] | None) -> bool:
    """True when a trusted generation is equal to this attempt or newer."""
    if newest is None:
        return False
    return not contract.generation_after(evaluated, newest)


def pending_write(
    *,
    caller_event: str,
    live_head: str,
    triggering_head: str,
    evaluated_generation: tuple[int, int],
    newest_generation: tuple[int, int] | None,
) -> str:
    """Pending for review and manual dispatch. Schedule and superseded work write nothing."""
    if caller_event not in ("workflow_run", "workflow_dispatch"):
        return WRITE_NOTHING
    if live_head != triggering_head:
        return WRITE_NOTHING
    if superseded(evaluated_generation, newest_generation):
        return WRITE_NOTHING
    return WRITE_PENDING


def publication_write(evaluated: EvaluationSnapshot, live: LiveSnapshot) -> tuple[str, str | None]:
    """The status write for one fenced publication, and the reason when it writes."""
    if live.head_sha != evaluated.head_sha:
        return WRITE_NOTHING, None
    if superseded(evaluated.generation, live.newest_generation):
        return WRITE_NOTHING, None
    same = (
        live.closing_reference == evaluated.closing_reference
        and live.issue_state == evaluated.issue_state
        and live.criteria_digest == evaluated.criteria_digest
        and live.approval_key == evaluated.approval_key
    )
    if not same:
        return WRITE_FAILURE, "inputs_changed"
    if evaluated.result == "success" and evaluated.reason == "ok" and evaluated.board_read:
        return WRITE_SUCCESS, "ok"
    if evaluated.result == "failure":
        return WRITE_FAILURE, evaluated.reason
    return WRITE_FAILURE, "board_lookup_failed"


def _workflow_text(name: str) -> str:
    path = Path(__file__).resolve().parents[1] / "workflows" / name
    return path.read_text(encoding="utf-8")


def _job(text: str, name: str) -> str:
    marker = f"\n  {name}:\n"
    start = text.find(marker)
    if start < 0:
        raise GateInputError(name)
    lines = text[start + 1 :].splitlines()
    chunk = [lines[0]]
    for line in lines[1:]:
        if _JOB_HEAD.match(line):
            break
        chunk.append(line)
    return "\n".join(chunk) + "\n"


def _permissions(job: str) -> str:
    match = re.search(r"(?m)^    permissions:\n((?:      .+\n)+)", job)
    if not match:
        raise GateInputError("permissions")
    return match.group(1)


def _run_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        inline = re.match(r"^\s*run:\s*(\S.*)$", line)
        if inline:
            blocks.append(inline.group(1))
        index += 1
    return blocks


def _require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def _assert_workflows(failures: list[str]) -> None:
    approval = _workflow_text("grooming-approval.yml")
    review = _workflow_text("groomed-issue.yml")
    evaluate = _workflow_text("groomed-issue-evaluate.yml")
    files = {
        "grooming-approval.yml": approval,
        "groomed-issue.yml": review,
        "groomed-issue-evaluate.yml": evaluate,
    }
    for name, text in files.items():
        _require("pull_request_target" not in text, f"{name} pull_request_target", failures)
        _require("secrets: inherit" not in text, f"{name} secrets inherit", failures)
        _require("XAI_API_KEY" not in text, f"{name} model key", failures)
        _require(text.split("jobs:", 1)[0].count("\npermissions: {}") == 1, f"{name} top permissions", failures)
        _require(f"actions/checkout@{CHECKOUT_SHA}" in text, f"{name} checkout pin", failures)
        _require(re.search(r"uses:\s+\S+@v\d+", text) is None, f"{name} floating action", failures)
        for block in _run_blocks(text):
            _require("${{" not in block, f"{name} run interpolation", failures)
            command = block.strip().split()[-1]
            _require(command in RUNTIME_COMMANDS, f"{name} command {command}", failures)
        for job_name in re.findall(r"(?m)^  ([A-Za-z0-9_-]+):\s*$", text.split("jobs:", 1)[1]):
            job = _job(text, job_name)
            if "uses:" in job and "runs-on:" not in job:
                continue
            _require(f"timeout-minutes: {JOB_TIMEOUT_MINUTES}" in job, f"{name} {job_name} timeout", failures)
            _require("persist-credentials: false" in job, f"{name} {job_name} credentials", failures)
    _require("workflow_dispatch:" in approval, "approval trigger", failures)
    _require("environment:" not in approval, "approval environment", failures)
    _require("BOARD_READ_TOKEN" not in approval, "approval board token", failures)
    _require("concurrency:" not in approval, "approval concurrency", failures)
    _require(f"retention-days: {ARTIFACT_RETENTION_DAYS}" in approval, "approval retention", failures)
    _require("steps.record.outputs.artifact_name" in approval, "approval artifact name", failures)
    _require(f"actions/upload-artifact@{UPLOAD_SHA}" in approval, "approval upload pin", failures)
    _require("github.ref == 'refs/heads/main'" in approval, "approval main ref", failures)
    approve = _job(approval, "approve")
    _require(
        _permissions(approve)
        == "      contents: read\n      issues: read\n      pull-requests: read\n      actions: read\n",
        "approve permissions",
        failures,
    )
    _require("workflow_run:" in review and "\n      - CI\n" in review and "requested" in review, "review trigger", failures)
    _require("concurrency:" not in _job(review, "resolve"), "resolve concurrency", failures)
    resolve = _job(review, "resolve")
    _require(
        _permissions(resolve) == "      contents: read\n      actions: read\n      pull-requests: read\n",
        "resolve permissions",
        failures,
    )
    caller = _job(review, "evaluate")
    _require("uses: ./.github/workflows/groomed-issue-evaluate.yml" in caller, "caller uses", failures)
    _require("cancel-in-progress: false" in caller and "queue: max" in caller, "caller queue", failures)
    _require("groomed-issue-pr-" not in caller.split("concurrency:", 1)[0], "group is an output", failures)
    _require("needs.resolve.outputs.publication_group" in caller, "caller group output", failures)
    _require("secrets: inherit" not in caller, "caller inherit", failures)
    _require("BOARD_READ_TOKEN: ${{ secrets.BOARD_READ_TOKEN }}" in caller, "caller secret map", failures)
    _require(
        _permissions(caller)
        == "      contents: read\n      actions: read\n      issues: read\n      pull-requests: read\n      statuses: write\n",
        "caller permissions",
        failures,
    )
    _require("pr_number:" in caller and "head_sha:" in caller, "caller inputs", failures)
    _require(evaluate.count("environment:") == 1, "one environment", failures)
    _require("environment: groomed-issue" in _job(evaluate, "lookup"), "lookup environment", failures)
    _require("concurrency:" not in evaluate, "called workflow concurrency", failures)
    _require("BOARD_READ_TOKEN:" in evaluate.split("jobs:", 1)[0], "secret declared", failures)
    _require("required: true" in evaluate.split("jobs:", 1)[0], "secret required", failures)
    lookup = _job(evaluate, "lookup")
    _require("BOARD_READ_TOKEN: ${{ secrets.BOARD_READ_TOKEN }}" in lookup, "lookup secret", failures)
    _require("statuses:" not in _permissions(lookup), "lookup writes statuses", failures)
    _require(
        _permissions(lookup)
        == "      contents: read\n      actions: read\n      issues: read\n      pull-requests: read\n",
        "lookup permissions",
        failures,
    )
    fence_permissions = "      contents: read\n      actions: read\n      pull-requests: read\n      statuses: write\n"
    publish_permissions = (
        "      contents: read\n      actions: read\n      issues: read\n"
        "      pull-requests: read\n      statuses: write\n"
    )
    upload_permissions = "      contents: read\n      actions: read\n      pull-requests: read\n"
    _require(_permissions(_job(evaluate, "fence")) == fence_permissions, "fence permissions", failures)
    _require(_permissions(_job(evaluate, "pending")) == fence_permissions, "pending permissions", failures)
    _require(_permissions(_job(evaluate, "upload")) == upload_permissions, "upload permissions", failures)
    _require(_permissions(_job(evaluate, "publish")) == publish_permissions, "publish permissions", failures)
    _require(f"retention-days: {ARTIFACT_RETENTION_DAYS}" in _job(evaluate, "upload"), "upload retention", failures)
    _require("steps.stage.outputs.artifact_name" in _job(evaluate, "upload"), "evaluation artifact name", failures)
    _require(f"actions/upload-artifact@{UPLOAD_SHA}" in evaluate, "evaluation upload pin", failures)
    upload = _job(evaluate, "upload")
    publish = _job(evaluate, "publish")
    _require("LOOKUP_DIR" not in evaluate, "lookup dir between jobs", failures)
    _require("evaluation: ${{ steps.lookup.outputs.evaluation }}" in lookup, "lookup evaluation output", failures)
    _require("reason: ${{ steps.lookup.outputs.reason }}" in lookup, "lookup reason output", failures)
    _require("EVALUATION: ${{ needs.lookup.outputs.evaluation }}" in upload, "upload evaluation env", failures)
    _require("REASON: ${{ needs.lookup.outputs.reason }}" in upload, "upload reason env", failures)
    _require("HEAD_SHA: ${{ inputs.head_sha }}" in upload, "upload head", failures)
    _require("artifact_id: ${{ steps.upload.outputs.artifact-id }}" in upload, "upload artifact id", failures)
    _require("always() && needs.fence.outputs.proceed == 'true'" in upload, "upload follows fence", failures)
    _require("needs.lookup.outputs.upload" not in evaluate, "upload flag", failures)
    _require("EVALUATION: ${{ needs.lookup.outputs.evaluation }}" in publish, "publish evaluation env", failures)
    _require("REASON: ${{ needs.lookup.outputs.reason }}" in publish, "publish reason env", failures)
    _require("ARTIFACT_ID: ${{ needs.upload.outputs.artifact_id }}" in publish, "publish artifact id env", failures)
    _require("always() && needs.fence.outputs.proceed == 'true'" in publish, "publish follows fence", failures)
    for job_name in ("fence", "pending", "lookup", "upload", "publish"):
        _require(job_name in evaluate, job_name, failures)


def _passing_facts(**overrides: object) -> LookupFacts:
    facts = LookupFacts(
        pr_lookup_failed=False,
        refs=(IssueRef(HOME_REPOSITORY, 902, True, "open"),),
        on_board=True,
        board_lookup_failed=False,
        token_present=True,
        status="Todo",
        brief_present=True,
        stale=False,
        marker_revision="a" * 16,
        criteria_digest="b" * 64,
        approval="match",
        pr_opener="author",
        approval_identity=ApprovalIdentity("approver", "approver-rerun"),
        allowlist_empty=False,
    )
    if not overrides:
        return facts
    values = facts.__dict__.copy()
    values.update(overrides)
    return LookupFacts(**values)


def _provenance(**overrides: object) -> Provenance:
    row = Provenance(
        repository=HOME_REPOSITORY,
        workflow_path=".github/workflows/grooming-approval.yml",
        event="workflow_dispatch",
        ref=contract.TRUSTED_REF,
        on_main_history=True,
        conclusion="success",
        attempt=2,
        run_id=40,
        original_actor="approver",
        triggering_actor="approver",
        artifact_id=7,
        artifact_name=contract.approval_artifact_name("kazetsukaimiko", "freedriver-web", 902, 2),
        artifact_run_id=40,
        expired=False,
        upload_job_name=APPROVAL_UPLOAD_JOB,
        upload_job_conclusion="success",
        created_at="2026-12-03T00:01:00Z",
        job_started_at="2026-12-03T00:00:00Z",
        job_completed_at="2026-12-03T00:02:00Z",
        ambiguous=False,
        owner="kazetsukaimiko",
        repo="freedriver-web",
        subject_number=902,
    )
    if not overrides:
        return row
    values = row.__dict__.copy()
    values.update(overrides)
    return Provenance(**values)


def _eval_fields() -> dict[str, object]:
    return {
        "repository": HOME_REPOSITORY,
        "pr_number": 12,
        "head_sha": "a" * 40,
        "run_id": 10,
        "run_attempt": 1,
        "issue_repository": HOME_REPOSITORY,
        "issue_node_id": "I_node",
        "issue_number": 902,
        "eligibility": "Todo",
        "criteria_digest": "b" * 64,
        "grooming_revision": "c" * 16,
    }


def _snapshot(**overrides: object) -> EvaluationSnapshot:
    row = EvaluationSnapshot(
        head_sha="a" * 40,
        generation=(10, 1),
        closing_reference=f"{HOME_REPOSITORY}#902",
        issue_state="open",
        criteria_digest="b" * 64,
        approval_key=(HOME_REPOSITORY, "I_node", "b" * 64, "c" * 16),
        board_read=True,
        result="success",
        reason="ok",
    )
    if not overrides:
        return row
    values = row.__dict__.copy()
    values.update(overrides)
    return EvaluationSnapshot(**values)


def _live(**overrides: object) -> LiveSnapshot:
    row = LiveSnapshot(
        head_sha="a" * 40,
        newest_generation=(9, 1),
        closing_reference=f"{HOME_REPOSITORY}#902",
        issue_state="open",
        criteria_digest="b" * 64,
        approval_key=(HOME_REPOSITORY, "I_node", "b" * 64, "c" * 16),
    )
    if not overrides:
        return row
    values = row.__dict__.copy()
    values.update(overrides)
    return LiveSnapshot(**values)


def _sample_body(freeform: str, marker: str, criteria: str) -> contract.ParsedBody:
    body = (
        f"{freeform}\n\n## HTE brief\n\n<!-- hte-brief v1 freeform:{marker} -->\n\n"
        f"**Goal:** g\n\n**Acceptance criteria:**\n\n- {criteria}\n"
    )
    return contract.parse_body(body)


API = "https://api.github.com"
BOARD_OWNER = "kazetsukaimiko"
BOARD_PROJECT = 8
PENDING_DESCRIPTION = "Waiting for the groomed issue lookup."
_PAGE_CAP = 200
_HEX40 = re.compile(r"^[0-9a-f]{40}$")
_OPEN_REASONS = frozenset({
    "ok",
    "board_lookup_failed",
    "missing_token",
    "off_board",
    "ineligible_status",
    "missing_brief",
    "stale_brief",
    "empty_criteria",
    "missing_approval",
    "approval_mismatch",
    "self_approval",
    "approval_lookup_failed",
})
_Exchange = Callable[..., tuple[int, Mapping[str, str], bytes]]
_exchange: _Exchange | None = None


def _request(
    operation: str,
    url: str,
    token: str,
    payload: dict[str, object] | None = None,
    method: str | None = None,
) -> tuple[int, Mapping[str, str], bytes]:
    """One GitHub call. HTTP errors keep the operation and the status, and drop the body."""
    if _exchange is not None:
        return _exchange(operation, url, token, payload, method)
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
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        print(f"{operation} HTTP {error.code}", file=sys.stderr)
        raise http_failure(operation, error.code, body) from None
    except urllib.error.URLError:
        print(f"{operation} unreachable", file=sys.stderr)
        raise GateInputError(operation) from None


def _decode(operation: str, status: int, body: bytes) -> object:
    if status >= 400:
        text = body.decode("utf-8", errors="replace")
        print(f"{operation} HTTP {status}", file=sys.stderr)
        raise http_failure(operation, status, text)
    if not body:
        return {}
    try:
        return json.loads(body.decode("utf-8"))
    except json.JSONDecodeError:
        raise GateInputError(operation) from None


def _call(
    operation: str,
    url: str,
    token: str,
    payload: dict[str, object] | None = None,
    method: str | None = None,
) -> tuple[object, Mapping[str, str]]:
    status, headers, body = _request(operation, url, token, payload, method)
    return _decode(operation, status, body), headers


def _next_link(header: object) -> str | None:
    if not isinstance(header, str):
        return None
    for part in header.split(","):
        if 'rel="next"' not in part:
            continue
        match = re.search(r"<([^>]+)>", part)
        if match:
            return match.group(1)
    return None


def rest_pages(operation: str, url: str, token: str, key: str | None) -> tuple[list[object], bool]:
    """Follow Link headers. The bool is false when the page cap stops the walk."""
    found: list[object] = []
    seen: set[str] = set()
    pages = 0
    while url and url not in seen:
        if pages >= _PAGE_CAP:
            return found, False
        pages += 1
        seen.add(url)
        payload, headers = _call(operation, url, token)
        if key is None:
            if not isinstance(payload, list):
                raise GateInputError(operation)
            found.extend(payload)
        else:
            if not isinstance(payload, dict):
                raise GateInputError(operation)
            rows = payload.get(key)
            if not isinstance(rows, list):
                raise GateInputError(operation)
            found.extend(rows)
        link = headers.get("Link")
        if link is None:
            link = headers.get("link")
        url = _next_link(link) or ""
    return found, True


def _graphql(operation: str, token: str, query: str, variables: dict[str, object]) -> dict[str, object]:
    payload, _headers = _call(
        operation,
        f"{API}/graphql",
        token,
        {"query": query, "variables": variables},
        "POST",
    )
    if not isinstance(payload, dict) or payload.get("errors"):
        print(f"{operation} HTTP 200", file=sys.stderr)
        raise http_failure(operation, 200, "")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise GateInputError(operation)
    return data


def _object(operation: str, url: str, token: str) -> dict[str, object] | None:
    try:
        payload, _headers = _call(operation, url, token)
    except GateHttpError as exc:
        if exc.status == 404:
            return None
        raise
    if not isinstance(payload, dict):
        raise GateInputError(operation)
    return payload


def select_bound_pr(pulls: Sequence[object], *, repository: str, head_sha: str) -> int | None:
    """The one open home pull request whose head is this commit, or None."""
    numbers: list[int] = []
    for pull in pulls:
        if not isinstance(pull, Mapping):
            continue
        if pull.get("state") != "open":
            continue
        head = pull.get("head") if isinstance(pull.get("head"), Mapping) else {}
        base = pull.get("base") if isinstance(pull.get("base"), Mapping) else {}
        head_repo = head.get("repo") if isinstance(head.get("repo"), Mapping) else {}
        base_repo = base.get("repo") if isinstance(base.get("repo"), Mapping) else {}
        number = pull.get("number")
        if (
            head.get("sha") == head_sha
            and head_repo.get("full_name") == repository
            and base_repo.get("full_name") == repository
            and isinstance(number, int)
            and number > 0
        ):
            numbers.append(number)
    distinct = set(numbers)
    if len(distinct) != 1:
        return None
    return distinct.pop()


def staged_upload(evaluation_text: str, fields: Mapping[str, object]) -> dict[str, object]:
    """The record the upload command writes. Empty text is ``board_lookup_failed`` and does not fail."""
    if not evaluation_text.strip():
        return build_evaluation("board_lookup_failed", **dict(fields))
    try:
        parsed = json.loads(evaluation_text)
    except json.JSONDecodeError:
        raise GateInputError("evaluation") from None
    if not isinstance(parsed, dict):
        raise GateInputError("evaluation")
    contract.validate_evaluation(parsed)
    return parsed


def publish_decision(
    artifact_id: str,
    evaluated: EvaluationSnapshot,
    live: LiveSnapshot,
) -> tuple[str, str | None]:
    """Publication for one receipt. An empty artifact id never publishes success."""
    decision, reason = publication_write(evaluated, live)
    if not artifact_id.strip() and decision == WRITE_SUCCESS:
        return WRITE_FAILURE, "board_lookup_failed"
    return decision, reason


def _state_for_reason(reason: str) -> str | None:
    if reason == "closed_issue":
        return "closed"
    if reason in _OPEN_REASONS:
        return "open"
    return None


def _closing_reference(record: Mapping[str, object]) -> str | None:
    repository = record.get("issue_repository")
    number = record.get("issue_number")
    if isinstance(repository, str) and isinstance(number, int):
        return f"{repository}#{number}"
    return None


def _approval_key(record: Mapping[str, object]) -> tuple[object, ...] | None:
    if record.get("reason") != "ok":
        return None
    return (
        record.get("issue_repository"),
        record.get("issue_node_id"),
        record.get("criteria_digest"),
        record.get("grooming_revision"),
    )


def snapshot_from_record(record: Mapping[str, object]) -> EvaluationSnapshot:
    """Rebuild the publication snapshot from one evaluation record."""
    reason = record.get("reason")
    result = record.get("result")
    head = record.get("head_sha")
    run_id = record.get("run_id")
    attempt = record.get("run_attempt")
    if not isinstance(reason, str) or not isinstance(result, str) or not isinstance(head, str):
        raise GateInputError("evaluation")
    if not isinstance(run_id, int) or not isinstance(attempt, int):
        raise GateInputError("evaluation")
    digest = record.get("criteria_digest")
    return EvaluationSnapshot(
        head_sha=head,
        generation=(run_id, attempt),
        closing_reference=_closing_reference(record),
        issue_state=_state_for_reason(reason),
        criteria_digest=digest if isinstance(digest, str) else None,
        approval_key=_approval_key(record),
        board_read=reason == "ok",
        result=result,
        reason=reason,
    )


def live_from_record(record: Mapping[str, object], newest: tuple[int, int] | None) -> LiveSnapshot:
    """The live half of publication, from a fresh evaluation of the same shape."""
    snap = snapshot_from_record(record)
    return LiveSnapshot(
        head_sha=snap.head_sha,
        newest_generation=newest,
        closing_reference=snap.closing_reference,
        issue_state=snap.issue_state,
        criteria_digest=snap.criteria_digest,
        approval_key=snap.approval_key,
    )


def read_record_archive(blob: bytes, member: str) -> dict[str, object]:
    """Read the one allowlisted JSON member from an artifact zip."""
    workspace = Path(__file__).resolve().parents[2]
    dest = Path(tempfile.mkdtemp(prefix="groomed-issue-"))
    data = shadow.inspect_archive(blob, allowed_name=member, dest_dir=dest, trusted_dir=workspace)
    try:
        parsed = json.loads(data.decode("utf-8"))
    except json.JSONDecodeError:
        raise GateInputError(member) from None
    if not isinstance(parsed, dict):
        raise GateInputError(member)
    return parsed


def _env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise GateInputError(name)
    return value


def _env_int(name: str) -> int:
    raw = _env(name)
    if not _ISSUE_NUMBER.fullmatch(raw) and not re.fullmatch(r"[1-9][0-9]*", raw):
        raise GateInputError(name)
    return int(raw)


def _outputs(pairs: dict[str, str]) -> None:
    shadow.write_outputs(pairs)


def _dump(record: Mapping[str, object]) -> str:
    return json.dumps(record, ensure_ascii=True, separators=(",", ":"))


def _pull_page(pull: Mapping[str, object]) -> str:
    head = pull.get("head") if isinstance(pull.get("head"), Mapping) else {}
    sha = head.get("sha")
    return sha if isinstance(sha, str) else ""


def _repo_parts() -> tuple[str, str]:
    owner, repo = HOME_REPOSITORY.split("/", 1)
    return owner, repo


def _artifact_identity(name: str) -> tuple[str, int, int] | None:
    """Return kind, subject number and attempt parsed from an artifact name."""
    approval = re.fullmatch(
        rf"{re.escape(contract.APPROVAL_VERSION)}-([A-Za-z0-9-]+)-([A-Za-z0-9_.-]+)-([1-9][0-9]*)-a([1-9][0-9]*)",
        name,
    )
    if approval:
        return "approval", int(approval.group(3)), int(approval.group(4))
    evaluation = re.fullmatch(
        rf"{re.escape(contract.EVALUATION_VERSION)}-pr-([1-9][0-9]*)-a([1-9][0-9]*)",
        name,
    )
    if evaluation:
        return "evaluation", int(evaluation.group(1)), int(evaluation.group(2))
    return None


def _on_main(token: str, sha: str, cache: dict[str, bool]) -> bool:
    if sha in cache:
        return cache[sha]
    if not _HEX40.fullmatch(sha):
        cache[sha] = False
        return False
    payload = _object("compare", f"{API}/repos/{HOME_REPOSITORY}/compare/{sha}...main", token)
    status = payload.get("status") if payload else None
    cache[sha] = status in ("ahead", "identical")
    return cache[sha]


def _history(token: str, kind: str, subject: int) -> tuple[list[Provenance], bool]:
    """Trusted-candidate rows for one subject. The bool is false when paging stopped early."""
    rows_raw, complete = rest_pages(
        "artifacts",
        f"{API}/repos/{HOME_REPOSITORY}/actions/artifacts?per_page=100",
        token,
        "artifacts",
    )
    chosen: list[tuple[dict[str, object], int]] = []
    counts: dict[tuple[int, str], int] = {}
    for item in rows_raw:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not isinstance(name, str):
            continue
        parsed = _artifact_identity(name)
        if parsed is None or parsed[0] != kind or parsed[1] != subject:
            continue
        run = item.get("workflow_run") if isinstance(item.get("workflow_run"), dict) else {}
        run_id = run.get("id")
        if not isinstance(run_id, int):
            continue
        counts[(run_id, name)] = counts.get((run_id, name), 0) + 1
        chosen.append((item, parsed[2]))
    cache: dict[str, bool] = {}
    rows: list[Provenance] = []
    owner, repo = _repo_parts()
    for artifact, attempt in chosen:
        run_info = artifact.get("workflow_run") if isinstance(artifact.get("workflow_run"), dict) else {}
        run_id = run_info.get("id")
        if not isinstance(run_id, int):
            continue
        run = _object(
            "run",
            f"{API}/repos/{HOME_REPOSITORY}/actions/runs/{run_id}/attempts/{attempt}",
            token,
        )
        if run is None:
            continue
        jobs, jobs_complete = rest_pages(
            "jobs",
            f"{API}/repos/{HOME_REPOSITORY}/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100",
            token,
            "jobs",
        )
        if not jobs_complete:
            complete = False
        expected = APPROVAL_UPLOAD_JOB if kind == "approval" else EVALUATION_UPLOAD_JOB
        matches = [job for job in jobs if isinstance(job, dict) and job.get("name") == expected]
        job = matches[0] if len(matches) == 1 else None
        head_sha = run.get("head_sha") if isinstance(run.get("head_sha"), str) else ""
        head_branch = run.get("head_branch") if isinstance(run.get("head_branch"), str) else ""
        actor = run.get("actor") if isinstance(run.get("actor"), dict) else {}
        triggering = run.get("triggering_actor") if isinstance(run.get("triggering_actor"), dict) else actor
        original = actor.get("login") if isinstance(actor.get("login"), str) else ""
        triggering_login = triggering.get("login") if isinstance(triggering.get("login"), str) else ""
        name = artifact.get("name") if isinstance(artifact.get("name"), str) else ""
        artifact_id = artifact.get("id")
        created = artifact.get("created_at") if isinstance(artifact.get("created_at"), str) else ""
        started = job.get("started_at") if isinstance(job, dict) and isinstance(job.get("started_at"), str) else ""
        completed = job.get("completed_at") if isinstance(job, dict) and isinstance(job.get("completed_at"), str) else ""
        conclusion = job.get("conclusion") if isinstance(job, dict) else None
        if conclusion is not None and not isinstance(conclusion, str):
            conclusion = None
        path = run.get("path") if isinstance(run.get("path"), str) else ""
        event = run.get("event") if isinstance(run.get("event"), str) else ""
        run_conclusion = run.get("conclusion") if isinstance(run.get("conclusion"), str) else ""
        if not isinstance(artifact_id, int):
            continue
        rows.append(
            Provenance(
                repository=HOME_REPOSITORY,
                workflow_path=path,
                event=event,
                ref=f"refs/heads/{head_branch}" if head_branch else "",
                on_main_history=_on_main(token, head_sha, cache),
                conclusion=run_conclusion,
                attempt=attempt,
                run_id=run_id,
                original_actor=original,
                triggering_actor=triggering_login,
                artifact_id=artifact_id,
                artifact_name=name,
                artifact_run_id=run_id,
                expired=bool(artifact.get("expired")),
                upload_job_name=expected if isinstance(job, dict) else "",
                upload_job_conclusion=conclusion,
                created_at=created or "invalid",
                job_started_at=started or "invalid",
                job_completed_at=completed or "invalid",
                ambiguous=counts.get((run_id, name), 0) != 1,
                owner=owner,
                repo=repo,
                subject_number=subject,
            )
        )
    return rows, complete


def _newest(token: str, kind: str, subject: int, run_id: int, attempt: int) -> tuple[Provenance | None, bool]:
    rows, complete = _history(token, kind, subject)
    if not complete:
        return None, False
    chosen = newest_trusted(
        rows,
        kind=kind,
        allowlist=APPROVER_ALLOWLIST,
        current_run_id=run_id,
        current_attempt=attempt,
    )
    return chosen, True


def _download_record(token: str, artifact_id: int, member: str) -> dict[str, object] | None:
    meta = _object("artifact", f"{API}/repos/{HOME_REPOSITORY}/actions/artifacts/{artifact_id}", token)
    if meta is None:
        return None
    url = meta.get("archive_download_url")
    if not isinstance(url, str) or not url:
        return None
    if _exchange is not None:
        status, _headers, blob = _request("artifact", url, token)
        if status >= 400:
            return None
    else:
        try:
            blob = shadow._download_zip(url, token)
        except SystemExit:
            return None
    try:
        return read_record_archive(blob, member)
    except (GateInputError, shadow.ShadowStop, contract.ContractError):
        return None


def _closing_nodes(token: str, pr_number: int) -> list[object]:
    owner, repo = _repo_parts()
    query = """
    query($owner:String!, $name:String!, $number:Int!, $cursor:String) {
      repository(owner:$owner, name:$name) {
        pullRequest(number:$number) {
          closingIssuesReferences(first:20, after:$cursor) {
            pageInfo { hasNextPage endCursor }
            nodes { number state id repository { nameWithOwner } }
          }
        }
      }
    }
    """
    cursor: object = None
    nodes: list[object] = []
    for _page in range(_PAGE_CAP):
        data = _graphql(
            "pull",
            token,
            query,
            {"owner": owner, "name": repo, "number": pr_number, "cursor": cursor},
        )
        pull = (data.get("repository") or {}) if isinstance(data.get("repository"), dict) else {}
        if not isinstance(pull, dict):
            raise GateInputError("pull")
        connection = pull.get("pullRequest")
        if not isinstance(connection, dict):
            return nodes
        refs = connection.get("closingIssuesReferences")
        if not isinstance(refs, dict):
            raise GateInputError("pull")
        page = refs.get("nodes")
        if not isinstance(page, list):
            raise GateInputError("pull")
        nodes.extend(page)
        info = refs.get("pageInfo") if isinstance(refs.get("pageInfo"), dict) else {}
        if not info.get("hasNextPage"):
            return nodes
        cursor = info.get("endCursor")
        if not isinstance(cursor, str):
            raise GateInputError("pull")
    raise GateHttpError("pull", 200)


def _issue_refs(nodes: Sequence[object]) -> tuple[tuple[IssueRef, ...], dict[int, str]]:
    refs: list[IssueRef] = []
    nodes_by_number: dict[int, str] = {}
    for node in nodes:
        if not isinstance(node, dict):
            refs.append(IssueRef(None, None, False, None))
            continue
        repository = node.get("repository") if isinstance(node.get("repository"), dict) else {}
        name = repository.get("nameWithOwner") if isinstance(repository, dict) else None
        number = node.get("number")
        state = node.get("state")
        node_id = node.get("id")
        lowered = state.lower() if isinstance(state, str) else None
        readable = isinstance(name, str) and isinstance(number, int) and isinstance(node_id, str)
        refs.append(IssueRef(name if isinstance(name, str) else None, number if isinstance(number, int) else None, readable, lowered))
        if isinstance(number, int) and isinstance(node_id, str):
            nodes_by_number[number] = node_id
    return tuple(refs), nodes_by_number


def _project_status(token: str, repository: str, number: int) -> str | None:
    """Status name on Project 8, or None when the issue is not on that project."""
    owner, repo = repository.split("/", 1)
    query = """
    query($owner:String!, $name:String!, $number:Int!, $cursor:String) {
      repository(owner:$owner, name:$name) {
        issue(number:$number) {
          projectItems(first:20, after:$cursor) {
            pageInfo { hasNextPage endCursor }
            nodes {
              project { number owner { ... on User { login } ... on Organization { login } } }
              fieldValues(first:20) {
                nodes {
                  ... on ProjectV2ItemFieldSingleSelectValue {
                    name
                    field { ... on ProjectV2FieldCommon { name } }
                  }
                }
              }
            }
          }
        }
      }
    }
    """
    cursor: object = None
    for _page in range(_PAGE_CAP):
        data = _graphql(
            "board",
            token,
            query,
            {"owner": owner, "name": repo, "number": number, "cursor": cursor},
        )
        repo_node = data.get("repository") if isinstance(data.get("repository"), dict) else None
        issue = repo_node.get("issue") if isinstance(repo_node, dict) else None
        if not isinstance(issue, dict):
            raise GateHttpError("board", 404)
        items = issue.get("projectItems")
        if not isinstance(items, dict):
            raise GateInputError("board")
        nodes = items.get("nodes")
        if not isinstance(nodes, list):
            raise GateInputError("board")
        for item in nodes:
            if not isinstance(item, dict):
                continue
            project = item.get("project") if isinstance(item.get("project"), dict) else {}
            project_owner = project.get("owner") if isinstance(project.get("owner"), dict) else {}
            if project.get("number") != BOARD_PROJECT or project_owner.get("login") != BOARD_OWNER:
                continue
            values = item.get("fieldValues") if isinstance(item.get("fieldValues"), dict) else {}
            fields = values.get("nodes") if isinstance(values.get("nodes"), list) else []
            for field in fields:
                if not isinstance(field, dict):
                    continue
                meta = field.get("field") if isinstance(field.get("field"), dict) else {}
                if meta.get("name") == "Status" and isinstance(field.get("name"), str):
                    return field["name"]
            return ""
        info = items.get("pageInfo") if isinstance(items.get("pageInfo"), dict) else {}
        if not info.get("hasNextPage"):
            return None
        cursor = info.get("endCursor")
        if not isinstance(cursor, str):
            raise GateInputError("board")
    raise GateHttpError("board", 200)


def _record_fields(
    *,
    pr_number: int,
    head_sha: str,
    run_id: int,
    run_attempt: int,
    issue_repository: str | None = None,
    issue_node_id: str | None = None,
    issue_number: int | None = None,
    eligibility: str | None = None,
    criteria_digest: str | None = None,
    grooming_revision: str | None = None,
) -> dict[str, object]:
    return {
        "repository": HOME_REPOSITORY,
        "pr_number": pr_number,
        "head_sha": head_sha,
        "run_id": run_id,
        "run_attempt": run_attempt,
        "issue_repository": issue_repository,
        "issue_node_id": issue_node_id,
        "issue_number": issue_number,
        "eligibility": eligibility,
        "criteria_digest": criteria_digest,
        "grooming_revision": grooming_revision,
    }


def _observed_facts(**overrides: object) -> LookupFacts:
    """Facts for one lookup. Defaults fail; the self-test fixture stays on ``_passing_facts``."""
    facts = LookupFacts(
        pr_lookup_failed=True,
        refs=(),
        on_board=False,
        board_lookup_failed=False,
        token_present=False,
        status=None,
        brief_present=False,
        stale=False,
        marker_revision=None,
        criteria_digest=None,
        approval=None,
        pr_opener=None,
        approval_identity=None,
        allowlist_empty=True,
    )
    return replace(facts, **overrides) if overrides else facts


def _evaluate_pull(
    token: str,
    board_token: str,
    *,
    pr_number: int,
    head_sha: str,
    run_id: int,
    run_attempt: int,
) -> dict[str, object]:
    """One evaluation record for the triggering head. Lookup failures stay inside the record."""
    base = _record_fields(pr_number=pr_number, head_sha=head_sha, run_id=run_id, run_attempt=run_attempt)
    try:
        pull = _object("pull", f"{API}/repos/{HOME_REPOSITORY}/pulls/{pr_number}", token)
        nodes = _closing_nodes(token, pr_number) if pull is not None else []
    except (GateHttpError, GateInputError):
        return build_evaluation("pr_lookup_failed", **base)
    if pull is None or _pull_page(pull) == "":
        return build_evaluation("pr_lookup_failed", **base)
    author = pull.get("user") if isinstance(pull.get("user"), dict) else {}
    opener = author.get("login") if isinstance(author.get("login"), str) else None
    refs, node_ids = _issue_refs(nodes)
    facts = _observed_facts(
        pr_lookup_failed=False,
        refs=refs,
        token_present=bool(board_token),
        pr_opener=opener,
        allowlist_empty=not APPROVER_ALLOWLIST,
    )
    identity: dict[str, object] = {}
    if len(refs) == 1 and refs[0].readable and refs[0].number is not None and refs[0].repository:
        number = refs[0].number
        node_id = node_ids.get(number)
        if isinstance(node_id, str):
            identity = {
                "issue_repository": refs[0].repository,
                "issue_node_id": node_id,
                "issue_number": number,
            }
        if reference_reason(refs) is None:
            issue = _object("issue", f"{API}/repos/{refs[0].repository}/issues/{number}", token)
            if issue is None:
                identity = {}
                facts = replace(facts, refs=(IssueRef(None, None, False, None),))
            else:
                body = issue.get("body") if isinstance(issue.get("body"), str) else ""
                parsed = contract.parse_body(body)
                state = issue.get("state") if isinstance(issue.get("state"), str) else refs[0].state
                facts = replace(
                    facts,
                    refs=(IssueRef(refs[0].repository, number, True, state),),
                    brief_present=parsed.brief_present,
                    stale=parsed.stale,
                    marker_revision=contract.marker_revision(parsed),
                    criteria_digest=contract.criteria_digest(parsed.criteria),
                )
                if not board_token:
                    facts = replace(facts, token_present=False)
                else:
                    try:
                        status = _project_status(board_token, refs[0].repository, number)
                    except (GateHttpError, GateInputError):
                        facts = replace(facts, board_lookup_failed=True, token_present=True)
                    else:
                        if status is None:
                            facts = replace(facts, on_board=False, token_present=True)
                        elif status == "":
                            facts = replace(facts, board_lookup_failed=True, token_present=True)
                        else:
                            known = status in contract.PASSING_ELIGIBILITY or status in contract.INELIGIBLE_ELIGIBILITY
                            facts = replace(
                                facts,
                                on_board=True,
                                token_present=True,
                                status=status,
                                board_lookup_failed=not known,
                            )
    reason_first = evaluate_reason(facts)
    if reason_first not in ("missing_approval", "ok", "approval_mismatch", "self_approval", "approval_lookup_failed") or "issue_number" not in identity:
        try:
            return build_evaluation(
                reason_first,
                **{
                    **base,
                    **identity,
                    "eligibility": facts.status,
                    "criteria_digest": facts.criteria_digest,
                    "grooming_revision": facts.marker_revision,
                },
            )
        except (GateInputError, contract.ContractError):
            return build_evaluation("pr_lookup_failed", **base)
    issue_number = identity.get("issue_number")
    approval_state = "lookup_failed"
    approval_identity = None
    try:
        chosen, complete = _newest(token, "approval", int(issue_number), run_id, run_attempt)
    except (GateHttpError, GateInputError):
        chosen, complete = None, False
    if not complete:
        approval_state = "lookup_failed"
    elif chosen is None:
        approval_state = None
    else:
        record = _download_record(token, chosen.artifact_id, contract.APPROVAL_MEMBER)
        if record is None:
            approval_state = "lookup_failed"
        else:
            try:
                contract.validate_approval(record)
            except contract.ContractError:
                approval_state = "lookup_failed"
            else:
                approval_identity = ApprovalIdentity(chosen.original_actor, chosen.triggering_actor)
                if (
                    record.get("repository") == identity.get("issue_repository")
                    and record.get("issue_node_id") == identity.get("issue_node_id")
                    and record.get("criteria_digest") == facts.criteria_digest
                    and record.get("grooming_revision") == facts.marker_revision
                ):
                    approval_state = "match"
                else:
                    approval_state = "mismatch"
    facts = replace(facts, approval=approval_state, approval_identity=approval_identity)
    reason = evaluate_reason(facts)
    eligibility = facts.status if facts.status else None
    try:
        return build_evaluation(
            reason,
            **{
                **base,
                **identity,
                "eligibility": eligibility,
                "criteria_digest": facts.criteria_digest,
                "grooming_revision": facts.marker_revision,
            },
        )
    except (GateInputError, contract.ContractError):
        return build_evaluation("pr_lookup_failed", **base)


def _fallback_record(fields: Mapping[str, object]) -> dict[str, object]:
    try:
        return staged_upload("", fields)
    except (GateInputError, contract.ContractError):
        return build_evaluation(
            "pr_lookup_failed",
            repository=fields["repository"],
            pr_number=fields["pr_number"],
            head_sha=fields["head_sha"],
            run_id=fields["run_id"],
            run_attempt=fields["run_attempt"],
        )


def _identity_fields(token: str, pr_number: int, head_sha: str, run_id: int, run_attempt: int) -> dict[str, object]:
    fields = _record_fields(pr_number=pr_number, head_sha=head_sha, run_id=run_id, run_attempt=run_attempt)
    try:
        nodes = _closing_nodes(token, pr_number)
    except (GateHttpError, GateInputError):
        return fields
    refs, node_ids = _issue_refs(nodes)
    if len(refs) != 1 or not refs[0].readable or refs[0].repository is None or refs[0].number is None:
        return fields
    node_id = node_ids.get(refs[0].number)
    if not isinstance(node_id, str):
        return fields
    fields["issue_repository"] = refs[0].repository
    fields["issue_node_id"] = node_id
    fields["issue_number"] = refs[0].number
    return fields


def _openers(token: str, issue_number: int) -> list[str]:
    owner, repo = _repo_parts()
    query = """
    query($owner:String!, $name:String!, $number:Int!, $cursor:String) {
      repository(owner:$owner, name:$name) {
        issue(number:$number) {
          timelineItems(first:50, after:$cursor, itemTypes:[CROSS_REFERENCED_EVENT]) {
            pageInfo { hasNextPage endCursor }
            nodes {
              ... on CrossReferencedEvent {
                source {
                  ... on PullRequest {
                    state
                    author { login }
                    closingIssuesReferences(first:20) { nodes { number } }
                  }
                }
              }
            }
          }
        }
      }
    }
    """
    cursor: object = None
    openers: list[str] = []
    for _page in range(_PAGE_CAP):
        data = _graphql(
            "issue",
            token,
            query,
            {"owner": owner, "name": repo, "number": issue_number, "cursor": cursor},
        )
        repository = data.get("repository") if isinstance(data.get("repository"), dict) else {}
        issue = repository.get("issue") if isinstance(repository, dict) else None
        if not isinstance(issue, dict):
            raise GateHttpError("issue", 404)
        timeline = issue.get("timelineItems")
        if not isinstance(timeline, dict):
            raise GateInputError("issue")
        nodes = timeline.get("nodes")
        if not isinstance(nodes, list):
            raise GateInputError("issue")
        for node in nodes:
            if not isinstance(node, dict):
                continue
            source = node.get("source") if isinstance(node.get("source"), dict) else {}
            if source.get("state") != "OPEN":
                continue
            author = source.get("author") if isinstance(source.get("author"), dict) else {}
            login = author.get("login")
            refs = source.get("closingIssuesReferences") if isinstance(source.get("closingIssuesReferences"), dict) else {}
            linked = refs.get("nodes") if isinstance(refs.get("nodes"), list) else []
            if any(isinstance(item, dict) and item.get("number") == issue_number for item in linked):
                if isinstance(login, str):
                    openers.append(login)
        info = timeline.get("pageInfo") if isinstance(timeline.get("pageInfo"), dict) else {}
        if not info.get("hasNextPage"):
            return openers
        cursor = info.get("endCursor")
        if not isinstance(cursor, str):
            raise GateInputError("issue")
    raise GateHttpError("issue", 200)


def cmd_resolve() -> None:
    repository = _env("REPO")
    event = _env("UPSTREAM_EVENT")
    workflow = _env("UPSTREAM_WORKFLOW")
    head_repo = _env("HEAD_REPO")
    head_sha = _env("HEAD_SHA")
    token = _env("GITHUB_TOKEN")
    number: int | None = None
    if (
        repository == HOME_REPOSITORY
        and head_repo == HOME_REPOSITORY
        and event == "pull_request"
        and workflow == contract.REVIEW_UPSTREAM_WORKFLOW
        and _HEX40.fullmatch(head_sha)
    ):
        pulls, complete = rest_pages(
            "pulls",
            f"{API}/repos/{repository}/commits/{head_sha}/pulls?per_page=100",
            token,
            None,
        )
        if complete:
            number = select_bound_pr(pulls, repository=repository, head_sha=head_sha)
    bound = number is not None
    outputs = {
        "bound": "true" if bound else "false",
        "pr_number": str(number) if number is not None else "0",
        "head_sha": head_sha if _HEX40.fullmatch(head_sha) else "0" * 40,
        "publication_group": contract.publication_group(number) if number is not None else "unbound",
    }
    _outputs(outputs)


def cmd_record_approval() -> None:
    token = _env("GITHUB_TOKEN")
    repository = _env("REPO")
    if repository != HOME_REPOSITORY:
        raise GateInputError("REPO")
    claim = parse_dispatch(_env("ISSUE_NUMBER"), _env("CRITERIA_DIGEST"), _env("FREEFORM_FINGERPRINT"))
    actor = _env("GITHUB_ACTOR")
    triggering = os.environ.get("GITHUB_TRIGGERING_ACTOR", "").strip() or actor
    if actor not in APPROVER_ALLOWLIST or triggering not in APPROVER_ALLOWLIST:
        print("disallowed_actor", file=sys.stderr)
        raise SystemExit(1)
    issue = _object("issue", f"{API}/repos/{repository}/issues/{claim.issue_number}", token)
    if issue is None:
        raise GateHttpError("issue", 404)
    body = issue.get("body") if isinstance(issue.get("body"), str) else ""
    node_id = issue.get("node_id") if isinstance(issue.get("node_id"), str) else ""
    parsed = contract.parse_body(body)
    openers = _openers(token, claim.issue_number)
    refusal = record_refusal(
        actor=actor,
        allowlist=APPROVER_ALLOWLIST,
        closing_pr_opener=actor if actor in openers else None,
        claim=claim,
        parsed=parsed,
    )
    if refusal is None and triggering != actor:
        refusal = record_refusal(
            actor=triggering,
            allowlist=APPROVER_ALLOWLIST,
            closing_pr_opener=triggering if triggering in openers else None,
            claim=claim,
            parsed=parsed,
        )
    if refusal:
        print(refusal, file=sys.stderr)
        raise SystemExit(1)
    record = build_approval(
        repository=repository,
        issue_node_id=node_id,
        issue_number=claim.issue_number,
        criteria_digest=claim.criteria_digest,
        grooming_revision=claim.freeform_fingerprint,
    )
    attempt = _env_int("RUN_ATTEMPT")
    owner, repo = _repo_parts()
    name = contract.approval_artifact_name(owner, repo, claim.issue_number, attempt)
    dest_dir = Path(_env("RUNNER_TEMP")) / "groomed-issue"
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / contract.APPROVAL_MEMBER).write_text(_dump(record) + "\n", encoding="utf-8")
    _outputs({"artifact_name": name})


def cmd_fence() -> None:
    token = _env("GITHUB_TOKEN")
    if _env("REPO") != HOME_REPOSITORY:
        raise GateInputError("REPO")
    pr_number = _env_int("PR_NUMBER")
    head_sha = _env("HEAD_SHA")
    event = _env("CALLER_EVENT")
    run_id = _env_int("RUN_ID")
    attempt = _env_int("RUN_ATTEMPT")
    if not _HEX40.fullmatch(head_sha):
        _outputs({"proceed": "false", "write_pending": "false"})
        return
    try:
        pull = _object("pull", f"{API}/repos/{HOME_REPOSITORY}/pulls/{pr_number}", token)
    except GateHttpError:
        _outputs({"proceed": "true", "write_pending": "false"})
        return
    if pull is None or _pull_page(pull) != head_sha:
        _outputs({"proceed": "false", "write_pending": "false"})
        return
    try:
        _chosen, complete = _newest(token, "evaluation", pr_number, run_id, attempt)
    except GateHttpError:
        _outputs({"proceed": "true", "write_pending": "false"})
        return
    newest = None
    if complete and _chosen is not None:
        newest = (_chosen.run_id, _chosen.attempt)
    if not complete:
        newest = (run_id, attempt)
    decision = pending_write(
        caller_event=event,
        live_head=head_sha,
        triggering_head=head_sha,
        evaluated_generation=(run_id, attempt),
        newest_generation=newest,
    )
    _outputs({"proceed": "true", "write_pending": "true" if decision == WRITE_PENDING else "false"})


def cmd_pending() -> None:
    token = _env("GITHUB_TOKEN")
    if _env("REPO") != HOME_REPOSITORY:
        raise GateInputError("REPO")
    pr_number = _env_int("PR_NUMBER")
    head_sha = _env("HEAD_SHA")
    pull = _object("pull", f"{API}/repos/{HOME_REPOSITORY}/pulls/{pr_number}", token)
    if pull is None or _pull_page(pull) != head_sha:
        return
    _call(
        "status",
        f"{API}/repos/{HOME_REPOSITORY}/statuses/{head_sha}",
        token,
        {
            "state": "pending",
            "context": contract.STATUS_GROOMED_ISSUE,
            "description": PENDING_DESCRIPTION,
        },
        "POST",
    )


def cmd_lookup() -> None:
    token = _env("GITHUB_TOKEN")
    board = os.environ.get("BOARD_READ_TOKEN", "").strip()
    if _env("REPO") != HOME_REPOSITORY:
        raise GateInputError("REPO")
    pr_number = _env_int("PR_NUMBER")
    head_sha = _env("HEAD_SHA")
    run_id = _env_int("RUN_ID")
    attempt = _env_int("RUN_ATTEMPT")
    if not _HEX40.fullmatch(head_sha):
        raise GateInputError("HEAD_SHA")
    try:
        record = _evaluate_pull(
            token,
            board,
            pr_number=pr_number,
            head_sha=head_sha,
            run_id=run_id,
            run_attempt=attempt,
        )
    except (GateHttpError, GateInputError, contract.ContractError):
        record = build_evaluation(
            "pr_lookup_failed",
            **_record_fields(pr_number=pr_number, head_sha=head_sha, run_id=run_id, run_attempt=attempt),
        )
    _outputs({"evaluation": _dump(record), "reason": str(record["reason"])})


def cmd_upload() -> None:
    token = _env("GITHUB_TOKEN")
    if _env("REPO") != HOME_REPOSITORY:
        raise GateInputError("REPO")
    pr_number = _env_int("PR_NUMBER")
    run_id = _env_int("RUN_ID")
    attempt = _env_int("RUN_ATTEMPT")
    head_sha = _env("HEAD_SHA")
    if not _HEX40.fullmatch(head_sha):
        raise GateInputError("HEAD_SHA")
    text = os.environ.get("EVALUATION", "")
    base = _record_fields(pr_number=pr_number, head_sha=head_sha, run_id=run_id, run_attempt=attempt)
    if text.strip():
        try:
            record = staged_upload(text, base)
        except (GateInputError, contract.ContractError, json.JSONDecodeError):
            record = _fallback_record(base)
    else:
        try:
            record = _fallback_record(_identity_fields(token, pr_number, head_sha, run_id, attempt))
        except (GateHttpError, GateInputError, contract.ContractError):
            record = _fallback_record(base)
    path = Path(os.environ.get("GITHUB_WORKSPACE", ".")) / contract.EVALUATION_MEMBER
    path.write_text(_dump(record) + "\n", encoding="utf-8")
    _outputs({"artifact_name": contract.evaluation_artifact_name(pr_number, attempt)})


def _status_write(token: str, head_sha: str, decision: str, reason: str | None) -> None:
    if decision == WRITE_NOTHING or reason is None:
        return
    state = "success" if decision == WRITE_SUCCESS else "failure"
    _call(
        "status",
        f"{API}/repos/{HOME_REPOSITORY}/statuses/{head_sha}",
        token,
        {"state": state, "context": contract.STATUS_GROOMED_ISSUE, "description": status_text(reason)},
        "POST",
    )


@dataclass(frozen=True)
class PublishView:
    """A board-free reread: the issue body and the newest trusted approval."""

    head_sha: str
    closing_reference: str | None
    issue_state: str | None
    criteria_digest: str | None
    marker_revision: str | None
    approval_key: tuple[object, ...] | None


def _approval_key_from_record(record: Mapping[str, object]) -> tuple[object, ...] | None:
    try:
        contract.validate_approval(record)
    except contract.ContractError:
        return None
    return (
        record.get("repository"),
        record.get("issue_node_id"),
        record.get("criteria_digest"),
        record.get("grooming_revision"),
    )


def _publish_view(token: str, pr_number: int, run_id: int, attempt: int) -> PublishView | None:
    """Live closing reference, issue state, digest, marker and approval. No board token."""
    pull = _object("pull", f"{API}/repos/{HOME_REPOSITORY}/pulls/{pr_number}", token)
    if pull is None:
        return None
    nodes = _closing_nodes(token, pr_number)
    refs, _node_ids = _issue_refs(nodes)
    closing: str | None = None
    state: str | None = None
    digest: str | None = None
    marker: str | None = None
    approval_key: tuple[object, ...] | None = None
    if len(refs) == 1 and refs[0].readable and refs[0].repository and refs[0].number is not None:
        closing = f"{refs[0].repository}#{refs[0].number}"
        state = refs[0].state
        issue = _object("issue", f"{API}/repos/{refs[0].repository}/issues/{refs[0].number}", token)
        if issue is not None:
            body = issue.get("body") if isinstance(issue.get("body"), str) else ""
            parsed = contract.parse_body(body)
            if isinstance(issue.get("state"), str):
                state = issue["state"].lower()
            digest = contract.criteria_digest(parsed.criteria)
            marker = contract.marker_revision(parsed)
        chosen, complete = _newest(token, "approval", refs[0].number, run_id, attempt)
        if complete and chosen is not None:
            record = _download_record(token, chosen.artifact_id, contract.APPROVAL_MEMBER)
            if record is not None:
                approval_key = _approval_key_from_record(record)
    return PublishView(_pull_page(pull), closing, state, digest, marker, approval_key)


def _decide_publish(
    artifact_id: str,
    stored: Mapping[str, object],
    view: PublishView,
    newest: tuple[int, int] | None,
) -> tuple[str, str | None]:
    """Guard success with a board-free reread. A stored failure is republished as stored."""
    evaluated = snapshot_from_record(stored)
    if stored.get("result") == "success" and stored.get("reason") == "ok":
        live = LiveSnapshot(
            head_sha=view.head_sha,
            newest_generation=newest,
            closing_reference=view.closing_reference,
            issue_state=view.issue_state,
            criteria_digest=view.criteria_digest,
            approval_key=view.approval_key,
        )
        decision, reason = publish_decision(artifact_id, evaluated, live)
        if decision != WRITE_NOTHING and stored.get("grooming_revision") != view.marker_revision:
            return WRITE_FAILURE, "inputs_changed"
        return decision, reason
    # Failure records store a null digest by ReasonRule. Comparing that with
    # the live body would always report inputs_changed.
    live = LiveSnapshot(
        head_sha=view.head_sha,
        newest_generation=newest,
        closing_reference=evaluated.closing_reference,
        issue_state=evaluated.issue_state,
        criteria_digest=evaluated.criteria_digest,
        approval_key=evaluated.approval_key,
    )
    return publish_decision(artifact_id, evaluated, live)


def cmd_publish() -> None:
    token = _env("GITHUB_TOKEN")
    if _env("REPO") != HOME_REPOSITORY:
        raise GateInputError("REPO")
    pr_number = _env_int("PR_NUMBER")
    head_sha = _env("HEAD_SHA")
    run_id = _env_int("RUN_ID")
    attempt = _env_int("RUN_ATTEMPT")
    artifact_id = os.environ.get("ARTIFACT_ID", "")
    if not _HEX40.fullmatch(head_sha):
        raise GateInputError("HEAD_SHA")
    text = os.environ.get("EVALUATION", "")
    base = _record_fields(pr_number=pr_number, head_sha=head_sha, run_id=run_id, run_attempt=attempt)
    if text.strip():
        try:
            stored = staged_upload(text, base)
        except (GateInputError, contract.ContractError, json.JSONDecodeError):
            stored = _fallback_record(base)
    else:
        try:
            stored = _fallback_record(_identity_fields(token, pr_number, head_sha, run_id, attempt))
        except (GateHttpError, GateInputError, contract.ContractError):
            stored = _fallback_record(base)
    if stored.get("head_sha") != head_sha or stored.get("run_id") != run_id or stored.get("run_attempt") != attempt:
        stored = _fallback_record(base)
    try:
        view = _publish_view(token, pr_number, run_id, attempt)
        _chosen, complete = _newest(token, "evaluation", pr_number, run_id, attempt)
    except (GateHttpError, GateInputError, contract.ContractError):
        _status_write(token, head_sha, WRITE_FAILURE, "pr_lookup_failed")
        return
    if view is None or view.head_sha != head_sha:
        return
    newest = (_chosen.run_id, _chosen.attempt) if complete and _chosen is not None else None
    if not complete:
        newest = (run_id, attempt)
    try:
        decision, reason = _decide_publish(artifact_id, stored, view, newest)
    except (GateInputError, contract.ContractError):
        decision, reason = WRITE_FAILURE, "pr_lookup_failed"
    _status_write(token, head_sha, decision, reason)

def _output_map(path: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        found[key] = value
    return found


def _assert_command_exchange(failures: list[str]) -> None:
    """Lookup holds the board token. Publish does not, and still writes the stored reason."""
    global _exchange, APPROVER_ALLOWLIST
    saved_allow = APPROVER_ALLOWLIST
    saved_env = {
        name: os.environ.get(name)
        for name in (
            "GITHUB_TOKEN",
            "REPO",
            "PR_NUMBER",
            "HEAD_SHA",
            "RUN_ID",
            "RUN_ATTEMPT",
            "BOARD_READ_TOKEN",
            "GITHUB_OUTPUT",
            "GITHUB_WORKSPACE",
            "EVALUATION",
            "ARTIFACT_ID",
            "REASON",
        )
    }
    workspace = Path(tempfile.mkdtemp(prefix="groomed-commands-"))
    output = workspace / "output.txt"
    freeform = "Ship the gate."
    marker = contract.fingerprint(freeform)
    body = (
        f"{freeform}\n\n## HTE brief\n\n<!-- hte-brief v1 freeform:{marker} -->\n\n"
        "**Goal:** g\n\n**Acceptance criteria:**\n\n- one criterion\n"
    )
    parsed = contract.parse_body(body)
    digest = contract.criteria_digest(parsed.criteria)
    if digest is None or contract.marker_revision(parsed) != marker:
        failures.append("command fixture")
        return
    approval = build_approval(
        repository=HOME_REPOSITORY,
        issue_node_id="I_node",
        issue_number=902,
        criteria_digest=digest,
        grooming_revision=marker,
    )
    archive = BytesIO()
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr(contract.APPROVAL_MEMBER, json.dumps(approval).encode())
    zip_bytes = archive.getvalue()
    sha = "a" * 40
    main_sha = "b" * 40
    artifact_name = contract.approval_artifact_name("kazetsukaimiko", "freedriver-web", 902, 1)
    scene: dict[str, object] = {
        "head": sha,
        "body": body,
        "nodes": [
            {
                "number": 902,
                "state": "OPEN",
                "id": "I_node",
                "repository": {"nameWithOwner": HOME_REPOSITORY},
            }
        ],
        "phase": "lookup",
        "board_queries": 0,
        "statuses": [],
    }

    def exchange(operation: str, url: str, token: str, payload: object, method: object) -> tuple[int, dict[str, str], bytes]:
        del operation, token
        if url.endswith("/zip/approval"):
            return 200, {}, zip_bytes
        if "/statuses/" in url and method == "POST" and isinstance(payload, dict):
            posted = scene["statuses"]
            if isinstance(posted, list):
                posted.append(payload)
            return 201, {}, b"{}"
        if "/graphql" in url and isinstance(payload, dict):
            query = payload.get("query")
            query_text = query if isinstance(query, str) else ""
            if "projectItems" in query_text:
                count = scene["board_queries"]
                scene["board_queries"] = count + 1 if isinstance(count, int) else 1
                data = {
                    "repository": {
                        "issue": {
                            "projectItems": {
                                "pageInfo": {"hasNextPage": False},
                                "nodes": [
                                    {
                                        "project": {"number": BOARD_PROJECT, "owner": {"login": BOARD_OWNER}},
                                        "fieldValues": {"nodes": [{"name": "Todo", "field": {"name": "Status"}}]},
                                    }
                                ],
                            }
                        }
                    }
                }
                return 200, {}, json.dumps({"data": data}).encode()
            data = {
                "repository": {
                    "pullRequest": {
                        "closingIssuesReferences": {
                            "pageInfo": {"hasNextPage": False},
                            "nodes": scene["nodes"],
                        }
                    }
                }
            }
            return 200, {}, json.dumps({"data": data}).encode()
        if "/pulls/" in url:
            return 200, {}, json.dumps(
                {"number": 12, "user": {"login": "author"}, "head": {"sha": scene["head"]}}
            ).encode()
        if "/issues/" in url:
            return 200, {}, json.dumps(
                {"number": 902, "state": "open", "node_id": "I_node", "body": scene["body"]}
            ).encode()
        if "/actions/artifacts?" in url:
            return 200, {}, json.dumps(
                {
                    "artifacts": [
                        {
                            "id": 7,
                            "name": artifact_name,
                            "expired": False,
                            "created_at": "2026-12-03T00:01:00Z",
                            "workflow_run": {"id": 40},
                        }
                    ]
                }
            ).encode()
        if url.endswith("/artifacts/7"):
            return 200, {}, json.dumps({"archive_download_url": "https://example.test/zip/approval"}).encode()
        if "/jobs" in url:
            return 200, {}, json.dumps(
                {
                    "jobs": [
                        {
                            "name": APPROVAL_UPLOAD_JOB,
                            "conclusion": "success",
                            "started_at": "2026-12-03T00:00:00Z",
                            "completed_at": "2026-12-03T00:02:00Z",
                        }
                    ]
                }
            ).encode()
        if "/attempts/" in url:
            return 200, {}, json.dumps(
                {
                    "head_branch": "main",
                    "head_sha": main_sha,
                    "path": ".github/workflows/grooming-approval.yml",
                    "event": "workflow_dispatch",
                    "conclusion": "success",
                    "actor": {"login": "approver"},
                    "triggering_actor": {"login": "approver"},
                }
            ).encode()
        if "/compare/" in url:
            return 200, {}, json.dumps({"status": "identical"}).encode()
        return 500, {}, b"unexpected"

    def scenario(label: str, allowlist: tuple[str, ...], lookup_reason: str, publish: tuple[str, str] | None, mutate) -> None:
        global APPROVER_ALLOWLIST
        APPROVER_ALLOWLIST = allowlist
        scene["head"] = sha
        scene["body"] = body
        scene["nodes"] = [
            {
                "number": 902,
                "state": "OPEN",
                "id": "I_node",
                "repository": {"nameWithOwner": HOME_REPOSITORY},
            }
        ]
        scene["phase"] = "lookup"
        posted = scene["statuses"]
        if isinstance(posted, list):
            posted.clear()
        os.environ["BOARD_READ_TOKEN"] = "board-token"
        os.environ.pop("EVALUATION", None)
        os.environ.pop("ARTIFACT_ID", None)
        output.write_text("", encoding="utf-8")
        try:
            cmd_lookup()
        except (GateHttpError, GateInputError, contract.ContractError) as exc:
            failures.append(f"{label} lookup {exc}")
            return
        recorded = _output_map(output)
        if recorded.get("reason") != lookup_reason:
            failures.append(f"{label} lookup {recorded.get('reason')}")
            return
        os.environ["EVALUATION"] = recorded.get("evaluation", "")
        os.environ.pop("BOARD_READ_TOKEN", None)
        output.write_text("", encoding="utf-8")
        try:
            cmd_upload()
        except (GateHttpError, GateInputError, contract.ContractError) as exc:
            failures.append(f"{label} upload {exc}")
            return
        uploaded = json.loads((workspace / contract.EVALUATION_MEMBER).read_text(encoding="utf-8"))
        if uploaded.get("reason") != lookup_reason:
            failures.append(f"{label} upload {uploaded.get('reason')}")
            return
        mutate()
        os.environ["ARTIFACT_ID"] = "15"
        scene["phase"] = "publish"
        boards = scene["board_queries"]
        try:
            cmd_publish()
        except (GateHttpError, GateInputError, contract.ContractError) as exc:
            failures.append(f"{label} publish {exc}")
            return
        if scene["board_queries"] != boards:
            failures.append(f"{label} publish read the board")
        statuses = scene["statuses"]
        if not isinstance(statuses, list):
            failures.append(f"{label} statuses")
            return
        if publish is None:
            if statuses:
                failures.append(f"{label} wrote {statuses}")
            return
        state, reason = publish
        if len(statuses) != 1 or statuses[0].get("state") != state or statuses[0].get("description") != status_text(reason):
            failures.append(f"{label} status {statuses}")

    try:
        _exchange = exchange
        os.environ["GITHUB_TOKEN"] = "token"
        os.environ["REPO"] = HOME_REPOSITORY
        os.environ["PR_NUMBER"] = "12"
        os.environ["HEAD_SHA"] = sha
        os.environ["RUN_ID"] = "10"
        os.environ["RUN_ATTEMPT"] = "1"
        os.environ["GITHUB_OUTPUT"] = str(output)
        os.environ["GITHUB_WORKSPACE"] = str(workspace)
        scenario("approved", ("approver",), "ok", ("success", "ok"), lambda: None)
        scenario("empty allowlist", (), "missing_approval", ("failure", "missing_approval"), lambda: None)

        def change_criteria() -> None:
            scene["body"] = body.replace("one criterion", "two criteria")

        scenario("criteria", ("approver",), "ok", ("failure", "inputs_changed"), change_criteria)

        def drop_reference() -> None:
            scene["nodes"] = []

        scenario("reference", ("approver",), "ok", ("failure", "inputs_changed"), drop_reference)

        def move_head() -> None:
            scene["head"] = "c" * 40

        scenario("moved head", ("approver",), "ok", None, move_head)

        closing = [
            {
                "number": 902,
                "state": "OPEN",
                "id": "I_node",
                "repository": {"nameWithOwner": HOME_REPOSITORY},
            }
        ]
        for reason, rule in contract.REASON_RULES.items():
            if rule.result != "failure":
                continue
            fields = _eval_fields()
            if rule.eligibility == "ineligible":
                fields["eligibility"] = "Done"
            record = build_evaluation(reason, **fields)
            scene["head"] = sha
            scene["body"] = body
            scene["nodes"] = list(closing)
            scene["phase"] = "publish"
            posted = scene["statuses"]
            if isinstance(posted, list):
                posted.clear()
            os.environ.pop("BOARD_READ_TOKEN", None)
            os.environ["EVALUATION"] = json.dumps(record)
            os.environ["ARTIFACT_ID"] = "15"
            boards = scene["board_queries"]
            try:
                cmd_publish()
            except (GateHttpError, GateInputError, contract.ContractError) as exc:
                failures.append(f"{reason} republish {exc}")
                continue
            if scene["board_queries"] != boards:
                failures.append(f"{reason} publish read the board")
            statuses = scene["statuses"]
            if (
                not isinstance(statuses, list)
                or len(statuses) != 1
                or statuses[0].get("state") != "failure"
                or statuses[0].get("description") != status_text(reason)
            ):
                failures.append(f"{reason} republish {statuses}")
    finally:
        _exchange = None
        APPROVER_ALLOWLIST = saved_allow
        for name, value in saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def self_test() -> None:
    """Check the pure gate and the workflow files. Exit non-zero on a difference."""
    failures: list[str] = []
    try:
        _assert_workflows(failures)
    except GateInputError as exc:
        failures.append(str(exc))
    if APPROVER_ALLOWLIST != ("kazetsukaimiko", "lonewatt-product"):
        failures.append("allowlist drifted from #896")
    claim = parse_dispatch("902", "d" * 64, "e" * 16)
    if claim.issue_number != 902:
        failures.append("dispatch parse")
    for bad in (
        ("0", "d" * 64, "e" * 16),
        ("01", "d" * 64, "e" * 16),
        ("902", "D" * 64, "e" * 16),
        ("902", "d" * 63, "e" * 16),
        ("902", "d" * 64, "E" * 16),
        ("902", "d" * 64, "e" * 15),
    ):
        try:
            parse_dispatch(*bad)
            failures.append(f"accepted dispatch {bad[0]}")
        except GateInputError:
            pass
    freeform = "Ship the gate."
    marker = contract.fingerprint(freeform)
    parsed = _sample_body(freeform, marker, "one criterion")
    digest = contract.criteria_digest(parsed.criteria)
    good = DispatchClaim(902, digest or "", marker)
    if record_refusal(actor="approver", allowlist=("approver",), closing_pr_opener=None, claim=good, parsed=parsed):
        failures.append("fresh approval refused")
    if record_refusal(actor="other", allowlist=(), closing_pr_opener=None, claim=good, parsed=parsed) != "disallowed_actor":
        failures.append("empty allowlist")
    if (
        record_refusal(
            actor="approver",
            allowlist=("approver",),
            closing_pr_opener="approver",
            claim=DispatchClaim(902, "f" * 64, marker),
            parsed=parsed,
        )
        != "implementation_opener"
    ):
        failures.append("opener check order")
    if record_refusal(actor="approver", allowlist=("approver",), closing_pr_opener=None, claim=DispatchClaim(902, "f" * 64, marker), parsed=parsed) != "digest_mismatch":
        failures.append("digest mismatch")
    if record_refusal(actor="approver", allowlist=("approver",), closing_pr_opener=None, claim=DispatchClaim(902, digest or "", "a" * 16), parsed=parsed) != "fingerprint_mismatch":
        failures.append("fingerprint mismatch")
    stale = _sample_body(freeform, "a" * 16, "one criterion")
    if record_refusal(actor="approver", allowlist=("approver",), closing_pr_opener=None, claim=DispatchClaim(902, contract.criteria_digest(stale.criteria) or "", contract.fingerprint(freeform)), parsed=stale) != "stale_brief":
        failures.append("stale marker")
    cases: list[tuple[dict[str, object], str]] = [
        ({"pr_lookup_failed": True}, "pr_lookup_failed"),
        ({"refs": ()}, "no_reference"),
        ({"refs": (IssueRef(HOME_REPOSITORY, 1, True, "open"), IssueRef(HOME_REPOSITORY, 2, True, "open"))}, "multiple_references"),
        ({"refs": (IssueRef("kazetsukaimiko/hte-tasks", 3, True, "open"),)}, "cross_repository"),
        ({"refs": (IssueRef("other/public", 4, True, "open"),)}, "cross_repository"),
        ({"refs": (IssueRef("kazetsukaimiko/hte-tasks", 3, False, None),)}, "cross_repository"),
        ({"refs": (IssueRef(None, None, False, None),)}, "unreadable_issue"),
        ({"refs": (IssueRef(HOME_REPOSITORY, 5, True, "closed"),)}, "closed_issue"),
        ({"board_lookup_failed": True}, "board_lookup_failed"),
        ({"token_present": False}, "missing_token"),
        ({"on_board": False}, "off_board"),
        ({"status": "Grooming"}, "ineligible_status"),
        ({"status": "Waiting"}, "ineligible_status"),
        ({"status": "Running epics"}, "ineligible_status"),
        ({"status": "Done"}, "ineligible_status"),
        ({"status": "Other"}, "ineligible_status"),
        ({"brief_present": False, "marker_revision": None, "criteria_digest": None}, "missing_brief"),
        ({"stale": True}, "stale_brief"),
        ({"marker_revision": None}, "stale_brief"),
        ({"criteria_digest": None}, "empty_criteria"),
        ({"approval": None}, "missing_approval"),
        ({"allowlist_empty": True}, "missing_approval"),
        ({"allowlist_empty": True, "status": "Done"}, "ineligible_status"),
        ({"approval": "lookup_failed"}, "approval_lookup_failed"),
        ({"approval": "mismatch"}, "approval_mismatch"),
        ({"pr_opener": "approver"}, "self_approval"),
        ({"pr_opener": "approver-rerun"}, "self_approval"),
        ({"status": "In progress"}, "ok"),
        ({"status": "In review"}, "ok"),
        ({"pr_opener": "dependabot[bot]"}, "ok"),
    ]
    for overrides, expected in cases:
        got = evaluate_reason(_passing_facts(**overrides))
        if got != expected:
            failures.append(f"reason {expected} got {got}")
    if evaluate_reason(_passing_facts()) != "ok":
        failures.append("todo success")
    if not is_self_approval("approver", ApprovalIdentity("approver", "other")):
        failures.append("original actor order")
    if not is_self_approval("other", ApprovalIdentity("approver", "other")):
        failures.append("rerun actor order")
    allow = ("approver",)
    if not provenance_trusted(_provenance(), kind="approval", allowlist=allow):
        failures.append("trusted approval")
    rejects = (
        {"repository": "other/repo"},
        {"ref": "refs/heads/topic", "on_main_history": False},
        {"on_main_history": False},
        {"conclusion": "failure"},
        {"workflow_path": ".github/workflows/groomed-issue.yml", "event": "workflow_run"},
        {"event": "schedule"},
        {"expired": True},
        {"ambiguous": True},
        {"artifact_run_id": 41},
        {"artifact_name": "other"},
        {"upload_job_name": "upload"},
        {"upload_job_conclusion": "failure"},
        {"original_actor": "stranger"},
        {"triggering_actor": "stranger"},
        {"created_at": "2026-12-03T00:03:00Z"},
        {"attempt": 3},
    )
    for item in rejects:
        if provenance_trusted(_provenance(**item), kind="approval", allowlist=allow):
            failures.append(f"trusted bad approval {item}")
    if provenance_trusted(_provenance(), kind="approval", allowlist=()):
        failures.append("empty allowlist trusted an approval")
    evaluation = _provenance(
        workflow_path=".github/workflows/groomed-issue.yml",
        event="workflow_run",
        original_actor="kazetsukaiyuni",
        triggering_actor="kazetsukaiyuni",
        upload_job_name=EVALUATION_UPLOAD_JOB,
        artifact_name=contract.evaluation_artifact_name(12, 2),
        subject_number=12,
        run_id=50,
        artifact_run_id=50,
    )
    if not provenance_trusted(evaluation, kind="evaluation", allowlist=allow):
        failures.append("trusted evaluation")
    failed_lookup = _provenance(
        workflow_path=".github/workflows/groomed-issue.yml",
        event="workflow_run",
        conclusion="failure",
        original_actor="kazetsukaiyuni",
        triggering_actor="kazetsukaiyuni",
        upload_job_name=EVALUATION_UPLOAD_JOB,
        upload_job_conclusion="success",
        artifact_name=contract.evaluation_artifact_name(12, 2),
        subject_number=12,
        run_id=60,
        artifact_run_id=60,
        attempt=2,
    )
    if not provenance_trusted(failed_lookup, kind="evaluation", allowlist=allow):
        failures.append("failed lookup evaluation untrusted")
    if provenance_trusted(
        _provenance(
            workflow_path=".github/workflows/groomed-issue.yml",
            event="workflow_run",
            original_actor="kazetsukaiyuni",
            triggering_actor="kazetsukaiyuni",
            upload_job_name=EVALUATION_UPLOAD_JOB,
            upload_job_conclusion="failure",
            artifact_name=contract.evaluation_artifact_name(12, 1),
            subject_number=12,
            run_id=61,
            artifact_run_id=61,
            attempt=1,
        ),
        kind="evaluation",
        allowlist=allow,
    ):
        failures.append("failed upload evaluation trusted")
    off_ref = _provenance(
        workflow_path=".github/workflows/groomed-issue-scan.yml",
        event="schedule",
        ref="refs/heads/topic",
        on_main_history=False,
        original_actor="kazetsukaiyuni",
        triggering_actor="kazetsukaiyuni",
        upload_job_name=EVALUATION_UPLOAD_JOB,
        artifact_name=contract.evaluation_artifact_name(12, 2),
        subject_number=12,
    )
    if provenance_trusted(off_ref, kind="evaluation", allowlist=allow):
        failures.append("off-main evaluation")
    high_untrusted = _provenance(run_id=90, artifact_run_id=90, conclusion="failure")
    low_trusted = _provenance(run_id=30, artifact_run_id=30)
    current = _provenance(run_id=100, artifact_run_id=100, attempt=1, artifact_name=contract.approval_artifact_name("kazetsukaimiko", "freedriver-web", 902, 1))
    chosen = newest_trusted((high_untrusted, current, low_trusted), kind="approval", allowlist=allow, current_run_id=100, current_attempt=1)
    if chosen is None or chosen.run_id != 30:
        failures.append("newest trusted page")
    if pending_write(caller_event="schedule", live_head="a", triggering_head="a", evaluated_generation=(10, 1), newest_generation=None) != WRITE_NOTHING:
        failures.append("schedule pending")
    if pending_write(caller_event="workflow_dispatch", live_head="a", triggering_head="a", evaluated_generation=(10, 1), newest_generation=(9, 1)) != WRITE_PENDING:
        failures.append("manual pending")
    if pending_write(caller_event="workflow_run", live_head="a", triggering_head="b", evaluated_generation=(10, 1), newest_generation=None) != WRITE_NOTHING:
        failures.append("stale head pending")
    if pending_write(caller_event="workflow_run", live_head="a", triggering_head="a", evaluated_generation=(8, 1), newest_generation=(9, 2)) != WRITE_NOTHING:
        failures.append("older rerun pending")
    if publication_write(_snapshot(), _live()) != (WRITE_SUCCESS, "ok"):
        failures.append("publish success")
    if publication_write(_snapshot(), _live(head_sha="b" * 40)) != (WRITE_NOTHING, None):
        failures.append("changed head")
    if publication_write(_snapshot(generation=(8, 1)), _live(newest_generation=(9, 1)))[0] != WRITE_NOTHING:
        failures.append("newer generation")
    mismatch = publication_write(_snapshot(), _live(issue_state="closed"))
    if mismatch != (WRITE_FAILURE, "inputs_changed"):
        failures.append(f"same-head mismatch {mismatch}")
    failed = publication_write(_snapshot(result="failure", reason="no_reference"), _live())
    if failed != (WRITE_FAILURE, "no_reference"):
        failures.append("publish failure")
    lookup_failure = publication_write(
        _snapshot(result="failure", reason="board_lookup_failed", generation=(60, 2), board_read=False),
        _live(newest_generation=(50, 2)),
    )
    if lookup_failure != (WRITE_FAILURE, "board_lookup_failed"):
        failures.append("failed lookup publish")
    if pending_write(
        caller_event="workflow_run",
        live_head="a",
        triggering_head="a",
        evaluated_generation=(50, 2),
        newest_generation=(60, 2),
    ) != WRITE_NOTHING:
        failures.append("older rerun after failed lookup")
    unread = publication_write(_snapshot(board_read=False), _live())
    if unread != (WRITE_FAILURE, "board_lookup_failed"):
        failures.append("success without board read")
    marker_text = "SYNTHETIC-MARKER-902"
    error = http_failure("board", 500, marker_text)
    if marker_text in str(error) or error.status != 500 or error.operation != "board":
        failures.append("http body leaked")
    for reason in contract.REASON_RULES:
        text = status_text(reason)
        if marker_text in text or len(text) > 140:
            failures.append(f"description {reason}")
    full = _eval_fields()
    for reason, rule in contract.REASON_RULES.items():
        fields = dict(full)
        if rule.eligibility == "ineligible":
            fields["eligibility"] = "Done"
        try:
            record = build_evaluation(reason, **fields)
        except contract.ContractError:
            failures.append(f"build {reason}")
            continue
        if record["reason"] != reason or record["result"] != rule.result:
            failures.append(f"build fields {reason}")
    approval_record = build_approval(
        repository=HOME_REPOSITORY,
        issue_node_id="I_node",
        issue_number=902,
        criteria_digest="d" * 64,
        grooming_revision="e" * 16,
    )
    if approval_record["version"] != contract.APPROVAL_VERSION:
        failures.append("approval builder")
    try:
        build_evaluation("inputs_changed", **{**full, "issue_number": None})
        failures.append("partial identity")
    except GateInputError:
        pass
    blank = staged_upload("", _eval_fields())
    if blank["reason"] != "board_lookup_failed" or blank["result"] != "failure":
        failures.append("empty evaluation upload")
    empty_artifact = publish_decision("", _snapshot(), _live())
    if empty_artifact != (WRITE_FAILURE, "board_lookup_failed"):
        failures.append("empty artifact success")
    if publish_decision("15", _snapshot(), _live()) != (WRITE_SUCCESS, "ok"):
        failures.append("artifact receipt")
    if len(PENDING_DESCRIPTION) > 140 or "SYNTHETIC-MARKER-902" in PENDING_DESCRIPTION:
        failures.append("pending description")
    sha = "a" * 40
    open_pull = {
        "number": 12,
        "state": "open",
        "head": {"sha": sha, "repo": {"full_name": HOME_REPOSITORY}},
        "base": {"repo": {"full_name": HOME_REPOSITORY}},
    }
    closed_pull = {"number": 13, "state": "closed", "head": {"sha": sha, "repo": {"full_name": HOME_REPOSITORY}}, "base": {"repo": {"full_name": HOME_REPOSITORY}}}

    def _pages(operation: str, url: str, token: str, payload: object, method: object) -> tuple[int, dict[str, str], bytes]:
        del operation, token, payload, method
        if "page=2" in url:
            return 200, {}, json.dumps([open_pull]).encode()
        link = f'<https://example.test/pulls?page=2>; rel="next"'
        return 200, {"Link": link}, json.dumps([closed_pull]).encode()

    global _exchange
    _exchange = _pages
    try:
        import io
        from contextlib import redirect_stderr

        pulled, complete = rest_pages("pulls", "https://example.test/pulls?page=1", "token", None)
        if not complete or select_bound_pr(pulled, repository=HOME_REPOSITORY, head_sha=sha) != 12:
            failures.append("paged identity")
        marker = "SYNTHETIC-MARKER-902"
        log = io.StringIO()

        def _fail(operation: str, url: str, token: str, payload: object, method: object) -> tuple[int, dict[str, str], bytes]:
            del operation, url, token, payload, method
            return 500, {}, marker.encode()

        _exchange = _fail
        with redirect_stderr(log):
            try:
                _call("board", "https://example.test/board", "token")
                failures.append("http status ignored")
            except GateHttpError as exc:
                if marker in str(exc) or exc.status != 500 or exc.operation != "board":
                    failures.append("http body leaked")
        if marker in log.getvalue() or "HTTP 500" not in log.getvalue():
            failures.append("http log leaked")
    finally:
        _exchange = None
    archive = BytesIO()
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr(contract.EVALUATION_MEMBER, json.dumps(blank).encode())
    try:
        loaded = read_record_archive(archive.getvalue(), contract.EVALUATION_MEMBER)
    except (GateInputError, shadow.ShadowStop):
        failures.append("artifact archive")
    else:
        if loaded.get("reason") != "board_lookup_failed":
            failures.append("artifact archive")
    _assert_command_exchange(failures)
    if failures:
        for item in failures:
            print(item, file=sys.stderr)
        raise SystemExit(1)
    print(f"groomed_issue_gate self-test: ok ({len(contract.REASON_RULES)} reasons)")


def main(argv: Sequence[str]) -> None:
    commands = {
        "resolve": cmd_resolve,
        "record-approval": cmd_record_approval,
        "fence": cmd_fence,
        "pending": cmd_pending,
        "lookup": cmd_lookup,
        "upload": cmd_upload,
        "publish": cmd_publish,
    }
    if list(argv) == ["--self-test"]:
        self_test()
        return
    if len(argv) == 1 and argv[0] in commands:
        try:
            commands[argv[0]]()
        except GateHttpError as exc:
            print(f"{exc.operation} HTTP {exc.status}", file=sys.stderr)
            raise SystemExit(1) from None
        except (GateInputError, contract.ContractError):
            print(argv[0], file=sys.stderr)
            raise SystemExit(1) from None
        return
    print("usage: groomed_issue_gate.py --self-test", file=sys.stderr)
    raise SystemExit(2)


if __name__ == "__main__":
    main(sys.argv[1:])
