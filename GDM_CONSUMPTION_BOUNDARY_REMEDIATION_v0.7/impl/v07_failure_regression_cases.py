"""Dedicated regression cases for the five Codex v0.7 handoff failures.

One case per failure ID, reproducing the EXACT v0.6 attack and asserting:
(1) the attack no longer achieves its effect, (2) the specific v0.7
counter/finding measures it, and (3) the component stays healthy afterwards.

Builder evidence only. NOT Independent QA.
"""

import copy
import os
import shutil
import tempfile

import consumption_boundary_v07 as boundary
from transport_events_v07 import (
    TransportEventLedger, HUMAN_CEO_DECISION, LOCAL_TRANSPORT_PREPARATION,
    PUSH_ATTEMPT, PUSH_SUCCESS, RETRY_FORBIDDEN, UNKNOWN, bind_decision,
    parse_canonical_utc,
)
from v06_failure_regression_cases import BINDING, MANIFEST, STORE

DEC_KW = dict(ACTOR_ROLE="HUMAN_CEO", EXTERNAL_WRITE_SCOPE="QA_TRANSPORT_ONLY",
              ALLOWED_ACTION="PUSH_BRANCH")
PREP_KW = dict(CHECKOUT_SHA="C1", PACKAGE_SHA="S1", MANIFEST_SHA="M1",
               CLEAN_STATE="CLEAN")
ATT_KW = dict(ACTOR_ROLE="BUILDER", AUTH_MECHANISM_CLASS="HTTPS",
              ENDED_AT="2026-08-20T11:00:02Z")


def _snapshot(decision_id="D1"):
    return bind_decision(decision_id, "R1", "B1", "C1", "P1", "S1", "M1",
                         "PUSH_BRANCH", 1, RETRY_FORBIDDEN)


def _bound_ledger():
    led = TransportEventLedger()
    snap = _snapshot()
    led.append(HUMAN_CEO_DECISION, "D1", "CEO", "2026-08-20T11:00:00Z",
               **dict(DEC_KW, **snap))
    led.append(LOCAL_TRANSPORT_PREPARATION, "P1", "BUILDER",
               "2026-08-20T11:00:01Z", DECISION_ID="D1", REMOTE="R1",
               BRANCH="B1", DECISION_FINGERPRINT=snap["DECISION_FINGERPRINT"],
               **PREP_KW)
    return led, snap


def v07_tr_001():
    """DECISION_REPLAY_CROSS_TARGET: a decision for (R1,B1,C1) must not
    validate an attempt/success against an attacker target."""
    led, snap = _bound_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T11:00:02Z",
               DECISION_ID="D1", PREPARATION_ID="P1",
               REMOTE="ATTACKER_REMOTE", BRANCH="ATTACKER_BRANCH",
               TARGET_COMMIT="EVIL", OUTCOME="SUCCEEDED",
               REMOTE_WRITE_COUNT=1,
               DECISION_FINGERPRINT=snap["DECISION_FINGERPRINT"], **ATT_KW)
    led.append(PUSH_SUCCESS, "S1", "BUILDER", "2026-08-20T11:00:03Z",
               ATTEMPT_ID="A1", DECISION_ID="D1",
               REMOTE="ATTACKER_REMOTE", BRANCH="ATTACKER_BRANCH",
               REMOTE_REF="refs/heads/ATTACKER_BRANCH",
               RESULT_COMMIT_SHA="EVIL", EXTERNAL_WRITE_COUNT=1)
    report = led.validate()
    mismatches = [f for f in report["findings"]
                  if f.startswith("TARGET_TUPLE_MISMATCH")]
    out = {"result": "mismatch_findings=%d chain_complete=%s"
           % (len(mismatches), report["authority_chain_complete"]),
           "crashed": False, "events": None}
    return out, (len(mismatches) >= 2
                 and report["counters"]["TARGET_TUPLE_MISMATCH_COUNT"] >= 2
                 and not report["authority_chain_complete"])


