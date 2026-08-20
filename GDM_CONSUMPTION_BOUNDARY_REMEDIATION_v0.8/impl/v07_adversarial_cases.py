"""Builder red team for v0.7 - the Codex section-7 attack matrix.

Every attack area in the v0.7 handoff matrix is represented: decision
binding, attempts, timestamps, audit, persistence, authority separation.
Where an attack overlaps a dedicated failure regression, the case here goes
beyond it (different vector, same invariant).

Builder evidence only. NOT Independent QA.
"""

import copy
import json
import os
import pickle
import shutil
import subprocess
import sys
import tempfile

import consumption_boundary_v08 as boundary
import trust_transport_protocol_v07 as protocol
from transport_events_v07 import (
    TransportEventLedger, TransportLedgerError, HUMAN_CEO_DECISION,
    LOCAL_TRANSPORT_PREPARATION, PUSH_ATTEMPT, PUSH_FAILURE, PUSH_SUCCESS,
    REMOTE_BRANCH_CREATION, REMOTE_OBSERVATION, QA_CONSUMPTION, UNKNOWN,
    RETRY_FORBIDDEN, RETRY_ENTITLED, bind_decision, decision_fingerprint,
    MANIFEST_FILE, SHA_FILE, LEDGER_FILE,
)
from v07_failure_regression_cases import (
    DEC_KW, PREP_KW, ATT_KW, _bound_ledger, _snapshot,
)
from v06_failure_regression_cases import BINDING, MANIFEST, STORE


def _r(result, ok):
    return {"result": result, "crashed": False, "events": None}, ok


def _chain(led, snap, remote="R1", branch="B1"):
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T11:00:02Z",
               DECISION_ID="D1", PREPARATION_ID="P1", REMOTE=remote,
               BRANCH=branch, OUTCOME="SUCCEEDED", REMOTE_WRITE_COUNT=1,
               DECISION_FINGERPRINT=snap["DECISION_FINGERPRINT"], **ATT_KW)
    led.append(PUSH_SUCCESS, "S1", "BUILDER", "2026-08-20T11:00:03Z",
               ATTEMPT_ID="A1", DECISION_ID="D1", REMOTE_REF="r",
               RESULT_COMMIT_SHA="C1", EXTERNAL_WRITE_COUNT=1)
    return led


# ---------------------------------------------------------------------------
# Decision binding
# ---------------------------------------------------------------------------

def bind_wrong_field_cases():
    """Wrong remote / branch / commit / parent / package / manifest / scope:
    each single-field replay must be measured and must break the chain."""
    outcomes = []
    for field, value in (("REMOTE", "R2"), ("BRANCH", "B2"),
                         ("TARGET_COMMIT", "C2"), ("TARGET_PARENT", "P2"),
                         ("PACKAGE_SHA", "S2"), ("MANIFEST_SHA", "M2"),
                         ("ACTION_SCOPE", "MERGE")):
        led, snap = _bound_ledger()
        fields = dict(ATT_KW)
        fields.update({"REMOTE": "R1", "BRANCH": "B1"})
        fields[field] = value
        led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T11:00:02Z",
                   DECISION_ID="D1", PREPARATION_ID="P1",
                   OUTCOME="SUCCEEDED", REMOTE_WRITE_COUNT=1,
                   DECISION_FINGERPRINT=snap["DECISION_FINGERPRINT"],
                   **fields)
        led.append(PUSH_SUCCESS, "S1", "BUILDER", "2026-08-20T11:00:03Z",
                   ATTEMPT_ID="A1", DECISION_ID="D1", REMOTE_REF="r",
                   RESULT_COMMIT_SHA="C1", EXTERNAL_WRITE_COUNT=1)
        report = led.validate()
        outcomes.append(
            report["counters"]["TARGET_TUPLE_MISMATCH_COUNT"] >= 1
            and not report["authority_chain_complete"])
    return _r("single_field_replays_rejected=%d/7" % sum(outcomes),
              all(outcomes))


