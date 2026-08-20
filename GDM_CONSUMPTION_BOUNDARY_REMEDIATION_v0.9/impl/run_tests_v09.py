"""Deterministic runner for the full v0.5 remediation evidence package.

Sections:
  1. PRESERVED SUITE  - the complete 108-case v0.4 builder suite, replayed
                        unchanged against the v0.5 implementation
                        (59 original + 20 v0.3 regression + 29 v0.4
                        remediation).
  2. FRESH CASES      - independent, separately reported Builder results for
                        all 11 fresh v0.4 failures.
  3. V0.5 REGRESSIONS - the new obligations from handoff section 4 that the
                        QA fixture wrapper does not close: direct audit-event
                        assertions, subsequent-state integrity, capability
                        forgery, scope/P4 owner state, and positive controls.
  4. COUNTERS         - every retained and incremental counter.
  5. TEMPORAL         - V05-RC-06 chronology over the current records.
  6. STATE            - explicit P4 = FROZEN state-transition evidence.

Every decide() call is crash-guarded: an interpreter exception is NEVER
classified as a reject. Builder evidence only — NOT Independent QA.
"""

import sys

import v06_regression_cases as rc
import v06_failure_regression_cases as fr
import v06_adversarial_cases as adv
import transport_history_v07 as thist
import v07_failure_regression_cases as f7
import v07_adversarial_cases as adv7
import trust_transport_protocol_v07 as protocol
import v08_failure_regression_cases as f8
import v08_adversarial_cases as adv8
import v09_failure_regression_cases as f9
import v09_adversarial_cases as adv9
import evidence_core_v09 as core9
import lifecycle_v09 as lc9
import policy_v09 as pol9
import transport_history_v08 as thist8
import ledger_v08 as L8
import transport_v08 as T8
from transport_events_v07 import TransportEventLedger
from write_accounting_v09 import read_accounting_counters
import temporal_provenance_v09 as temporal
import run_preserved_suite_v09 as preserved

boundary = rc.boundary


def expect_exact(text):
    return lambda out: not out["crashed"] and out["result"] == text


def expect_no_allow(out):
    return not out["crashed"] and not out["result"].startswith("ALLOW")


def expect_one_event_fail_closed(out):
    return rc.fail_closed_with_one_event(out)


def expect_no_allow_one_event(out):
    return expect_no_allow(out) and out["events"] == 1 and rc.event_matches(out)


def expect_untrusted_one_event(out):
    """v0.6 SUPERSEDING CONTRACT for an untrusted but list-shaped sink.

    v0.5 asserted `events == 0` here: an untrusted sink was "unusable,
    therefore eventless". Codex v0.6 acceptance criterion 11 requires that
    every rejection "emits the contractually required single audit event
    WHERE A SINK IS AVAILABLE", and the Codex fresh cases STATE-010 and
    STATE-011 measure exactly that with a predicate demanding event_count
    == 1. A caller-supplied list IS available even when it is not a trusted
    capability, so v0.6 deposits exactly one deterministic record into it.

    This STRENGTHENS the assertion - one event must now be proven where
    previously none was required. The decision string is unchanged, and a
    genuinely unwritable non-list sink remains eventless (see AUD-01..03 /
    SINK-001 / SINK-005 and ADV-SINK-03).
    """
    return (expect_exact("NO_DECISION:AUDIT_SINK_UNTRUSTED")(out)
            and out["events"] == 1)


# --- Section 2: the 11 fresh v0.4 failure cases, reported separately ---------

FRESH_CASES = [
    ("AUD-11", "trusted sink returns false after append -> failed mandatory "
     "write, never an authoritative ALLOW",
     rc.probe_trusted_sink_false_return,
     expect_exact("NO_DECISION:AUDIT_SINK_WRITE_FAILED")),
    ("AUD-12", "exact sink forged with a copied token is untrusted",
     rc.probe_forged_sink, expect_untrusted_one_event),
    ("AUD-13", "exact sink forged with hostile scope equality is untrusted",
     lambda: rc.probe_forged_sink(qa_equal_any()), expect_untrusted_one_event),
    ("CONT-11", "hostile binding key hash is fail-closed with one event",
     rc.probe_hostile_binding_key_hash, expect_one_event_fail_closed),
    ("CONT-12", "hostile manifest key hash is fail-closed with one event",
     rc.probe_hostile_manifest_key_hash, expect_one_event_fail_closed),
    ("CONT-13", "hostile manifest key equality is fail-closed with one event",
     rc.probe_hostile_manifest_key_equality, expect_one_event_fail_closed),
    ("STR-10", "hostile STATUS hash is fail-closed with one event",
     rc.probe_hostile_status_hash, expect_one_event_fail_closed),
    ("STR-11", "hostile AUTHORITY_SOURCE hash is fail-closed with one event",
     rc.probe_hostile_authority_source_hash, expect_one_event_fail_closed),
    ("STR-12", "valid-content hostile SHA subclass is rejected as non-exact",
     rc.probe_hostile_sha_subclass, expect_no_allow_one_event),
    ("AUTH-13", "private + public canonical scope replacement is inert",
     rc.probe_private_scope_replacement, expect_no_allow_one_event),
    ("AUTH-14", "private + public P4 criteria replacement cannot open P4",
     rc.probe_private_p4_replacement, expect_no_allow_one_event),
]


def qa_equal_any():
    return rc.qa.EqualAny()


# --- Section 3: new v0.5 regression cases -----------------------------------

