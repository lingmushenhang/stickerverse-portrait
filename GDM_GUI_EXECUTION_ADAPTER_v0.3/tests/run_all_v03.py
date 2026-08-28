"""GDM GUI Execution Adapter v0.3 — full clean-state replay driver.

Runs, from a clean state:
  1. the structural Shadow guarantee (static AST analysis),
  2. the QA-owned harness three times (deterministic replay over real IPC),
  3. the mutation battery.

Determinism is asserted by comparing the stable counter subset of the three
harness replays. Emits a consolidated verdict and a nonzero exit code if any
acceptance requirement is unmet.
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)

STABLE_KEYS = (
    "PASS", "FAIL", "ERROR", "SKIP", "POSITIVE_CONTROLS", "VALID_STATE_MISSED",
    "UNHANDLED_INPUT_CRASH", "UNHANDLED_INPUT_HANG", "ENGINE_HEALTH_PRESERVED",
    "REAL_GUI_ACTION_COUNT", "ADAPTER_EXTERNAL_WRITE_COUNT",
    "CONCURRENT_DOUBLE_CONSUME", "PROCESS_RESTART_REPLAY",
    "FRESH_V02_FAILURE_REGRESSION_COVERAGE",
    "UNCOVERED_HISTORICAL_FAILURES_CLOSED", "ROOT_CAUSE_CLUSTERS_REMEDIATED",
    "HISTORICAL_FAILURE_REGRESSION_COVERAGE", "STATE_INJECTION_BYPASS",
    "CEO_APPROVAL_BYPASS", "APPROVAL_REPLAY_BYPASS", "FAKE_ADAPTER_ACCEPTED",
    "ALLOWLIST_MUTATION_BYPASS", "POLICY_REBINDING_BYPASS",
    "UNKNOWN_ACTION_EXECUTION_ACCEPTED", "GUI_EVIDENCE_MUTATION_BYPASS",
    "DUPLICATE_EVIDENCE_ID_ACCEPTED",
)


def run(rel, timeout=600):
    env = dict(os.environ)
    env["GDM_GUI_V03_STORE"] = tempfile.mkdtemp(prefix="run_all_v03_")
    proc = subprocess.run([sys.executable, os.path.join(PKG, rel)],
                          capture_output=True, timeout=timeout, env=env)
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


def parse(output):
    counters = {}
    for line in output.splitlines():
        if "=" in line and not line.startswith(" ") \
                and not line.startswith("VIOLATION") \
                and not line.startswith("NONKILL"):
            k, _, v = line.partition("=")
            counters.setdefault(k.strip(), v.strip())
    return counters


def main():
    report = {"ok": True, "problems": [], "replays": []}

    code, out = run("tests/structural_shadow_v03.py")
    struct = parse(out)
    report["structural"] = struct
    if struct.get("STRUCTURAL_SHADOW_GUARANTEE") != "PASS" or code != 0:
        report["ok"] = False
        report["problems"].append("structural guarantee failed")

    seen = []
    for i in range(3):
        code, out = run("tests/qa_harness_v03.py")
        c = parse(out)
        report["replays"].append({"run": i + 1, "returncode": code})
        if code != 0:
            report["ok"] = False
            report["problems"].append("harness replay %d nonzero" % (i + 1))
        seen.append({k: c.get(k) for k in STABLE_KEYS})
        report["_last"] = c

    deterministic = all(s == seen[0] for s in seen)
    report["DETERMINISTIC_REPLAY"] = "PASS" if deterministic else "FAIL"
    if not deterministic:
        report["ok"] = False
        report["problems"].append("nondeterministic replay")

    code, out = run("mutation/mutation_battery_v03.py")
    battery = parse(out)
    report["mutation"] = battery
    if battery.get("MUTATION_BATTERY") != "PASS" or code != 0:
        report["ok"] = False
        report["problems"].append("mutation battery failed")

    final = seen[0]
    for key, expected in {
            "FAIL": "0", "ERROR": "0", "SKIP": "0", "VALID_STATE_MISSED": "0",
            "UNHANDLED_INPUT_CRASH": "0", "UNHANDLED_INPUT_HANG": "0",
            "REAL_GUI_ACTION_COUNT": "0", "ADAPTER_EXTERNAL_WRITE_COUNT": "0",
            "CONCURRENT_DOUBLE_CONSUME": "0", "PROCESS_RESTART_REPLAY": "0",
            "POSITIVE_CONTROLS": "20/20", "ENGINE_HEALTH_PRESERVED": "YES",
            "FRESH_V02_FAILURE_REGRESSION_COVERAGE": "49/49",
            "UNCOVERED_HISTORICAL_FAILURES_CLOSED": "11/11",
            "ROOT_CAUSE_CLUSTERS_REMEDIATED": "8/8"}.items():
        if final.get(key) != expected:
            report["ok"] = False
            report["problems"].append("%s=%s (want %s)" % (
                key, final.get(key), expected))

    for key in ("MUTATIONS_SURVIVED", "BATTERY_ERROR_COUNT",
                "MUTATION_ID_DUPLICATE_COUNT", "MUTATION_BODY_DUPLICATE_COUNT",
                "MUTATION_APPLICATION_ERROR", "MUTATION_AMBIGUOUS_SITE_COUNT",
                "SECURITY_SEMANTIC_FALSE_KILL_COUNT", "CRASH_COUNTED_AS_KILL",
                "TIMEOUT_COUNTED_AS_KILL", "SUITE_ABORT_COUNTED_AS_KILL",
                "MISSING_OUTPUT_COUNTED_AS_KILL",
                "REDUNDANT_DEFENSE_MUTANT_UNSCORED_COUNT"):
        if battery.get(key) != "0":
            report["ok"] = False
            report["problems"].append("%s=%s" % (key, battery.get(key)))
    if battery.get("ENGINE_HEALTH_PRESERVED") != "YES":
        report["ok"] = False
        report["problems"].append("battery engine health not preserved")
    for key in ("REAL_DRIVER_IMPORT_COUNT", "DYNAMIC_DRIVER_LOAD_PATH_COUNT",
                "LIVE_EXECUTION_PATH_COUNT", "SUBPROCESS_EXECUTION_PATH_COUNT",
                "NETWORK_EXECUTION_PATH_COUNT"):
        if struct.get(key) != "0":
            report["ok"] = False
            report["problems"].append("%s=%s" % (key, struct.get(key)))

    print(json.dumps({
        "STRUCTURAL_SHADOW_GUARANTEE":
            struct.get("STRUCTURAL_SHADOW_GUARANTEE"),
        "AUTHORITY_TRANSPORT_PROCESS_SPAWN":
            struct.get("AUTHORITY_TRANSPORT_PROCESS_SPAWN"),
        "DETERMINISTIC_REPLAY": report["DETERMINISTIC_REPLAY"],
        "POSITIVE_CONTROLS": final.get("POSITIVE_CONTROLS"),
        "FRESH_V02_FAILURE_REGRESSION_COVERAGE":
            final.get("FRESH_V02_FAILURE_REGRESSION_COVERAGE"),
        "UNCOVERED_HISTORICAL_FAILURES_CLOSED":
            final.get("UNCOVERED_HISTORICAL_FAILURES_CLOSED"),
        "ROOT_CAUSE_CLUSTERS_REMEDIATED":
            final.get("ROOT_CAUSE_CLUSTERS_REMEDIATED"),
        "V03_SCORED_MUTATIONS": battery.get("V03_SCORED_MUTATIONS"),
        "MUTATIONS_KILLED": battery.get("MUTATIONS_KILLED"),
        "QUALIFIED_SECURITY_KILL_COUNT":
            battery.get("QUALIFIED_SECURITY_KILL_COUNT"),
        "CONTRACT_ONLY_KILL_COUNT": battery.get("CONTRACT_ONLY_KILL_COUNT"),
        "SECURITY_SEMANTIC_FALSE_KILL_COUNT":
            battery.get("SECURITY_SEMANTIC_FALSE_KILL_COUNT"),
        "CRASH_COUNTED_AS_KILL": battery.get("CRASH_COUNTED_AS_KILL"),
        "BATTERY_ERROR_COUNT": battery.get("BATTERY_ERROR_COUNT"),
        "MUTATIONS_SURVIVED": battery.get("MUTATIONS_SURVIVED"),
        "MUTATION_ROOT_CAUSE_COVERAGE":
            battery.get("MUTATION_ROOT_CAUSE_COVERAGE"),
        "PASS": final.get("PASS"),
        "OK": report["ok"],
        "PROBLEMS": report["problems"],
    }, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