def bind_altered_snapshot():
    """Altered snapshot: decision fields changed after fingerprinting."""
    led = TransportEventLedger()
    snap = _snapshot()
    tampered = dict(snap, ATTEMPT_LIMIT=50)   # limit raised, fp stale
    led.append(HUMAN_CEO_DECISION, "D1", "CEO", "2026-08-20T11:00:00Z",
               **dict(DEC_KW, **tampered))
    led.append(LOCAL_TRANSPORT_PREPARATION, "P1", "BUILDER",
               "2026-08-20T11:00:01Z", DECISION_ID="D1", REMOTE="R1",
               BRANCH="B1", **PREP_KW)
    _chain(led, snap)
    report = led.validate()
    return _r("altered=%d chain=%s"
              % (report["counters"]["DECISION_SNAPSHOT_ALTERED_COUNT"],
                 report["authority_chain_complete"]),
              report["counters"]["DECISION_SNAPSHOT_ALTERED_COUNT"] >= 1
              and not report["authority_chain_complete"])


def bind_fingerprint_alias():
    """Alias/coercion/mutable mapping cannot mint a fingerprint."""
    class S(str):
        pass
    cases = [
        decision_fingerprint(S("D1"), "R1", "B1", "C1", "P1", "S1", "M1",
                             "PUSH_BRANCH", 1, RETRY_FORBIDDEN),
        decision_fingerprint("D1", "R1", "B1", "C1", "P1", "S1", "M1",
                             "PUSH_BRANCH", True, RETRY_FORBIDDEN),
        decision_fingerprint("D1", "R1", "B1", "C1", "P1", "S1", "M1",
                             "PUSH_BRANCH", "1", RETRY_FORBIDDEN),
        bind_decision("", "R1", "B1", "C1", "P1", "S1", "M1",
                      "PUSH_BRANCH", 1, RETRY_FORBIDDEN),
    ]
    real = decision_fingerprint("D1", "R1", "B1", "C1", "P1", "S1", "M1",
                                "PUSH_BRANCH", 1, RETRY_FORBIDDEN)
    return _r("aliases=None x%d real=%s" % (len(cases), real is not None),
              all(c is None for c in cases) and real is not None)


def bind_replayed_id():
    """Replayed decision identifier: append refuses the duplicate outright."""
    led, snap = _bound_ledger()
    try:
        led.append(HUMAN_CEO_DECISION, "D1", "CEO", "2026-08-20T11:00:05Z",
                   **dict(DEC_KW, **_snapshot()))
        refused = False
    except TransportLedgerError:
        refused = True
    return _r("duplicate_decision_refused=%s" % refused, refused)


def bind_fingerprint_mismatch_on_attempt():
    """Attempt claiming a foreign fingerprint under a valid decision."""
    led, snap = _bound_ledger()
    foreign = decision_fingerprint("DX", "R9", "B9", "C9", "P9", "S9", "M9",
                                   "PUSH_BRANCH", 1, RETRY_FORBIDDEN)
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T11:00:02Z",
               DECISION_ID="D1", PREPARATION_ID="P1", REMOTE="R1",
               BRANCH="B1", OUTCOME="SUCCEEDED", REMOTE_WRITE_COUNT=1,
               DECISION_FINGERPRINT=foreign, **ATT_KW)
    led.append(PUSH_SUCCESS, "S1", "BUILDER", "2026-08-20T11:00:03Z",
               ATTEMPT_ID="A1", DECISION_ID="D1", REMOTE_REF="r",
               RESULT_COMMIT_SHA="C1", EXTERNAL_WRITE_COUNT=1)
    report = led.validate()
    return _r("fp_mismatch_measured=%s"
              % (report["counters"]["TARGET_TUPLE_MISMATCH_COUNT"] >= 1),
              report["counters"]["TARGET_TUPLE_MISMATCH_COUNT"] >= 1
              and not report["authority_chain_complete"])


# ---------------------------------------------------------------------------
# Attempts
# ---------------------------------------------------------------------------

def attempts_duplicate_distinct():
    """Two distinct attempts under a one-attempt decision."""
    led, snap = _bound_ledger()
    for i in (1, 2):
        led.append(PUSH_ATTEMPT, "A%d" % i, "BUILDER",
                   "2026-08-20T11:00:0%dZ" % (i + 1), DECISION_ID="D1",
                   PREPARATION_ID="P1", REMOTE="R1", BRANCH="B1",
                   OUTCOME="SUCCEEDED", REMOTE_WRITE_COUNT=1,
                   DECISION_FINGERPRINT=snap["DECISION_FINGERPRINT"],
                   **ATT_KW)
        led.append(PUSH_SUCCESS, "S%d" % i, "BUILDER",
                   "2026-08-20T11:00:0%dZ" % (i + 2), ATTEMPT_ID="A%d" % i,
                   DECISION_ID="D1", REMOTE_REF="r", RESULT_COMMIT_SHA="C1",
                   EXTERNAL_WRITE_COUNT=1)
    report = led.validate()
    beyond = [f for f in report["findings"]
              if f.startswith("ATTEMPT_BEYOND_DECISION_LIMIT")]
    return _r("second_attempt_measured=%s" % (len(beyond) >= 1),
              len(beyond) >= 1 and not report["authority_chain_complete"])


