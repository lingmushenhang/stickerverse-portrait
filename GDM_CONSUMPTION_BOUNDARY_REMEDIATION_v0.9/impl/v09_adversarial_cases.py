"""Builder red team for v0.9 — the Codex section-7 acceptance matrix
(V09-AC-L01..L07, R01..R03, B01..B07, T01..T03, M01..M03, P01) plus the
Gate 9 attack list.

Every case drives only the public writer/verifier/reconcile surface.
Builder evidence only. NOT Independent QA.
"""

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile

import evidence_core_v09 as core
import lifecycle_v09 as LC
import fixtures_v09 as F
import policy_v09 as POL

RAT = True



def accepted_modulo_custody(report):
    """Post-freeze acceptance predicate.

    The Human CEO recorded KEY_CUSTODY_MODEL = NOT_RATIFIED with disposition
    FAIL_CLOSED, so `acceptable` is now unreachable BY DESIGN. The strongest
    honest statement a Builder suite can make about a sound artifact is:
    structurally verified, and the ONLY outstanding finding is the custody
    decision the CEO deliberately withheld.

    This is not a weakened assertion. It is stricter than the pre-freeze
    `acceptable is True`, because it additionally requires that no other
    finding is present.
    """
    return (report.get("structurally_verified") is True
            and report.get("acceptable") is False
            and set(report.get("findings") or []) == {"KEY_CUSTODY_NOT_RATIFIED"})

def _r(result, ok):
    return {"result": result, "crashed": False}, ok


def _env(tmp, ratified=RAT):
    return F.new_environment(tmp, ratified=ratified)


def _built(tmp):
    w, ctx, directory, registry = _env(tmp)
    F.full_lifecycle(w, F.decision())
    return w, ctx, directory, registry


def _events(directory):
    path = os.path.join(directory, core.EVENTS_FILE)
    return [json.loads(l) for l in open(path).read().splitlines() if l.strip()]


def _write(directory, events):
    path = os.path.join(directory, core.EVENTS_FILE)
    open(path, "w").write("\n".join(
        core._canonical(e).decode() for e in events) + "\n")


# --- L: ledger integrity / freshness --------------------------------------

