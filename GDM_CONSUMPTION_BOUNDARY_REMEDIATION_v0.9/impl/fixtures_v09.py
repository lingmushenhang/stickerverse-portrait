"""Shared v0.9 Builder fixtures: an owner writer, an UNRATIFIED policy
context, and a complete valid lifecycle.

Everything here is Builder scaffolding. The owner context is constructed
with ratified=False, so every report it produces carries POLICY_NOT_RATIFIED
and no Builder run can be mistaken for Independent QA acceptance.
"""

import os
import tempfile

import evidence_core_v09 as core
import policy_v09 as POL

FIXTURE_KEY = b"v09-builder-fixture-owner-key-NOT-PRODUCTION-CUSTODY"
FIXTURE_KEY_ID = "GDM_V09_BUILDER_FIXTURE_KEY"
LEDGER_ID = "GDM-V09-BUILDER-LEDGER"
EPOCH = 1

REMOTE = "https://example.invalid/gdm/transport"
BRANCH = "gdm/v09-reference"
COMMIT = "c" * 40
PARENT = "p" * 40
PACKAGE_SHA = "s" * 64
MANIFEST_SHA = "m" * 64


def decision(commit=COMMIT, branch=BRANCH, remote=REMOTE,
             package_sha=PACKAGE_SHA, manifest_sha=MANIFEST_SHA,
             attempt_limit=1, retry=core.RETRY_FORBIDDEN,
             issued="2026-08-20T11:00:00Z", valid_from="2026-08-20T11:00:00Z",
             valid_until="2026-08-21T11:00:00Z", decision_id="DEC-1",
             parent=PARENT, scope="PUSH_BRANCH"):
    return core.build_decision(
        DECISION_ID=decision_id, REMOTE=remote, BRANCH=branch,
        TARGET_COMMIT=commit, TARGET_PARENT=parent, PACKAGE_SHA=package_sha,
        TRANSPORT_MANIFEST_SHA=manifest_sha, ACTION_SCOPE=scope,
        ATTEMPT_LIMIT=attempt_limit, RETRY_POLICY=retry, ISSUED_AT=issued,
        VALID_FROM=valid_from, VALID_UNTIL=valid_until,
        AUTHORITY_RECORD_ID="AUTH-REC-1")


# Explicit trusted clock. Decision 4 of the CEO freeze is
# CLOCK_POLICY = EXPLICIT_REQUIRED, so there is no process-time fallback:
# every context must be handed a fixed canonical UTC value. Chosen well
# after the fixture event timestamps and inside the frozen 300s skew.
FIXTURE_TRUSTED_NOW = "2026-08-20T11:05:00Z"


def new_environment(tmp, ledger_id=LEDGER_ID, epoch=EPOCH, ratified=True,
                    trusted_now=FIXTURE_TRUSTED_NOW):
    """Returns (writer, owner_context, directory, witness_registry).

    `ratified` is retained for call compatibility but is no longer a Builder
    choice: the five adopted decisions are ratified by the CEO freeze, and
    key custody stays NOT_RATIFIED / FAIL_CLOSED regardless of what a caller
    passes. Passing ratified=False is honoured only by withholding the
    explicit clock, which is itself a fail-closed condition.
    """
    signer = core.OwnerSigner(FIXTURE_KEY, FIXTURE_KEY_ID)
    registry = core.OwnerWitnessRegistry()
    context = POL.frozen_owner_context(
        registry, signer.verifier(),
        trusted_now if ratified else None)
    directory = os.path.join(tmp, "artifact")
    writer = core.WitnessedLedgerWriter(ledger_id, epoch, signer, registry,
                                        context, directory,
                                        "2026-08-20T11:00:00Z")
    return writer, context, directory, registry


def _t(offset):
    return "2026-08-20T11:%02d:%02dZ" % (offset // 60, offset % 60)


def full_lifecycle(writer, d, ref=None):
    """Append a complete, fully-bound valid lifecycle."""
    if ref is None:
        ref = "refs/heads/" + d["BRANCH"]
    commit = d["TARGET_COMMIT"]
    writer.append_event(core.DECISION_BOUND, "E0", d, "HUMAN_CEO",
                        "HUMAN_CEO", _t(0), _t(0), "REQ-0",
                        {"DECISION_SNAPSHOT": d})
    writer.append_event(core.LOCAL_TRANSPORT_PREPARATION, "E1", d, "BUILDER",
                        "BUILDER", _t(1), _t(1), "REQ-1",
                        {"CHECKOUT_SHA": commit, "CLEAN_STATE": "CLEAN"})
    writer.append_event(core.PUSH_ATTEMPT, "E2", d, "BUILDER", "BUILDER",
                        _t(2), _t(2), "REQ-2",
                        {"ATTEMPT_ID": "ATT-1", "ATTEMPT_NONCE": "NONCE-1",
                         "ATTEMPT_INDEX": 1, "AUTH_MECHANISM_CLASS": "HTTPS",
                         "ENDED_AT": _t(3)})
    writer.append_event(core.PUSH_SUCCESS, "E3", d, "BUILDER", "BUILDER",
                        _t(3), _t(3), "REQ-3",
                        {"ATTEMPT_ID": "ATT-1", "RESULT_COMMIT_SHA": commit,
                         "REMOTE_REF": ref})
    writer.append_event(core.REMOTE_BRANCH_CREATION, "E4", d, "REMOTE",
                        "REMOTE_SYSTEM", _t(4), _t(4), "REQ-4",
                        {"SUCCESS_ID": "E3", "RESULT_SHA": commit,
                         "REMOTE_REF": ref, "CREATE_OR_UPDATE": "CREATE"})
    writer.append_event(core.REMOTE_OBSERVATION, "E5", d, "QA", "INDEPENDENT",
                        _t(5), _t(5), "REQ-5",
                        {"BRANCH_EVENT_ID": "E4", "OBSERVED_SHA": commit,
                         "REMOTE_REF": ref, "READ_ONLY": True})
    writer.append_event(core.QA_CONSUMPTION, "E6", d, "QA", "INDEPENDENT",
                        _t(6), _t(6), "REQ-6",
                        {"OBSERVATION_ID": "E5", "CONSUMED_COMMIT": commit,
                         "CONSUMED_PACKAGE_SHA": d["PACKAGE_SHA"],
                         "CONSUMED_MANIFEST_SHA": d["TRANSPORT_MANIFEST_SHA"],
                         "AUTHORITY_BINDING_STATUS": "BLOCKED"})
    return writer
