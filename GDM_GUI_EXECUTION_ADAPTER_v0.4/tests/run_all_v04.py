"""GDM GUI Execution Adapter v0.4 — consolidated release gate.

Runs, from a clean state each time:

  1. the structural Shadow guarantee (static + reachability);
  2. the QA harness, THREE times, each in its own process against its own
     freshly provisioned owner root, asserting that the three runs are
     identical case-for-case;
  3. the mutation battery.

Exits non-zero if any acceptance requirement is unmet. Determinism is asserted
by comparing the three runs' full case ledgers, not just their pass counts: two
runs that both say "PASS=319" while disagreeing about WHICH cases passed are
not deterministic, and this compares the ledgers.

    python3 tests/run_all_v04.py
    python3 tests/run_all_v04.py --json
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
HARNESS = os.path.join(HERE, "qa_harness_v04.py")
STRUCTURAL = os.path.join(HERE, "structural_shadow_v04.py")
BATTERY = os.path.join(PACKAGE, "mutation", "mutation_battery_v04.py")

REPLAYS = 3
HARNESS_TIMEOUT_S = 1800
BATTERY_TIMEOUT_S = 3600


def _run_json(script, timeout):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        completed = subprocess.run([sys.executable, script, "--json"],
                                   cwd=PACKAGE, env=env, timeout=timeout,
                                   stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return None, "TIMEOUT"
    text = completed.stdout.decode("utf-8", "replace")
    try:
        return json.loads(text), None
    except ValueError:
        tail = completed.stderr.decode("utf-8", "replace").strip()
        return None, "UNPARSEABLE_OUTPUT:" + (tail.splitlines()[-1][:160]
                                              if tail else "")


def _run_text(script, timeout):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    completed = subprocess.run([sys.executable, script], cwd=PACKAGE, env=env,
                               timeout=timeout, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
    return completed.returncode, completed.stdout.decode("utf-8", "replace")


def ledger(payload):
    """The comparable shape of one run: every case and its outcome."""
    return sorted((row["CASE"], row["OUTCOME"]) for row in payload["ROWS"])


def main(argv):
    report = {"SCHEMA": "GDM_GUI_V04_RELEASE_GATE/1", "REPLAYS": []}

    code, text = _run_text(STRUCTURAL, 600)
    report["STRUCTURAL_SHADOW_GUARANTEE"] = "PASS" if code == 0 else "FAIL"
    if "--json" not in argv:
        print(text.rstrip())
        print()

    ledgers = []
    for index in range(REPLAYS):
        payload, error = _run_json(HARNESS, HARNESS_TIMEOUT_S)
        if payload is None:
            report["REPLAYS"].append({"RUN": index + 1, "VERDICT": "ERROR",
                                      "REASON": error})
            ledgers.append(None)
            continue
        report["REPLAYS"].append({
            "RUN": index + 1, "VERDICT": payload["VERDICT"],
            "PASS": payload["PASS"], "FAIL": payload["FAIL"],
            "ERROR": payload["ERROR"], "TOTAL": payload["TOTAL"],
            "COUNTERS": payload["COUNTERS"],
            "SECTIONS": payload["SECTIONS"],
            "KILL_POINT_RECORD": payload["KILL_POINT_RECORD"],
            "FAILURES": payload["FAILURES"]})
        ledgers.append(ledger(payload))
        if "--json" not in argv:
            print("REPLAY %d: PASS=%d FAIL=%d ERROR=%d TOTAL=%d -> %s"
                  % (index + 1, payload["PASS"], payload["FAIL"],
                     payload["ERROR"], payload["TOTAL"], payload["VERDICT"]))

    identical = (all(item is not None for item in ledgers)
                 and all(item == ledgers[0] for item in ledgers))
    report["DETERMINISTIC_REPLAY"] = "PASS" if identical else "FAIL"
    report["THREE_CLEAN_SUITE_RUNS"] = (
        "identical PASS results" if identical else "DIVERGENT")

    battery, battery_error = _run_json(BATTERY, BATTERY_TIMEOUT_S)
    if battery is None:
        report["MUTATION_BATTERY"] = "ERROR"
        report["MUTATION_ERROR"] = battery_error
    else:
        report["MUTATION_BATTERY"] = battery["VERDICT"]
        report["MUTATION_SUMMARY"] = {
            key: battery[key] for key in (
                "MUTATION_REGISTRY_DEFINITION_COUNT", "SCORED_MUTATIONS",
                "QUALIFIED_SECURITY_KILLS", "CONTRACT_ONLY_KILLS",
                "MUTATIONS_SURVIVED", "BATTERY_ERROR_COUNT",
                "CRASH_COUNTED_AS_KILL", "TIMEOUT_COUNTED_AS_KILL",
                "SUITE_ABORT_COUNTED_AS_KILL",
                "MISSING_OUTPUT_COUNTED_AS_KILL",
                "CONTRACT_ONLY_KILL_USED_AS_SECURITY_COVERAGE",
                "QUALIFIED_SECURITY_MUTATION_COVERAGE",
                "FAMILIES_WITHOUT_QUALIFIED_KILL", "SURVIVORS", "ERRORS")}

    gates = (report["STRUCTURAL_SHADOW_GUARANTEE"],
             report["DETERMINISTIC_REPLAY"], report["MUTATION_BATTERY"])
    replays_ok = all(entry.get("VERDICT") == "PASS"
                     for entry in report["REPLAYS"])
    ok = all(gate == "PASS" for gate in gates) and replays_ok
    report["VERDICT"] = "PASS" if ok else "FAIL"

    if "--json" in argv:
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if ok else 1

    print()
    print("STRUCTURAL_SHADOW_GUARANTEE = " + report["STRUCTURAL_SHADOW_GUARANTEE"])
    print("DETERMINISTIC_REPLAY        = " + report["DETERMINISTIC_REPLAY"])
    print("MUTATION_BATTERY            = " + report["MUTATION_BATTERY"])
    if "MUTATION_SUMMARY" in report:
        for key in sorted(report["MUTATION_SUMMARY"]):
            print("  %s = %s" % (key, report["MUTATION_SUMMARY"][key]))
    print()
    print("RELEASE_GATE = " + report["VERDICT"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
