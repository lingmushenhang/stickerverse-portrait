"""Dedicated regressions for the six Codex v0.9 handoff failures.

Each reproduces the EXACT v0.8 attack against the v0.9 trust core and proves
it is closed. Builder evidence only. NOT Independent QA.

  V09-LEDGER-001  LEDGER_MUTATION_BYPASS
  V09-SOURCE-001  PERSISTED_READBACK_MISMATCH_ACCEPTED
  V09-BIND-001    DECISION_BINDING_BYPASS
  V09-REPLAY-001  DECISION_REPLAY_ACCEPTED
  V09-TIME-001    TIMESTAMP_VALIDATION_BYPASS
  V09-PARSE-001   MALFORMED_CHECKPOINT_FAILURE
"""

import copy
import json
import os
import shutil
import tempfile

import evidence_core_v09 as core
import lifecycle_v09 as LC
import fixtures_v09 as F
import policy_v09 as POL

RAT = True   # regressions run under a ratified context so that a rejection
             # is attributable to the attack, not to the policy gate.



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


def v09_ledger_001():
    """Coherent 3-file rollback to a genuine earlier signed prefix, with the
    expected head NOT supplied by the caller. v0.8 accepted this
    (acceptable=True, count=2). v0.9 must reject via the EXTERNAL witness."""
    tmp = tempfile.mkdtemp(prefix="v09L")
    try:
        w, ctx, directory, registry = F.new_environment(tmp, ratified=RAT)
        d = F.decision()
        w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                       "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
                       "R0", {"DECISION_SNAPSHOT": d})
        w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "E1", d, "B", "B",
                       "2026-08-20T11:00:01Z", "2026-08-20T11:00:01Z", "R1",
                       {"CHECKOUT_SHA": d["TARGET_COMMIT"],
                        "CLEAN_STATE": "CLEAN"})
        # snapshot the genuine earlier signed triplet
        early = os.path.join(tmp, "early")
        shutil.copytree(directory, early)
        base = accepted_modulo_custody(
            LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH))
        # advance the ledger (witness advances with it)
        w.append_event(core.PUSH_ATTEMPT, "E2", d, "B", "B",
                       "2026-08-20T11:00:02Z", "2026-08-20T11:00:02Z", "R2",
                       {"ATTEMPT_ID": "ATT-1", "ATTEMPT_NONCE": "N1",
                        "ATTEMPT_INDEX": 1, "AUTH_MECHANISM_CLASS": "HTTPS",
                        "ENDED_AT": "2026-08-20T11:00:03Z"})
        # ATTACK: roll ALL THREE files back to the genuine earlier prefix
        for name in os.listdir(early):
            shutil.copyfile(os.path.join(early, name),
                            os.path.join(directory, name))
        after = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
        rollback = any(f.startswith("CHECKPOINT_ROLLBACK")
                       for f in after["findings"])
        after_bad = not accepted_modulo_custody(after)
        return _r("base=%s rolled_back_acceptable=%s findings=%s"
                  % (base, after["acceptable"], after["findings"]),
                  base and after_bad and rollback)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def v09_ledger_001b():
    """Same-length alternate signed fork must fail on digest/generation,
    not merely on LAST_SEQ (V09-AC-L03)."""
    tmp = tempfile.mkdtemp(prefix="v09Lf")
    try:
        w, ctx, directory, registry = F.new_environment(tmp, ratified=RAT)
        d = F.decision()
        w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                       "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z", "R0",
                       {"DECISION_SNAPSHOT": d})
        # build an alternate ledger of the SAME length under the same signer
        tmp2 = tempfile.mkdtemp(prefix="v09Lf2")
        w2, ctx2, dir2, reg2 = F.new_environment(tmp2, ratified=RAT)
        d2 = F.decision(decision_id="DEC-FORK")
        w2.append_event(core.DECISION_BOUND, "E0", d2, "CEO", "CEO",
                        "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z", "R0",
                        {"DECISION_SNAPSHOT": d2})
        # ATTACK: present the fork's artifact against the FIRST witness
        for name in os.listdir(dir2):
            shutil.copyfile(os.path.join(dir2, name),
                            os.path.join(directory, name))
        report = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
        fork = any("FORK" in f or "ROLLBACK" in f
                   for f in report["findings"])
        shutil.rmtree(tmp2, ignore_errors=True)
        return _r("fork_acceptable=%s findings=%s"
                  % (report["acceptable"], report["findings"]),
                  not report["acceptable"] and fork)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def v09_source_001():
    """PERSISTED_READBACK_MISMATCH: v0.8 authenticated directory A while
    evaluating an unrelated in-memory ledger B. v0.9 must offer NO API that
    accepts caller-owned events for authoritative reconciliation."""
    import inspect
    signature = inspect.signature(LC.reconcile)
    params = set(signature.parameters)
    # There must be no 'ledger'/'events'/'snapshot' input parameter.
    forbidden = params & {"ledger", "events", "snapshot", "in_memory"}
    tmp = tempfile.mkdtemp(prefix="v09S")
    try:
        w, ctx, directory, registry = F.new_environment(tmp, ratified=RAT)
        F.full_lifecycle(w, F.decision())
        report = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
        # the report binds the snapshot identity it actually verified
        bound = (report["snapshot_digest"] is not None
                 and report["checkpoint_digest"] is not None
                 and report["witness_generation"] is not None)
        return _r("reconcile_params=%s forbidden=%s snapshot_bound=%s"
                  % (sorted(params), sorted(forbidden), bound),
                  not forbidden and bound
                  and accepted_modulo_custody(report))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def v09_bind_001():
    """DECISION_BINDING_BYPASS: wrong REMOTE_REF, ghost SUCCESS_ID, and
    contradictory package identity. v0.8 accepted all three."""
    tmp = tempfile.mkdtemp(prefix="v09B")
    try:
        w, ctx, directory, registry = F.new_environment(tmp, ratified=RAT)
        d = F.decision()
        commit = d["TARGET_COMMIT"]
        w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                       "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z", "R0",
                       {"DECISION_SNAPSHOT": d})
        w.append_event(core.PUSH_ATTEMPT, "E1", d, "B", "B",
                       "2026-08-20T11:00:02Z", "2026-08-20T11:00:02Z", "R1",
                       {"ATTEMPT_ID": "ATT-1", "ATTEMPT_NONCE": "N1",
                        "ATTEMPT_INDEX": 1, "AUTH_MECHANISM_CLASS": "HTTPS",
                        "ENDED_AT": "2026-08-20T11:00:03Z"})
        # (a) wrong REMOTE_REF
        try:
            w.append_event(core.PUSH_SUCCESS, "EW", d, "B", "B",
                           "2026-08-20T11:00:03Z", "2026-08-20T11:00:03Z",
                           "RW", {"ATTEMPT_ID": "ATT-1",
                                  "RESULT_COMMIT_SHA": commit,
                                  "REMOTE_REF": "refs/heads/ATTACKER"})
            ref_refused = False
        except core.LedgerError as error:
            ref_refused = "REMOTE_REF_MISMATCH" in str(error)
        # (b) ghost SUCCESS_ID
        w.append_event(core.PUSH_SUCCESS, "E2", d, "B", "B",
                       "2026-08-20T11:00:03Z", "2026-08-20T11:00:03Z", "R2",
                       {"ATTEMPT_ID": "ATT-1", "RESULT_COMMIT_SHA": commit,
                        "REMOTE_REF": "refs/heads/" + d["BRANCH"]})
        try:
            w.append_event(core.REMOTE_BRANCH_CREATION, "EG", d, "R", "R",
                           "2026-08-20T11:00:04Z", "2026-08-20T11:00:04Z",
                           "RG", {"SUCCESS_ID": "GHOST-NEVER-EXISTED",
                                  "RESULT_SHA": commit,
                                  "REMOTE_REF": "refs/heads/" + d["BRANCH"],
                                  "CREATE_OR_UPDATE": "CREATE"})
            ghost_refused = False
        except core.LedgerError as error:
            ghost_refused = "STALE_SUCCESS_ID" in str(error)
        # (c) contradictory package identity in preparation
        try:
            w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "EP", d, "B",
                           "B", "2026-08-20T11:00:05Z",
                           "2026-08-20T11:00:05Z", "RP",
                           {"CHECKOUT_SHA": "TOTALLY-DIFFERENT",
                            "CLEAN_STATE": "CLEAN"})
            package_refused = False
        except core.LedgerError as error:
            package_refused = "PACKAGE_BINDING_MISMATCH" in str(error)
        # (d) an unknown payload key is a closed-schema violation
        try:
            w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "EX", d, "B",
                           "B", "2026-08-20T11:00:05Z",
                           "2026-08-20T11:00:05Z", "RX",
                           {"CHECKOUT_SHA": commit, "CLEAN_STATE": "CLEAN",
                            "PACKAGE_SHA": "SMUGGLED"})
            extra_refused = False
        except core.LedgerError as error:
            extra_refused = "PAYLOAD_SCHEMA_VIOLATION" in str(error)
        return _r("ref=%s ghost=%s package=%s extra_key=%s"
                  % (ref_refused, ghost_refused, package_refused,
                     extra_refused),
                  ref_refused and ghost_refused and package_refused
                  and extra_refused)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def v09_replay_001():
    """DECISION_REPLAY_ACCEPTED: old decision + new target, and a mutated
    stored snapshot retaining ID/fingerprint."""
    tmp = tempfile.mkdtemp(prefix="v09R")
    try:
        w, ctx, directory, registry = F.new_environment(tmp, ratified=RAT)
        d = F.decision()
        w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                       "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z", "R0",
                       {"DECISION_SNAPSHOT": d})
        # replay the decision onto every single tuple field
        refused = 0
        for index, field in enumerate(core.TARGET_TUPLE_FIELDS):
            replay = dict(d)
            replay[field] = "REPLAYED-VALUE"
            try:
                w.append_event(core.PUSH_ATTEMPT, "ER-%d" % index, replay,
                               "B", "B", "2026-08-20T11:00:02Z",
                               "2026-08-20T11:00:02Z", "RR-%d" % index,
                               {"ATTEMPT_ID": "A-%d" % index,
                                "ATTEMPT_NONCE": "N", "ATTEMPT_INDEX": 1,
                                "AUTH_MECHANISM_CLASS": "HTTPS",
                                "ENDED_AT": "2026-08-20T11:00:03Z"})
            except core.LedgerError:
                refused += 1
        # persisted decision snapshot mutated, ID/fingerprint retained
        F.full_lifecycle_ok = True
        path = os.path.join(directory, core.EVENTS_FILE)
        events = [json.loads(line) for line in open(path).read().splitlines()
                  if line.strip()]
        events[0]["PAYLOAD"]["DECISION_SNAPSHOT"]["TARGET_COMMIT"] = "EVIL"
        open(path, "w").write("\n".join(
            core._canonical(e).decode() for e in events) + "\n")
        report = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
        altered = any("EVENT_BYTES_CHANGED" in f
                      or "DECISION_SNAPSHOT_ALTERED" in f
                      for f in report["findings"])
        return _r("field_replays_refused=%d/%d snapshot_mutation_detected=%s"
                  % (refused, len(core.TARGET_TUPLE_FIELDS), altered),
                  refused == len(core.TARGET_TUPLE_FIELDS) and altered
                  and not report["acceptable"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def v09_time_001():
    """TIMESTAMP_VALIDATION_BYPASS: v0.8 accepted canonical year-2099 times.
    v0.9 must reject beyond the owner skew, and fail closed with no clock."""
    tmp = tempfile.mkdtemp(prefix="v09T")
    try:
        w, ctx, directory, registry = F.new_environment(tmp, ratified=RAT)
        future = F.decision(issued="2099-01-01T00:00:00Z",
                            valid_from="2099-01-01T00:00:00Z",
                            valid_until="2099-12-31T00:00:00Z")
        try:
            w.append_event(core.DECISION_BOUND, "E0", future, "CEO", "CEO",
                           "2099-01-01T00:00:00Z", "2099-01-01T00:00:00Z",
                           "R0", {"DECISION_SNAPSHOT": future})
            future_refused = False
        except core.LedgerError as error:
            future_refused = "FUTURE_TIMESTAMP" in str(error) \
                or "SEMANTIC_REJECT" in str(error)
        # AT after RECORDED_AT
        d = F.decision()
        w.append_event(core.DECISION_BOUND, "E0", d, "CEO", "CEO",
                       "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z", "R0",
                       {"DECISION_SNAPSHOT": d})
        try:
            w.append_event(core.LOCAL_TRANSPORT_PREPARATION, "E1", d, "B",
                           "B", "2026-08-20T11:00:09Z",
                           "2026-08-20T11:00:01Z", "R1",
                           {"CHECKOUT_SHA": d["TARGET_COMMIT"],
                            "CLEAN_STATE": "CLEAN"})
            inversion_refused = False
        except core.LedgerError as error:
            inversion_refused = "SEMANTIC_REJECT" in str(error)
        # no clock policy at all -> fail closed
        blind = POL.OwnerVerificationContext(
            witness_provider=registry.current_head,
            trusted_now_provider=None, max_future_skew_seconds=None,
            canonical_ref_builder=lambda r, b: "refs/heads/" + b,
            verification_material=ctx.verification_material(), ratified=True)
        blind_report = LC.reconcile(directory, blind, F.LEDGER_ID, F.EPOCH)
        clock_closed = (not blind_report["acceptable"]
                        and any("CLOCK_POLICY_UNAVAILABLE" in f
                                for f in blind_report["findings"]))
        return _r("future_refused=%s inversion_refused=%s clock_fail_closed=%s"
                  % (future_refused, inversion_refused, clock_closed),
                  future_refused and inversion_refused and clock_closed)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def v09_parse_001():
    """MALFORMED_CHECKPOINT_FAILURE: v0.8 raised JSONDecodeError and left a
    failed append partially applied. v0.9 must contain both."""
    tmp = tempfile.mkdtemp(prefix="v09P")
    try:
        w, ctx, directory, registry = F.new_environment(tmp, ratified=RAT)
        F.full_lifecycle(w, F.decision())
        good = accepted_modulo_custody(
            LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH))
        contained = 0
        probes = [
            (core.CHECKPOINT_FILE, "{ not json"),
            (core.CHECKPOINT_FILE, '"scalar"'),
            (core.EVENTS_FILE, "{ broken\n"),
            (core.ANCHOR_FILE, "{ broken\n"),
        ]
        original = {name: open(os.path.join(directory, name)).read()
                    for name, _ in probes if
                    os.path.exists(os.path.join(directory, name))}
        for name, body in probes:
            path = os.path.join(directory, name)
            saved = open(path).read() if os.path.exists(path) else None
            open(path, "w").write(body)
            try:
                report = LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH)
                if not accepted_modulo_custody(report) and \
                        report["findings"]:
                    contained += 1
            except Exception:
                pass          # an escape means NOT contained
            if saved is not None:
                open(path, "w").write(saved)
        # V09-AC-M03: a valid artifact verifies again afterwards
        recovered = accepted_modulo_custody(
            LC.reconcile(directory, ctx, F.LEDGER_ID, F.EPOCH))
        # partial-append containment: malformed anchor before append
        state_before = w.state_fingerprint()
        anchor_path = os.path.join(directory, core.ANCHOR_FILE)
        open(anchor_path, "w").write("{ malformed anchor\n")
        d = F.decision()
        try:
            w.append_event(core.QA_CONSUMPTION, "EZ", d, "QA", "INDEPENDENT",
                           "2026-08-20T11:00:07Z", "2026-08-20T11:00:07Z",
                           "RZ", {"OBSERVATION_ID": "E5",
                                  "CONSUMED_COMMIT": d["TARGET_COMMIT"],
                                  "CONSUMED_PACKAGE_SHA": d["PACKAGE_SHA"],
                                  "CONSUMED_MANIFEST_SHA":
                                      d["TRANSPORT_MANIFEST_SHA"],
                                  "AUTHORITY_BINDING_STATUS": "BLOCKED"})
        except Exception:
            pass
        state_after = w.state_fingerprint()
        no_partial = state_before == state_after
        return _r("contained=%d/%d recovered=%s no_partial_state=%s"
                  % (contained, len(probes), recovered, no_partial),
                  contained == len(probes) and good and recovered
                  and no_partial)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


V09_FAILURE_CASES = [
    ("V09-LEDGER-001", "LEDGER_MUTATION_BYPASS (coherent rollback)",
     v09_ledger_001),
    ("V09-LEDGER-001b", "same-length signed fork", v09_ledger_001b),
    ("V09-SOURCE-001", "PERSISTED_READBACK_MISMATCH_ACCEPTED",
     v09_source_001),
    ("V09-BIND-001", "DECISION_BINDING_BYPASS", v09_bind_001),
    ("V09-REPLAY-001", "DECISION_REPLAY_ACCEPTED", v09_replay_001),
    ("V09-TIME-001", "TIMESTAMP_VALIDATION_BYPASS", v09_time_001),
    ("V09-PARSE-001", "MALFORMED_CHECKPOINT_FAILURE", v09_parse_001),
]
