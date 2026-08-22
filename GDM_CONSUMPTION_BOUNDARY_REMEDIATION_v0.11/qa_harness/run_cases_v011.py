"""Run named regression cases in THIS package and print a JSON verdict map.

    python3 qa_harness/run_cases_v011.py <case-id> [<case-id> ...]
    python3 qa_harness/run_cases_v011.py --suite authority

Used two ways: by the runner to execute a suite, and by the mutation probe to
execute one mutation's kill set against a MUTATED COPY of the package. In the
second use the copy is a different directory, so the case IDs resolve against
the mutated code and not against this one.

A case that raises counts as failed, not as an error to be excused: an
implementation that crashes under a regression case has not passed it.
"""

import json
import os
import sys
import traceback

_HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(_HERE)
for _path in (os.path.join(PACKAGE_ROOT, "tests"),
              os.path.join(PACKAGE_ROOT, "impl"),
              os.path.join(PACKAGE_ROOT, "shared")):
    sys.path.insert(0, _path)

SUITES = ("authority", "totality", "transaction", "integrity", "evidence")


def load_cases():
    cases = {}
    order = []
    for suite in SUITES:
        module = __import__("cases_%s_v011" % suite)
        for case_id, name, function in module.CASES:
            cases[case_id] = (suite, name, function)
            order.append(case_id)
    return cases, order


def run(selected):
    cases, order = load_cases()
    results = {}
    for case_id in (selected or order):
        entry = cases.get(case_id)
        if entry is None:
            results[case_id] = {"PASSED": False, "DETAIL": "UNKNOWN_CASE_ID"}
            continue
        suite, name, function = entry
        try:
            passed, detail = function()
        except Exception:
            passed, detail = False, {"RAISED": traceback.format_exc()[-600:]}
        results[case_id] = {"PASSED": bool(passed), "SUITE": suite,
                            "NAME": name, "DETAIL": detail}
    return results


def main(argv):
    selected = None
    if len(argv) > 1 and argv[1] == "--suite":
        cases, order = load_cases()
        wanted = argv[2:]
        selected = [case_id for case_id in order
                    if cases[case_id][0] in wanted]
    elif len(argv) > 1:
        selected = argv[1:]
    results = run(selected)
    sys.stdout.write(json.dumps(results, sort_keys=True, default=str) + "\n")
    return 0 if all(row["PASSED"] for row in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
