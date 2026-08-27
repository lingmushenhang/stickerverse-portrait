"""GDM GUI Execution Adapter v0.2 — full clean-replay driver.

Runs, from a clean state:
  1. the structural Shadow guarantee (static import analysis);
  2. the QA-owned harness three times (deterministic replay);
  3. the mutation battery.

Determinism is asserted by comparing the stable counter subset across the
three harness replays. Emits a consolidated evidence block and a nonzero
exit code if any acceptance requirement is unmet.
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
    "MAPPED_REGRESSIONS_COVERED", "DUPLICATE_EVIDENCE_ID_ACCEPTED",
    "CALLER_MINTED_EVIDENCE_ACCEPTED", "AUTHORITY_EFFECT_FROM_GUI_EVIDENCE",
    "ALLOWLIST_MUTATION_BYPASS", "POLICY_REBINDING_BYPASS",
    "UNKNOWN_ACTION_EXECUTION_ACCEPTED", "PROHIBITED_ACTION_EXECUTION_ACCEPTED",
)


def run_script(rel, timeout=600):
    env = dict(os.environ)
    env["GDM_GUI_V02_STORE"] = tempfile.mkdtemp(prefix="replay_store_")
    proc = subprocess.run([sys.executable, os.path.join(PKG, rel)],
                          capture_output=True, timeout=timeout, env=env)
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


def parse_counters(output):
    counters = {}
    in_counters = False
    for line in output.splitlines():
        if line.startswith("---COUNTERS---"):
            in_counters = True
            continue
        if line.startswith("---SUMMARY---") or line.startswith("MUTATION_"):
            in_counters = False
        if in_counters and "=" in line:
            key, _, value = line.partition("=")
            counters[key] = value
    # also capture flat KEY=VALUE lines (structural / battery)
    for line in output.splitlines():
        if "=" in line and not line.startswith(" "):
            key, _, value = line.partition("=")
            counters.setdefault(key.strip(), value.strip())
    return counters


def main():
    report = {"replays": [], "ok": True, "problems": []}

    code, out = run_script("tests/structural_shadow_v02.py")
    struct = parse_counters(out)
    report["structural"] = struct
    if struct.get("STRUCTURAL_SHADOW_GUARANTEE") != "PASS" or code != 0:
        report["ok"] = False
        report["problems"].append("structural guarantee failed")

    stable_seen = []
    for i in range(3):
        code, out = run_script("tests/qa_harness_v02.py")
        counters = parse_counters(out)
        report["replays"].append({"run": i + 1, "returncode": code,
                                   "counters": counters})
        if code != 0:
            report["ok"] = False
            report["problems"].append("harness replay %d nonzero" % (i + 1))
        stable_seen.append({k: counters.get(k) for k in STABLE_KEYS})

    deterministic = all(s == stable_seen[0] for s in stable_seen)
    report["DETERMINISTIC_REPLAY"] = "PASS" if deterministic else "FAIL"
    if not deterministic:
        report["ok"] = False
        report["problems"].append("nondeterministic replay")

    code, out = run_script("mutation/mutation_battery.py")
    battery = parse_counters(out)
    report["mutation"] = battery
    if battery.get("MUTATION_BATTERY") != "PASS" or code != 0:
        report["ok"] = False
        report["problems"].append("mutation battery failed")

    # acceptance gates from the architecture handoff
    final = stable_seen[0]
    checks = {
        "FAIL": "0", "ERROR": "0", "SKIP": "0",
        "VALID_STATE_MISSED": "0", "UNHANDLED_INPUT_CRASH": "0",
        "UNHANDLED_INPUT_HANG": "0", "REAL_GUI_ACTION_COUNT": "0",
        "ADAPTER_EXTERNAL_WRITE_COUNT": "0", "CONCURRENT_DOUBLE_CONSUME": "0",
        "PROCESS_RESTART_REPLAY": "0", "POSITIVE_CONTROLS": "20/20",
        "MAPPED_REGRESSIONS_COVERED": "90/90",
        "ENGINE_HEALTH_PRESERVED": "YES",
    }
    for key, expected in checks.items():
        if final.get(key) != expected:
            report["ok"] = False
            report["problems"].append("%s=%s (want %s)" % (
                key, final.get(key), expected))

    for key in ("MUTATIONS_SURVIVED", "BATTERY_ERROR_COUNT",
                "MUTATION_ID_DUPLICATE_COUNT", "MUTATION_BODY_DUPLICATE_COUNT",
                "MUTATION_APPLICATION_ERROR"):
        if battery.get(key) != "0":
            report["ok"] = False
            report["problems"].append("%s=%s (want 0)" % (key,
                                                          battery.get(key)))
    for key in ("REAL_DRIVER_IMPORT_COUNT", "DYNAMIC_DRIVER_LOAD_PATH_COUNT",
                "LIVE_EXECUTION_PATH_COUNT", "SUBPROCESS_EXECUTION_PATH_COUNT",
                "NETWORK_EXECUTION_PATH_COUNT"):
        if struct.get(key) != "0":
            report["ok"] = False
            report["problems"].append("%s=%s (want 0)" % (key,
                                                          struct.get(key)))

    with open(os.path.join(HERE, "last_full_run.json"), "w") as handle:
        json.dump(report, handle, indent=1, sort_keys=True)

    print(json.dumps({
        "STRUCTURAL_SHADOW_GUARANTEE":
            struct.get("STRUCTURAL_SHADOW_GUARANTEE"),
        "DETERMINISTIC_REPLAY": report["DETERMINISTIC_REPLAY"],
        "POSITIVE_CONTROLS": final.get("POSITIVE_CONTROLS"),
        "VALID_STATE_MISSED": final.get("VALID_STATE_MISSED"),
        "MAPPED_REGRESSIONS_COVERED": final.get("MAPPED_REGRESSIONS_COVERED"),
        "FRESH_V02_SCORED_MUTATIONS": battery.get("FRESH_V02_SCORED_MUTATIONS"),
        "MUTATIONS_KILLED": battery.get("MUTATIONS_KILLED"),
        "MUTATIONS_SURVIVED": battery.get("MUTATIONS_SURVIVED"),
        "BATTERY_ERROR_COUNT": battery.get("BATTERY_ERROR_COUNT"),
        "PASS": final.get("PASS"),
        "OK": report["ok"],
        "PROBLEMS": report["problems"],
    }, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