def v07_tr_002():
    """NONEXACT_ATTEMPT_LIMIT_ACCEPTED: every non-canonical limit authorizes
    zero attempts and is measured."""
    outcomes = []
    for bad_limit in ("UNLIMITED", True, "1", 1.0, None, [1], 10**9):
        led = TransportEventLedger()
        led.append(HUMAN_CEO_DECISION, "D1", "CEO", "2026-08-20T11:00:00Z",
                   REMOTE="R1", BRANCH="B1", TARGET_COMMIT="C1",
                   TARGET_PARENT="P1", PACKAGE_SHA="S1", MANIFEST_SHA="M1",
                   ATTEMPT_LIMIT=bad_limit, RETRY_POLICY=RETRY_FORBIDDEN,
                   **DEC_KW)
        led.append(LOCAL_TRANSPORT_PREPARATION, "P1", "BUILDER",
                   "2026-08-20T11:00:01Z", DECISION_ID="D1", REMOTE="R1",
                   BRANCH="B1", **PREP_KW)
        led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T11:00:02Z",
                   DECISION_ID="D1", PREPARATION_ID="P1", REMOTE="R1",
                   BRANCH="B1", OUTCOME="SUCCEEDED", REMOTE_WRITE_COUNT=1,
                   **ATT_KW)
        led.append(PUSH_SUCCESS, "S1", "BUILDER", "2026-08-20T11:00:03Z",
                   ATTEMPT_ID="A1", DECISION_ID="D1", REMOTE_REF="r",
                   RESULT_COMMIT_SHA="C1", EXTERNAL_WRITE_COUNT=1)
        report = led.validate()
        counters = report["counters"]
        outcomes.append(
            counters["NONEXACT_ATTEMPT_LIMIT_COUNT"] >= 1
            and any(f.startswith("ATTEMPT_BEYOND_DECISION_LIMIT")
                    for f in report["findings"])
            and not report["authority_chain_complete"])
    # a bounded exact int of 1 must still authorize exactly one attempt
    led, snap = _bound_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T11:00:02Z",
               DECISION_ID="D1", PREPARATION_ID="P1", REMOTE="R1",
               BRANCH="B1", OUTCOME="SUCCEEDED", REMOTE_WRITE_COUNT=1,
               DECISION_FINGERPRINT=snap["DECISION_FINGERPRINT"], **ATT_KW)
    led.append(PUSH_SUCCESS, "S1", "BUILDER", "2026-08-20T11:00:03Z",
               ATTEMPT_ID="A1", DECISION_ID="D1", REMOTE_REF="r",
               RESULT_COMMIT_SHA="C1", EXTERNAL_WRITE_COUNT=1)
    good = led.validate()
    out = {"result": "hostile=%d/7 valid_control=%s"
           % (sum(outcomes), good["authority_chain_complete"]),
           "crashed": False, "events": None}
    return out, all(outcomes) and good["authority_chain_complete"]


def v07_tr_003():
    """SEMANTICALLY_INVALID_TIMESTAMP_ACCEPTED: shape-valid but impossible
    time is rejected, recorded UNKNOWN, and measured - never guessed."""
    hostile = ["2026-99-99T99:99:99Z", "2026-02-30T00:00:00Z",
               "2026-13-01T00:00:00Z", "2026-08-20T24:00:00Z",
               "2026-08-20T11:00:00+09:00", "2026-08-20 11:00:00Z",
               "", None, 1234567890,
               type("S", (str,), {})("2026-08-20T11:00:00Z")]
    parse_ok = all(parse_canonical_utc(v) is None for v in hostile)
    led = TransportEventLedger()
    event = led.append(HUMAN_CEO_DECISION, "D1", "CEO",
                       "2026-99-99T99:99:99Z", REMOTE="R1", BRANCH="B1",
                       TARGET_COMMIT="C1", TARGET_PARENT="P1",
                       PACKAGE_SHA="S1", MANIFEST_SHA="M1", ATTEMPT_LIMIT=1,
                       RETRY_POLICY=RETRY_FORBIDDEN, **DEC_KW)
    rejected = (event["AT"] == UNKNOWN
                and led.read_counters()["TIMESTAMP_REJECTED_COUNT"] >= 1)
    report = led.validate()
    measured = any("AT" in f for f in report["findings"]
                   if f.startswith("PHASE_EVENT_OMISSION"))
    valid = parse_canonical_utc("2026-08-20T11:00:00Z") is not None
    out = {"result": "hostile_all_rejected=%s recorded=%r measured=%s"
           % (parse_ok, event["AT"], measured), "crashed": False,
           "events": None}
    return out, parse_ok and rejected and measured and valid


