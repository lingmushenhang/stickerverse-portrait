"""LEGACY REGRESSION TARGET — SUPERSEDED BY THE v0.8 TRUST CORE.

This module is the v0.7 transport trust core, carried UNMODIFIED into the
v0.8 package solely so the preserved v0.6/v0.7 regression suites keep
running against their original target. It is NOT the v0.8 evidence model:
the Codex v0.8 handoff (V08-LEDGER-001, V08-BIND-001, V08-REPLAY-001)
measured that this design accepts a fully-rewritten artifact and an
unbound success. The v0.8 trust core is ledger_v08.py, a new namespace.
Do not extend this module.
"""

"""v0.7 replay and DURABLE PERSISTENCE of the known transport history.

Two ledgers, both expressed in the full v0.7 schema (decision fingerprints,
complete target tuples, semantic timestamps):

  V05_INCIDENT   the v0.5 transport (2 attempts, 1 failed auth, 1 later
                 Human Terminal success with no recorded reauthorization).
                 Its defects are PRESERVED as measured findings: the missing
                 attempt timestamps stay UNKNOWN and the unauthorized retry
                 stays a reauthorization gap. History is never repaired.

  V06_TRANSPORT  the v0.6 QA transport (one decision recorded before one
                 attempt, one success, one branch, one observation) - the
                 first transport in this program whose authority chain is
                 complete.

`persist_all()` writes both ledgers as durable artifacts (canonical JSONL +
manifest + SHA-256 coverage) under the package's transport_ledger/ directory,
closing V07-TR-004 for the KNOWN history: Independent QA can reconstruct
every event from the persisted bytes in a fresh process, with no Builder
adapter and no in-memory trust.

All timestamps below are the previously measured values from the recorded
missions; no clock is read and no new time is invented.
"""

import os

from transport_events_v07 import (
    TransportEventLedger, HUMAN_CEO_DECISION, LOCAL_TRANSPORT_PREPARATION,
    PUSH_ATTEMPT, PUSH_FAILURE, PUSH_SUCCESS, REMOTE_BRANCH_CREATION,
    REMOTE_OBSERVATION, UNKNOWN, RETRY_FORBIDDEN, bind_decision,
)

REMOTE = "https://github.com/lingmushenhang/stickerverse-portrait"

# --- v0.5 incident ---------------------------------------------------------

V05_BRANCH = "gdm/consumption-boundary-remediation-v05"
V05_CORRECTION = "9120eb9278ec6a7d2e59e49dfb3834f11ad9cdec"
V05_PARENT = "f4daa63105303ef852e3fdceb5db0a38ad57319e"
V05_TRANSPORT_COMMIT = "43cbd633681577ea2aa66d4e34a36b721a3cebda"
V05_PACKAGE_SHA = \
    "ade0ee13ad00053697401dd4e0f82add7b287ee837af7133b9479ce94c44f33c"

# --- v0.6 transport --------------------------------------------------------

V06_BRANCH = "gdm/consumption-boundary-remediation-v06"
V06_COMMIT = "5650f4d16a0009b54339f1b2820199d0d9b4fc88"
V06_PARENT = "43cbd633681577ea2aa66d4e34a36b721a3cebda"
V06_TRANSPORT_COMMIT = "d42488f60dddf297fa5f5ec6eb46c0dda10e1b3a"
V06_PACKAGE_SHA = \
    "43be58bd9465c05b034a2bcd8e4f32351b35b34e6b8bcde283e9253bc8cd78aa"
V06_MANIFEST_SHA = \
    "cb8eb39109b1bacd420f1ad63ac02c9cc456aac117d7d6ca32e14678d6848732"


