"""GDM GUI Execution Adapter v0.4 — QA harness.

Runs every section against a freshly provisioned owner root and prints one
consolidated ledger plus the acceptance counters. PASS, FAIL and ERROR are
distinct outcomes; an ERROR is never counted as a pass and there is no SKIP.

    python3 tests/qa_harness_v04.py            # human-readable
    python3 tests/qa_harness_v04.py --json     # machine-readable
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from harness_support_v04 import (          # noqa: E402
    CORE, OWNER, Results, OwnerFixture, PASS, FAIL, ERROR)
import section_regressions_v04 as REGRESSIONS   # noqa: E402
import section_clusters_v04 as CLUSTERS        # noqa: E402
import section_redteam_v04 as REDTEAM          # noqa: E402
import section_controls_v04 as CONTROLS        # noqa: E402
import section_recovery_v04 as RECOVERY        # noqa: E402
import section_contract_v04 as CONTRACT        # noqa: E402
import structural_shadow_v04 as STRUCTURAL     # noqa: E402


DISPOSITIONS = ("ROLLBACK", "ROLL_FORWARD", "QUARANTINE",
                "RECONCILIATION_REQUIRED", "FATAL_STOP")

# Dispositions that no approval kill point reaches NATURALLY, because the
# partial state that would require them cannot arise once the approval record
# and the lifecycle edge are one ACID transaction. Each is instead reached by
# forcing the ambiguity directly, in the named case.
FORCED_AMBIGUITY_CASES = {
    "RECONCILIATION_REQUIRED": "RT-WITNESS-DIVERGENCE",
    "QUARANTINE": "RT-CORRUPT-STORE-QUARANTINE",
}


def kill_point_accounting(results, kill_records):
    """Gate 4 accounting, reported separately for naturally-reached and
    forced-ambiguity dispositions.

    A disposition is NOT manufactured because a historical table expected it.
    The naturally-reached counts are whatever the eight injected points
    actually produced; the two dispositions they cannot reach are recorded
    against the cases that force them, and the overclaim counter is 0 only if
    every forced case actually ran and passed."""
    natural = dict((d, 0) for d in DISPOSITIONS)
    natural["CLEAN"] = 0
    orphan = partial = undefined = 0
    for record in kill_records:
        disposition = record["DISPOSITION"]
        if disposition in natural:
            natural[disposition] += 1
        else:
            undefined += 1
        if record["ORPHAN_APPROVAL"]:
            orphan += 1
        if record["DURABLE_APPROVALS"] > 1 or record["APPROVALS_AFTER_RETRY"] > 1:
            partial += 1
        if record["REMINTED"]:
            partial += 1
    for disposition in DISPOSITIONS:
        results.counters["NATURALLY_REACHED_%s_COUNT" % disposition] = \
            natural[disposition]
    results.counters["NATURALLY_REACHED_CLEAN_COUNT"] = natural["CLEAN"]
    results.counters["KILL_POINTS_INJECTED"] = len(kill_records)

    outcomes = dict((row["CASE"], row["OUTCOME"]) for row in results.rows)
    overclaim = 0
    forced = {}
    for disposition, case_id in sorted(FORCED_AMBIGUITY_CASES.items()):
        ran_and_passed = outcomes.get(case_id) == PASS
        forced[disposition] = case_id if ran_and_passed else "NOT_DEMONSTRATED"
        if not ran_and_passed:
            overclaim += 1
    results.counters["FORCED_AMBIGUITY_RECONCILIATION_CASES"] = \
        forced.get("RECONCILIATION_REQUIRED")
    results.counters["FORCED_AMBIGUITY_QUARANTINE_CASES"] = \
        forced.get("QUARANTINE")

    # every injected point must have landed on ONE documented terminal state
    for record in kill_records:
        if record["DISPOSITION"] not in tuple(DISPOSITIONS) + ("CLEAN",):
            overclaim += 1
    results.counters["ORPHAN_APPROVAL_COUNT"] = orphan
    results.counters["PARTIALLY_APPLIED_APPROVAL_STATE_COUNT"] = partial
    results.counters["UNDEFINED_RECOVERY_STATE_COUNT"] = undefined
    results.counters["KILL_POINT_DISPOSITION_OVERCLAIM"] = overclaim
    return natural, forced


def run():
    results = Results()
    kill_records = []
    with OwnerFixture() as fixture:
        REGRESSIONS.register(results, fixture)
        CLUSTERS.register(results, fixture)
        REDTEAM.register(results, fixture)
        CONTROLS.register(results, fixture)
        RECOVERY.register(results, fixture, kill_records)

        structural = STRUCTURAL.run()
        results.record("STRUCTURAL_SHADOW_GUARANTEE",
                       PASS if structural.ok() else FAIL,
                       "%d structural checks" % len(structural.rows),
                       "STRUCTURAL")
        for key, value in structural.counters.items():
            if key not in results.counters:
                results.counters[key] = value
                continue
            existing = results.counters[key]
            if existing == value:
                continue
            # Both a runtime probe and the structural pass measured this name.
            # Keep BOTH: any non-zero from either is a bypass, and the static
            # result is preserved under its own name so neither measurement is
            # silently discarded by the other.
            results.counters["STRUCTURAL_" + key] = value
            if type(existing) is int and type(value) is int:
                results.counters[key] = max(existing, value)
            else:
                results.counters[key] = existing

        # the contract section derives from what has already run, so it runs
        # last inside the fixture
        CONTRACT.register(results, fixture)

    kill_point_accounting(results, kill_records)
    verdicts, domain_detail = CONTRACT.domain_verdicts(results)
    # every counter is now written, including the ten whose names are built at
    # runtime, so provenance can finally see all of them
    CONTRACT.register_provenance(results)

    # counters the harness itself owns
    results.counters["ENGINE_HEALTH_PRESERVED"] = \
        "YES" if results.count(ERROR) == 0 else "NO"
    # CRASH_COUNTED_AS_KILL / TIMEOUT_COUNTED_AS_KILL are properties of the
    # MUTATION BATTERY and are measured there, by its own classifier. They are
    # deliberately NOT written here: the harness has no probe for them, and
    # printing them as harness counters would be a hard-coded zero wearing the
    # word "measured".
    results.domain_detail = domain_detail
    return results, kill_records, structural


def section_summary(results):
    sections = {}
    for row in results.rows:
        entry = sections.setdefault(row["SECTION"],
                                    {"PASS": 0, "FAIL": 0, "ERROR": 0})
        entry[row["OUTCOME"]] += 1
    return sections


def main(argv):
    results, kill_records, structural = run()
    payload = {
        "SCHEMA": "GDM_GUI_V04_QA_RESULTS/1",
        "PASS": results.count(PASS),
        "FAIL": results.count(FAIL),
        "ERROR": results.count(ERROR),
        "TOTAL": len(results.rows),
        "SECTIONS": section_summary(results),
        "COUNTERS": results.counters,
        "KILL_POINT_RECORD": kill_records,
        "FAILURES": results.failures(),
        "ROWS": results.rows,
        "DOMAIN_DETAIL": getattr(results, "domain_detail", {}),
        "VERDICT": "PASS" if results.ok() else "FAIL",
    }
    if "--json" in argv:
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0 if results.ok() else 1

    for row in results.rows:
        if row["OUTCOME"] != PASS:
            print("%-6s %-40s %s" % (row["OUTCOME"], row["CASE"],
                                     row["DETAIL"]))
    print()
    for section in sorted(payload["SECTIONS"]):
        counts = payload["SECTIONS"][section]
        print("%-22s PASS=%-4d FAIL=%-3d ERROR=%d"
              % (section, counts["PASS"], counts["FAIL"], counts["ERROR"]))
    print()
    print("KILL POINT RECORD")
    for record in kill_records:
        print("  %-24s exit=%-4s %-24s approvals=%d retry=%s control=%s"
              % (record["KILL_POINT"], record["WORKER_EXIT"],
                 record["DISPOSITION"], record["DURABLE_APPROVALS"],
                 record["RETRY_OUTCOME"], record["POSITIVE_CONTROL"]))
    print()
    for key in sorted(results.counters):
        print("%s = %s" % (key, results.counters[key]))
    print()
    print("PASS=%d FAIL=%d ERROR=%d TOTAL=%d"
          % (payload["PASS"], payload["FAIL"], payload["ERROR"],
             payload["TOTAL"]))
    print("QA_HARNESS = " + payload["VERDICT"])
    return 0 if results.ok() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