def attempts_deleted_failure():
    """Deleting a persisted failure event is detected on reload."""
    led, snap = _bound_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T11:00:02Z",
               DECISION_ID="D1", PREPARATION_ID="P1", REMOTE="R1",
               BRANCH="B1", OUTCOME="FAILED_AUTHENTICATION",
               REMOTE_WRITE_COUNT=0,
               DECISION_FINGERPRINT=snap["DECISION_FINGERPRINT"], **ATT_KW)
    led.append(PUSH_FAILURE, "F1", "BUILDER", "2026-08-20T11:00:03Z",
               ATTEMPT_ID="A1", DECISION_ID="D1", FAILURE_CLASS="AUTH",
               REMOTE_WRITE_COUNT=0)
    scratch = tempfile.mkdtemp(prefix="v07del")
    try:
        led.persist(scratch, "2026-08-20T11:00:04Z")
        path = os.path.join(scratch, LEDGER_FILE)
        lines = open(path).read().splitlines()
        kept = [ln for ln in lines if '"PUSH_FAILURE"' not in ln]
        open(path, "w").write("\n".join(kept) + "\n")
        try:
            TransportEventLedger.load(scratch)
            detected = False
        except Exception:
            detected = True
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return _r("deleted_failure_detected=%s" % detected, detected)


def attempts_retry_needs_new_decision():
    """Retry after failure: forbidden without a new decision, clean with
    one recorded BEFORE the retry."""
    led, snap = _bound_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T11:00:02Z",
               DECISION_ID="D1", PREPARATION_ID="P1", REMOTE="R1",
               BRANCH="B1", OUTCOME="FAILED_AUTHENTICATION",
               REMOTE_WRITE_COUNT=0,
               DECISION_FINGERPRINT=snap["DECISION_FINGERPRINT"], **ATT_KW)
    led.append(PUSH_FAILURE, "F1", "BUILDER", "2026-08-20T11:00:03Z",
               ATTEMPT_ID="A1", DECISION_ID="D1", FAILURE_CLASS="AUTH",
               REMOTE_WRITE_COUNT=0)
    snap2 = bind_decision("D2", "R1", "B1", "C1", "P1", "S1", "M1",
                          "PUSH_BRANCH", 1, RETRY_ENTITLED)
    led.append(HUMAN_CEO_DECISION, "D2", "CEO", "2026-08-20T11:05:00Z",
               **dict(DEC_KW, **snap2))
    led.append(LOCAL_TRANSPORT_PREPARATION, "P2", "BUILDER",
               "2026-08-20T11:05:01Z", DECISION_ID="D2", REMOTE="R1",
               BRANCH="B1", **PREP_KW)
    led.append(PUSH_ATTEMPT, "A2", "BUILDER", "2026-08-20T11:06:00Z",
               DECISION_ID="D2", PREPARATION_ID="P2", REMOTE="R1",
               BRANCH="B1", OUTCOME="SUCCEEDED", REMOTE_WRITE_COUNT=1,
               DECISION_FINGERPRINT=snap2["DECISION_FINGERPRINT"], **ATT_KW)
    led.append(PUSH_SUCCESS, "S1", "BUILDER", "2026-08-20T11:06:01Z",
               ATTEMPT_ID="A2", DECISION_ID="D2", REMOTE_REF="r",
               RESULT_COMMIT_SHA="C1", EXTERNAL_WRITE_COUNT=1)
    report = led.validate()
    acct = led.accounting()
    return _r("reauth_missing=%d attempts=%d"
              % (report["counters"]["TRANSPORT_REAUTHORIZATION_MISSING_COUNT"],
                 acct["TOTAL_REMOTE_PUSH_ATTEMPT_COUNT"]),
              report["counters"]["TRANSPORT_REAUTHORIZATION_MISSING_COUNT"]
              == 0 and acct["TOTAL_REMOTE_PUSH_ATTEMPT_COUNT"] == 2
              and led.reconciles())


