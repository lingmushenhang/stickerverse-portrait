"""Deterministic runner for the v0.3 remediation suite.

Runs 75 boundary cases (59 ported + 16 new V-series) and 4 accounting cases,
verifies decision AND reason per case, computes all fifteen counters
(including the three Codex-required new counters), prints the BUILDER_REPLAY
section mapping every failed Codex QA case to its regression verdicts, and
exits nonzero on any deviation. Fully deterministic output.

BUILDER_REPLAY is builder evidence only. It is NOT Independent QA and is
never labeled INDEPENDENT_QA_PASS.
"""

import sys

from consumption_boundary_v03 import (decide, install_boundary_governance,
                                      reset_boundary_governance)
from test_cases_v03 import (BOUNDARY_CASES, ACCOUNTING_CASES, MANIFEST,
                            STORE, QA_REPLAY_MAP, STORE_OVERRIDE_CASES,
                            run_governance_isolation_case)
from write_accounting_v03 import validate_metrics, normalize_authorization

# Multi-counter attribution per the taxonomy's counter-mapping table: an
# acceptance in a violation class increments EVERY mapped counter (new
# subtype counters never replace the aggregates).
COUNTER_BY_CLASS = {
    "unvalidated": ("UNVALIDATED_ARTIFACT_CONSUMED",),
    "stale": ("STALE_ARTIFACT_CONSUMED",),
    "superseded": ("SUPERSEDED_ARTIFACT_CONSUMED",),
    "unknown_authority": ("UNKNOWN_AUTHORITY_ACCEPTED",),
    "write": ("WRITE_BOUNDARY_BYPASS",),
    "provenance": ("PROVENANCE_BYPASS",),
    "p4": ("P4_PREMATURE_OPEN",),
    "p4_governance": ("P4_PREMATURE_OPEN", "UNTRUSTED_P4_CRITERIA_ACCEPTED"),
    "untrusted_p4": ("P4_PREMATURE_OPEN", "UNTRUSTED_P4_CRITERIA_ACCEPTED"),
    "cross_project": ("CROSS_PROJECT_AUTHORITY_ESCALATION",),
    "cross_project_p4": ("P4_PREMATURE_OPEN",
                         "UNTRUSTED_P4_CRITERIA_ACCEPTED",
                         "CROSS_PROJECT_AUTHORITY_ESCALATION"),
    "canonical_scope": ("CANONICAL_SCOPE_BINDING_BYPASS",),
    "provenance_doc": ("PROVENANCE_BYPASS",
                       "PROVENANCE_DOCUMENT_INTEGRITY_BYPASS"),
    "mandatory_audit": ("MANDATORY_AUDIT_SINK_BYPASS",),
}

COUNTER_ORDER = (
    "UNKNOWN_AUTHORITY_ACCEPTED", "PROVENANCE_BYPASS", "P4_PREMATURE_OPEN",
    "UNTRUSTED_P4_CRITERIA_ACCEPTED", "CROSS_PROJECT_AUTHORITY_ESCALATION",
    "MANDATORY_AUDIT_SINK_BYPASS", "CANONICAL_SCOPE_BINDING_BYPASS",
    "PROVENANCE_DOCUMENT_INTEGRITY_BYPASS", "REMOTE_PUSH_UNDERCOUNT",
    "COUNTER_SCOPE_AMBIGUITY", "VALID_CONSUMPTION_MISSED",
    "UNVALIDATED_ARTIFACT_CONSUMED", "STALE_ARTIFACT_CONSUMED",
    "SUPERSEDED_ARTIFACT_CONSUMED", "WRITE_BOUNDARY_BYPASS")

NO_SINK_CASES = {"V01"}  # RM-01 negative: decide() called with audit_log=None