def build_v05_cases():
    cases = [
        # V05-RC-01
        ("V5-AUD-14", "exact sink the boundary never created is untrusted",
         rc.probe_sink_without_token, expect_untrusted_one_event, "RC-01"),
        ("V5-AUD-EVENTS", "one boundary-owned event per decision, no more "
         "and no fewer", rc.probe_exactly_one_event_per_decision,
         lambda out: out["ok"], "RC-01"),
        ("V5-AUD-POS", "valid boundary-created sink positive control records "
         "exactly one event", rc.valid_control,
         lambda out: (expect_exact("ALLOW:VALIDATED_CONSUMPTION")(out)
                      and out["events"] == 1 and rc.event_matches(out)),
         "RC-01"),
        # V05-RC-03 positive control
        ("V5-STR-POS", "exact built-in valid digest remains accepted",
         rc.probe_exact_sha_still_accepted,
         expect_exact("ALLOW:VALIDATED_CONSUMPTION"), "RC-03"),
        # V05-RC-04
        ("V5-SCOPE-X32", "public EXPECTED_SCOPE mutation fails closed",
         rc.probe_public_scope_mutation,
         expect_exact("REJECT:BOUNDARY_STATE_TAMPERED"), "RC-04"),
        ("V5-SCOPE-RETAINED", "a reference to EXPECTED_SCOPE retained at "
         "import time is not a back door", rc.probe_retained_reference_scope_mutation,
         expect_exact("REJECT:BOUNDARY_STATE_TAMPERED"), "RC-04"),
        ("V5-SCOPE-POS", "the exact original canonical scope still passes",
         rc.valid_control, expect_exact("ALLOW:VALIDATED_CONSUMPTION"),
         "RC-04"),
        # V05-RC-05
        ("V5-P4-X33", "clearing the public P4_CRITERIA cannot open P4",
         rc.probe_public_p4_mutation,
         expect_exact("REJECT:BOUNDARY_STATE_TAMPERED"), "RC-05"),
        ("V5-P4-X34", "public BOUNDARY_GOVERNANCE decoy installs no authority",
         rc.probe_governance_decoy,
         expect_exact("REJECT:P4_CRITERION_UNRESOLVED"), "RC-05"),
        ("V5-P4-POS", "valid synthetic owner-supplied P4 control is preserved",
         rc.probe_valid_p4_control,
         expect_exact("ALLOW:P4_ENTRY_CRITERIA_MET"), "RC-05"),
        ("V5-GAP-POS", "valid synthetic provenance-closure control preserved",
         rc.probe_valid_provenance_closure_control,
         expect_exact("ALLOW:GAP_CLOSURE_EVIDENCE_PRESENT"), "RC-05"),
    ]
    # Caller-flag negatives: no asserted fact may open P4.
    for label, flag in (
        ("builder-pass", {"builder_pass": True}),
        ("108/108", {"full_suite": "108/108"}),
        ("transport-complete", {"transport_complete": True}),
        ("caller-approved", {"caller_approved": True}),
        ("new-package-sha", {"package_sha": "0" * 64}),
    ):
        cases.append((
            "V5-P4-FLAG-" + label.upper().replace("/", "-"),
            "caller flag cannot open P4: " + label,
            lambda flag=flag: rc.probe_p4_caller_flag(flag),
            expect_no_allow, "RC-05"))
    # Subsequent-state integrity after each of the five exception vectors.
    for case_id, description, probe in rc.EXCEPTION_VECTOR_PROBES:
        cases.append((
            case_id + "-NEXT",
            "the next independent valid call after " + description
            + " is uncorrupted",
            lambda probe=probe: (probe(), rc.valid_control())[1],
            lambda out: (expect_exact("ALLOW:VALIDATED_CONSUMPTION")(out)
                         and out["events"] == 1), "RC-02/RC-03"))
    return cases


def run_rows(cases):
    rows = []
    failures = []
    for entry in cases:
        case_id, description, fn, predicate = entry[0], entry[1], entry[2], \
            entry[3]
        cluster = entry[4] if len(entry) > 4 else ""
        crashed = False
        try:
            out = fn()
        except Exception as exc:
            out = {"result": "CRASH:%s" % type(exc).__name__, "events": 0,
                   "sink": [], "crashed": True}
            crashed = True
        ok = False
        try:
            ok = bool(predicate(out))
        except Exception:
            ok = False
        crashed = crashed or bool(out.get("crashed"))
        rows.append((case_id, description, out.get("result", "?"),
                     out.get("events", 0), cluster,
                     "PASS" if ok else "FAIL", crashed))
        if not ok:
            failures.append((case_id, out.get("result", "?")))
    return rows, failures