def build_v05_incident():
    ledger = TransportEventLedger()
    snapshot = bind_decision(
        "DEC-V05-001", REMOTE, V05_BRANCH, V05_CORRECTION, V05_PARENT,
        V05_PACKAGE_SHA, V05_PACKAGE_SHA, "PUSH_BRANCH", 1, RETRY_FORBIDDEN)
    ledger.append(HUMAN_CEO_DECISION, "DEC-V05-001", "HUMAN_CEO",
                  "2026-08-20T06:21:41Z",
                  ACTOR_ROLE="HUMAN_CEO",
                  EXTERNAL_WRITE_SCOPE="QA_TRANSPORT_ONLY",
                  ALLOWED_ACTION="PUSH_BRANCH", **snapshot)
    ledger.append(LOCAL_TRANSPORT_PREPARATION, "PREP-V05-001",
                  "CLOUD_CODE_BUILDER", "2026-08-20T06:23:49Z",
                  DECISION_ID="DEC-V05-001",
                  CHECKOUT_SHA=V05_TRANSPORT_COMMIT,
                  PACKAGE_SHA=V05_PACKAGE_SHA, MANIFEST_SHA=V05_PACKAGE_SHA,
                  CLEAN_STATE="CLEAN", REMOTE=REMOTE, BRANCH=V05_BRANCH,
                  DECISION_FINGERPRINT=snapshot["DECISION_FINGERPRINT"])
    # Attempt timestamps are genuinely absent from the v0.5 evidence: they
    # stay UNKNOWN, and the ledger measures the omission.
    ledger.append(PUSH_ATTEMPT, "ATT-V05-001", "CLOUD_CODE_BUILDER", UNKNOWN,
                  ACTOR_ROLE="BUILDER", DECISION_ID="DEC-V05-001",
                  PREPARATION_ID="PREP-V05-001", REMOTE=REMOTE,
                  BRANCH=V05_BRANCH,
                  AUTH_MECHANISM_CLASS="HTTPS_NONINTERACTIVE",
                  ENDED_AT=UNKNOWN, OUTCOME="FAILED_AUTHENTICATION",
                  REMOTE_WRITE_COUNT=0,
                  DECISION_FINGERPRINT=snapshot["DECISION_FINGERPRINT"])
    ledger.append(PUSH_FAILURE, "FAIL-V05-001", "CLOUD_CODE_BUILDER", UNKNOWN,
                  ATTEMPT_ID="ATT-V05-001", DECISION_ID="DEC-V05-001",
                  FAILURE_CLASS="AUTHENTICATION_UNAVAILABLE",
                  REMOTE_WRITE_COUNT=0)
    ledger.append(PUSH_ATTEMPT, "ATT-V05-002", "HUMAN_TERMINAL", UNKNOWN,
                  ACTOR_ROLE="HUMAN_CEO", DECISION_ID="DEC-V05-001",
                  PREPARATION_ID="PREP-V05-001", REMOTE=REMOTE,
                  BRANCH=V05_BRANCH,
                  AUTH_MECHANISM_CLASS="TERMINAL_INTERACTIVE",
                  ENDED_AT=UNKNOWN, OUTCOME="SUCCEEDED",
                  REMOTE_WRITE_COUNT=1,
                  REAUTHORIZATION_DECISION_ID=UNKNOWN,
                  DECISION_FINGERPRINT=snapshot["DECISION_FINGERPRINT"])
    ledger.append(PUSH_SUCCESS, "SUC-V05-001", "HUMAN_TERMINAL", UNKNOWN,
                  ATTEMPT_ID="ATT-V05-002", DECISION_ID="DEC-V05-001",
                  REMOTE_REF="refs/heads/" + V05_BRANCH,
                  RESULT_COMMIT_SHA=V05_TRANSPORT_COMMIT,
                  EXTERNAL_WRITE_COUNT=1, SUCCESS_STATUS="OK")
    ledger.append(REMOTE_BRANCH_CREATION, "BRN-V05-001",
                  "REMOTE_SYSTEM_GITHUB", "2026-08-20T07:22:13Z",
                  ATTEMPT_ID="ATT-V05-002", SUCCESS_ID="SUC-V05-001",
                  REMOTE=REMOTE, BRANCH=V05_BRANCH, PRIOR_REF=UNKNOWN,
                  RESULT_SHA=V05_TRANSPORT_COMMIT, CREATE_OR_UPDATE="CREATE")
    ledger.append(REMOTE_OBSERVATION, "OBS-V05-001", "CODEX_INDEPENDENT_QA",
                  "2026-08-20T07:22:13Z", OBSERVER_ROLE="INDEPENDENT",
                  BRANCH_EVENT_ID="BRN-V05-001", REMOTE=REMOTE,
                  BRANCH=V05_BRANCH, OBSERVED_SHA=V05_TRANSPORT_COMMIT,
                  READ_ONLY=True, SOURCE="git ls-remote")
    return ledger


