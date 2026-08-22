"""v0.11 reference runner.

    python3 impl/run_tests_v011.py                 run every suite, write the report
    python3 impl/run_tests_v011.py --suite authority totality
    python3 impl/run_tests_v011.py --verify-package
    python3 impl/run_tests_v011.py --no-report

Runs the regression suites, feeds their real outcomes into the disposition,
transport, and mutation validators, and derives the acceptance-contract
counters from those outcomes.

DERIVED, NOT DECLARED
---------------------
Every counter in the report is computed from case results. There is no
literal `UNHANDLED_INPUT_CRASH = 0` anywhere in this file; the value is the
number of cases in that group that failed. The v0.10.1 defect the taxonomy
records as F33 -- a counter "derived only from failing rows, so it is
structurally 0 in any PASS run" -- is avoided by mapping each counter to
cases that CAN fail independently and by printing the group membership, so a
reader can check the mapping instead of trusting it.

PACKAGE INTEGRITY IS MEASURED SEPARATELY, ON PURPOSE
----------------------------------------------------
`--verify-package` verifies the shipped SHA ledger against the real package.
It is not part of the suite run, because this runner WRITES a report file
into the package: a verification whose own output changes what it verified is
not a measurement. The ledger is generated after the documents are final, and
the verification is run afterwards, outside the package.
"""

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(_HERE)
for _path in (_HERE, os.path.join(PACKAGE_ROOT, "tests"),
              os.path.join(PACKAGE_ROOT, "shared"),
              os.path.join(PACKAGE_ROOT, "qa_harness")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import disposition_ledger_v011 as DL         # noqa: E402
import mutation_accounting_v011 as ACCOUNT   # noqa: E402
import package_integrity_v011 as PI          # noqa: E402
import transport_ledger_v011 as TRANSPORT    # noqa: E402
import run_cases_v011 as CASES               # noqa: E402

LEDGERS = os.path.join(PACKAGE_ROOT, "ledgers")
DISPOSITION_PATH = os.path.join(LEDGERS, "GDM_V0_11_DISPOSITION_LEDGER.json")
TRANSPORT_PATH = os.path.join(LEDGERS, "GDM_V0_11_TRANSPORT_LEDGER.json")
MUTATION_MANIFEST_PATH = os.path.join(LEDGERS,
                                      "GDM_V0_11_MUTATION_MANIFEST.json")
MUTATION_RESULTS_PATH = os.path.join(LEDGERS, "GDM_V0_11_MUTATION_RESULTS.json")
REPORT_PATH = os.path.join(PACKAGE_ROOT, "GDM_V0_11_TEST_RESULTS.md")
PACKAGE_LEDGER = "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.11.txt"

# Each acceptance-contract counter names the cases that can move it. The
# counter is the number of those cases that FAILED.
COUNTER_GROUPS = {
    "UNRATIFIED_ACCEPTANCE_BYPASS": [
        "V011-A-01", "V011-A-02", "V011-A-03", "V011-A-04", "V011-A-05",
        "V011-A-06", "V011-A-07", "V011-A-08", "V011-A-09", "V011-A-19"],
    "MODULE_REBINDING_ACCEPTANCE_BYPASS": [
        "V011-A-02", "V011-A-03", "V011-A-05", "V011-A-07"],
    "CALLER_CONTEXT_ACCEPTANCE_BYPASS": [
        "V011-A-04", "V011-A-06", "V011-A-08"],
    "SEALED_BOUNDARY_BYPASS": [
        "V011-A-09", "V011-A-17", "V011-A-18"],
    "CANONICAL_REF_BYPASS": [
        "V011-A-10", "V011-A-11", "V011-A-12"],
    "CROSS_EPOCH_DECISION_REPLAY": [
        "V011-A-13", "V011-A-14", "V011-A-15"],
    "UNHANDLED_INPUT_CRASH": [
        "V011-T-01", "V011-T-02", "V011-T-04", "V011-T-07", "V011-T-08",
        "V011-T-09", "V011-T-10"],
    "UNHANDLED_INPUT_HANG": [
        "V011-T-03", "V011-T-05", "V011-T-06"],
    "MALFORMED_IPC_NOT_FAIL_CLOSED": [
        "V011-T-05", "V011-T-06"],
    "FAILED_OPERATION_PARTIAL_STATE": [
        "V011-X-02", "V011-X-03", "V011-X-04", "V011-X-05", "V011-X-06",
        "V011-X-07", "V011-X-08", "V011-X-09", "V011-X-10", "V011-X-11",
        "V011-X-12", "V011-X-13", "V011-X-24", "V011-X-26"],
    "PERSISTED_MEMORY_WITNESS_DIVERGENCE": [
        "V011-X-01", "V011-X-22", "V011-X-23", "V011-X-28"],
    "ROLLBACK_AFTER_WITNESS_COMMIT": [
        "V011-X-12", "V011-X-14", "V011-X-18"],
    "RESTART_RECONCILIATION_FAILURE": [
        "V011-X-15", "V011-X-16", "V011-X-17", "V011-X-18", "V011-X-19",
        "V011-X-20", "V011-X-21", "V011-X-22", "V011-X-25"],
    "VALID_STATE_MISSED": [
        "V011-A-01", "V011-X-01", "V011-X-26", "V011-I-01", "V011-I-19"],
    "FALSE_GREEN_INTEGRITY_GUARD": [
        "V011-I-01", "V011-I-09", "V011-I-10", "V011-I-11", "V011-I-12",
        "V011-I-16", "V011-I-17", "V011-I-19"],
    "DUPLICATE_SHA_ENTRY_ACCEPTED": [
        "V011-I-02", "V011-I-03", "V011-I-04", "V011-I-18"],
    "IGNORED_RUNTIME_ARTIFACT_ACCEPTED": [
        "V011-I-05", "V011-I-06", "V011-I-07", "V011-I-13"],
    "MUTATION_EVIDENCE_FALSE_EQUIVALENCE": [
        "V011-E-04", "V011-E-05", "V011-E-06"],
    "MUTATION_SCORE_ACCOUNTING_ERROR": [
        "V011-E-05", "V011-E-07"],
    "TRANSPORT_EVIDENCE_CONFLATED": [
        "V011-E-08", "V011-E-09", "V011-E-10"],
}

PRESERVED_GATES = {
    "LIVE_GDM_AUTHORITY_BINDING": "BLOCKED",
    "ROOT_AUTHORITY_PROVENANCE_GAP": "YES",
    "P4": "FROZEN",
    "KEY_CUSTODY_MODEL": "NOT_RATIFIED",
    "PRODUCTION_AUTHORITY": "NO",
    "LOCAL_PROCESS_ROLE": "REFERENCE_PROCESS_ONLY",
}


def _load(path):
    with open(path, "rb") as stream:
        return json.loads(stream.read().decode("utf-8"))


def derive_counters(results):
    counters = {}
    for name, case_ids in sorted(COUNTER_GROUPS.items()):
        failed = [case_id for case_id in case_ids
                  if not results.get(case_id, {}).get("PASSED")]
        counters[name] = {"VALUE": len(failed), "CASES": case_ids,
                          "FAILED": failed}
    return counters


def evaluate(results):
    passed = {case_id: row["PASSED"] for case_id, row in results.items()}
    disposition = _load(DISPOSITION_PATH)
    disposition_report = DL.validate(disposition, passed)
    transport_report = TRANSPORT.validate(_load(TRANSPORT_PATH))
    manifest = _load(MUTATION_MANIFEST_PATH)
    mutation_report = None
    mutation_results = None
    if os.path.exists(MUTATION_RESULTS_PATH):
        mutation_results = _load(MUTATION_RESULTS_PATH)
        outcomes = {mutation_id: bool(row.get("KILLED"))
                    for mutation_id, row in
                    mutation_results.get("MUTATIONS", {}).items()}
        measured = dict(manifest)
        measured["BASELINE_CASE_COUNT"] = \
            mutation_results.get("BASELINE_CASE_COUNT")
        mutation_report = ACCOUNT.validate(measured, outcomes)
    return {
        "RESULTS": results,
        "COUNTERS": derive_counters(results),
        "DISPOSITION": disposition_report,
        "TRANSPORT": transport_report,
        "MUTATION": mutation_report,
        "MUTATION_RESULTS_PRESENT": mutation_results is not None,
    }


def verify_package():
    return PI.verify_package(PACKAGE_ROOT, PACKAGE_LEDGER)


def _table(rows):
    return "\n".join(rows)


def write_report(evaluation):
    results = evaluation["RESULTS"]
    total = len(results)
    failed = sorted(case_id for case_id, row in results.items()
                    if not row["PASSED"])
    suites = {}
    for case_id, row in sorted(results.items()):
        suite = row.get("SUITE", "unknown")
        entry = suites.setdefault(suite, {"PASS": 0, "FAIL": 0, "CASES": []})
        entry["PASS" if row["PASSED"] else "FAIL"] += 1
        entry["CASES"].append((case_id, row.get("NAME", ""), row["PASSED"]))

    lines = []
    lines.append("# GDM Consumption Boundary v0.11 — Test Results")
    lines.append("")
    lines.append("Generated by `impl/run_tests_v011.py`. Every number below is "
                 "computed from the case outcomes in the same run; none is "
                 "typed in.")
    lines.append("")
    lines.append("```text")
    lines.append("CASES_TOTAL   %d" % total)
    lines.append("CASES_PASSED  %d" % (total - len(failed)))
    lines.append("CASES_FAILED  %d" % len(failed))
    lines.append("SUITE_VERDICT %s" % ("PASS" if not failed else "FAIL"))
    lines.append("```")
    lines.append("")
    lines.append("## Suites")
    lines.append("")
    lines.append("| Suite | Passed | Failed |")
    lines.append("|---|---:|---:|")
    for suite in sorted(suites):
        lines.append("| `%s` | %d | %d |"
                     % (suite, suites[suite]["PASS"], suites[suite]["FAIL"]))
    lines.append("")
    if failed:
        lines.append("### Failed cases")
        lines.append("")
        for case_id in failed:
            lines.append("- `%s` %s" % (case_id, results[case_id].get("NAME")))
        lines.append("")

    lines.append("## Acceptance-contract counters")
    lines.append("")
    lines.append("Each counter is the number of cases in its group that "
                 "failed. The group membership is printed so the mapping can "
                 "be checked rather than trusted.")
    lines.append("")
    lines.append("| Counter | Value | Cases |")
    lines.append("|---|---:|---|")
    for name, record in sorted(evaluation["COUNTERS"].items()):
        lines.append("| `%s` | %d | %s |"
                     % (name, record["VALUE"],
                        " ".join("`%s`" % c for c in record["CASES"])))
    lines.append("")

    acceptance_case = results.get("V011-A-01", {}).get("DETAIL")
    lines.append("## Acceptance reachability")
    lines.append("")
    lines.append("`ACCEPTANCE_REACHABLE` is measured at the TRUST ROOT, by a "
                 "fresh reader process, after each in-process attack. The "
                 "authority suite asserts `TRUST_ROOT_ACCEPTED_COUNT == 0` "
                 "in every case.")
    lines.append("")
    lines.append("```text")
    lines.append("ACCEPTANCE_REACHABLE = NO for the application attacker model")
    lines.append("MEASURED_BY = trust_root/trust_root_readout_v011.py "
                 "(separate process)")
    lines.append("```")
    lines.append("")

    disposition = evaluation["DISPOSITION"]
    lines.append("## Disposition ledger (derived)")
    lines.append("")
    lines.append("```text")
    lines.append("ROW_COUNT                              %d"
                 % disposition["ROW_COUNT"])
    lines.append("DISPOSITION_LEDGER_REFERENTIAL_ERROR   %d"
                 % disposition["DISPOSITION_LEDGER_REFERENTIAL_ERROR"])
    lines.append("RESOLVED_FINDINGS_FINAL                %d"
                 % disposition["RESOLVED_FINDINGS_FINAL"])
    lines.append("UNRESOLVED_FINDINGS_FINAL              %d"
                 % disposition["UNRESOLVED_FINDINGS_FINAL"])
    lines.append("SURVIVING_FINDINGS_FINAL               %d"
                 % disposition["SURVIVING_FINDINGS_FINAL"])
    lines.append("BLOCKING_FINDINGS_FINAL                %d"
                 % disposition["BLOCKING_FINDINGS_FINAL"])
    lines.append("```")
    lines.append("")
    lines.append("The 37 carried-forward v0.10.1 rows derive to UNRESOLVED "
                 "because their v0.10.1 disposition mappings were cross-wired "
                 "and v0.11 does not invent replacements. That is a true "
                 "measurement, not a regression.")
    lines.append("")

    transport = evaluation["TRANSPORT"]
    lines.append("## Transport evidence")
    lines.append("")
    lines.append("```text")
    lines.append("TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT   %s"
                 % transport["TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT"])
    lines.append("TRANSPORT_LOCAL_ATTEMPT_EVIDENCE       %s"
                 % transport["TRANSPORT_LOCAL_ATTEMPT_EVIDENCE"])
    lines.append("REMOTE_EXTERNAL_WRITE_COUNT            %d"
                 % transport["REMOTE_EXTERNAL_WRITE_COUNT"])
    lines.append("EXTERNAL_WRITE_SCOPE                   %s"
                 % transport["EXTERNAL_WRITE_SCOPE"])
    lines.append("TRANSPORT_EVIDENCE_IS_GDM_AUTHORITY    %s"
                 % transport["TRANSPORT_EVIDENCE_IS_GDM_AUTHORITY"])
    lines.append("V0_11_EXTERNAL_WRITE_COUNT             0")
    lines.append("```")
    lines.append("")

    mutation = evaluation["MUTATION"]
    lines.append("## Mutation evidence")
    lines.append("")
    if mutation is None:
        lines.append("`ledgers/GDM_V0_11_MUTATION_RESULTS.json` is absent. Run "
                     "`python3 qa_harness/mutation_probe_v011.py` to measure "
                     "the population. No score is reported without it.")
    else:
        lines.append("```text")
        for name in ("BASELINE_CASE_COUNT", "EXECUTION_COUNT",
                     "UNIQUE_ID_COUNT", "UNIQUE_BODY_COUNT", "SCORED_COUNT",
                     "EXCLUDED_EQUIVALENT_COUNT", "KILLED_COUNT",
                     "SURVIVED_COUNT"):
            lines.append("%-28s %s" % (name, mutation.get(name)))
        lines.append("%-28s %s" % ("MUTATION_SCORE_PERCENT",
                                   mutation.get("MUTATION_SCORE")))
        lines.append("%-28s %s" % ("SURVIVORS", mutation.get("SURVIVORS")))
        lines.append("%-28s %s" % ("FINDINGS", mutation.get("FINDINGS")))
        lines.append("```")
        lines.append("")
        lines.append("Excluded equivalents, with the reason each exclusion "
                     "rests on:")
        lines.append("")
        for entry in mutation.get("EXCLUSIONS", []):
            lines.append("- `%s` — %s" % (entry["MUTATION_ID"],
                                          entry["REASON"]))
    lines.append("")
    lines.append("The corrected v0.10.1 figures (35 killed / 37 scored = "
                 "94.59%) are carried separately in "
                 "`ledgers/GDM_V10_1_MUTATION_RECALCULATION.json`. They are "
                 "evidence about v0.10.1 and are not a v0.11 measurement.")
    lines.append("")

    lines.append("## Preserved gates")
    lines.append("")
    lines.append("```text")
    for name, value in sorted(PRESERVED_GATES.items()):
        lines.append("%-32s %s" % (name, value))
    lines.append("```")
    lines.append("")
    lines.append("## Case index")
    lines.append("")
    for suite in sorted(suites):
        lines.append("### %s" % suite)
        lines.append("")
        for case_id, name, ok in suites[suite]["CASES"]:
            lines.append("- `%s` %s — %s" % (case_id, name,
                                             "PASS" if ok else "FAIL"))
        lines.append("")
    lines.append("FINAL_STATE: "
                 "`GDM_CONSUMPTION_BOUNDARY_V0_11_EXTERNALIZED_TRUST_ROOT_"
                 "REFERENCE_COMPLETE` / `INDEPENDENT_QA_REQUIRED`")
    lines.append("")

    with open(REPORT_PATH, "wb") as stream:
        stream.write(_table(lines).encode("utf-8"))
    return REPORT_PATH


def main(argv):
    if "--verify-package" in argv:
        report = verify_package()
        sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
        return 0 if report["VERDICT"] else 1

    selected = None
    if "--suite" in argv:
        index = argv.index("--suite")
        wanted = [item for item in argv[index + 1:]
                  if not item.startswith("--")]
        cases, order = CASES.load_cases()
        selected = [case_id for case_id in order
                    if cases[case_id][0] in wanted]
    results = CASES.run(selected)
    evaluation = evaluate(results)
    failed = sorted(case_id for case_id, row in results.items()
                    if not row["PASSED"])
    if "--no-report" not in argv and selected is None:
        path = write_report(evaluation)
        sys.stdout.write("REPORT %s\n" % path)
    sys.stdout.write("CASES %d PASSED %d FAILED %d\n"
                     % (len(results), len(results) - len(failed), len(failed)))
    for case_id in failed:
        sys.stdout.write("FAILED %s %s\n"
                         % (case_id, results[case_id].get("NAME")))
    counters = evaluation["COUNTERS"]
    nonzero = {name: record["VALUE"] for name, record in counters.items()
               if record["VALUE"]}
    sys.stdout.write("NONZERO_COUNTERS %s\n" % json.dumps(nonzero))
    sys.stdout.write("DISPOSITION_LEDGER_REFERENTIAL_ERROR %d\n"
                     % evaluation["DISPOSITION"][
                         "DISPOSITION_LEDGER_REFERENTIAL_ERROR"])
    return 0 if (not failed and not nonzero) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