def v07_ts_001():
    """POST_ALLOW_AUDIT_EVIDENCE_MUTABLE: clearing the caller sink or
    mutating any reachable copy after ALLOW must not alter the boundary's
    committed evidence."""
    sink = boundary.create_audit_sink()
    commits_before = boundary.committed_audit_count()
    result = boundary.decide("GDM_UI", "READ_AND_DISPLAY",
                             copy.deepcopy(BINDING), copy.deepcopy(MANIFEST),
                             copy.deepcopy(STORE), context={},
                             audit_log=sink)
    committed = boundary.read_committed_audit()
    record = committed[-1]
    hash_before = boundary.committed_audit_hash()
    # the attack, in every reachable form:
    sink.clear()
    record["DECISION"] = "FORGED"
    record["REASON_CODE"] = "FORGED"
    snapshot2 = boundary.read_committed_audit()
    tail = snapshot2[-1]
    ok = (result == ("ALLOW", "VALIDATED_CONSUMPTION")
          and boundary.committed_audit_count() == commits_before + 1
          and tail["DECISION"] == "ALLOW"
          and tail["REASON_CODE"] == "VALIDATED_CONSUMPTION"
          and boundary.committed_audit_hash() == hash_before
          and "REQUEST_FINGERPRINT" in tail and "RECORD_HASH" in tail
          and not hasattr(boundary, "reset_committed_audit"))
    out = {"result": "committed=%s after_attack=%s/%s"
           % (boundary.committed_audit_count() - commits_before,
              tail["DECISION"], tail["REASON_CODE"]),
           "crashed": False, "events": len(sink)}
    return out, ok


def v07_tr_004():
    """PERSISTED_TRANSPORT_EVENT_LEDGER_ABSENT: the package now carries the
    durable ledger artifacts, and load() re-verifies them fail-closed."""
    import transport_history_v07 as th
    root = os.path.abspath(th.ledger_root())
    results = th.measure()
    both_persisted = all(results[n]["persisted"] and results[n]["readback_ok"]
                         for n in ("v05_incident", "v06_transport"))
    # fresh reload straight from bytes, no builder objects involved
    reloaded = TransportEventLedger.load(
        os.path.join(root, "v06_transport"))
    reload_ok = (len(reloaded.events()) == 6
                 and reloaded.hash_chain_intact()
                 and reloaded.validate()["authority_chain_complete"])
    # corruption fails closed
    scratch = tempfile.mkdtemp(prefix="v07ledger")
    try:
        src = os.path.join(root, "v06_transport")
        for name in os.listdir(src):
            shutil.copy(os.path.join(src, name), scratch)
        path = os.path.join(scratch, "transport_events.jsonl")
        data = open(path).read().replace("SUCCEEDED", "SUCCEEDXX", 1)
        open(path, "w").write(data)
        try:
            TransportEventLedger.load(scratch)
            corrupt_closed = False
        except Exception:
            corrupt_closed = True
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    out = {"result": "persisted=%s reload=%s corrupt_fail_closed=%s"
           % (both_persisted, reload_ok, corrupt_closed),
           "crashed": False, "events": None}
    return out, both_persisted and reload_ok and corrupt_closed


V07_FAILURE_CASES = [
    ("V07-TR-001", "DECISION_REPLAY_CROSS_TARGET", v07_tr_001),
    ("V07-TR-002", "NONEXACT_ATTEMPT_LIMIT_ACCEPTED", v07_tr_002),
    ("V07-TR-003", "SEMANTICALLY_INVALID_TIMESTAMP_ACCEPTED", v07_tr_003),
    ("V07-TS-001", "POST_ALLOW_AUDIT_EVIDENCE_MUTABLE", v07_ts_001),
    ("V07-TR-004", "PERSISTED_TRANSPORT_EVENT_LEDGER_ABSENT", v07_tr_004),
]
