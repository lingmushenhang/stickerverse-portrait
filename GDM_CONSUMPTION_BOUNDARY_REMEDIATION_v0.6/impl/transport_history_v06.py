"""Replay of the v0.5 QA transport incident in the v0.6 event model.

PURPOSE: demonstrate that the v0.6 ledger can represent the real history
EXACTLY, including its defects, without rewriting a single v0.5 record and
without inventing the reauthorization that never existed.

Every value below is taken from the Codex v0.6 architecture handoff section
"Measured facts, kept separate". Facts the handoff records as absent are
recorded here as the explicit string UNKNOWN. That is the whole point: the
ledger is supposed to make the missing authority link measurable, not
presentable.

MEASURED HISTORY
    decision            2026-08-20T06:21:41Z, attempt limit 1, no retry
    attempt 1           Cloud Code, non-interactive auth failure, write 0,
                        distinct attempt timestamp NOT PRESENT -> UNKNOWN
    attempt 2           later Human Terminal push, succeeded,
                        distinct push-event timestamp NOT PRESENT -> UNKNOWN,
                        durable reauthorization NOT PRESENT
    branch              one remote branch created, head 43cbd633...
    observation         2026-08-20T07:22:13Z, read-only

REQUIRED AGGREGATE (Codex Gate 5), reproduced without contradiction:
    TOTAL_REMOTE_PUSH_ATTEMPT_COUNT   = 2
    SUCCESSFUL_REMOTE_PUSH_COUNT      = 1
    FAILED_REMOTE_PUSH_ATTEMPT_COUNT  = 1
    REMOTE_BRANCH_CREATE_COUNT        = 1
    EXTERNAL_WRITE_COUNT              = 1

The branch was created BY the successful push, so it is a dimension of that
one external write and not a second one - the same normalization the write
accounting contract has used since v0.4.

EXPECTED DEFECTS, PRESERVED RATHER THAN REPAIRED
    TRANSPORT_REAUTHORIZATION_MISSING_COUNT >= 1
        attempt 2 followed a recorded failure under a decision whose retry
        policy forbids it, and no later decision exists.
    TRANSPORT_PHASE_EVENT_OMISSION_COUNT >= 1
        the two attempt timestamps are genuinely absent from the evidence.

This module is a historical READING. It is not a new transport record, it
authorizes nothing, and it does not alter the v0.5 package.
"""

from transport_events_v06 import (
    TransportEventLedger, HUMAN_CEO_DECISION, LOCAL_TRANSPORT_PREPARATION,
    PUSH_ATTEMPT, PUSH_FAILURE, PUSH_SUCCESS, REMOTE_BRANCH_CREATION,
    REMOTE_OBSERVATION, UNKNOWN, RETRY_FORBIDDEN,
)

CORRECTION_COMMIT = "9120eb9278ec6a7d2e59e49dfb3834f11ad9cdec"
CORRECTION_PARENT = "f4daa63105303ef852e3fdceb5db0a38ad57319e"
TRANSPORT_COMMIT = "43cbd633681577ea2aa66d4e34a36b721a3cebda"
REMOTE = "https://github.com/lingmushenhang/stickerverse-portrait"
BRANCH = "gdm/consumption-boundary-remediation-v05"
PACKAGE_SHA = "ade0ee13ad00053697401dd4e0f82add7b287ee837af7133b9479ce94c44f33c"