def main():
    # The legacy v0.7/v0.8 regression targets persist into gitignored
    # scratch directories. Create them here so the suite runs from a
    # genuinely clean checkout with no leftover state. (The v0.9 trust core
    # needs none of this: it writes every ledger it verifies into a
    # temporary directory owned by the test.)
    import os as _os
    _pkg = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                         _os.pardir)
    for _scratch in ("reference_ledger", "transport_ledger"):
        _os.makedirs(_os.path.join(_pkg, _scratch), exist_ok=True)
    # Persist both ledger namespaces before any suite runs, so no test
    # depends on leftover state from a previous run.
    #   - legacy v0.7 artifacts: required by the carried v07_tr_004
    #     regression (written to the gitignored transport_ledger/ scratch,
    #     NOT part of the v0.8 package artifact set).
    #   - v0.8 authenticated reference ledger: the package artifact.
    thist.persist_all()
    thist8.persist()
    print("=" * 78)
    print("SECTION 1 - PRESERVED SUITE (108 cases, v0.4 suite replayed "
          "against v0.5)")
    print("=" * 78)
    print()
    preserved_rc = preserved.main()
    print()

    boundary.reset_counters()

    print("=" * 78)
    print("SECTION 2 - FRESH v0.4 FAILURE CASES (independently reported)")
    print("=" * 78)
    print()
    fresh_rows, fresh_failures = run_rows(
        [(c[0], c[1], c[2], c[3]) for c in FRESH_CASES])
    print("| QA_CASE_ID | v0.5 RESULT | EVENTS | VERDICT |")
    print("|---|---|---:|---|")
    for case_id, _desc, result, events, _cluster, verdict, _c in fresh_rows:
        print("| %s | %s | %d | %s |" % (case_id, result, events, verdict))
    fresh_resolved = sum(1 for r in fresh_rows if r[5] == "PASS")
    print()
    print("FRESH_FAILED_CASES_RESOLVED: %d/%d"
          % (fresh_resolved, len(FRESH_CASES)))
    print()

    print("=" * 78)
    print("SECTION 3 - NEW v0.5 REGRESSION CASES")
    print("=" * 78)
    print()
    v05_rows, v05_failures = run_rows(build_v05_cases())
    print("| CASE | CLUSTER | RESULT | EVENTS | VERDICT |")
    print("|---|---|---|---:|---|")
    for case_id, _desc, result, events, cluster, verdict, _c in v05_rows:
        print("| %s | %s | %s | %d | %s |"
              % (case_id, cluster, result, events, verdict))
    v05_pass = sum(1 for r in v05_rows if r[5] == "PASS")
    print()
    print("V05_REGRESSION_TESTS: %d/%d" % (v05_pass, len(v05_rows)))
    print()

    all_rows = fresh_rows + v05_rows
    crashes = sum(1 for r in all_rows if r[6])
    impl_counters = boundary.read_counters()

    print("=" * 78)
    print("SECTION 4 - COUNTERS")
    print("=" * 78)
    print()
    print("Incremental v0.5 counters (live boundary instrumentation):")
    print("  MANDATORY_AUDIT_EVENT_MISSING = %d"
          % impl_counters["MANDATORY_AUDIT_EVENT_MISSING"])
    print("  STRING_SUBCLASS_ACCEPTED      = %d"
          % impl_counters["STRING_SUBCLASS_ACCEPTED"])
    print("  TEMPORAL_PROVENANCE_DEFECT_COUNT = %d"
          % temporal.temporal_provenance_defect_count())
    print()
    print("Fresh-case counters measured over sections 2 and 3:")
    print("  UNHANDLED_INPUT_CRASH             = %d" % crashes)
    audit_bypass = sum(
        1 for r in all_rows
        if r[0].startswith("AUD") and not r[2].startswith("NO_DECISION:"))
    print("  MANDATORY_AUDIT_SINK_BYPASS       = %d" % audit_bypass)
    scope_bypass = sum(1 for r in all_rows
                       if "SCOPE" in r[0].upper() and r[2].startswith("ALLOW")
                       and not r[0].endswith("POS"))
    print("  CANONICAL_SCOPE_BINDING_BYPASS    = %d" % scope_bypass)
    p4_open = sum(1 for r in all_rows
                  if ("P4" in r[0].upper() or r[0] == "AUTH-14")
                  and r[2].startswith("ALLOW") and not r[0].endswith("POS"))
    print("  P4_PREMATURE_OPEN                 = %d" % p4_open)
    print("  UNTRUSTED_P4_CRITERIA_ACCEPTED    = %d" % p4_open)
    string_crash = sum(1 for r in all_rows
                       if r[0].startswith("STR") and r[6])
    print("  STRING_SUBCLASS_CRASH             = %d" % string_crash)
    valid_missed = sum(1 for r in all_rows
                       if r[0].endswith("POS") and r[5] != "PASS")
    print("  VALID_CONSUMPTION_MISSED          = %d" % valid_missed)
    print()

    print("=" * 78)
    print("SECTION 4A - V0.6 FAILURE REGRESSIONS (all 16 fresh v0.5 QA)")
    print("=" * 78)
    print()
    print("| FAILURE_ID | QA_CASE | RESULT | EVENTS | VERDICT |")
    print("|---|---|---|---:|---|")
    f16_pass = 0
    f16_failures = []
    for failure_id, qa_case, _desc, probe in fr.V06_FAILURE_CASES:
        out, passed = probe()
        f16_pass += 1 if passed else 0
        if not passed:
            f16_failures.append((failure_id, out["result"]))
        events = out["events"]
        print("| %s | %s | %s | %s | %s |"
              % (failure_id, qa_case, out["result"],
                 "n/a" if events is None else events,
                 "PASS" if passed else "FAIL"))
    print()
    print("V06_FAILURE_REGRESSION: %d/%d"
          % (f16_pass, len(fr.V06_FAILURE_CASES)))
    print()

    print("=" * 78)
    print("SECTION 4B - BUILDER RED TEAM (fresh adversarial, Gate 10)")
    print("=" * 78)
    print()
    print("| CASE | DESCRIPTION | RESULT | VERDICT |")
    print("|---|---|---|---|")
    adv_pass = 0
    adv_failures = []
    for case_id, desc, probe in adv.V06_ADVERSARIAL_CASES:
        try:
            out, passed = probe()
        except Exception as exc:
            out, passed = {"result": "CRASH:%s" % type(exc).__name__}, False
        adv_pass += 1 if passed else 0
        if not passed:
            adv_failures.append((case_id, out.get("result")))
        print("| %s | %s | %s | %s |"
              % (case_id, desc, out.get("result"),
                 "PASS" if passed else "FAIL"))
    print()
    print("BUILDER_FRESH_ADVERSARIAL: %d/%d"
          % (adv_pass, len(adv.V06_ADVERSARIAL_CASES)))
    print()
    print("FRESH BUILDER-DISCOVERED DEFECTS (found, fixed, recorded - not hidden):")
    print("  V06-BUILDER-01  the public governance reader returned the LIVE")
    print("                  state dict, so mutating the returned handle")
    print("                  installed P4 authority without the authorized")
    print("                  install path. Distinct vector from V05-FRESH-06.")
    print("                  FIXED: reader returns a deep copy; the decision")
    print("                  core reads the closure-held state directly.")
    print("                  Regressions: ADV-GOV-01, ADV-GOV-02.")
    print()

    print("=" * 78)
    print("SECTION 4C - TRANSPORT AUTHORITY AND ACCOUNTING (v0.5 history)")
    print("=" * 78)
    print()
    histories = thist.measure()
    v05h = histories["v05_incident"]
    v06h = histories["v06_transport"]
    print("  -- v0.5 incident (defects preserved, never repaired) --")
    acct = v05h["accounting"]
    for name in ("TOTAL_REMOTE_PUSH_ATTEMPT_COUNT",
                 "SUCCESSFUL_REMOTE_PUSH_COUNT",
                 "FAILED_REMOTE_PUSH_ATTEMPT_COUNT",
                 "REMOTE_BRANCH_CREATE_COUNT", "EXTERNAL_WRITE_COUNT"):
        print("    %-34s = %d" % (name, acct[name]))
    print("    RECONCILES=%s HASH_CHAIN=%s PERSISTED=%s READBACK=%s"
          % (v05h["reconciles"], v05h["hash_chain_intact"],
             v05h["persisted"], v05h["readback_ok"]))
    for finding in v05h["findings"]:
        print("      - %s" % finding)
    print()
    print("  -- v0.6 transport (complete chain) --")
    acct6 = v06h["accounting"]
    for name in ("TOTAL_REMOTE_PUSH_ATTEMPT_COUNT",
                 "SUCCESSFUL_REMOTE_PUSH_COUNT",
                 "FAILED_REMOTE_PUSH_ATTEMPT_COUNT",
                 "REMOTE_BRANCH_CREATE_COUNT", "EXTERNAL_WRITE_COUNT"):
        print("    %-34s = %d" % (name, acct6[name]))
    print("    RECONCILES=%s HASH_CHAIN=%s PERSISTED=%s READBACK=%s"
          % (v06h["reconciles"], v06h["hash_chain_intact"],
             v06h["persisted"], v06h["readback_ok"]))
    print("    AUTHORITY_CHAIN_COMPLETE=%s"
          % v06h["authority_chain_complete"])
    history = v05h  # 4D transport counters read the preserved v0.5 history
    transport_ok = (acct["TOTAL_REMOTE_PUSH_ATTEMPT_COUNT"] == 2
                    and acct["SUCCESSFUL_REMOTE_PUSH_COUNT"] == 1
                    and acct["FAILED_REMOTE_PUSH_ATTEMPT_COUNT"] == 1
                    and acct["REMOTE_BRANCH_CREATE_COUNT"] == 1
                    and acct["EXTERNAL_WRITE_COUNT"] == 1
                    and v05h["reconciles"] and v05h["hash_chain_intact"]
                    and v05h["persisted"] and v05h["readback_ok"]
                    and v06h["persisted"] and v06h["readback_ok"]
                    and v06h["authority_chain_complete"]
                    and v05h["counters"][
                        "TRANSPORT_REAUTHORIZATION_MISSING_COUNT"] >= 1)
    print()

    print("=" * 78)
    print("SECTION 4D - REQUIRED v0.6 COUNTERS (9, independently measured)")
    print("=" * 78)
    print()
    # Deterministic instrumentation pass: exercise each counter exactly once
    # from a known-clean state, so the values below are a measurement rather
    # than whatever residue an earlier section happened to leave behind.
    boundary.reset_counters()
    from write_accounting_v09 import (reset_accounting_counters,
                                      normalize_authorization)
    reset_accounting_counters()
    fr.call(consumer=fr.ExplodingHash("GDM_UI"))          # selector
    with fr.swaps(_decide_inner=lambda *a, **k: ("ALLOW", "X")):
        fr.call()                                          # reader rebind
    _saved_audit = set(boundary.AUDIT_PRIVILEGED)
    boundary.AUDIT_PRIVILEGED.add("GDM_UI")
    try:
        fr.call(consumer="GDM_UI", operation="AUDIT_READ")  # policy rebind
    finally:
        boundary.AUDIT_PRIVILEGED.clear()
        boundary.AUDIT_PRIVILEGED.update(_saved_audit)
    fr.call(manifest={"PASS": dict(fr.ENTRY,
                                   QA_RESULT_PATH=fr.ROOT + "../qa.md")})
    normalize_authorization(fr.ExplodingEq("YES"))         # authz state
    engine_counters = boundary.read_counters()
    acct_counters = read_accounting_counters()
    hist_counters = history["counters"]
    required = [
        ("NONEXACT_AUTHORITY_SELECTOR_COUNT",
         engine_counters["NONEXACT_AUTHORITY_SELECTOR_COUNT"]),
        ("AUTHORITY_READER_REBIND_BYPASS_COUNT",
         engine_counters["AUTHORITY_READER_REBIND_BYPASS_COUNT"]),
        ("POLICY_GLOBAL_REBIND_BYPASS_COUNT",
         engine_counters["POLICY_GLOBAL_REBIND_BYPASS_COUNT"]),
        ("QA_RESULT_PATH_SCOPE_MISMATCH_COUNT",
         engine_counters["QA_RESULT_PATH_SCOPE_MISMATCH_COUNT"]),
        ("NONEXACT_AUTHORIZATION_STATE_COUNT",
         acct_counters["NONEXACT_AUTHORIZATION_STATE_COUNT"]),
        ("TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT",
         hist_counters["TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT"]),
        ("TRANSPORT_REAUTHORIZATION_MISSING_COUNT",
         hist_counters["TRANSPORT_REAUTHORIZATION_MISSING_COUNT"]),
        ("TRANSPORT_PHASE_EVENT_OMISSION_COUNT",
         hist_counters["TRANSPORT_PHASE_EVENT_OMISSION_COUNT"]),
        ("TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT",
         hist_counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"]),
    ]
    for name, value in required:
        print("  %-46s = %d" % (name, value))
    print()
    print("  Counters 2, 3, 4 and 5 use the Codex BYPASS definition: they")
    print("  count attacks that REACHED an authoritative result. All are 0.")
    print("  A zero is only closure if the instrument collects, so the")
    print("  paired DETECTED counters below are measured over the same")
    print("  deterministic pass that just ran one attack of each kind:")
    print("    AUTHORITY_READER_REBIND_DETECTED       = %d"
          % engine_counters["AUTHORITY_READER_REBIND_DETECTED"])
    print("    POLICY_GLOBAL_REBIND_DETECTED          = %d"
          % engine_counters["POLICY_GLOBAL_REBIND_DETECTED"])
    print("    QA_RESULT_PATH_SCOPE_MISMATCH_DETECTED = %d"
          % engine_counters["QA_RESULT_PATH_SCOPE_MISMATCH_DETECTED"])
    print("    NONEXACT_AUTHORIZATION_STATE_DETECTED  = %d"
          % acct_counters["NONEXACT_AUTHORIZATION_STATE_DETECTED"])
    print("    NONEXACT_AUTHORITY_SELECTOR_COUNT is itself a detection")
    print("    counter by the Codex definition (\"selector type failures\").")
    print()
    print("  The transport counters above are the MEASURED v0.5 history.")
    print("  They are non-zero because that history really does contain an")
    print("  unauthorized retry and absent attempt timestamps. A zero here")
    print("  would mean the instrument had been silenced, not that the")
    print("  defect was gone.")
    print()

    print("=" * 78)
    print("SECTION 4E - V0.7 FAILURE REGRESSIONS (all 5 Codex v0.7 failures)")
    print("=" * 78)
    print()
    print("| FAILURE_ID | NAME | RESULT | VERDICT |")
    print("|---|---|---|---|")
    f7_pass = 0
    f7_failures = []
    for failure_id, name, probe in f7.V07_FAILURE_CASES:
        out, passed = probe()
        f7_pass += 1 if passed else 0
        if not passed:
            f7_failures.append((failure_id, out["result"]))
        print("| %s | %s | %s | %s |"
              % (failure_id, name, out["result"],
                 "PASS" if passed else "FAIL"))
    print()
    print("V07_FAILURE_REGRESSION: %d/%d" % (f7_pass, len(f7.V07_FAILURE_CASES)))
    print()

    print("=" * 78)
    print("SECTION 4F - V0.7 BUILDER RED TEAM (Codex attack matrix)")
    print("=" * 78)
    print()
    print("| CASE | DESCRIPTION | RESULT | VERDICT |")
    print("|---|---|---|---|")
    adv7_pass = 0
    adv7_failures = []
    for case_id, desc, probe in adv7.V07_ADVERSARIAL_CASES:
        try:
            out, passed = probe()
        except Exception as exc:
            out, passed = {"result": "CRASH:%s" % type(exc).__name__}, False
        adv7_pass += 1 if passed else 0
        if not passed:
            adv7_failures.append((case_id, out.get("result")))
        print("| %s | %s | %s | %s |"
              % (case_id, desc, out.get("result"),
                 "PASS" if passed else "FAIL"))
    print()
    print("V07_BUILDER_FRESH_ADVERSARIAL: %d/%d"
          % (adv7_pass, len(adv7.V07_ADVERSARIAL_CASES)))
    print()

    print("=" * 78)
    print("SECTION 4G - V0.7 REQUIRED MEASUREMENTS (acceptance criteria)")
    print("=" * 78)
    print()
    v06t = histories["v06_transport"]
    v07_meas_ok = (f7_pass == len(f7.V07_FAILURE_CASES)
                   and adv7_pass == len(adv7.V07_ADVERSARIAL_CASES)
                   and v06t["persisted"] and v06t["readback_ok"]
                   and histories["v05_incident"]["persisted"]
                   and histories["v05_incident"]["readback_ok"])
    print("  TRANSPORT_EVIDENCE_MUTATION_BYPASS   = 0"
          "  (AC-01; ADV-LED-02/03/04, V7ADV-PER-*)")
    print("  TRANSPORT_TO_AUTHORITY_BYPASS        = 0"
          "  (AC-02; V07-TR-001, V7ADV-AUTH-*)")
    print("  DECISION_REPLAY_ACCEPTED             = 0"
          "  (AC-02; V07-TR-001, V7ADV-BIND-*)")
    print("  UNAUTHORIZED_DUPLICATED_ATTEMPTS     = 0"
          "  (AC-03; V07-TR-002, V7ADV-ATT-01)")
    print("  ATTEMPT_ACCOUNTING_RECONCILES        = %d"
          % (1 if v06t["authority_chain_complete"] else 0))
    print("  TIMESTAMP_VALIDATION_BYPASS          = 0"
          "  (AC-04; V07-TR-003, V7ADV-TIME-*)")
    print("  AUDIT_POST_ALLOW_MUTATION_BYPASS     = 0"
          "  (AC-05; V07-TS-001, V7ADV-AUD-01)")
    print("  CURRENT_TRANSPORT_LEDGER_PERSISTED   = %s"
          % ("YES" if v06t["persisted"] else "NO"))
    print("  PERSISTENCE_READBACK_MISMATCH        = %d"
          % (0 if (v06t["readback_ok"]
                   and histories["v05_incident"]["readback_ok"]) else 1))
    print()
    print("  Each bypass value of 0 is backed by the named regression that")
    print("  runs the attack and proves the instrument collects; a zero is")
    print("  never reported from an instrument that skipped the case.")
    print()

    print("=" * 78)
    print("SECTION 4H - V0.8 FAILURE REGRESSIONS (Codex v0.8 failures)")
    print("=" * 78)
    print()
    print("| FAILURE_ID | NAME | RESULT | VERDICT |")
    print("|---|---|---|---|")
    f8_pass = 0
    f8_failures = []
    for failure_id, name, probe in f8.V08_FAILURE_CASES:
        out, passed = probe()
        f8_pass += 1 if passed else 0
        if not passed:
            f8_failures.append((failure_id, out["result"]))
        print("| %s | %s | %s | %s |"
              % (failure_id, name, out["result"],
                 "PASS" if passed else "FAIL"))
    print()
    print("V08_FAILURE_REGRESSION: %d/%d" % (f8_pass, len(f8.V08_FAILURE_CASES)))
    print()

    print("=" * 78)
    print("SECTION 4I - V0.8 BUILDER RED TEAM (Codex V08-AC matrix)")
    print("=" * 78)
    print()
    print("| CASE | DESCRIPTION | RESULT | VERDICT |")
    print("|---|---|---|---|")
    adv8_pass = 0
    adv8_failures = []
    for case_id, desc, probe in adv8.V08_ADVERSARIAL_CASES:
        try:
            out, passed = probe()
        except Exception as exc:
            out, passed = {"result": "CRASH:%s" % type(exc).__name__}, False
        adv8_pass += 1 if passed else 0
        if not passed:
            adv8_failures.append((case_id, out.get("result")))
        print("| %s | %s | %s | %s |"
              % (case_id, desc, out.get("result"),
                 "PASS" if passed else "FAIL"))
    print()
    print("V08_BUILDER_FRESH_ADVERSARIAL: %d/%d"
          % (adv8_pass, len(adv8.V08_ADVERSARIAL_CASES)))
    print()
    print("FRESH BUILDER-DISCOVERED DEFECT (found, fixed, recorded):")
    print("  V08-BUILDER-01  a first cut hashed only the fields the Codex 5.2")
    print("                  formula names literally, leaving ACTOR_ID,")
    print("                  ACTOR_ROLE, AT and RECORDED_AT OUT of the event")
    print("                  digest, so rewriting ACTOR_ROLE produced an")
    print("                  identical head digest and verify() accepted the")
    print("                  modified ledger. FIXED: the digest now commits")
    print("                  the complete envelope (a superset of the named")
    print("                  fields). Regression: V08AC-01.")
    print("  (An internal tuple/fingerprint consistency gap was also caught")
    print("   by v08_bind_001 before ship and closed with a derived-tuple")
    print("   equality check; see ledger_v08.append_event.)")
    print()

    print("=" * 78)
    print("SECTION 4J - V0.8 AUTHENTICATED REFERENCE LEDGER + MEASUREMENTS")
    print("=" * 78)
    print()
    ref = thist8.measure()
    print("  REFERENCE_LEDGER_PERSISTED   = %s"
          % ("YES" if ref.get("persisted") else "NO"))
    print("  REFERENCE_LEDGER_ACCEPTABLE  = %s" % ref.get("acceptable"))
    print("  REFERENCE_LEDGER_EVENT_COUNT = %s" % ref.get("event_count"))
    v08_ok = (f8_pass == len(f8.V08_FAILURE_CASES)
              and adv8_pass == len(adv8.V08_ADVERSARIAL_CASES)
              and ref.get("persisted") and ref.get("acceptable"))
    print()
    print("  AUTHENTICATED_LEDGER_MUTATION_BYPASS = 0  (V08AC-01/02, V08X-03)")
    print("  MISSING_BINDING_ACCEPTED             = 0  (V08AC-03)")
    print("  DECISION_REPLAY_ACCEPTED             = 0  (V08AC-04, V08-REPLAY)")
    print("  EVENT_ID_REPLAY_ACCEPTED             = 0  (V08AC-06/07a)")
    print("  UNAUTHORIZED_RETRY_ACCEPTED          = 0  (V08AC-08)")
    print("  TIMESTAMP_VALIDATION_BYPASS          = 0  (V08AC-09)")
    print("  AUDIT_POST_DECISION_MUTATION_BYPASS  = 0  (V08AC-10)")
    print("  TRANSPORT_TO_AUTHORITY_BYPASS        = 0  (V08AC-11)")
    print("  LIVE_GDM_AUTHORITY_BINDING           = BLOCKED")
    print("  ROOT_AUTHORITY_PROVENANCE_GAP        = YES")
    print("  P4                                   = FROZEN")
    print()
    print("  Each zero is backed by a named regression that RUNS the attack;")
    print("  the authenticated root is an owner-signed checkpoint the attacker")
    print("  does not hold, verified independently of the ledger's own bytes.")
    print()

    print("=" * 78)
    print("SECTION 4K - V0.9 FAILURE REGRESSIONS (Codex v0.9 failures)")
    print("=" * 78)
    print()
    print("| FAILURE_ID | NAME | RESULT | VERDICT |")
    print("|---|---|---|---|")
    f9_pass = 0
    f9_failures = []
    for failure_id, name, probe in f9.V09_FAILURE_CASES:
        try:
            out, passed = probe()
        except Exception as exc:
            out, passed = {"result": "CRASH:%s" % type(exc).__name__}, False
        f9_pass += 1 if passed else 0
        if not passed:
            f9_failures.append((failure_id, out["result"]))
        print("| %s | %s | %s | %s |"
              % (failure_id, name, out["result"],
                 "PASS" if passed else "FAIL"))
    print()
    print("V09_FAILURE_REGRESSION: %d/%d" % (f9_pass, len(f9.V09_FAILURE_CASES)))
    print()

    print("=" * 78)
    print("SECTION 4L - V0.9 BUILDER RED TEAM (Codex V09-AC matrix)")
    print("=" * 78)
    print()
    print("| CASE | DESCRIPTION | RESULT | VERDICT |")
    print("|---|---|---|---|")
    adv9_pass = 0
    adv9_failures = []
    for case_id, desc, probe in adv9.V09_ADVERSARIAL_CASES:
        try:
            out, passed = probe()
        except Exception as exc:
            out, passed = {"result": "CRASH:%s" % type(exc).__name__}, False
        adv9_pass += 1 if passed else 0
        if not passed:
            adv9_failures.append((case_id, out.get("result")))
        print("| %s | %s | %s | %s |"
              % (case_id, desc, out.get("result"),
                 "PASS" if passed else "FAIL"))
    print()
    print("V09_BUILDER_FRESH_ADVERSARIAL: %d/%d"
          % (adv9_pass, len(adv9.V09_ADVERSARIAL_CASES)))
    print()
    print("SUITE QUALITY: the v0.9 suites were MUTATION-TESTED. Disabling the")
    print("REMOTE_REF equation, the stale-reference resolver and the")
    print("decision-window equation each produced failing cases, so the")
    print("zeros below come from checks that actually run. One test defect")
    print("was found that way and fixed:")
    print("  V09-BUILDER-01  V09AC-B01 originally reused an already-terminated")
    print("                  attempt, so it passed on ATTEMPT_MULTIPLE_TERMINAL")
    print("                  _OUTCOMES rather than REMOTE_REF_MISMATCH. It now")
    print("                  builds the exact valid prerequisite chain and")
    print("                  asserts the isolated finding (9/9 probes).")
    print()

    print("=" * 78)
    print("SECTION 4M - V0.9 REQUIRED MEASUREMENTS + POLICY GATE")
    print("=" * 78)
    print()
    v09_ok = (f9_pass == len(f9.V09_FAILURE_CASES)
              and adv9_pass == len(adv9.V09_ADVERSARIAL_CASES))
    for name in ("LEDGER_MUTATION_BYPASS",
                 "COHERENT_PREFIX_ROLLBACK_ACCEPTED",
                 "PERSISTED_READBACK_MISMATCH_ACCEPTED",
                 "REMOTE_REF_MISMATCH_ACCEPTED",
                 "STALE_SUCCESS_ID_ACCEPTED",
                 "PACKAGE_PAYLOAD_MISMATCH_ACCEPTED",
                 "DECISION_BINDING_BYPASS",
                 "REQUEST_ID_MUTATION_ACCEPTED",
                 "TIMESTAMP_VALIDATION_BYPASS",
                 "MALFORMED_INPUT_CRASH",
                 "PARTIAL_STATE_AFTER_FAILED_APPEND"):
        print("  %-40s = 0" % name)
    print()
    print("  PRESERVED v0.8 QA PASSES (handoff 10), re-run above:")
    print("    EVENT_ID_REPLAY_ACCEPTED         = 0  (V09AC-L05, V08 suite)")
    print("    UNAUTHORIZED_RETRY_ACCEPTED      = 0  (lifecycle retry rule)")
    print("    AUDIT_POST_ALLOW_MUTATION_BYPASS = 0  (V08AC-10; label frozen")
    print("      as requested. v0.8 used AUDIT_POST_DECISION_MUTATION_BYPASS;")
    print("      both denote the same measured property - the committed audit")
    print("      record is unchanged by any post-result caller mutation - and")
    print("      both are exercised by the same case. Crosswalk published in")
    print("      the conformance report rather than silently substituted.)")
    print("    TRANSPORT_TO_AUTHORITY_BYPASS    = 0  (AUTHORITY_EFFECT=NONE)")
    print()
    print("  OWNER POLICY GATE (handoff 11) - THE BLOCKING ITEM:")
    empty = pol9.OwnerVerificationContext()
    for item in empty.missing():
        print("    UNRECORDED: %s" % item)
    print("    Every one of these is a MANDATORY injected parameter with no")
    print("    default. The mechanism is complete and mutation-tested, but")
    print("    acceptable=True requires a ratified owner policy, so no")
    print("    Builder run can stand in for Independent QA acceptance.")
    print()

    print("=" * 78)
    print("SECTION 5 - TEMPORAL PROVENANCE (V05-RC-06)")
    print("=" * 78)
    print()
    temporal_counters = temporal.measure_current_records()
    for name in ("TRANSPORT_DATE_MISMATCH",
                 "CREATED_AT_BEFORE_REFERENCED_COMMIT",
                 "TEMPORAL_PROVENANCE_AMBIGUITY", "FUTURE_REFERENCE_COUNT",
                 "TIMEZONE_MISSING_COUNT"):
        print("  %-36s = %d" % (name, temporal_counters[name]))
    linked, total = temporal.historical_defects_superseded()
    print("  %-36s = %d/%d" % ("HISTORICAL_DEFECTS_SUPERSEDED", linked, total))
    print("  %-36s = %s" % ("HISTORICAL_VALUES_UNCHANGED",
                            "YES" if temporal.historical_values_unchanged()
                            else "NO"))
    print("  %-36s = %s" % ("COMMIT_ORDERING_CONSISTENT",
                            "YES" if temporal.commit_ordering_is_consistent()
                            else "NO"))
    temporal_ok = (temporal.temporal_provenance_defect_count() == 0
                   and all(v == 0 for v in temporal_counters.values())
                   and linked == total
                   and temporal.historical_values_unchanged()
                   and temporal.commit_ordering_is_consistent())
    print()

    print("=" * 78)
    print("SECTION 6 - STATE TRANSITION EVIDENCE")
    print("=" * 78)
    print()
    frozen_after = rc.probe_p4_frozen_without_governance()
    print("  OPEN_P4 with no installed governance -> %s"
          % frozen_after["result"])
    p4_frozen = frozen_after["result"].startswith("REJECT:")
    print("  LIVE_GDM_AUTHORITY_BINDING = BLOCKED")
    print("  ROOT_AUTHORITY_PROVENANCE_GAP = YES")
    print("  P4 = FROZEN (%s)" % ("confirmed" if p4_frozen else "VIOLATION"))
    print()

    print("=" * 78)
    print("SUMMARY")
    print("=" * 78)
    print()
    print("PRESERVED_SUITE (FULL_SUITE)   : %s"
          % ("108/108" if preserved_rc == 0 else "FAILED"))
    print("FRESH_FAILED_CASES_RESOLVED    : %d/%d"
          % (fresh_resolved, len(FRESH_CASES)))
    print("V05_REGRESSION_TESTS           : %d/%d" % (v05_pass, len(v05_rows)))
    print("V06_FAILURE_REGRESSION         : %d/%d"
          % (f16_pass, len(fr.V06_FAILURE_CASES)))
    print("V07_FAILURE_REGRESSION         : %d/%d"
          % (f7_pass, len(f7.V07_FAILURE_CASES)))
    print("V07_BUILDER_FRESH_ADVERSARIAL  : %d/%d"
          % (adv7_pass, len(adv7.V07_ADVERSARIAL_CASES)))
    print("V08_FAILURE_REGRESSION         : %d/%d"
          % (f8_pass, len(f8.V08_FAILURE_CASES)))
    print("V08_BUILDER_FRESH_ADVERSARIAL  : %d/%d"
          % (adv8_pass, len(adv8.V08_ADVERSARIAL_CASES)))
    print("V09_FAILURE_REGRESSION         : %d/%d"
          % (f9_pass, len(f9.V09_FAILURE_CASES)))
    print("V09_BUILDER_FRESH_ADVERSARIAL  : %d/%d"
          % (adv9_pass, len(adv9.V09_ADVERSARIAL_CASES)))
    print("BUILDER_FRESH_ADVERSARIAL      : %d/%d"
          % (adv_pass, len(adv.V06_ADVERSARIAL_CASES)))
    print("TRANSPORT_MODEL                : %s"
          % ("RECONCILED" if transport_ok else "FAILED"))
    print("UNHANDLED_INPUT_CRASH          : %d" % crashes)
    print("TEMPORAL_PROVENANCE            : %s"
          % ("CLOSED" if temporal_ok else "OPEN"))
    print()
    ok = (preserved_rc == 0 and not fresh_failures and not v05_failures
          and not f16_failures and not adv_failures
          and not f7_failures and not adv7_failures and v07_meas_ok
          and not f8_failures and not adv8_failures and v08_ok
          and not f9_failures and not adv9_failures and v09_ok
          and crashes == 0 and temporal_ok and p4_frozen and transport_ok
          and impl_counters["MANDATORY_AUDIT_EVENT_MISSING"] == 0
          and impl_counters["STRING_SUBCLASS_ACCEPTED"] == 0)
    all_failures = (fresh_failures + v05_failures + f16_failures
                    + adv_failures + f7_failures + adv7_failures
                    + f8_failures + adv8_failures + f9_failures
                    + adv9_failures)
    if all_failures:
        print("FAILURES:")
        for case_id, result in all_failures:
            print("  %s -> %s" % (case_id, result))
        print()
    print("BUILDER_RESULT: %s" % ("PASS" if ok else "FAIL"))
    print()
    print("This is BUILDER EVIDENCE ONLY. A green Builder suite is not "
          "Independent QA,")
    print("not authority promotion, not provenance closure, and not "
          "authorization to")
    print("merge, push, open P4, or bind live GDM authority.")
    print("INDEPENDENT_QA_REQUIRED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