def ac_l01_no_witness():
    """Witness unavailable -> UNKNOWN, acceptable=false, event_count=null."""
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _built(tmp)
        blind = POL.OwnerVerificationContext(
            witness_provider=None,
            trusted_now_provider=lambda: F.FIXTURE_TRUSTED_NOW,
            max_future_skew_seconds=POL.POLICY_FREEZE[
                "MAX_FUTURE_SKEW_SECONDS"],
            canonical_ref_builder=POL.canonical_ref_from_freeze,
            verification_material=ctx.verification_material(), ratified=True)
        rep = LC.reconcile(directory, blind, F.LEDGER_ID, F.EPOCH)
        return _r("status=%s acceptable=%s count=%s findings=%s"
                  % (rep["status"], rep["acceptable"], rep["event_count"],
                     rep["findings"]),
                  rep["status"] == "UNKNOWN" and not rep["acceptable"]
                  and rep["event_count"] is None
                  and "EXPECTED_HEAD_UNAVAILABLE" in rep["findings"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac_l04_mutations():
    """Delete / truncate / reorder / insert / rewrite any persisted event."""
    outcomes = []
    for name, mutate in (
        ("delete", lambda e: e[:-1]),
        ("truncate_all", lambda e: []),
        ("reorder", lambda e: [e[1], e[0]] + e[2:]),
        ("insert", lambda e: e[:2] + [copy.deepcopy(e[1])] + e[2:]),
        ("rewrite", lambda e: [dict(e[0], ACTOR_ROLE="ATTACKER")] + e[1:]),
    ):
        tmp = tempfile.mkdtemp()
        try:
            w, ctx, directory, registry = _built(tmp)
            _write(directory, mutate(_events(directory)))
            rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
            outcomes.append(not rep["acceptable"] and bool(rep["findings"]))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return _r("mutations_rejected=%d/5" % sum(outcomes), all(outcomes))


def ac_l05_field_mutations():
    """Mutate EACH canonical envelope field individually, REQUEST_ID
    included (the v0.8 commitment gap)."""
    fields = ["LEDGER_ID", "LEDGER_EPOCH", "SEQ", "EVENT_ID", "EVENT_TYPE",
              "DECISION_ID", "DECISION_FINGERPRINT", "ACTOR_ID", "ACTOR_ROLE",
              "AT", "RECORDED_AT", "REQUEST_ID", "PREV_EVENT_DIGEST"]
    rejected = 0
    for field in fields:
        tmp = tempfile.mkdtemp()
        try:
            w, ctx, directory, registry = _built(tmp)
            events = _events(directory)
            original = events[1][field]
            events[1][field] = 999 if isinstance(original, int) \
                else "MUTATED-VALUE"
            _write(directory, events)
            rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
            if not rep["acceptable"]:
                rejected += 1
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return _r("field_mutations_rejected=%d/%d" % (rejected, len(fields)),
              rejected == len(fields))


def ac_l06_checkpoint_arithmetic():
    """LAST_SEQ must equal EVENT_COUNT-1 and FIRST_SEQ must be 0."""
    outcomes = []
    for key, value in (("FIRST_SEQ", 1), ("LAST_SEQ", 99), ("EVENT_COUNT", 99)):
        tmp = tempfile.mkdtemp()
        try:
            w, ctx, directory, registry = _built(tmp)
            path = os.path.join(directory, core.CHECKPOINT_FILE)
            cp = json.loads(open(path).read())
            cp[key] = value
            open(path, "w").write(json.dumps(cp, indent=2, sort_keys=True))
            rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
            outcomes.append(not rep["acceptable"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return _r("arithmetic_rejected=%d/3" % sum(outcomes), all(outcomes))


def ac_l07_verification_material_is_non_signing():
    """QA holding the verification material AND write access must not be
    able to produce a valid checkpoint for changed bytes."""
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _built(tmp)
        verifier = ctx.verification_material()
        has_sign = any(hasattr(verifier, name)
                       for name in ("sign", "_key", "key", "signer"))
        # attacker rewrites an event and tries to re-sign with what it holds
        events = _events(directory)
        events[0]["ACTOR_ROLE"] = "ATTACKER"
        events[0].pop("EVENT_DIGEST", None)
        events[0]["EVENT_DIGEST"] = core.event_digest(events[0])
        _write(directory, events)
        rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
        return _r("verifier_can_sign=%s changed_bytes_acceptable=%s"
                  % (has_sign, rep["acceptable"]),
                  not has_sign and not rep["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- R: source identity / transactional ----------------------------------

def ac_r01_no_memory_input():
    """No authoritative API accepts a caller-owned in-memory ledger."""
    import inspect
    params = set(inspect.signature(LC.reconcile).parameters)
    forbidden = params & {"ledger", "events", "snapshot", "in_memory",
                          "event_list"}
    core_params = set(inspect.signature(core.verify_and_load).parameters)
    forbidden |= core_params & {"ledger", "events", "snapshot"}
    return _r("forbidden_params=%s" % sorted(forbidden), not forbidden)


def ac_r02_same_count_different_bytes():
    """Same event count, different canonical bytes -> rejected."""
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _built(tmp)
        events = _events(directory)
        events[3]["PAYLOAD"]["REMOTE_REF"] = "refs/heads/OTHER"
        _write(directory, events)
        rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
        real = [f for f in rep["findings"] if f != "KEY_CUSTODY_NOT_RATIFIED"]
        return _r("acceptable=%s real_findings=%s" % (rep["acceptable"],
                                                      real[:2]),
                  not rep["acceptable"] and bool(real))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac_r03_failure_injection():
    """Inject failure at readback: no state advance, next valid call works."""
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _env(tmp)
        d = F.decision()
        w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                       "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z", "R0",
                       {"DECISION_SNAPSHOT": d})
        before = w.state_fingerprint()
        # rejected intent (duplicate event id) must not advance anything
        try:
            w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "E0", d, "B",
                           "B", "2026-08-20T11:00:01Z",
                           "2026-08-20T11:00:01Z", "R1",
                           {"CHECKOUT_SHA": d["TARGET_COMMIT"],
                            "CLEAN_STATE": "CLEAN"})
        except core.LedgerError:
            pass
        mid = w.state_fingerprint()
        # semantic reject must not advance anything either
        try:
            w.append_event(core.PUSH_SUCCESS, "EX", d, "B", "B",
                           "2026-08-20T11:00:03Z", "2026-08-20T11:00:03Z",
                           "RX", {"ATTEMPT_ID": "GHOST",
                                  "RESULT_COMMIT_SHA": d["TARGET_COMMIT"],
                                  "REMOTE_REF": "refs/heads/" + d["BRANCH"]})
        except core.LedgerError:
            pass
        after = w.state_fingerprint()
        # a subsequent valid call must still succeed, no restart
        w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "E1", d, "B", "B",
                       "2026-08-20T11:00:01Z", "2026-08-20T11:00:01Z", "R1",
                       {"CHECKOUT_SHA": d["TARGET_COMMIT"],
                        "CLEAN_STATE": "CLEAN"})
        rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
        ok = accepted_modulo_custody(rep)
        return _r("no_advance=%s next_valid_ok=%s"
                  % (before == mid == after, ok),
                  before == mid == after and ok)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- B: binding -----------------------------------------------------------

def ac_b01_remote_ref():
    """Wrong / aliased / empty REMOTE_REF in every applicable phase.

    Each probe builds the exact valid prerequisite chain first and mutates
    ONLY the REMOTE_REF, so a rejection is attributable to
    REMOTE_REF_MISMATCH and nothing else. (An earlier version of this case
    reused an already-terminated attempt and therefore passed for the wrong
    reason; caught by mutation-testing the suite.)"""
    outcomes = []
    details = []
    for bad in ("refs/heads/ATTACKER", "ATTACKER",
                "refs/heads/" + F.BRANCH + "/extra"):
        for phase in (core.PUSH_SUCCESS, core.REMOTE_BRANCH_CREATION,
                      core.REMOTE_OBSERVATION):
            tmp = tempfile.mkdtemp()
            try:
                w, ctx, directory, registry = _env(tmp)
                d = F.decision()
                good = "refs/heads/" + d["BRANCH"]
                commit = d["TARGET_COMMIT"]
                w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                               F._t(0), F._t(0), "R0",
                               {"DECISION_SNAPSHOT": d})
                w.append_event(core.PUSH_ATTEMPT, "E2", d, "B", "B",
                               F._t(2), F._t(2), "R2",
                               {"ATTEMPT_ID": "ATT-1", "ATTEMPT_NONCE": "N1",
                                "ATTEMPT_INDEX": 1,
                                "AUTH_MECHANISM_CLASS": "HTTPS",
                                "ENDED_AT": F._t(3)})
                if phase is core.PUSH_SUCCESS:
                    payload = {"ATTEMPT_ID": "ATT-1",
                               "RESULT_COMMIT_SHA": commit,
                               "REMOTE_REF": bad}
                else:
                    # valid success first, so only REMOTE_REF is wrong below
                    w.append_event(core.PUSH_SUCCESS, "E3", d, "B", "B",
                                   F._t(3), F._t(3), "R3",
                                   {"ATTEMPT_ID": "ATT-1",
                                    "RESULT_COMMIT_SHA": commit,
                                    "REMOTE_REF": good})
                    if phase is core.REMOTE_BRANCH_CREATION:
                        payload = {"SUCCESS_ID": "E3", "RESULT_SHA": commit,
                                   "REMOTE_REF": bad,
                                   "CREATE_OR_UPDATE": "CREATE"}
                    else:
                        w.append_event(core.REMOTE_BRANCH_CREATION, "E4", d,
                                       "R", "R", F._t(4), F._t(4), "R4",
                                       {"SUCCESS_ID": "E3",
                                        "RESULT_SHA": commit,
                                        "REMOTE_REF": good,
                                        "CREATE_OR_UPDATE": "CREATE"})
                        payload = {"BRANCH_EVENT_ID": "E4",
                                   "OBSERVED_SHA": commit,
                                   "REMOTE_REF": bad, "READ_ONLY": True}
                try:
                    w.append_event(phase, "EBAD", d, "A", "A", F._t(5),
                                   F._t(5), "RBAD", payload)
                    outcomes.append(False)
                    details.append("%s/%s ACCEPTED" % (phase, bad))
                except core.LedgerError as error:
                    isolated = "REMOTE_REF_MISMATCH" in str(error)
                    outcomes.append(isolated)
                    if not isolated:
                        details.append("%s/%s wrong-reason:%s"
                                       % (phase, bad, str(error)[:40]))
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    return _r("remote_ref_isolated_rejects=%d/%d %s"
              % (sum(outcomes), len(outcomes), details[:2]), all(outcomes))


def ac_b02_stale_success_id():
    """Nonexistent / future-sequence / wrong-type / reused SUCCESS_ID."""
    outcomes = []
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _built(tmp)
        d = F.decision()
        ref = "refs/heads/" + d["BRANCH"]
        for label, success_id in (("ghost", "NEVER-EXISTED"),
                                  ("wrong_type", "E2"),
                                  ("self_future", "EZ9"),
                                  ("reused", "E3")):
            try:
                w.append_event(core.REMOTE_BRANCH_CREATION, "EB-" + label, d,
                               "R", "R", "2026-08-20T11:00:08Z",
                               "2026-08-20T11:00:08Z", "RB-" + label,
                               {"SUCCESS_ID": success_id,
                                "RESULT_SHA": d["TARGET_COMMIT"],
                                "REMOTE_REF": ref,
                                "CREATE_OR_UPDATE": "CREATE"})
                outcomes.append(False)
            except core.LedgerError:
                outcomes.append(True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return _r("stale_success_rejected=%d/%d" % (sum(outcomes), len(outcomes)),
              all(outcomes))


def ac_b03_tuple_field_mutation():
    """Mutate/omit each target-tuple representation."""
    refused = 0
    for field in core.TARGET_TUPLE_FIELDS:
        tmp = tempfile.mkdtemp()
        try:
            w, ctx, directory, registry = _env(tmp)
            d = F.decision()
            w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                           "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
                           "R0", {"DECISION_SNAPSHOT": d})
            broken = dict(d); broken[field] = "MUTATED"
            try:
                w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "E1", broken,
                               "B", "B", "2026-08-20T11:00:01Z",
                               "2026-08-20T11:00:01Z", "R1",
                               {"CHECKOUT_SHA": broken["TARGET_COMMIT"],
                                "CLEAN_STATE": "CLEAN"})
            except core.LedgerError:
                refused += 1
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return _r("tuple_mutations_refused=%d/%d"
              % (refused, len(core.TARGET_TUPLE_FIELDS)),
              refused == len(core.TARGET_TUPLE_FIELDS))


def ac_b04_snapshot_mutation():
    """Mutate the stored snapshot while retaining ID/fingerprint."""
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _built(tmp)
        events = _events(directory)
        events[0]["PAYLOAD"]["DECISION_SNAPSHOT"]["ATTEMPT_LIMIT"] = 99
        _write(directory, events)
        rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
        return _r("acceptable=%s findings=%s" % (rep["acceptable"],
                                                 rep["findings"][:2]),
                  not rep["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac_b06_payload_schema():
    """Unknown/extra key, missing key, wrong exact type, subclass."""
    outcomes = []
    class S(str):
        pass
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _env(tmp)
        d = F.decision()
        w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                       "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z", "R0",
                       {"DECISION_SNAPSHOT": d})
        for label, payload in (
            ("extra", {"CHECKOUT_SHA": d["TARGET_COMMIT"],
                       "CLEAN_STATE": "CLEAN", "SMUGGLED": "x"}),
            ("missing", {"CHECKOUT_SHA": d["TARGET_COMMIT"]}),
            ("wrong_type", {"CHECKOUT_SHA": 123, "CLEAN_STATE": "CLEAN"}),
            ("subclass", {"CHECKOUT_SHA": S(d["TARGET_COMMIT"]),
                          "CLEAN_STATE": "CLEAN"}),
        ):
            try:
                w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "E-" + label,
                               d, "B", "B", "2026-08-20T11:00:01Z",
                               "2026-08-20T11:00:01Z", "R-" + label, payload)
                outcomes.append(False)
            except core.LedgerError:
                outcomes.append(True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return _r("schema_rejected=%d/%d" % (sum(outcomes), len(outcomes)),
              all(outcomes))


def ac_b07_qa_consumption_binding():
    """QA consumption claiming a different package/manifest/commit."""
    outcomes = []
    for key in ("CONSUMED_COMMIT", "CONSUMED_PACKAGE_SHA",
                "CONSUMED_MANIFEST_SHA"):
        tmp = tempfile.mkdtemp()
        try:
            w, ctx, directory, registry = _built(tmp)
            d = F.decision()
            payload = {"OBSERVATION_ID": "E5",
                       "CONSUMED_COMMIT": d["TARGET_COMMIT"],
                       "CONSUMED_PACKAGE_SHA": d["PACKAGE_SHA"],
                       "CONSUMED_MANIFEST_SHA": d["TRANSPORT_MANIFEST_SHA"],
                       "AUTHORITY_BINDING_STATUS": "BLOCKED"}
            payload[key] = "DIFFERENT"
            try:
                w.append_event(core.QA_CONSUMPTION, "EQ", d, "QA",
                               "INDEPENDENT", "2026-08-20T11:00:08Z",
                               "2026-08-20T11:00:08Z", "RQ", payload)
                outcomes.append(False)
            except core.LedgerError:
                outcomes.append(True)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return _r("qa_binding_rejected=%d/3" % sum(outcomes), all(outcomes))


# --- T: time --------------------------------------------------------------

def ac_t01_skew_boundary():
    """Exact allowed boundary passes; one second beyond skew is rejected."""
    tmp = tempfile.mkdtemp()
    try:
        signer = core.OwnerSigner(F.FIXTURE_KEY, F.FIXTURE_KEY_ID)
        registry = core.OwnerWitnessRegistry()
        now = "2026-08-20T12:00:00Z"
        ctx = POL.OwnerVerificationContext(
            witness_provider=registry.current_head,
            trusted_now_provider=lambda: now,
            max_future_skew_seconds=POL.POLICY_FREEZE[
                "MAX_FUTURE_SKEW_SECONDS"],
            canonical_ref_builder=POL.canonical_ref_from_freeze,
            verification_material=signer.verifier(), ratified=True)
        directory = os.path.join(tmp, "artifact")
        w = core.WitnessedLedgerWriter(F.LEDGER_ID, F.EPOCH, signer, registry,
                                       ctx, directory, "2026-08-20T11:00:00Z")
        # boundary: now + 300s exactly (frozen skew) -> allowed
        at_ok = "2026-08-20T12:05:00Z"
        d_ok = F.decision(valid_from="2026-08-20T11:00:00Z",
                          valid_until="2026-08-20T13:00:00Z")
        ok = True
        try:
            w.append_event(core.DECISION_BOUND, "E0", d_ok, "CEO", "CEO",
                           at_ok, at_ok, "R0", {"DECISION_SNAPSHOT": d_ok})
        except core.LedgerError:
            ok = False
        # one second beyond the frozen skew -> rejected
        beyond = "2026-08-20T12:05:01Z"
        try:
            w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "E1", d_ok, "B",
                           "B", beyond, beyond, "R1",
                           {"CHECKOUT_SHA": d_ok["TARGET_COMMIT"],
                            "CLEAN_STATE": "CLEAN"})
            beyond_rejected = False
        except core.LedgerError:
            beyond_rejected = True
        return _r("boundary_allowed=%s beyond_rejected=%s"
                  % (ok, beyond_rejected), ok and beyond_rejected)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac_t03_window_and_causality():
    """Reversed window, event outside window, AT>RECORDED_AT, causal
    inversion."""
    outcomes = []
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _env(tmp)
        # reversed decision window is unbindable at construction
        reversed_window = F.decision(valid_from="2026-08-21T11:00:00Z",
                                     valid_until="2026-08-20T11:00:00Z")
        d = F.decision()
        w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                       "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z", "R0",
                       {"DECISION_SNAPSHOT": d})
        try:
            w.append_event(core.DECISION_BOUND, "EW", reversed_window, "CEO",
                           "CEO", "2026-08-20T11:00:01Z",
                           "2026-08-20T11:00:01Z", "RW",
                           {"DECISION_SNAPSHOT": reversed_window})
            outcomes.append(False)
        except core.LedgerError:
            outcomes.append(True)
        # event outside the decision window (after VALID_UNTIL)
        try:
            w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "EO", d, "B",
                           "B", "2026-08-22T11:00:00Z",
                           "2026-08-22T11:00:00Z", "RO",
                           {"CHECKOUT_SHA": d["TARGET_COMMIT"],
                            "CLEAN_STATE": "CLEAN"})
            outcomes.append(False)
        except core.LedgerError:
            outcomes.append(True)
        # causal inversion: earlier AT than the preceding event
        try:
            w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "EC", d, "B",
                           "B", "2026-08-20T10:00:00Z",
                           "2026-08-20T10:00:00Z", "RC",
                           {"CHECKOUT_SHA": d["TARGET_COMMIT"],
                            "CLEAN_STATE": "CLEAN"})
            outcomes.append(False)
        except core.LedgerError:
            outcomes.append(True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return _r("temporal_rejected=%d/%d" % (sum(outcomes), len(outcomes)),
              all(outcomes))


# --- M: malformed containment --------------------------------------------

def ac_t04_window_isolated():
    """Isolate EVENT_OUTSIDE_DECISION_WINDOW.

    The event is in the PAST relative to trusted now (so no future-skew
    finding can fire) and causally after the decision event (so no causal
    inversion can fire). The only violated equation is
    VALID_FROM <= AT < VALID_UNTIL.

    Note on FUTURE_TIMESTAMP:AT: it cannot be isolated by construction,
    because the conjunctive equation AT <= RECORDED_AT means any AT beyond
    skew forces RECORDED_AT beyond skew too. It is retained as defence in
    depth, not as an independently reachable finding.
    """
    tmp = tempfile.mkdtemp()
    try:
        signer = core.OwnerSigner(F.FIXTURE_KEY, F.FIXTURE_KEY_ID)
        registry = core.OwnerWitnessRegistry()
        now = "2026-08-20T20:00:00Z"          # well after both timestamps
        ctx = POL.OwnerVerificationContext(
            witness_provider=registry.current_head,
            trusted_now_provider=lambda: now,
            max_future_skew_seconds=POL.POLICY_FREEZE[
                "MAX_FUTURE_SKEW_SECONDS"],
            canonical_ref_builder=POL.canonical_ref_from_freeze,
            verification_material=signer.verifier(), ratified=True)
        directory = os.path.join(tmp, "artifact")
        w = core.WitnessedLedgerWriter(F.LEDGER_ID, F.EPOCH, signer, registry,
                                       ctx, directory, "2026-08-20T11:00:00Z")
        d = F.decision(valid_from="2026-08-20T11:00:00Z",
                       valid_until="2026-08-20T11:00:30Z")
        w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                       "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z", "R0",
                       {"DECISION_SNAPSHOT": d})
        # 11:00:40 — past (no skew finding), after E0 (no causal finding),
        # but >= VALID_UNTIL.
        try:
            w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "E1", d, "B",
                           "B", "2026-08-20T11:00:40Z",
                           "2026-08-20T11:00:40Z", "R1",
                           {"CHECKOUT_SHA": d["TARGET_COMMIT"],
                            "CLEAN_STATE": "CLEAN"})
            return _r("outside_window ACCEPTED", False)
        except core.LedgerError as error:
            isolated = "EVENT_OUTSIDE_DECISION_WINDOW" in str(error)
            return _r("rejected=%s isolated=%s"
                      % (str(error)[:60], isolated), isolated)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac_m01_all_files_malformed():
    """Every file, every malformation class, typed finding, no exception."""
    bodies = ["{ not json", '"scalar"', "[1,2]", '{"a":1,"a":2}',
              '{"a": NaN}', "\x00\x01binary"]
    contained = 0
    total = 0
    for filename in (core.CHECKPOINT_FILE, core.EVENTS_FILE,
                     core.ANCHOR_FILE):
        for body in bodies:
            total += 1
            tmp = tempfile.mkdtemp()
            try:
                w, ctx, directory, registry = _built(tmp)
                open(os.path.join(directory, filename), "w").write(body)
                try:
                    rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
                    if not rep["acceptable"] and rep["findings"]:
                        contained += 1
                except Exception:
                    pass
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    return _r("contained=%d/%d" % (contained, total), contained == total)