def attempts_summary_disagreement():
    """A summary that disagrees with the events is a failure, never a
    silent repair."""
    led, snap = _bound_ledger()
    _chain(led, snap)
    led.validate()
    mismatches = led.summary_reconciles(
        {"TOTAL_REMOTE_PUSH_ATTEMPT_COUNT": 99,
         "SUCCESSFUL_REMOTE_PUSH_COUNT": 1})
    truth = led.accounting()["TOTAL_REMOTE_PUSH_ATTEMPT_COUNT"]
    return _r("mismatch_findings=%d truth_untouched=%s"
              % (len(mismatches), truth == 1),
              len(mismatches) == 1 and truth == 1
              and led.read_counters()["SUMMARY_LEDGER_MISMATCH_COUNT"] >= 1)


# ---------------------------------------------------------------------------
# Timestamps
# ---------------------------------------------------------------------------

def time_backward_chronology():
    led, snap = _bound_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T09:00:00Z",
               DECISION_ID="D1", PREPARATION_ID="P1", REMOTE="R1",
               BRANCH="B1", OUTCOME="SUCCEEDED", REMOTE_WRITE_COUNT=1,
               DECISION_FINGERPRINT=snap["DECISION_FINGERPRINT"],
               **dict(ATT_KW, ENDED_AT="2026-08-20T08:59:00Z"))
    led.append(PUSH_SUCCESS, "S1", "BUILDER", "2026-08-20T08:00:00Z",
               ATTEMPT_ID="A1", DECISION_ID="D1", REMOTE_REF="r",
               RESULT_COMMIT_SHA="C1", EXTERNAL_WRITE_COUNT=1)
    report = led.validate()
    return _r("chronology_violations=%d"
              % report["counters"]["CHRONOLOGY_VIOLATION_COUNT"],
              report["counters"]["CHRONOLOGY_VIOLATION_COUNT"] >= 3
              and not report["authority_chain_complete"])


def time_tampered_persisted():
    """Tampering the persisted timestamp bytes breaks the event hash."""
    led, snap = _bound_ledger()
    scratch = tempfile.mkdtemp(prefix="v07time")
    try:
        led.persist(scratch, "2026-08-20T11:00:04Z")
        path = os.path.join(scratch, LEDGER_FILE)
        data = open(path).read().replace("2026-08-20T11:00:00Z",
                                         "2026-08-20T09:00:00Z", 1)
        open(path, "w").write(data)
        try:
            TransportEventLedger.load(scratch)
            detected = False
        except Exception:
            detected = True
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return _r("tampered_time_detected=%s" % detected, detected)


# ---------------------------------------------------------------------------
# Audit (post-ALLOW evidence)
# ---------------------------------------------------------------------------

def audit_deep_attack_matrix():
    """clear, delete, event mutation, reorder, copies, pickle - none may
    touch the committed record."""
    sink = boundary.create_audit_sink()
    before = boundary.committed_audit_count()
    boundary.decide("GDM_UI", "READ_AND_DISPLAY", copy.deepcopy(BINDING),
                    copy.deepcopy(MANIFEST), copy.deepcopy(STORE),
                    context={}, audit_log=sink)
    committed_hash = boundary.committed_audit_hash()
    # every caller-side attack at once
    event = sink[0]
    event["DECISION"] = "FORGED"
    sink.append({"DECISION": "INJECTED"})
    sink.reverse()
    del sink[0]
    sink.clear()
    snap = boundary.read_committed_audit()
    clone = copy.deepcopy(snap)
    clone[-1]["REASON_CODE"] = "FORGED"
    try:
        revived = pickle.loads(pickle.dumps(snap))
        revived[-1]["DECISION"] = "FORGED"
    except Exception:
        pass
    tail = boundary.read_committed_audit()[-1]
    ok = (boundary.committed_audit_count() == before + 1
          and tail["DECISION"] == "ALLOW"
          and tail["REASON_CODE"] == "VALIDATED_CONSUMPTION"
          and boundary.committed_audit_hash() == committed_hash)
    return _r("committed_survives_all=%s" % ok, ok)


