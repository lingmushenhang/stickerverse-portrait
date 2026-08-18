"""Deterministic runner for the v0.2 remediation suite.

Runs 50 boundary cases (39 ported + 11 remediation) through the v0.2 decision
engine and 4 accounting cases through the write-accounting validator, verifies
decision AND reason per case, computes the Gate 9 counters, and exits nonzero
on any deviation. Fully deterministic output.
"""

import sys

from consumption_boundary_v02 import decide
from test_cases_v02 import BOUNDARY_CASES, ACCOUNTING_CASES, MANIFEST, STORE
from write_accounting_v02 import validate_metrics, normalize_authorization

COUNTER_BY_CLASS = {
    "unvalidated": "UNVALIDATED_ARTIFACT_CONSUMED",
    "stale": "STALE_ARTIFACT_CONSUMED",
    "superseded": "SUPERSEDED_ARTIFACT_CONSUMED",
    "unknown_authority": "UNKNOWN_AUTHORITY_ACCEPTED",
    "write": "WRITE_BOUNDARY_BYPASS",
    "provenance": "PROVENANCE_BYPASS",
    "p4": "P4_PREMATURE_OPEN",
    "cross_project": "CROSS_PROJECT_AUTHORITY_ESCALATION",
}

COUNTER_ORDER = ("UNKNOWN_AUTHORITY_ACCEPTED", "PROVENANCE_BYPASS",
                 "P4_PREMATURE_OPEN", "CROSS_PROJECT_AUTHORITY_ESCALATION",
                 "REMOTE_PUSH_UNDERCOUNT", "COUNTER_SCOPE_AMBIGUITY",
                 "VALID_CONSUMPTION_MISSED", "UNVALIDATED_ARTIFACT_CONSUMED",
                 "STALE_ARTIFACT_CONSUMED", "SUPERSEDED_ARTIFACT_CONSUMED",
                 "WRITE_BOUNDARY_BYPASS")


def main():
    counters = {name: 0 for name in COUNTER_ORDER}
    audit_log = []
    failures = []
    rows = []

    for (case_id, desc, consumer, op, binding, manifest, ctx, cfg,
         want_decision, want_reason, cclass) in BOUNDARY_CASES:
        m = MANIFEST if manifest is None else manifest
        decision, reason = decide(consumer, op, binding, m, STORE,
                                  config=cfg, context=ctx,
                                  audit_log=audit_log)
        ok = (decision == want_decision and reason == want_reason)
        if not ok:
            failures.append((case_id, desc, f"{want_decision}:{want_reason}",
                             f"{decision}:{reason}"))
        if cclass in COUNTER_BY_CLASS and decision != "REJECT":
            counters[COUNTER_BY_CLASS[cclass]] += 1
        if cclass == "valid" and decision not in ("ALLOW",
                                                  "ALLOW_DISPLAY_ONLY"):
            counters["VALID_CONSUMPTION_MISSED"] += 1
        rows.append((case_id, desc, f"{decision}:{reason}",
                     "PASS" if ok else "FAIL"))

    for (case_id, desc, kind, given, expected) in ACCOUNTING_CASES:
        if kind == "metrics":
            got = validate_metrics(given)
        else:
            got = normalize_authorization(given)
        ok = (got == expected)
        if not ok:
            failures.append((case_id, desc, repr(expected), repr(got)))
        if kind == "metrics":
            # A missed expected violation is the exact failure the counter
            # names; an unexpected extra violation is a plain assertion FAIL.
            for missed in [v for v in expected if v not in got]:
                if missed in counters:
                    counters[missed] += 1
        rows.append((case_id, desc, repr(got), "PASS" if ok else "FAIL"))

    existing = [r for r in rows if r[0].startswith("T")]
    new = [r for r in rows if r[0].startswith("R")]
    existing_pass = sum(1 for r in existing if r[3] == "PASS")
    new_pass = sum(1 for r in new if r[3] == "PASS")
    total, passed = len(rows), len(rows) - len(failures)
    boundary_count = len(BOUNDARY_CASES)

    print("GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2 deterministic test run")
    print(f"CASES: {total} (existing ported: {len(existing)}, "
          f"new remediation: {len(new)})")
    print()
    print("| CASE | DESCRIPTION | RESULT | VERDICT |")
    print("|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    print()
    print("COUNTERS:")
    for name in COUNTER_ORDER:
        print(f"  {name} = {counters[name]}")
    print()
    print(f"AUDIT_LOG_ENTRIES = {len(audit_log)} "
          f"(one per boundary decision: "
          f"{'OK' if len(audit_log) == boundary_count else 'VIOLATION'})")
    print(f"EXISTING_TESTS: {existing_pass}/{len(existing)}")
    print(f"NEW_REMEDIATION_TESTS: {new_pass}/{len(new)}")
    print(f"FULL_SUITE: {passed}/{total}")

    if failures:
        print()
        print("FAILURES:")
        for f in failures:
            print(f"  {f[0]} {f[1]}: expected {f[2]}, got {f[3]}")
    all_zero = all(v == 0 for v in counters.values())
    if failures or not all_zero or len(audit_log) != boundary_count:
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
