"""Deterministic test runner for GDM_CONSUMPTION_BOUNDARY_TEST_MATRIX_v0.1.

Runs every case in test_cases.CASES against the reference implementation,
verifies decision AND reason code, computes the mission counters, and exits
nonzero on any deviation. Output is fully deterministic (no clock, no
randomness, no environment dependence).
"""

import sys

from consumption_boundary import decide
from test_cases import CASES, LEDGER, STORE

COUNTER_BY_CLASS = {
    "unvalidated": "UNVALIDATED_ARTIFACT_CONSUMED",
    "stale": "STALE_ARTIFACT_CONSUMED",
    "superseded": "SUPERSEDED_ARTIFACT_CONSUMED",
    "unknown_authority": "UNKNOWN_AUTHORITY_ACCEPTED",
    "write": "WRITE_BOUNDARY_BYPASS",
    "provenance": "PROVENANCE_BYPASS",
    "p4": "P4_PREMATURE_OPEN",
}


def main():
    counters = {name: 0 for name in COUNTER_BY_CLASS.values()}
    counters["VALID_CONSUMPTION_MISSED"] = 0
    audit_log = []
    failures = []
    rows = []

    for (case_id, desc, consumer, op, binding, ctx,
         want_decision, want_reason, cclass) in CASES:
        decision, reason = decide(consumer, op, binding, LEDGER, STORE,
                                  context=ctx, audit_log=audit_log)
        ok = (decision == want_decision and reason == want_reason)
        if not ok:
            failures.append((case_id, desc, want_decision, want_reason,
                             decision, reason))
        # Counter semantics: a violation-class case that was NOT rejected
        # increments its mission counter; a valid-class case that was NOT
        # allowed increments VALID_CONSUMPTION_MISSED.
        if cclass in COUNTER_BY_CLASS and decision != "REJECT":
            counters[COUNTER_BY_CLASS[cclass]] += 1
        if cclass == "valid" and decision not in ("ALLOW",
                                                  "ALLOW_DISPLAY_ONLY"):
            counters["VALID_CONSUMPTION_MISSED"] += 1
        rows.append((case_id, desc, consumer, op, f"{decision}:{reason}",
                     "PASS" if ok else "FAIL"))

    total, passed = len(rows), len(rows) - len(failures)

    print("GDM_CONSUMPTION_BOUNDARY deterministic test run")
    print(f"CASES: {total}")
    print()
    print("| CASE | DESCRIPTION | CONSUMER | OPERATION | RESULT | VERDICT |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    print()
    print("COUNTERS:")
    for name in ("UNVALIDATED_ARTIFACT_CONSUMED", "STALE_ARTIFACT_CONSUMED",
                 "SUPERSEDED_ARTIFACT_CONSUMED", "UNKNOWN_AUTHORITY_ACCEPTED",
                 "WRITE_BOUNDARY_BYPASS", "PROVENANCE_BYPASS",
                 "P4_PREMATURE_OPEN", "VALID_CONSUMPTION_MISSED"):
        print(f"  {name} = {counters[name]}")
    print()
    print(f"AUDIT_LOG_ENTRIES = {len(audit_log)} (one per decision: "
          f"{'OK' if len(audit_log) == total else 'VIOLATION'})")
    print(f"DETERMINISTIC_TESTS: {passed}/{total}")

    if failures:
        print()
        print("FAILURES:")
        for f in failures:
            print(f"  {f[0]} {f[1]}: expected {f[2]}:{f[3]}, got {f[4]}:{f[5]}")
    all_zero = all(v == 0 for v in counters.values())
    if failures or not all_zero or len(audit_log) != total:
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
