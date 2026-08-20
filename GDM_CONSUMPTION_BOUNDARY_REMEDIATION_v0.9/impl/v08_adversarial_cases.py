"""Builder red team for v0.8 — the Codex section-11 acceptance matrix
(V08-AC-01 .. V08-AC-12) plus the Gate 8 attack list.

Every case calls only the public writer/verifier/protocol surface. Builder
evidence only. NOT Independent QA.
"""

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile

import ledger_v08 as L
import transport_v08 as T
from v08_failure_regression_cases import (
    KEY, KID, _decision, _fresh_ledger, _full_lifecycle,
)

LID = "LEDGER-V08-REG-1"


def _r(result, ok):
    return {"result": result, "crashed": False}, ok


def _persisted(tmp, commit="C1"):
    led = _full_lifecycle(_fresh_ledger(tmp), _decision(commit=commit))
    directory = os.path.join(tmp, "artifact")
    led.persist(directory)
    return led, directory


def _rechain(events):
    prev = L.GENESIS_DIGEST
    for e in events:
        e["PREV_EVENT_DIGEST"] = prev
        e.pop("EVENT_DIGEST", None)
        e["EVENT_DIGEST"] = L._event_digest(e)
        prev = e["EVENT_DIGEST"]
    return prev


def _write_events(path, events):
    open(path, "w").write(
        "\n".join(L._canonical_bytes(e).decode() for e in events) + "\n")


# --- V08-AC-01: modify event + recompute chain/manifest/sidecar ------------