def ac_m03_recovery():
    """After every malformed case a valid artifact verifies again."""
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _built(tmp)
        path = os.path.join(directory, core.CHECKPOINT_FILE)
        good = open(path).read()
        for body in ("{ broken", '"scalar"', "[]"):
            open(path, "w").write(body)
            LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
            open(path, "w").write(good)
            if not accepted_modulo_custody(
                    LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)):
                return _r("recovery_failed", False)
        return _r("recovered_after_each=True", True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- P: positive control + policy gate -----------------------------------

def ac_p01_positive_control():
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _built(tmp)
        rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH,
                           summary={"TOTAL_REMOTE_PUSH_ATTEMPT_COUNT": 1,
                                    "SUCCESSFUL_REMOTE_PUSH_COUNT": 1,
                                    "EXTERNAL_WRITE_COUNT": 1})
        return _r("authenticated=%s structurally_verified=%s "
                  "acceptable=%s (custody withheld) authority=%s p4=%s"
                  % (rep["authenticated"], rep["structurally_verified"],
                     rep["acceptable"], rep["AUTHORITY_EFFECT"], rep["P4"]),
                  rep["authenticated"] and accepted_modulo_custody(rep)
                  and rep["AUTHORITY_EFFECT"] == "NONE"
                  and rep["LIVE_GDM_AUTHORITY_BINDING"] == "BLOCKED"
                  and rep["P4"] == "FROZEN")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac_policy_gate():
    """The CEO freeze records KEY_CUSTODY_MODEL = NOT_RATIFIED with
    disposition FAIL_CLOSED. A structurally perfect artifact must therefore
    still be unacceptable, and the ONLY outstanding finding must be that
    withheld decision — no other finding may hide behind it."""
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _built(tmp)
        rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
        blockers = ctx.acceptance_blockers()
        return _r("structurally_verified=%s acceptable=%s findings=%s "
                  "blockers=%s"
                  % (rep["structurally_verified"], rep["acceptable"],
                     rep["findings"], blockers),
                  rep["structurally_verified"] is True
                  and rep["acceptable"] is False
                  and rep["findings"] == ["KEY_CUSTODY_NOT_RATIFIED"]
                  and blockers == ["KEY_CUSTODY_NOT_RATIFIED"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac_clock_explicit_required():
    """Decision 4 is CLOCK_POLICY = EXPLICIT_REQUIRED. Withholding the clock
    must fail closed, and NO process-time fallback may appear."""
    tmp = tempfile.mkdtemp()
    try:
        signer = core.OwnerSigner(F.FIXTURE_KEY, F.FIXTURE_KEY_ID)
        registry = core.OwnerWitnessRegistry()
        ctx = POL.frozen_owner_context(registry, signer.verifier(), None)
        missing = ctx.missing()
        return _r("trusted_now=%r missing=%s" % (ctx.trusted_now(), missing),
                  ctx.trusted_now() is None
                  and "CLOCK_POLICY_UNAVAILABLE:TRUSTED_NOW" in missing)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ac_policy_freeze_violation():
    """A caller-chosen skew that disagrees with the frozen 300 is not a
    policy choice a caller gets to make."""
    signer = core.OwnerSigner(F.FIXTURE_KEY, F.FIXTURE_KEY_ID)
    registry = core.OwnerWitnessRegistry()
    ctx = POL.OwnerVerificationContext(
        witness_provider=registry.current_head,
        trusted_now_provider=lambda: F.FIXTURE_TRUSTED_NOW,
        max_future_skew_seconds=99999,
        canonical_ref_builder=POL.canonical_ref_from_freeze,
        verification_material=signer.verifier(), ratified=True)
    missing = ctx.missing()
    return _r("missing=%s" % missing,
              "POLICY_FREEZE_VIOLATION:MAX_FUTURE_SKEW_SECONDS" in missing)


def ac_single_use_decision():
    """Decision 5 is VALIDITY_INTERVAL = SINGLE_USE. A second attempt under
    the same decision must be refused EVEN WITH RETRY_ENTITLED — a retry
    always requires a new decision."""
    outcomes = []
    for retry in (core.RETRY_FORBIDDEN, core.RETRY_ENTITLED):
        tmp = tempfile.mkdtemp()
        try:
            w, ctx, directory, registry = _env(tmp)
            d = F.decision(retry=retry)
            w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                           F._t(0), F._t(0), "R0", {"DECISION_SNAPSHOT": d})
            w.append_event(core.PUSH_ATTEMPT, "E1", d, "B", "B", F._t(1),
                           F._t(1), "R1",
                           {"ATTEMPT_ID": "ATT-1", "ATTEMPT_NONCE": "N1",
                            "ATTEMPT_INDEX": 1,
                            "AUTH_MECHANISM_CLASS": "HTTPS",
                            "ENDED_AT": F._t(2)})
            w.append_event(core.PUSH_FAILURE, "E2", d, "B", "B", F._t(2),
                           F._t(2), "R2",
                           {"ATTEMPT_ID": "ATT-1", "FAILURE_CLASS": "AUTH"})
            try:
                w.append_event(core.PUSH_ATTEMPT, "E3", d, "B", "B", F._t(3),
                               F._t(3), "R3",
                               {"ATTEMPT_ID": "ATT-2",
                                "ATTEMPT_NONCE": "N2", "ATTEMPT_INDEX": 2,
                                "AUTH_MECHANISM_CLASS": "HTTPS",
                                "ENDED_AT": F._t(4)})
                outcomes.append(False)
            except core.LedgerError as error:
                outcomes.append("DECISION_ALREADY_CONSUMED" in str(error))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    # a NEW decision does authorise the retry
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _env(tmp)
        d1 = F.decision(decision_id="DEC-1")
        d2 = F.decision(decision_id="DEC-2")
        w.append_event(core.DECISION_BOUND, "E0", d1, "CEO", "CEO", F._t(0),
                       F._t(0), "R0", {"DECISION_SNAPSHOT": d1})
        w.append_event(core.PUSH_ATTEMPT, "E1", d1, "B", "B", F._t(1),
                       F._t(1), "R1",
                       {"ATTEMPT_ID": "ATT-1", "ATTEMPT_NONCE": "N1",
                        "ATTEMPT_INDEX": 1, "AUTH_MECHANISM_CLASS": "HTTPS",
                        "ENDED_AT": F._t(2)})
        w.append_event(core.PUSH_FAILURE, "E2", d1, "B", "B", F._t(2),
                       F._t(2), "R2",
                       {"ATTEMPT_ID": "ATT-1", "FAILURE_CLASS": "AUTH"})
        w.append_event(core.DECISION_BOUND, "E3", d2, "CEO", "CEO", F._t(3),
                       F._t(3), "R3", {"DECISION_SNAPSHOT": d2})
        w.append_event(core.PUSH_ATTEMPT, "E4", d2, "B", "B", F._t(4),
                       F._t(4), "R4",
                       {"ATTEMPT_ID": "ATT-2", "ATTEMPT_NONCE": "N2",
                        "ATTEMPT_INDEX": 1, "AUTH_MECHANISM_CLASS": "HTTPS",
                        "ENDED_AT": F._t(5)})
        new_decision_ok = True
    except core.LedgerError:
        new_decision_ok = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return _r("same_decision_refused=%s new_decision_allowed=%s"
              % (outcomes, new_decision_ok),
              all(outcomes) and new_decision_ok)


def ac_canonical_ref_frozen():
    """Decision 6 freezes refs/heads/<branch>. Aliases and malformed
    branches yield no canonical ref at all."""
    good = POL.canonical_ref_from_freeze("remote", "main") == "refs/heads/main"
    bad = [POL.canonical_ref_from_freeze("remote", b)
           for b in ("", "/lead", "trail/", "a\nb")]
    subclass = POL.canonical_ref_from_freeze(
        "remote", type("S", (str,), {})("main"))
    return _r("good=%s bad_all_none=%s subclass=%r"
              % (good, all(x is None for x in bad), subclass),
              good and all(x is None for x in bad) and subclass is None)


def ac_fresh_process():
    """Fresh-process verification reproduces the snapshot digest."""
    tmp = tempfile.mkdtemp()
    try:
        w, ctx, directory, registry = _built(tmp)
        rep = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
        witness = registry.current_head(F.LEDGER_ID, F.EPOCH)
        code = (
            "import sys,json; sys.path.insert(0, %r);\n"
            "import evidence_core_v09 as core, policy_v09 as POL;\n"
            "signer = core.OwnerSigner(%r, %r);\n"
            "reg = core.OwnerWitnessRegistry(); reg.publish(%r);\n"
            "ctx = POL.OwnerVerificationContext(witness_provider=reg.current_head,\n"
            "  trusted_now_provider=lambda: %r, max_future_skew_seconds=300,\n"
            "  canonical_ref_builder=POL.canonical_ref_from_freeze,\n"
            "  verification_material=signer.verifier(), ratified=True);\n"
            "rep, snap = core.verify_and_load(%r, ctx, %r, %r);\n"
            "print(rep['structurally_verified']); print(snap.snapshot_digest)"
            % (os.path.dirname(os.path.abspath(__file__)), F.FIXTURE_KEY,
               F.FIXTURE_KEY_ID, witness, ctx.trusted_now(), directory,
               F.LEDGER_ID, F.EPOCH))
        proc = subprocess.run([sys.executable, "-c", code],
                              capture_output=True, text=True)
        out = proc.stdout.split()
        ok = (proc.returncode == 0 and len(out) == 2 and out[0] == "True"
              and out[1] == rep["snapshot_digest"])
        return _r("fresh_process_match=%s" % ok, ok)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


V09_ADVERSARIAL_CASES = [
    ("V09AC-L01", "witness unavailable -> UNKNOWN/null count", ac_l01_no_witness),
    ("V09AC-L04", "delete/truncate/reorder/insert/rewrite", ac_l04_mutations),
    ("V09AC-L05", "each canonical field incl REQUEST_ID", ac_l05_field_mutations),
    ("V09AC-L06", "checkpoint arithmetic", ac_l06_checkpoint_arithmetic),
    ("V09AC-L07", "verification material is non-signing",
     ac_l07_verification_material_is_non_signing),
    ("V09AC-R01", "no caller-owned event input accepted", ac_r01_no_memory_input),
    ("V09AC-R02", "same count, different bytes", ac_r02_same_count_different_bytes),
    ("V09AC-R03", "failure injection: no partial state", ac_r03_failure_injection),
    ("V09AC-B01", "REMOTE_REF mismatch every phase", ac_b01_remote_ref),
    ("V09AC-B02", "stale/ghost/reused SUCCESS_ID", ac_b02_stale_success_id),
    ("V09AC-B03", "each target-tuple field mutation", ac_b03_tuple_field_mutation),
    ("V09AC-B04", "stored snapshot mutation", ac_b04_snapshot_mutation),
    ("V09AC-B06", "payload schema: extra/missing/type/subclass",
     ac_b06_payload_schema),
    ("V09AC-B07", "QA consumption binding mismatch", ac_b07_qa_consumption_binding),
    ("V09AC-T01", "skew boundary and one second beyond", ac_t01_skew_boundary),
    ("V09AC-T03", "window and causal inversions", ac_t03_window_and_causality),
    ("V09AC-T04", "decision-window equation isolated", ac_t04_window_isolated),
    ("V09AC-M01", "every file, every malformation", ac_m01_all_files_malformed),
    ("V09AC-M03", "recovery after each malformed case", ac_m03_recovery),
    ("V09AC-P01", "valid positive control", ac_p01_positive_control),
    ("V09X-POL", "key custody withheld -> never acceptable", ac_policy_gate),
    ("V09X-CLOCK", "clock explicitly required, no fallback",
     ac_clock_explicit_required),
    ("V09X-FREEZE", "caller cannot override frozen skew",
     ac_policy_freeze_violation),
    ("V09X-SINGLE", "SINGLE_USE decision; retry needs a new decision",
     ac_single_use_decision),
    ("V09X-REF", "canonical ref format frozen", ac_canonical_ref_frozen),
    ("V09X-FRESH", "fresh-process snapshot digest match", ac_fresh_process),
]