def build_v05_history():
    """Return the ledger for the real v0.5 transport incident."""
    ledger = TransportEventLedger()

    ledger.append(
        HUMAN_CEO_DECISION, "DEC-V05-001", "HUMAN_CEO",
        "2026-08-20T06:21:41Z",
        ACTOR_ROLE="HUMAN_CEO", REMOTE=REMOTE, BRANCH=BRANCH,
        TARGET_COMMIT=CORRECTION_COMMIT, TARGET_PARENT=CORRECTION_PARENT,
        PACKAGE_SHA=PACKAGE_SHA, MANIFEST_SHA=PACKAGE_SHA,
        EXTERNAL_WRITE_SCOPE="QA_TRANSPORT_ONLY", ATTEMPT_LIMIT=1,
        RETRY_POLICY=RETRY_FORBIDDEN, ALLOWED_ACTION="PUSH_BRANCH",
        MERGE="NO", P4="FROZEN", PROVENANCE_CLOSURE="NO",
    )

    ledger.append(
        LOCAL_TRANSPORT_PREPARATION, "PREP-V05-001", "CLOUD_CODE_BUILDER",
        "2026-08-20T06:23:49Z",
        DECISION_ID="DEC-V05-001", CHECKOUT_SHA=TRANSPORT_COMMIT,
        PACKAGE_SHA=PACKAGE_SHA, MANIFEST_SHA=PACKAGE_SHA,
        CLEAN_STATE="CLEAN", REMOTE=REMOTE, BRANCH=BRANCH,
        EXTERNAL_WRITE_RESULT=0,
    )

    # Attempt 1. The measured start/end timestamps are NOT present in the
    # v0.5 evidence package, so they stay UNKNOWN. Fabricating them would be
    # exactly the defect this model exists to prevent.
    ledger.append(
        PUSH_ATTEMPT, "ATT-V05-001", "CLOUD_CODE_BUILDER", UNKNOWN,
        ACTOR_ROLE="BUILDER", DECISION_ID="DEC-V05-001",
        PREPARATION_ID="PREP-V05-001", REMOTE=REMOTE, BRANCH=BRANCH,
        AUTH_MECHANISM_CLASS="HTTPS_NONINTERACTIVE", ENDED_AT=UNKNOWN,
        OUTCOME="FAILED_AUTHENTICATION", REMOTE_WRITE_COUNT=0,
    )
    ledger.append(
        PUSH_FAILURE, "FAIL-V05-001", "CLOUD_CODE_BUILDER", UNKNOWN,
        ATTEMPT_ID="ATT-V05-001", DECISION_ID="DEC-V05-001",
        FAILURE_CLASS="AUTHENTICATION_UNAVAILABLE", REMOTE_WRITE_COUNT=0,
    )

    # Attempt 2. A later Human Terminal push that succeeded. No later
    # HUMAN_CEO_DECISION exists in the evidence, and DEC-V05-001 forbids a
    # retry, so this attempt is recorded against that decision and the
    # ledger reports the missing reauthorization.
    ledger.append(
        PUSH_ATTEMPT, "ATT-V05-002", "HUMAN_TERMINAL", UNKNOWN,
        ACTOR_ROLE="HUMAN_CEO", DECISION_ID="DEC-V05-001",
        PREPARATION_ID="PREP-V05-001", REMOTE=REMOTE, BRANCH=BRANCH,
        AUTH_MECHANISM_CLASS="TERMINAL_INTERACTIVE", ENDED_AT=UNKNOWN,
        OUTCOME="SUCCEEDED", REMOTE_WRITE_COUNT=1,
        REAUTHORIZATION_DECISION_ID=UNKNOWN,
    )
    ledger.append(
        PUSH_SUCCESS, "SUC-V05-001", "HUMAN_TERMINAL", UNKNOWN,
        ATTEMPT_ID="ATT-V05-002", DECISION_ID="DEC-V05-001",
        REMOTE_REF="refs/heads/" + BRANCH,
        RESULT_COMMIT_SHA=TRANSPORT_COMMIT, EXTERNAL_WRITE_COUNT=1,
        SUCCESS_STATUS="OK",
    )
    ledger.append(
        REMOTE_BRANCH_CREATION, "BRN-V05-001", "REMOTE_SYSTEM_GITHUB",
        "2026-08-20T07:22:13Z",
        ATTEMPT_ID="ATT-V05-002", SUCCESS_ID="SUC-V05-001", REMOTE=REMOTE,
        BRANCH=BRANCH, PRIOR_REF=UNKNOWN, RESULT_SHA=TRANSPORT_COMMIT,
        CREATE_OR_UPDATE="CREATE",
    )
    ledger.append(
        REMOTE_OBSERVATION, "OBS-V05-001", "CODEX_INDEPENDENT_QA",
        "2026-08-20T07:22:13Z",
        OBSERVER_ROLE="INDEPENDENT", BRANCH_EVENT_ID="BRN-V05-001",
        REMOTE=REMOTE, BRANCH=BRANCH, OBSERVED_SHA=TRANSPORT_COMMIT,
        READ_ONLY=True, SOURCE="git ls-remote",
    )
    return ledger


def measure():
    """Return the measured reading of the v0.5 transport history."""
    ledger = build_v05_history()
    report = ledger.validate()
    return {
        "accounting": ledger.accounting(),
        "reconciles": ledger.reconciles(),
        "counters": report["counters"],
        "findings": report["findings"],
        "authority_chain_complete": report["authority_chain_complete"],
        "hash_chain_intact": ledger.hash_chain_intact(),
        "ledger_hash": report["ledger_hash"],
    }


if __name__ == "__main__":
    result = measure()
    print("GDM_V05_TRANSPORT_HISTORY_REPLAY")
    for name, value in sorted(result["accounting"].items()):
        print("  %s = %s" % (name, value))
    print("  RECONCILES = %s" % result["reconciles"])
    print("  HASH_CHAIN_INTACT = %s" % result["hash_chain_intact"])
    for name, value in sorted(result["counters"].items()):
        print("  %s = %s" % (name, value))
    print("  AUTHORITY_CHAIN_COMPLETE = %s"
          % result["authority_chain_complete"])
    print("  FINDINGS (preserved, not repaired):")
    for finding in result["findings"]:
        print("    - %s" % finding)