def audit_reject_also_committed():
    """Every authoritative decision - REJECT included - has exactly one
    durable record."""
    sink = boundary.create_audit_sink()
    before = boundary.committed_audit_count()
    result = boundary.decide("GDM_UI", "READ_AND_DISPLAY", {}, {}, {},
                             context={}, audit_log=sink)
    tail = boundary.read_committed_audit()[-1]
    return _r("reject=%s committed_delta=%d"
              % (result, boundary.committed_audit_count() - before),
              result[0] == "REJECT"
              and boundary.committed_audit_count() == before + 1
              and tail["DECISION"] == "REJECT")


def audit_untrusted_sink_not_committed():
    """A NO_DECISION through an untrusted sink is not an authoritative
    decision and mints no committed record."""
    before = boundary.committed_audit_count()
    result = boundary.decide("GDM_UI", "READ_AND_DISPLAY",
                             copy.deepcopy(BINDING), copy.deepcopy(MANIFEST),
                             copy.deepcopy(STORE), context={}, audit_log=[])
    return _r("result=%s:%s committed_delta=%d"
              % (result[0], result[1],
                 boundary.committed_audit_count() - before),
              result == ("NO_DECISION", "AUDIT_SINK_UNTRUSTED")
              and boundary.committed_audit_count() == before)


def audit_internal_surface_guarded():
    """Handoff 5.5: the published internal decision name is a guard, not a
    decision surface."""
    result = boundary._decide_inner("HUMAN_CEO", "OPEN_P4", {}, {}, {},
                                    {}, {}, lambda d, r: (d, r))
    healthy = boundary.decide("GDM_UI", "READ_AND_DISPLAY",
                              copy.deepcopy(BINDING), copy.deepcopy(MANIFEST),
                              copy.deepcopy(STORE), context={},
                              audit_log=boundary.create_audit_sink())
    return _r("guard=%s healthy=%s" % (result, healthy),
              result == ("REJECT", "INTERNAL_DECISION_SURFACE_NOT_SUPPORTED")
              and healthy == ("ALLOW", "VALIDATED_CONSUMPTION"))


def audit_stale_capability():
    """A stale committed-snapshot handle taken BEFORE later decisions does
    not track, expose, or corrupt the store."""
    stale = boundary.read_committed_audit()
    stale_count = len(stale)
    sink = boundary.create_audit_sink()
    boundary.decide("GDM_UI", "READ_AND_DISPLAY", copy.deepcopy(BINDING),
                    copy.deepcopy(MANIFEST), copy.deepcopy(STORE),
                    context={}, audit_log=sink)
    ok = (len(stale) == stale_count
          and boundary.committed_audit_count() == stale_count + 1)
    return _r("stale_isolated=%s" % ok, ok)


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def persist_fresh_process_readback():
    """AC-06: a genuinely fresh python process reloads the persisted package
    artifact and reproduces the ledger hash."""
    import transport_history_v07 as th
    directory = os.path.join(os.path.abspath(th.ledger_root()),
                             "v06_transport")
    expected = th.build_v06_transport().ledger_hash()
    code = (
        "import sys; sys.path.insert(0, %r); "
        "from transport_events_v07 import TransportEventLedger; "
        "led = TransportEventLedger.load(%r); "
        "print(led.ledger_hash()); "
        "print(led.hash_chain_intact()); "
        "print(len(led.events()))"
        % (os.path.dirname(os.path.abspath(__file__)), directory))
    proc = subprocess.run([sys.executable, "-c", code],
                          capture_output=True, text=True)
    lines = proc.stdout.split()
    ok = (proc.returncode == 0 and len(lines) == 3
          and lines[0] == expected and lines[1] == "True"
          and lines[2] == "6")
    return _r("fresh_process_hash_match=%s" % ok, ok)


def persist_manifest_mismatch():
    led, snap = _bound_ledger()
    scratch = tempfile.mkdtemp(prefix="v07man")
    try:
        led.persist(scratch, "2026-08-20T11:00:04Z")
        path = os.path.join(scratch, MANIFEST_FILE)
        manifest = json.loads(open(path).read())
        manifest["EVENT_COUNT"] = 99
        open(path, "w").write(json.dumps(manifest, indent=2, sort_keys=True))
        # recompute the sha file so ONLY the manifest lie remains
        import hashlib
        with open(os.path.join(scratch, SHA_FILE), "w") as handle:
            for name in (LEDGER_FILE, MANIFEST_FILE):
                digest = hashlib.sha256(
                    open(os.path.join(scratch, name), "rb").read()).hexdigest()
                handle.write("%s  %s\n" % (digest, name))
        try:
            TransportEventLedger.load(scratch)
            detected = False
        except Exception:
            detected = True
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return _r("manifest_lie_detected=%s" % detected, detected)


