"""LEGACY REGRESSION TARGET — SUPERSEDED BY THE v0.9 EVIDENCE TRUST CORE.

Carried UNMODIFIED into the v0.9 package so the preserved v0.6/v0.7/v0.8
regression suites keep running against their original target. This is NOT
the v0.9 evidence model: Codex v0.9 measured that this design accepts a
coherent ledger rollback, a persisted/memory mismatch, unbound successes,
future timestamps, and lets malformed JSON escape as an exception. The v0.9
trust core is evidence_core_v09.py + lifecycle_v09.py, a new namespace.
v0.8 records are historical evidence only and are never migrated.
Do not extend this module.
"""

"""v0.8 authenticated reference ledger, persisted as a package artifact.

Builds one complete, fully-bound v0.8 transport lifecycle and persists it as
a durable authenticated artifact under reference_ledger/, so Independent QA
can verify the authenticated root (events + checkpoint + anchor) in a fresh
process against the pinned key, with no Builder object involved.

This is a SYNTHETIC reference history: it demonstrates the schema and the
authenticated-root contract. It authorizes nothing. The evidence-signing key
below is a fixture; a real deployment substitutes the Human-CEO-chosen key
custody service (handoff 13) without changing the verifier contract.

The v0.7 historical ledgers remain immutable historical inputs and are NOT
migrated into the v0.8 namespace (handoff 5.5).
"""

import os

import ledger_v08 as L

REFERENCE_KEY = b"GDM_V08_REFERENCE_EVIDENCE_KEY_fixture_only"
REFERENCE_KEY_ID = "GDM_V08_REFERENCE_ROOT_KEY"
LEDGER_ID = "GDM-V08-REFERENCE-LEDGER-001"
EPOCH = 1

REMOTE = "https://github.com/lingmushenhang/stickerverse-portrait"
BRANCH = "gdm/consumption-boundary-remediation-v08-reference"
TARGET_COMMIT = "0000000000000000000000000000000000000000"


def reference_dir():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        os.pardir, "reference_ledger")


def build():
    d = L.build_decision(
        "DEC-V08-REF-1", REMOTE, BRANCH, TARGET_COMMIT, "PARENT-COMMIT",
        "PACKAGE-SHA-REF", "MANIFEST-SHA-REF", "PUSH_BRANCH", 1,
        L.RETRY_FORBIDDEN, "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
        "2026-08-21T11:00:00Z", "AUTHORITY-RECORD-REF")
    anchor = os.path.join(os.path.abspath(reference_dir()), L.ANCHOR_FILE)
    if os.path.exists(anchor):
        os.remove(anchor)
    led = L.AuthenticatedLedger(LEDGER_ID, EPOCH, REFERENCE_KEY,
                                REFERENCE_KEY_ID, anchor,
                                "2026-08-20T11:00:00Z")
    led.append_event(L.DECISION_BOUND, "REF-E0", d, "HUMAN_CEO", "HUMAN_CEO",
                     "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z", "REF-0",
                     payload={"RETRY_POLICY": d["RETRY_POLICY"],
                              "ATTEMPT_LIMIT": d["ATTEMPT_LIMIT"]})
    led.append_event(L.LOCAL_TRANSPORT_PREPARATION, "REF-E1", d, "BUILDER",
                     "BUILDER", "2026-08-20T11:00:01Z", "2026-08-20T11:00:01Z",
                     "REF-1")
    led.append_event(L.PUSH_ATTEMPT, "REF-E2", d, "BUILDER", "BUILDER",
                     "2026-08-20T11:00:02Z", "2026-08-20T11:00:02Z", "REF-2",
                     payload={"OUTCOME": "SUCCEEDED"}, attempt_id="REF-ATT-1")
    led.append_event(L.PUSH_SUCCESS, "REF-E3", d, "BUILDER", "BUILDER",
                     "2026-08-20T11:00:03Z", "2026-08-20T11:00:03Z", "REF-3",
                     payload={"RESULT_COMMIT_SHA": TARGET_COMMIT,
                              "REMOTE_REF": "refs/heads/" + BRANCH},
                     attempt_id="REF-ATT-1")
    led.append_event(L.REMOTE_BRANCH_CREATION, "REF-E4", d, "REMOTE",
                     "REMOTE_SYSTEM", "2026-08-20T11:00:04Z",
                     "2026-08-20T11:00:04Z", "REF-4",
                     payload={"RESULT_SHA": TARGET_COMMIT, "SUCCESS_ID":
                              "REF-E3", "CREATE_OR_UPDATE": "CREATE"})
    led.append_event(L.REMOTE_OBSERVATION, "REF-E5", d, "QA", "INDEPENDENT",
                     "2026-08-20T11:00:05Z", "2026-08-20T11:00:05Z", "REF-5",
                     payload={"OBSERVED_SHA": TARGET_COMMIT,
                              "BRANCH_EVENT_ID": "REF-E4", "READ_ONLY": True})
    return led, d


def persist():
    led, _ = build()
    directory = os.path.abspath(reference_dir())
    return led.persist(directory)


def measure():
    directory = os.path.abspath(reference_dir())
    persisted = os.path.isfile(os.path.join(directory, L.LEDGER_FILE))
    if not persisted:
        return {"persisted": False}
    result = L.verify(directory, LEDGER_ID, EPOCH, REFERENCE_KEY,
                      REFERENCE_KEY_ID, 0, 5)
    return {"persisted": True, "acceptable": result["acceptable"],
            "findings": result["findings"],
            "event_count": result["event_count"]}


if __name__ == "__main__":
    persist()
    print("GDM_V08_REFERENCE_LEDGER", measure())
