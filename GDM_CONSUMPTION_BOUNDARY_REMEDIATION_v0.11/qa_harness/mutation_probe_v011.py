"""Mutation probe for v0.11.

    python3 qa_harness/mutation_probe_v011.py [--manifest PATH] [--out PATH]

For each scored mutation: copy the package to a temporary directory, apply
the exact `(FILE, FIND, REPLACE)` triple, run that mutation's declared kill
set against the COPY, and record KILLED if any kill case fails.

Three properties this harness has that the v0.10.1 one did not:

  * A mutation whose FIND string does not appear EXACTLY ONCE is a hard error
    (`ANCHOR_NOT_UNIQUE`), not a silently skipped mutation. A mutation that
    did not apply cannot be reported as killed.
  * A BASELINE run of every kill case happens first. If a case fails on
    unmutated code, the whole probe fails: a red baseline makes every kill
    meaningless.
  * A suite that raises is a FAILED case, not a discarded suite. v0.10.1's
    probe silently discarded the entire red-team suite if it raised.

Output is a JSON results map consumed by `mutation_accounting_v011`, which
does the arithmetic. This file measures; it does not score.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(PACKAGE_ROOT, "impl"))

import mutation_accounting_v011 as ACCOUNT  # noqa: E402

DEFAULT_MANIFEST = os.path.join(PACKAGE_ROOT, "ledgers",
                                "GDM_V0_11_MUTATION_MANIFEST.json")
DEFAULT_OUT = os.path.join(PACKAGE_ROOT, "ledgers",
                           "GDM_V0_11_MUTATION_RESULTS.json")

ANCHOR_NOT_UNIQUE = "ANCHOR_NOT_UNIQUE"
FILE_ABSENT = "MUTATION_FILE_ABSENT"


def _copy_package(destination):
    shutil.copytree(PACKAGE_ROOT, destination,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return destination


def _run_cases(package, case_ids):
    completed = subprocess.run(
        [sys.executable, os.path.join(package, "qa_harness",
                                      "run_cases_v011.py")] + list(case_ids),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=1800,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    try:
        return json.loads(completed.stdout.decode("utf-8").strip().split("\n")[-1])
    except Exception:
        return {"_HARNESS": {"PASSED": False,
                             "DETAIL": completed.stderr.decode("utf-8")[-600:]}}


def apply_mutation(package, mutation):
    """Apply one mutation in place. Returns findings (empty when applied)."""
    path = os.path.join(package, mutation["FILE"])
    if not os.path.isfile(path):
        return [FILE_ABSENT + ":" + mutation["FILE"]]
    with open(path, "rb") as stream:
        source = stream.read().decode("utf-8")
    occurrences = source.count(mutation["FIND"])
    if occurrences != 1:
        return [ANCHOR_NOT_UNIQUE + ":%d" % occurrences]
    with open(path, "wb") as stream:
        stream.write(source.replace(mutation["FIND"],
                                    mutation["REPLACE"]).encode("utf-8"))
    return []


def probe(manifest_path=DEFAULT_MANIFEST, out_path=DEFAULT_OUT):
    manifest = ACCOUNT.load(manifest_path)
    scored = manifest["SCORED_MUTATIONS"]
    baseline_cases = sorted(set(
        case for mutation in scored for case in mutation["KILL_CASES"]))

    root = tempfile.mkdtemp(prefix="gdm-mutation-")
    results = {"BASELINE": {}, "MUTATIONS": {}, "FINDINGS": []}
    try:
        baseline_package = _copy_package(os.path.join(root, "baseline"))
        baseline = _run_cases(baseline_package, baseline_cases)
        results["BASELINE"] = {case: row["PASSED"]
                               for case, row in sorted(baseline.items())}
        failed_baseline = sorted(case for case, passed
                                 in results["BASELINE"].items() if not passed)
        if failed_baseline:
            results["FINDINGS"].append(
                "BASELINE_RED:" + ",".join(failed_baseline))
            results["BASELINE_CASE_COUNT"] = len(baseline_cases)
            return results
        results["BASELINE_CASE_COUNT"] = len(baseline_cases)

        for index, mutation in enumerate(scored):
            mutation_id = mutation["MUTATION_ID"]
            package = _copy_package(os.path.join(root, "m%03d" % index))
            findings = apply_mutation(package, mutation)
            if findings:
                results["MUTATIONS"][mutation_id] = {
                    "KILLED": False, "FINDINGS": findings}
                results["FINDINGS"].append(mutation_id + ":" + findings[0])
                shutil.rmtree(package, ignore_errors=True)
                continue
            observed = _run_cases(package, mutation["KILL_CASES"])
            killers = sorted(case for case, row in observed.items()
                             if not row["PASSED"])
            results["MUTATIONS"][mutation_id] = {
                "KILLED": bool(killers), "KILLED_BY": killers,
                "KILL_CASES": mutation["KILL_CASES"]}
            shutil.rmtree(package, ignore_errors=True)
            sys.stderr.write("%s %s %s\n" % (
                mutation_id, "KILLED" if killers else "SURVIVED",
                ",".join(killers)))
            sys.stderr.flush()
    finally:
        shutil.rmtree(root, ignore_errors=True)

    if out_path:
        with open(out_path, "wb") as stream:
            stream.write((json.dumps(results, indent=2, sort_keys=True)
                          + "\n").encode("utf-8"))
    return results


def main(argv):
    manifest_path = DEFAULT_MANIFEST
    out_path = DEFAULT_OUT
    index = 1
    while index < len(argv):
        if argv[index] == "--manifest":
            manifest_path = argv[index + 1]
            index += 2
        elif argv[index] == "--out":
            out_path = argv[index + 1]
            index += 2
        else:
            index += 1
    results = probe(manifest_path, out_path)
    killed = len([row for row in results["MUTATIONS"].values()
                  if row.get("KILLED")])
    total = len(results["MUTATIONS"])
    sys.stdout.write("KILLED %d/%d  FINDINGS %s\n"
                     % (killed, total, results["FINDINGS"]))
    return 0 if (total and killed == total and not results["FINDINGS"]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