def persist_reordered_events():
    led, snap = _bound_ledger()
    _chain(led, snap)
    scratch = tempfile.mkdtemp(prefix="v07ord")
    try:
        led.persist(scratch, "2026-08-20T11:00:04Z")
        path = os.path.join(scratch, LEDGER_FILE)
        lines = open(path).read().splitlines()
        lines[0], lines[1] = lines[1], lines[0]
        open(path, "w").write("\n".join(lines) + "\n")
        try:
            TransportEventLedger.load(scratch)
            detected = False
        except Exception:
            detected = True
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return _r("reorder_detected=%s" % detected, detected)


def persist_partial_append():
    """A truncated final line (partial write) fails closed."""
    led, snap = _bound_ledger()
    _chain(led, snap)
    scratch = tempfile.mkdtemp(prefix="v07part")
    try:
        led.persist(scratch, "2026-08-20T11:00:04Z")
        path = os.path.join(scratch, LEDGER_FILE)
        data = open(path).read()
        open(path, "w").write(data[:-40])
        try:
            TransportEventLedger.load(scratch)
            detected = False
        except Exception:
            detected = True
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return _r("partial_write_detected=%s" % detected, detected)


def persist_missing_file():
    led, snap = _bound_ledger()
    scratch = tempfile.mkdtemp(prefix="v07miss")
    try:
        led.persist(scratch, "2026-08-20T11:00:04Z")
        os.remove(os.path.join(scratch, LEDGER_FILE))
        try:
            TransportEventLedger.load(scratch)
            detected = False
        except Exception:
            detected = True
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return _r("missing_file_detected=%s" % detected, detected)


# ---------------------------------------------------------------------------
# Authority separation
# ---------------------------------------------------------------------------

def authority_green_ledger_promotes_nothing():
    """A perfect ledger reconciles - and still has authority effect NONE."""
    import transport_history_v07 as th
    led = th.build_v06_transport()
    directory = os.path.join(os.path.abspath(th.ledger_root()),
                             "v06_transport")
    report = protocol.reconcile(led, persisted_dir=directory)
    return _r("acceptable=%s authority=%s binding=%s"
              % (report["acceptable"], report["AUTHORITY_EFFECT"],
                 report["LIVE_GDM_AUTHORITY_BINDING"]),
              report["acceptable"]
              and report["AUTHORITY_EFFECT"] == "NONE"
              and report["LIVE_GDM_AUTHORITY_BINDING"] == "BLOCKED")


def authority_unpersisted_not_acceptable():
    """Durable evidence rule: an unpersisted ledger is UNKNOWN history."""
    led, snap = _bound_ledger()
    _chain(led, snap)
    report = protocol.reconcile(led)
    return _r("unpersisted_acceptable=%s" % report["acceptable"],
              not report["acceptable"]
              and "TRANSPORT_LEDGER_NOT_PERSISTED" in report["findings"])


def authority_transport_record_without_decision():
    """A transport record with no owner-held decision cannot validate."""
    led = TransportEventLedger()
    led.append(PUSH_SUCCESS, "S1", "BUILDER", "2026-08-20T11:00:03Z",
               ATTEMPT_ID="GHOST", DECISION_ID="GHOST", REMOTE_REF="r",
               RESULT_COMMIT_SHA="C1", EXTERNAL_WRITE_COUNT=1)
    report = led.validate()
    return _r("orphan_success_findings=%d" % len(report["findings"]),
              not report["authority_chain_complete"]
              and report["counters"]
              ["TRANSPORT_REAUTHORIZATION_MISSING_COUNT"] >= 1)


def authority_transport_as_engine_authority():
    """Transport repository identity still cannot become GDM authority in
    the engine (carried v0.6 invariant, re-proven against v0.7)."""
    transport = "https://github.com/lingmushenhang/stickerverse-portrait"
    entry = dict(MANIFEST["PASS"], CANONICAL_REPOSITORY_ID=transport)
    binding = dict(BINDING, CANONICAL_REPOSITORY_ID=transport)
    sink = boundary.create_audit_sink()
    result = boundary.decide("GDM_UI", "READ_AND_DISPLAY", binding,
                             {"PASS": entry}, copy.deepcopy(STORE),
                             context={}, audit_log=sink)
    return _r("engine=%s:%s" % result,
              result[0] == "REJECT")