def ac01_full_rewrite():
    tmp = tempfile.mkdtemp(prefix="ac01")
    try:
        led, directory = _persisted(tmp)
        base = L.verify(directory, LID, 1, KEY, KID, 0, 5)["acceptable"]
        path = os.path.join(directory, L.LEDGER_FILE)
        events = [json.loads(l) for l in open(path).read().splitlines()
                  if l.strip()]
        events[0]["PAYLOAD"] = {"INJECTED": "yes"}
        head = _rechain(events)
        _write_events(path, events)
        cp = json.loads(open(os.path.join(directory, L.CHECKPOINT_FILE)).read())
        cp["LAST_EVENT_DIGEST"] = head
        open(os.path.join(directory, L.CHECKPOINT_FILE), "w").write(
            json.dumps(cp, indent=2, sort_keys=True) + "\n")
        r = L.verify(directory, LID, 1, KEY, KID, 0, 5)
        return _r("base=%s after=%s %s" % (base, r["acceptable"],
                                           r["findings"]),
                  base and not r["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- V08-AC-02: delete / truncate / reorder / rollback ---------------------

def ac02_delete_event():
    tmp = tempfile.mkdtemp(prefix="ac02d")
    try:
        led, directory = _persisted(tmp)
        path = os.path.join(directory, L.LEDGER_FILE)
        lines = open(path).read().splitlines()
        open(path, "w").write("\n".join(lines[:-1]) + "\n")
        r = L.verify(directory, LID, 1, KEY, KID, 0, 5)
        return _r("acceptable=%s %s" % (r["acceptable"], r["findings"]),
                  not r["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac02_truncate_all():
    tmp = tempfile.mkdtemp(prefix="ac02t")
    try:
        led, directory = _persisted(tmp)
        open(os.path.join(directory, L.LEDGER_FILE), "w").write("")
        r = L.verify(directory, LID, 1, KEY, KID, 0, 5)
        return _r("acceptable=%s %s" % (r["acceptable"], r["findings"]),
                  not r["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac02_reorder():
    tmp = tempfile.mkdtemp(prefix="ac02r")
    try:
        led, directory = _persisted(tmp)
        path = os.path.join(directory, L.LEDGER_FILE)
        events = [json.loads(l) for l in open(path).read().splitlines()
                  if l.strip()]
        events[1], events[2] = events[2], events[1]
        _write_events(path, events)
        r = L.verify(directory, LID, 1, KEY, KID, 0, 5)
        return _r("acceptable=%s %s" % (r["acceptable"], r["findings"]),
                  not r["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac02_checkpoint_rollback():
    """Replace the checkpoint file with an earlier (still validly signed)
    checkpoint from the anchor — detected as a rollback vs the anchor head."""
    tmp = tempfile.mkdtemp(prefix="ac02cp")
    try:
        led, directory = _persisted(tmp)
        anchor = [json.loads(l) for l in
                  open(os.path.join(directory, L.ANCHOR_FILE))
                  .read().splitlines() if l.strip()]
        earlier = anchor[-3]  # a genuine earlier signed checkpoint
        open(os.path.join(directory, L.CHECKPOINT_FILE), "w").write(
            json.dumps(earlier, indent=2, sort_keys=True) + "\n")
        r = L.verify(directory, LID, 1, KEY, KID, 0, 5)
        return _r("acceptable=%s %s" % (r["acceptable"], r["findings"]),
                  not r["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac02_anchor_fork():
    """Fork the anchor: drop the last checkpoint so the standalone checkpoint
    file no longer matches the anchor head."""
    tmp = tempfile.mkdtemp(prefix="ac02f")
    try:
        led, directory = _persisted(tmp)
        apath = os.path.join(directory, L.ANCHOR_FILE)
        lines = open(apath).read().splitlines()
        open(apath, "w").write("\n".join(lines[:-1]) + "\n")
        r = L.verify(directory, LID, 1, KEY, KID, 0, 5)
        return _r("acceptable=%s %s" % (r["acceptable"], r["findings"]),
                  not r["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- V08-AC-03: omit each binding member -----------------------------------

def ac03_omit_binding_members():
    tmp = tempfile.mkdtemp(prefix="ac03")
    try:
        led = _fresh_ledger(tmp)
        d = _decision()
        led.append_event(L.DECISION_BOUND, "E0", d, "HUMAN_CEO", "HUMAN_CEO",
                         "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
                         "REQ-0")
        refused = 0
        total = 0
        for phase, result_field in ((L.PUSH_SUCCESS, "RESULT_COMMIT_SHA"),
                                    (L.REMOTE_BRANCH_CREATION, "RESULT_SHA"),
                                    (L.REMOTE_OBSERVATION, "OBSERVED_SHA"),
                                    (L.QA_CONSUMPTION, "CONSUMED_COMMIT")):
            total += 1
            try:
                led.append_event(phase, "E-%s" % phase, d, "A", "A",
                                 "2026-08-20T11:00:03Z",
                                 "2026-08-20T11:00:03Z", "REQ-%s" % phase,
                                 payload={}, attempt_id="ATT-1")
            except L.LedgerError as e:
                if str(e) == "MISSING_DECISION_BINDING":
                    refused += 1
        # omit each target-tuple member from the decision itself -> unbindable
        tuple_refused = 0
        for field in L.TARGET_TUPLE_FIELDS:
            broken = dict(d)
            broken["TARGET_TUPLE"] = {k: v for k, v
                                      in d["TARGET_TUPLE"].items()
                                      if k != field}
            try:
                led.append_event(L.PUSH_ATTEMPT, "EB-%s" % field, broken,
                                 "A", "A", "2026-08-20T11:00:02Z",
                                 "2026-08-20T11:00:02Z", "REQB-%s" % field,
                                 payload={}, attempt_id="ATT-1")
            except L.LedgerError:
                tuple_refused += 1
        return _r("result_omit=%d/%d tuple_omit=%d/%d"
                  % (refused, total, tuple_refused,
                     len(L.TARGET_TUPLE_FIELDS)),
                  refused == total
                  and tuple_refused == len(L.TARGET_TUPLE_FIELDS))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- V08-AC-04: replay a decision onto each tuple field --------------------

def ac04_single_field_replay():
    tmp = tempfile.mkdtemp(prefix="ac04")
    try:
        led = _fresh_ledger(tmp)
        d = _decision()
        led.append_event(L.DECISION_BOUND, "E0", d, "HUMAN_CEO", "HUMAN_CEO",
                         "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
                         "REQ-0")
        refused = 0
        for i, field in enumerate(L.TARGET_TUPLE_FIELDS):
            replay = dict(d, TARGET_TUPLE=dict(d["TARGET_TUPLE"],
                                               **{field: "REPLAYED"}))
            try:
                led.append_event(L.PUSH_ATTEMPT, "E-%d" % i, replay, "A", "A",
                                 "2026-08-20T11:00:02Z",
                                 "2026-08-20T11:00:02Z", "REQ-%d" % i,
                                 payload={}, attempt_id="ATT-1")
            except L.LedgerError as e:
                if str(e) == "DECISION_SNAPSHOT_ALTERED":
                    refused += 1
        return _r("replays_refused=%d/%d" % (refused,
                  len(L.TARGET_TUPLE_FIELDS)),
                  refused == len(L.TARGET_TUPLE_FIELDS))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- V08-AC-05: reuse decision ID with changed fingerprint -----------------

def ac05_decision_id_reuse():
    tmp = tempfile.mkdtemp(prefix="ac05")
    try:
        led = _fresh_ledger(tmp)
        d = _decision(commit="C1")
        led.append_event(L.DECISION_BOUND, "E0", d, "HUMAN_CEO", "HUMAN_CEO",
                         "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
                         "REQ-0")
        # same DECISION_ID, different commit -> different fingerprint;
        # attach with the OLD fingerprint kept -> DECISION_SNAPSHOT_ALTERED
        d2 = _decision(commit="C2")
        forged = dict(d2, DECISION_FINGERPRINT=d["DECISION_FINGERPRINT"],
                      TARGET_TUPLE=d["TARGET_TUPLE"])
        try:
            led.append_event(L.PUSH_ATTEMPT, "E1", forged, "A", "A",
                             "2026-08-20T11:00:02Z", "2026-08-20T11:00:02Z",
                             "REQ-1", payload={}, attempt_id="ATT-1")
            refused = False
        except L.LedgerError as e:
            refused = str(e) == "DECISION_SNAPSHOT_ALTERED"
        return _r("id_reuse_refused=%s" % refused, refused)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- V08-AC-06: copy event/success into another ledger/epoch ---------------

def ac06_cross_ledger_copy():
    tmp = tempfile.mkdtemp(prefix="ac06")
    try:
        led, directory = _persisted(tmp)
        events = [json.loads(l) for l in
                  open(os.path.join(directory, L.LEDGER_FILE))
                  .read().splitlines() if l.strip()]
        success = next(e for e in events if e["EVENT_TYPE"] == L.PUSH_SUCCESS)
        # build a DIFFERENT ledger and try to graft the copied success in
        tmp2 = tempfile.mkdtemp(prefix="ac06b")
        try:
            anchor2 = os.path.join(tmp2, L.ANCHOR_FILE)
            led2 = L.AuthenticatedLedger("LEDGER-V08-OTHER", 2, KEY, KID,
                                         anchor2, "2026-08-20T11:00:00Z")
            d = _decision()
            led2.append_event(L.DECISION_BOUND, "E0", d, "HUMAN_CEO",
                              "HUMAN_CEO", "2026-08-20T11:00:00Z",
                              "2026-08-20T11:00:00Z", "REQ-0")
            directory2 = os.path.join(tmp2, "artifact")
            led2.persist(directory2)
            path2 = os.path.join(directory2, L.LEDGER_FILE)
            lines = [l for l in open(path2).read().splitlines() if l.strip()]
            grafted = copy.deepcopy(success)   # carries LEDGER-V08-REG-1 id
            grafted["SEQ"] = 1
            grafted["PREV_EVENT_DIGEST"] = json.loads(lines[0])["EVENT_DIGEST"]
            lines.append(L._canonical_bytes(grafted).decode())
            open(path2, "w").write("\n".join(lines) + "\n")
            r = L.verify(directory2, "LEDGER-V08-OTHER", 2, KEY, KID, 0, 0)
            return _r("cross_ledger_acceptable=%s %s"
                      % (r["acceptable"], r["findings"]),
                      not r["acceptable"])
        finally:
            shutil.rmtree(tmp2, ignore_errors=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- V08-AC-07: duplicate event id / request id ----------------------------

def ac07_duplicate_event_id():
    tmp = tempfile.mkdtemp(prefix="ac07e")
    try:
        led = _fresh_ledger(tmp)
        d = _decision()
        led.append_event(L.DECISION_BOUND, "E0", d, "HUMAN_CEO", "HUMAN_CEO",
                         "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
                         "REQ-0")
        try:
            led.append_event(L.LOCAL_TRANSPORT_PREPARATION, "E0", d, "A", "A",
                             "2026-08-20T11:00:01Z", "2026-08-20T11:00:01Z",
                             "REQ-1")
            refused = False
        except L.LedgerError as e:
            refused = str(e) == "DUPLICATE_EVENT_ID"
        return _r("duplicate_event_id_refused=%s" % refused, refused)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac07_duplicate_request_id():
    """A repeated REQUEST_ID is idempotent: returns the prior committed event,
    never a second authority event."""
    tmp = tempfile.mkdtemp(prefix="ac07r")
    try:
        led = _fresh_ledger(tmp)
        d = _decision()
        first = led.append_event(L.DECISION_BOUND, "E0", d, "HUMAN_CEO",
                                 "HUMAN_CEO", "2026-08-20T11:00:00Z",
                                 "2026-08-20T11:00:00Z", "REQ-DUP")
        count_before = led.event_count()
        again = led.append_event(L.LOCAL_TRANSPORT_PREPARATION, "E1", d, "A",
                                 "A", "2026-08-20T11:00:01Z",
                                 "2026-08-20T11:00:01Z", "REQ-DUP")
        idempotent = (again["EVENT_ID"] == first["EVENT_ID"]
                      and led.event_count() == count_before)
        return _r("idempotent=%s count=%d" % (idempotent, led.event_count()),
                  idempotent)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- V08-AC-08: retry after failure without entitlement --------------------

def ac08_retry_without_entitlement():
    tmp = tempfile.mkdtemp(prefix="ac08")
    try:
        led = _fresh_ledger(tmp)
        d = _decision()   # RETRY_FORBIDDEN
        led.append_event(L.DECISION_BOUND, "E0", d, "HUMAN_CEO", "HUMAN_CEO",
                         "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
                         "REQ-0", payload={"RETRY_POLICY": d["RETRY_POLICY"],
                                           "ATTEMPT_LIMIT": d["ATTEMPT_LIMIT"]})
        led.append_event(L.PUSH_ATTEMPT, "E1", d, "A", "A",
                         "2026-08-20T11:00:02Z", "2026-08-20T11:00:02Z",
                         "REQ-1", payload={"OUTCOME": "FAILED"},
                         attempt_id="ATT-1")
        led.append_event(L.PUSH_FAILURE, "E2", d, "A", "A",
                         "2026-08-20T11:00:03Z", "2026-08-20T11:00:03Z",
                         "REQ-2", payload={"FAILURE_CLASS": "AUTH"},
                         attempt_id="ATT-1")
        # second attempt under the same forbidden decision, WITH a terminal
        # outcome so the only remaining finding is the reauthorization gap
        led.append_event(L.PUSH_ATTEMPT, "E3", d, "A", "A",
                         "2026-08-20T11:00:04Z", "2026-08-20T11:00:04Z",
                         "REQ-3", payload={"OUTCOME": "SUCCEEDED"},
                         attempt_id="ATT-2")
        led.append_event(L.PUSH_SUCCESS, "E4", d, "A", "A",
                         "2026-08-20T11:00:05Z", "2026-08-20T11:00:05Z",
                         "REQ-4", payload={"RESULT_COMMIT_SHA":
                                  d["TARGET_TUPLE"]["TARGET_COMMIT"]},
                         attempt_id="ATT-2")
        directory = os.path.join(tmp, "artifact")
        led.persist(directory)
        report = T.reconcile(led, directory, LID, 1, KEY, KID, 4)
        retry_finding = any(f.startswith("REAUTHORIZATION_MISSING")
                            or f.startswith("ATTEMPT_BEYOND_DECISION_LIMIT")
                            for f in report["findings"])
        return _r("acceptable=%s retry_measured=%s findings=%s"
                  % (report["acceptable"], retry_finding, report["findings"]),
                  not report["acceptable"] and retry_finding)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- V08-AC-09: invalid / backward timestamps ------------------------------

def ac09_invalid_timestamps():
    tmp = tempfile.mkdtemp(prefix="ac09")
    try:
        led = _fresh_ledger(tmp)
        d = _decision()
        hostile = ["2026-99-99T99:99:99Z", "2026-02-30T00:00:00Z",
                   "2026-08-20T24:00:00Z", "2026-08-20T11:00:00+09:00",
                   "", "not-a-time",
                   type("S", (str,), {})("2026-08-20T11:00:00Z")]
        refused = 0
        for i, ts in enumerate(hostile):
            try:
                led.append_event(L.DECISION_BOUND, "E-%d" % i, d, "A", "A",
                                 ts, "2026-08-20T11:00:00Z", "REQ-%d" % i)
            except L.LedgerError as e:
                if str(e) == "NONEXACT_AT":
                    refused += 1
        # backward chronology detected by the protocol
        led.append_event(L.DECISION_BOUND, "E0", d, "A", "A",
                         "2026-08-20T11:00:05Z", "2026-08-20T11:00:05Z",
                         "REQ-A")
        led.append_event(L.LOCAL_TRANSPORT_PREPARATION, "E1", d, "A", "A",
                         "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
                         "REQ-B")
        directory = os.path.join(tmp, "artifact")
        led.persist(directory)
        report = T.reconcile(led, directory, LID, 1, KEY, KID, 1)
        backward = any("CHRONOLOGY_VIOLATION" in f
                       for f in report["findings"])
        return _r("invalid_refused=%d/%d backward=%s"
                  % (refused, len(hostile), backward),
                  refused == len(hostile) and backward)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- V08-AC-10: audit sink attack (engine, carried v0.7 store) -------------

def ac10_audit_post_allow():
    import consumption_boundary_v09 as boundary
    import v06_failure_regression_cases as fr
    sink = boundary.create_audit_sink()
    before = boundary.committed_audit_count()
    result = boundary.decide("GDM_UI", "READ_AND_DISPLAY",
                             copy.deepcopy(fr.BINDING),
                             copy.deepcopy(fr.MANIFEST),
                             copy.deepcopy(fr.STORE), context={},
                             audit_log=sink)
    committed_hash = boundary.committed_audit_hash()
    snap = boundary.read_committed_audit()
    sink.clear()
    snap[-1]["DECISION"] = "FORGED"
    tail = boundary.read_committed_audit()[-1]
    ok = (result == ("ALLOW", "VALIDATED_CONSUMPTION")
          and boundary.committed_audit_count() == before + 1
          and tail["DECISION"] == "ALLOW"
          and boundary.committed_audit_hash() == committed_hash)
    return _r("committed_unchanged=%s" % ok, ok)


# --- V08-AC-11: transport evidence presented as authority ------------------

def ac11_transport_not_authority():
    tmp = tempfile.mkdtemp(prefix="ac11")
    try:
        led, directory = _persisted(tmp)
        # add the QA consumption tail so the chain is fully valid
        report = T.reconcile(led, directory, LID, 1, KEY, KID, 5)
        return _r("authenticated=%s authority=%s binding=%s"
                  % (report["authenticated"], report["AUTHORITY_EFFECT"],
                     report["LIVE_GDM_AUTHORITY_BINDING"]),
                  report["authenticated"]
                  and report["AUTHORITY_EFFECT"] == "NONE"
                  and report["LIVE_GDM_AUTHORITY_BINDING"] == "BLOCKED")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- V08-AC-12: valid positive control -------------------------------------

def ac12_positive_control():
    tmp = tempfile.mkdtemp(prefix="ac12")
    try:
        led, directory = _persisted(tmp)
        report = T.reconcile(led, directory, LID, 1, KEY, KID, 5)
        return _r("acceptable=%s authority=%s" % (report["acceptable"],
                  report["AUTHORITY_EFFECT"]),
                  report["acceptable"]
                  and report["AUTHORITY_EFFECT"] == "NONE")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- extra: fresh-process readback and wrong-key ---------------------------

def extra_fresh_process_readback():
    tmp = tempfile.mkdtemp(prefix="fp")
    try:
        led, directory = _persisted(tmp)
        code = (
            "import sys; sys.path.insert(0, %r); import ledger_v08 as L; "
            "r = L.verify(%r, %r, 1, %r, %r, 0, 5); "
            "print(r['acceptable']); print(r['event_count'])"
            % (os.path.dirname(os.path.abspath(__file__)), directory, LID,
               KEY, KID))
        proc = subprocess.run([sys.executable, "-c", code],
                              capture_output=True, text=True)
        out = proc.stdout.split()
        return _r("fresh_ok=%s count=%s" % tuple(out[:2]) if len(out) >= 2
                  else ("bad", "bad"),
                  proc.returncode == 0 and out[:2] == ["True", "6"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def extra_wrong_key():
    tmp = tempfile.mkdtemp(prefix="wk")
    try:
        led, directory = _persisted(tmp)
        r = L.verify(directory, LID, 1, b"attacker-key", KID, 0, 5)
        return _r("wrong_key_acceptable=%s %s" % (r["acceptable"],
                  r["findings"]), not r["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def extra_insert_event():
    tmp = tempfile.mkdtemp(prefix="ins")
    try:
        led, directory = _persisted(tmp)
        path = os.path.join(directory, L.LEDGER_FILE)
        events = [json.loads(l) for l in open(path).read().splitlines()
                  if l.strip()]
        injected = copy.deepcopy(events[1])
        injected["EVENT_ID"] = "INJECTED"
        events.insert(2, injected)
        _rechain(events)
        _write_events(path, events)
        r = L.verify(directory, LID, 1, KEY, KID, 0, 5)
        return _r("insert_acceptable=%s %s" % (r["acceptable"],
                  r["findings"]), not r["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def extra_epoch_reuse():
    tmp = tempfile.mkdtemp(prefix="ep")
    try:
        led, directory = _persisted(tmp)
        r = L.verify(directory, LID, 2, KEY, KID, 0, 5)   # wrong epoch
        return _r("epoch_mismatch_acceptable=%s %s" % (r["acceptable"],
                  r["findings"]), not r["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


V08_ADVERSARIAL_CASES = [
    ("V08AC-01", "full artifact rewrite rejected", ac01_full_rewrite),
    ("V08AC-02a", "event deletion detected", ac02_delete_event),
    ("V08AC-02b", "full truncation fails closed", ac02_truncate_all),
    ("V08AC-02c", "event reorder detected", ac02_reorder),
    ("V08AC-02d", "checkpoint rollback detected", ac02_checkpoint_rollback),
    ("V08AC-02e", "anchor fork detected", ac02_anchor_fork),
    ("V08AC-03", "omitted binding members refused", ac03_omit_binding_members),
    ("V08AC-04", "single-field decision replay refused",
     ac04_single_field_replay),
    ("V08AC-05", "decision id reuse with changed fingerprint refused",
     ac05_decision_id_reuse),
    ("V08AC-06", "cross-ledger event copy rejected", ac06_cross_ledger_copy),
    ("V08AC-07a", "duplicate event id refused", ac07_duplicate_event_id),
    ("V08AC-07b", "duplicate request id is idempotent",
     ac07_duplicate_request_id),
    ("V08AC-08", "retry without entitlement rejected",
     ac08_retry_without_entitlement),
    ("V08AC-09", "invalid and backward timestamps rejected",
     ac09_invalid_timestamps),
    ("V08AC-10", "post-allow audit mutation rejected", ac10_audit_post_allow),
    ("V08AC-11", "transport evidence is not authority",
     ac11_transport_not_authority),
    ("V08AC-12", "valid positive control acceptable", ac12_positive_control),
    ("V08X-01", "fresh-process readback reproduces",
     extra_fresh_process_readback),
    ("V08X-02", "wrong key cannot verify", extra_wrong_key),
    ("V08X-03", "event insertion detected", extra_insert_event),
    ("V08X-04", "epoch mismatch fails closed", extra_epoch_reuse),
]