def build_v06_transport():
    ledger = TransportEventLedger()
    snapshot = bind_decision(
        "DEC-V06-001", REMOTE, V06_BRANCH, V06_COMMIT, V06_PARENT,
        V06_PACKAGE_SHA, V06_MANIFEST_SHA, "PUSH_BRANCH", 1, RETRY_FORBIDDEN)
    ledger.append(HUMAN_CEO_DECISION, "DEC-V06-001", "HUMAN_CEO",
                  "2026-08-20T10:08:10Z", ACTOR_ROLE="HUMAN_CEO",
                  EXTERNAL_WRITE_SCOPE="QA_TRANSPORT_ONLY",
                  ALLOWED_ACTION="PUSH_BRANCH", **snapshot)
    ledger.append(LOCAL_TRANSPORT_PREPARATION, "PREP-V06-001",
                  "CLOUD_CODE_BUILDER", "2026-08-20T10:09:11Z",
                  DECISION_ID="DEC-V06-001",
                  CHECKOUT_SHA=V06_TRANSPORT_COMMIT,
                  PACKAGE_SHA=V06_PACKAGE_SHA, MANIFEST_SHA=V06_MANIFEST_SHA,
                  CLEAN_STATE="CLEAN", REMOTE=REMOTE, BRANCH=V06_BRANCH,
                  DECISION_FINGERPRINT=snapshot["DECISION_FINGERPRINT"])
    ledger.append(PUSH_ATTEMPT, "ATT-V06-001", "CLOUD_CODE_BUILDER",
                  "2026-08-20T10:09:20Z", ACTOR_ROLE="BUILDER",
                  DECISION_ID="DEC-V06-001", PREPARATION_ID="PREP-V06-001",
                  REMOTE=REMOTE, BRANCH=V06_BRANCH,
                  AUTH_MECHANISM_CLASS="HTTPS",
                  ENDED_AT="2026-08-20T10:09:23Z", OUTCOME="SUCCEEDED",
                  REMOTE_WRITE_COUNT=1,
                  DECISION_FINGERPRINT=snapshot["DECISION_FINGERPRINT"])
    ledger.append(PUSH_SUCCESS, "SUC-V06-001", "CLOUD_CODE_BUILDER",
                  "2026-08-20T10:09:23Z", ATTEMPT_ID="ATT-V06-001",
                  DECISION_ID="DEC-V06-001",
                  REMOTE_REF="refs/heads/" + V06_BRANCH,
                  RESULT_COMMIT_SHA=V06_TRANSPORT_COMMIT,
                  EXTERNAL_WRITE_COUNT=1, SUCCESS_STATUS="OK")
    ledger.append(REMOTE_BRANCH_CREATION, "BRN-V06-001",
                  "REMOTE_SYSTEM_GITHUB", "2026-08-20T10:09:23Z",
                  ATTEMPT_ID="ATT-V06-001", SUCCESS_ID="SUC-V06-001",
                  REMOTE=REMOTE, BRANCH=V06_BRANCH, PRIOR_REF="NONE",
                  RESULT_SHA=V06_TRANSPORT_COMMIT, CREATE_OR_UPDATE="CREATE")
    ledger.append(REMOTE_OBSERVATION, "OBS-V06-001", "CLOUD_CODE_BUILDER",
                  "2026-08-20T10:09:31Z", OBSERVER_ROLE="BUILDER",
                  BRANCH_EVENT_ID="BRN-V06-001", REMOTE=REMOTE,
                  BRANCH=V06_BRANCH, OBSERVED_SHA=V06_TRANSPORT_COMMIT,
                  READ_ONLY=True, SOURCE="git ls-remote")
    return ledger


def ledger_root():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        os.pardir, "transport_ledger")


def persist_all():
    """Write both histories as durable artifacts. Manifest timestamps are the
    last measured event time of each history - no clock is read."""
    root = os.path.abspath(ledger_root())
    v05 = build_v05_incident()
    v06 = build_v06_transport()
    m1 = v05.persist(os.path.join(root, "v05_incident"),
                     "2026-08-20T07:22:13Z")
    m2 = v06.persist(os.path.join(root, "v06_transport"),
                     "2026-08-20T10:09:31Z")
    return m1, m2


def measure():
    root = os.path.abspath(ledger_root())
    out = {}
    for name, builder in (("v05_incident", build_v05_incident),
                          ("v06_transport", build_v06_transport)):
        ledger = builder()
        report = ledger.validate()
        directory = os.path.join(root, name)
        persisted = os.path.isdir(directory)
        readback_ok, mismatches = (ledger.readback_verify(directory)
                                   if persisted else (False, ["NOT_PERSISTED"]))
        out[name] = {
            "accounting": ledger.accounting(),
            "reconciles": ledger.reconciles(),
            "hash_chain_intact": ledger.hash_chain_intact(),
            "findings": report["findings"],
            "counters": report["counters"],
            "authority_chain_complete": report["authority_chain_complete"],
            "persisted": persisted,
            "readback_ok": readback_ok,
            "readback_mismatches": mismatches,
            "ledger_hash": ledger.ledger_hash(),
        }
    return out


if __name__ == "__main__":
    results = measure()
    for name in ("v05_incident", "v06_transport"):
        r = results[name]
        print("== %s ==" % name)
        for k, v in sorted(r["accounting"].items()):
            print("   %s = %s" % (k, v))
        print("   RECONCILES=%s HASH_CHAIN=%s PERSISTED=%s READBACK=%s"
              % (r["reconciles"], r["hash_chain_intact"], r["persisted"],
                 r["readback_ok"]))
        print("   AUTHORITY_CHAIN_COMPLETE=%s"
              % r["authority_chain_complete"])
        for f in r["findings"]:
            print("   - %s" % f)