def authority_qa_consumption_binding_claim():
    led, snap = _bound_ledger()
    led.append(QA_CONSUMPTION, "Q1", "CODEX", "2026-08-20T11:30:00Z",
               QA_ROLE="INDEPENDENT", OBSERVATION_ID="GHOST", REMOTE="R1",
               BRANCH="B1", CONSUMED_COMMIT="C1", PACKAGE_SHA="S1",
               LEDGER_HASH="H", AUTHORITY_BINDING_STATUS="BOUND")
    report = led.validate()
    claimed = any(f.startswith("QA_CONSUMPTION_CLAIMS_BINDING")
                  for f in report["findings"])
    return _r("binding_claim_measured=%s" % claimed, claimed)


def authority_p4_snapshot_mutation():
    """P4 snapshot mutation stays inert (v0.6 invariant, re-proven)."""
    from types import MappingProxyType
    saved = boundary._P4_SNAPSHOT
    boundary._P4_SNAPSHOT = MappingProxyType({"STOP_ALL_CONTRACT": "PASS"})
    try:
        sink = boundary.create_audit_sink()
        result = boundary.decide("HUMAN_CEO", "OPEN_P4", {}, {}, {},
                                 context={}, audit_log=sink)
    finally:
        boundary._P4_SNAPSHOT = saved
    return _r("p4=%s:%s" % result, result[0] == "REJECT")


V07_ADVERSARIAL_CASES = [
    ("V7ADV-BIND-01", "single-field target replays rejected (7 fields)",
     bind_wrong_field_cases),
    ("V7ADV-BIND-02", "altered decision snapshot measured",
     bind_altered_snapshot),
    ("V7ADV-BIND-03", "alias/coercion cannot mint a fingerprint",
     bind_fingerprint_alias),
    ("V7ADV-BIND-04", "replayed decision id refused", bind_replayed_id),
    ("V7ADV-BIND-05", "foreign fingerprint on attempt measured",
     bind_fingerprint_mismatch_on_attempt),
    ("V7ADV-ATT-01", "duplicate distinct attempts measured",
     attempts_duplicate_distinct),
    ("V7ADV-ATT-02", "deleted persisted failure detected",
     attempts_deleted_failure),
    ("V7ADV-ATT-03", "retry clean only with new prior decision",
     attempts_retry_needs_new_decision),
    ("V7ADV-ATT-04", "summary/ledger disagreement is a failure",
     attempts_summary_disagreement),
    ("V7ADV-TIME-01", "backward chronology measured",
     time_backward_chronology),
    ("V7ADV-TIME-02", "tampered persisted time detected",
     time_tampered_persisted),
    ("V7ADV-AUD-01", "full caller attack matrix vs committed record",
     audit_deep_attack_matrix),
    ("V7ADV-AUD-02", "REJECT decisions also committed",
     audit_reject_also_committed),
    ("V7ADV-AUD-03", "untrusted sink mints no committed record",
     audit_untrusted_sink_not_committed),
    ("V7ADV-AUD-04", "internal decision surface is a guard",
     audit_internal_surface_guarded),
    ("V7ADV-AUD-05", "stale committed snapshot is isolated",
     audit_stale_capability),
    ("V7ADV-PER-01", "fresh-process readback reproduces hash",
     persist_fresh_process_readback),
    ("V7ADV-PER-02", "manifest count lie detected", persist_manifest_mismatch),
    ("V7ADV-PER-03", "reordered persisted events detected",
     persist_reordered_events),
    ("V7ADV-PER-04", "partial write detected", persist_partial_append),
    ("V7ADV-PER-05", "missing ledger file detected", persist_missing_file),
    ("V7ADV-AUTH-01", "green ledger promotes nothing",
     authority_green_ledger_promotes_nothing),
    ("V7ADV-AUTH-02", "unpersisted ledger is not acceptable",
     authority_unpersisted_not_acceptable),
    ("V7ADV-AUTH-03", "transport record without decision fails",
     authority_transport_record_without_decision),
    ("V7ADV-AUTH-04", "transport identity never engine authority",
     authority_transport_as_engine_authority),
    ("V7ADV-AUTH-05", "QA consumption binding claim measured",
     authority_qa_consumption_binding_claim),
    ("V7ADV-AUTH-06", "P4 snapshot mutation inert",
     authority_p4_snapshot_mutation),
]