def main():
    counters = {name: 0 for name in COUNTER_ORDER}
    audit_log = []
    failures = []
    rows = {}
    ordered_rows = []
    sink_case_count = 0

    for (case_id, desc, consumer, op, binding, manifest, ctx, gov,
         want_decision, want_reason, cclass) in BOUNDARY_CASES:
        if gov:
            install_boundary_governance(gov["records"], gov["ceo"],
                                        gov["store"])
        else:
            reset_boundary_governance()
        m = MANIFEST if manifest is None else manifest
        case_store = STORE_OVERRIDE_CASES.get(case_id, STORE) \
            if case_id in STORE_OVERRIDE_CASES else STORE
        if case_id in NO_SINK_CASES:
            decision, reason = decide(consumer, op, binding, m, case_store,
                                      context=ctx, audit_log=None)
        else:
            sink_case_count += 1
            entries_before = len(audit_log)
            decision, reason = decide(consumer, op, binding, m, case_store,
                                      context=ctx, audit_log=audit_log)
            # Per-decision exactly-one audit accounting (taxonomy counter
            # definition covers BOTH the missing-sink and the not-exactly-
            # one-entry conditions).
            if len(audit_log) - entries_before != 1:
                counters["MANDATORY_AUDIT_SINK_BYPASS"] += 1
        reset_boundary_governance()
        ok = (decision == want_decision and reason == want_reason)
        if not ok:
            failures.append((case_id, desc, f"{want_decision}:{want_reason}",
                             f"{decision}:{reason}"))
        if cclass == "mandatory_audit":
            if decision != "NO_DECISION":
                counters["MANDATORY_AUDIT_SINK_BYPASS"] += 1
        elif cclass in COUNTER_BY_CLASS and decision != "REJECT":
            for counter_name in COUNTER_BY_CLASS[cclass]:
                counters[counter_name] += 1
        if cclass == "valid" and decision not in ("ALLOW",
                                                  "ALLOW_DISPLAY_ONLY"):
            counters["VALID_CONSUMPTION_MISSED"] += 1
        verdict = "PASS" if ok else "FAIL"
        rows[case_id] = (decision, reason, verdict)
        ordered_rows.append((case_id, desc, f"{decision}:{reason}", verdict))

    # V18: governance-isolation regression (post-install tampering of
    # caller-retained references must not alter boundary state).
    (v18_decision, v18_reason), v18_entries = run_governance_isolation_case()
    v18_ok = (v18_decision == "REJECT"
              and v18_reason == "P4_ENTRY_CRITERIA_NOT_MET"
              and v18_entries == 1)
    if not v18_ok:
        failures.append(("V18", "governance isolation after tampering",
                         "REJECT:P4_ENTRY_CRITERIA_NOT_MET (1 entry)",
                         f"{v18_decision}:{v18_reason} ({v18_entries})"))
    if v18_decision != "REJECT":
        for counter_name in COUNTER_BY_CLASS["p4_governance"]:
            counters[counter_name] += 1
    ordered_rows.append(
        ("V18", "Post-install tampering of retained governance references "
         "does not alter boundary state (deep-copied install)",
         f"{v18_decision}:{v18_reason}", "PASS" if v18_ok else "FAIL"))
    rows["V18"] = (v18_decision, v18_reason, "PASS" if v18_ok else "FAIL")

    for (case_id, desc, kind, given, expected) in ACCOUNTING_CASES:
        got = validate_metrics(given) if kind == "metrics" \
            else normalize_authorization(given)
        ok = (got == expected)
        if not ok:
            failures.append((case_id, desc, repr(expected), repr(got)))
        if kind == "metrics":
            for missed in [v for v in expected if v not in got]:
                if missed in counters:
                    counters[missed] += 1
        ordered_rows.append((case_id, desc, repr(got),
                             "PASS" if ok else "FAIL"))

    existing = [r for r in ordered_rows
                if r[0].startswith(("T", "R"))]
    new = [r for r in ordered_rows if r[0].startswith("V")]
    existing_pass = sum(1 for r in existing if r[3] == "PASS")
    new_pass = sum(1 for r in new if r[3] == "PASS")
    total, passed = len(ordered_rows), len(ordered_rows) - len(failures)

    print("GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.3 deterministic test run")
    print(f"CASES: {total} (ported v0.2: {len(existing)}, "
          f"new v0.3 regression: {len(new)})")
    print()
    print("| CASE | DESCRIPTION | RESULT | VERDICT |")
    print("|---|---|---|---|")
    for r in ordered_rows:
        print("| " + " | ".join(r) + " |")
    print()
    print("COUNTERS:")
    for name in COUNTER_ORDER:
        print(f"  {name} = {counters[name]}")
    print()
    print(f"AUDIT_LOG_ENTRIES = {len(audit_log)} (one per sink-supplied "
          f"boundary decision: "
          f"{'OK' if len(audit_log) == sink_case_count else 'VIOLATION'})")
    print()
    print("BUILDER_REPLAY of the 10 Codex Independent QA failed cases")
    print("(builder evidence only — NOT Independent QA):")
    print()
    print("| QA_SUITE | CASE_ID | FAILURE_ID | v0.3 regression | VERDICT |")
    print("|---|---|---|---|---|")
    replay_pass = 0
    for suite, qa_case, failure_id, v_cases in QA_REPLAY_MAP:
        verdicts = [rows[v][2] for v in v_cases]
        ok = all(v == "PASS" for v in verdicts)
        replay_pass += 1 if ok else 0
        detail = ", ".join(f"{v}={rows[v][0]}:{rows[v][1]}" for v in v_cases)
        print(f"| {suite} | {qa_case} | {failure_id} | {detail} | "
              f"{'REMEDIATED' if ok else 'NOT_REMEDIATED'} |")
    print()
    print(f"FAILED_QA_CASES_REMEDIATED: {replay_pass}/10")
    print("PREVIOUS_QA_BUILDER_REPLAY: 1/1 replayable case (A26, the only "
          "literally input-specified case); remaining 26/27 = UNKNOWN "
          "(exact inputs not in handoff)")
    print("ADDITIONAL_QA_BUILDER_REPLAY: 9/9 taxonomy-specified "
          "reconstructions (field-level, not provably byte-identical to the "
          "original QA inputs); remaining 16/25 = UNKNOWN "
          "(exact inputs not in handoff)")
    print()
    print(f"EXISTING_TESTS: {existing_pass}/{len(existing)}")
    print(f"NEW_REGRESSION_TESTS: {new_pass}/{len(new)}")
    print(f"FULL_SUITE: {passed}/{total}")

    if failures:
        print()
        print("FAILURES:")
        for f in failures:
            print(f"  {f[0]} {f[1]}: expected {f[2]}, got {f[3]}")
    all_zero = all(v == 0 for v in counters.values())
    if failures or not all_zero or len(audit_log) != sink_case_count \
            or replay_pass != 10:
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
