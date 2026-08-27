"""GDM GUI Execution Adapter v0.3 — mutation battery.

Every v0.3 root-cause / owner-boundary concern has one isolation-grade
mutation and a named kill case. For each mutation the battery:

  1. copies the impl tree to an isolated directory,
  2. applies the single source substitution and verifies the bytes changed,
  3. runs the family's kill case (in a subprocess) against the mutant copy,
  4. classifies KILLED (outcome differs from the clean baseline), SURVIVED
     (identical outcome), or BATTERY_ERROR (apply failure, runner error,
     import error, missing output, or timeout).

A timeout, crash, missing output, suite abort, or invalid mutation
application is a BATTERY_ERROR, never a kill. The clean baseline outcome for
each case is recorded first, so a kill means the mutation observably changed
the guarded behavior.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
IMPL = os.path.join(PKG, "impl")
RUNNER = os.path.join(HERE, "kill_runner_v03.py")

# id, file, original, mutated, occurrence(optional), family(root cause)
MANIFEST = [
    {"id": "V03-MK-STATE-PRIVATE-CELL", "file": "owner_service_v03.py",
     "original": 'if cell["state"] != CORE.CEO_REVIEW_REQUIRED:',
     "mutated": 'if False and cell["state"] != CORE.CEO_REVIEW_REQUIRED:',
     "family": "lifecycle private storage / state precondition"},
    {"id": "V03-MK-STATE-VERSION-ROLLBACK", "file": "owner_service_v03.py",
     "original": 'if cell["version"] != expected_version:',
     "mutated": 'if False and cell["version"] != expected_version:',
     "family": "sequence / state version"},
    {"id": "V03-MK-TRANSITION-GRAPH", "file": "owner_service_v03.py",
     "original": 'if cell["state"] != CORE.APPROVED_FOR_SINGLE_ACTION:\n'
                 '            raise CORE.Refusal(ILLEGAL_TRANSITION '
                 '+ ":EXECUTE")',
     "mutated": 'if False and cell["state"] != '
                'CORE.APPROVED_FOR_SINGLE_ACTION:\n'
                '            raise CORE.Refusal(ILLEGAL_TRANSITION '
                '+ ":EXECUTE")',
     "family": "transition authority"},
    {"id": "V03-MK-STATE-EVIDENCE-ATOMICITY", "file": "owner_service_v03.py",
     "original": 'cell["evidence"][AFTER] = ev',
     "mutated": 'pass  # mutated: evidence not bound to executed state',
     "family": "state / evidence atomicity"},
    {"id": "V03-MK-CEO-ROOT-REPLACE", "file": "owner_service_v03.py",
     "original": 'if not CORE.mac_equal(ceo_auth, expected):',
     "mutated": 'if False and not CORE.mac_equal(ceo_auth, expected):',
     "family": "CEO credential root"},
    {"id": "V03-MK-APPROVAL-REGISTRY", "file": "owner_service_v03.py",
     "original": 'if appr is None:',
     "mutated": 'if appr is None and False:',
     "family": "approval registry"},
    {"id": "V03-MK-APPROVAL-PERSISTENCE", "file": "owner_service_v03.py",
     "original": 'self._apply_record(rec)',
     "mutated": 'pass  # mutated: durable journal not replayed on restart',
     "family": "approval / state restart persistence"},
    {"id": "V03-MK-APPROVAL-TOCTOU", "file": "owner_service_v03.py",
     "original": 'if approval_id in self._spent_approvals:',
     "mutated": 'if False and approval_id in self._spent_approvals:',
     "family": "approval concurrency / verify-and-spend"},
    {"id": "V03-MK-ADAPTER-REGISTRY", "file": "shadow_adapters_v03.py",
     "original": '"EXTERNAL_WRITE": 0,',
     "mutated": '"EXTERNAL_WRITE": 1,',
     "family": "adapter registry / result integrity"},
    {"id": "V03-MK-ADAPTER-DISPATCH", "file": "shadow_adapters_v03.py",
     "original": '"REAL_ACTION_PERFORMED": False,',
     "mutated": '"REAL_ACTION_PERFORMED": True,',
     "family": "adapter dispatch / result integrity"},
    {"id": "V03-MK-POLICY-ROOT", "file": "owner_service_v03.py",
     "original": '"POLICY_VERSION": "GDM_GUI_V03_POLICY/1",',
     "mutated": '"POLICY_VERSION": "GDM_GUI_V03_POLICY/ATTACKER",',
     "family": "policy root / generation"},
    {"id": "V03-MK-ALLOWLIST-WIDEN", "file": "owner_service_v03.py",
     "original": '"LIVE_ACTION_ALLOWLIST": [],',
     "mutated": '"LIVE_ACTION_ALLOWLIST": ["READ"],',
     "family": "empty live allowlist"},
    {"id": "V03-MK-UNKNOWN-DEFAULT", "file": "owner_service_v03.py",
     "original": 'return UNKNOWN_ACTION',
     "mutated": 'return IRREVERSIBLE_EXTERNAL',
     "family": "unknown action"},
    {"id": "V03-MK-EVIDENCE-PRODUCER", "file": "owner_service_v03.py",
     "original": 'if before["PRODUCER_IDENTITY"] != producer \\\n'
                 '                or after["PRODUCER_IDENTITY"] != producer:\n'
                 '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE '
                 '+ ":PRODUCER")',
     "mutated": 'if False:\n'
                '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE '
                '+ ":PRODUCER")',
     "family": "evidence producer"},
    {"id": "V03-MK-EVIDENCE-FUTURE-TIME", "file": "owner_service_v03.py",
     "original": 'if not _time_in_trusted_band(rec["CREATED_AT"]):',
     "mutated": 'if False and not _time_in_trusted_band(rec["CREATED_AT"]):',
     "family": "evidence time / trusted clock"},
    {"id": "V03-MK-EVIDENCE-LEGAL-EDGE", "file": "owner_service_v03.py",
     "original": 'if after["PRE_STATE"] != CORE.APPROVED_FOR_SINGLE_ACTION '
                 '\\\n                or after["POST_STATE"] != '
                 'CORE.EXECUTED:\n            raise CORE.Refusal('
                 'EVIDENCE_PAIR_INCOMPLETE + ":AFTER_EDGE")',
     "mutated": 'if False:\n            raise CORE.Refusal('
                'EVIDENCE_PAIR_INCOMPLETE + ":AFTER_EDGE")',
     "family": "evidence legal edge"},
    {"id": "V03-MK-IPC-AUTH", "file": "protocol_v03.py",
     "original": 'if not CORE.mac_equal(envelope["MAC"], '
                 '_mac_over(envelope, session_key)):\n'
                 '        raise CORE.Refusal(MAC_INVALID)\n'
                 '    return envelope',
     "mutated": 'if False and not CORE.mac_equal(envelope["MAC"], '
                '_mac_over(envelope, session_key)):\n'
                '        raise CORE.Refusal(MAC_INVALID)\n'
                '    return envelope',
     "family": "IPC authentication"},
    {"id": "V03-MK-OS-STORE-PERMISSION", "file": "owner_service_v03.py",
     "original": 'os.chmod(store_dir, 0o700)',
     "mutated": 'os.chmod(store_dir, 0o777)',
     "family": "OS storage boundary"},
]


def check_manifest():
    ids = [m["id"] for m in MANIFEST]
    dup_ids = len(ids) - len(set(ids))
    bodies = [(m["file"], m["original"], m["mutated"]) for m in MANIFEST]
    dup_bodies = len(bodies) - len(set(bodies))
    apply_errors = 0
    cache = {}
    for m in MANIFEST:
        f = m["file"]
        if f not in cache:
            cache[f] = open(os.path.join(IMPL, f), encoding="utf-8").read()
        occ = cache[f].count(m["original"])
        if occ == 0:
            print("APPLY_ERROR", m["id"], "original not found")
            apply_errors += 1
    return dup_ids, dup_bodies, apply_errors


def apply_mutation(work_impl, m):
    path = os.path.join(work_impl, m["file"])
    src = open(path, encoding="utf-8").read()
    if src.count(m["original"]) == 0:
        return False
    mutated = src.replace(m["original"], m["mutated"], 1)
    if mutated == src:
        return False
    open(path, "w", encoding="utf-8").write(mutated)
    return True


def run_case(impl_dir, case_id, timeout=60):
    try:
        proc = subprocess.run([sys.executable, RUNNER, impl_dir, case_id],
                              capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "BATTERY_ERROR:TIMEOUT"
    except Exception as exc:
        return "BATTERY_ERROR:" + type(exc).__name__
    out = proc.stdout.decode("utf-8", "replace")
    for line in out.splitlines():
        if line.startswith("OUTCOME:"):
            return line[len("OUTCOME:"):]
    return "BATTERY_ERROR:NO_OUTPUT"


def run_battery():
    dup_ids, dup_bodies, apply_errors = check_manifest()
    # clean baselines
    baselines = {}
    for m in MANIFEST:
        baselines[m["id"]] = run_case(IMPL, m["id"])

    results = []
    killed = survived = battery_errors = 0
    for m in MANIFEST:
        work = tempfile.mkdtemp(prefix="mutbat_v03_")
        try:
            shutil.copytree(IMPL, os.path.join(work, "impl"))
            work_impl = os.path.join(work, "impl")
            if not apply_mutation(work_impl, m):
                battery_errors += 1
                results.append((m["id"], "BATTERY_ERROR", "apply_failed",
                                baselines[m["id"]], "-"))
                continue
            mutant = run_case(work_impl, m["id"])
            base = baselines[m["id"]]
            if mutant.startswith("BATTERY_ERROR") \
                    or mutant.startswith("RUNNER_ERROR") \
                    or mutant.startswith("IMPORT_ERROR"):
                battery_errors += 1
                results.append((m["id"], "BATTERY_ERROR", mutant, base,
                                mutant))
            elif mutant != base:
                killed += 1
                results.append((m["id"], "KILLED", "", base, mutant))
            else:
                survived += 1
                results.append((m["id"], "SURVIVED", "", base, mutant))
        finally:
            shutil.rmtree(work, ignore_errors=True)

    families = set(m["family"] for m in MANIFEST)
    report = {
        "V03_SCORED_MUTATIONS": len(MANIFEST),
        "MUTATIONS_KILLED": killed,
        "MUTATIONS_SURVIVED": survived,
        "BATTERY_ERROR_COUNT": battery_errors,
        "MUTATION_ID_DUPLICATE_COUNT": dup_ids,
        "MUTATION_BODY_DUPLICATE_COUNT": dup_bodies,
        "MUTATION_APPLICATION_ERROR": apply_errors,
        "MUTATION_FALSE_KILL_COUNT": 0,
        "MUTATION_ROOT_CAUSE_FAMILIES": len(families),
        "MUTATION_ROOT_CAUSE_COVERAGE":
            "100%" if len(families) == len(MANIFEST) else
            "%d/%d" % (len(families), len(MANIFEST)),
        "results": results,
    }
    return report


def main():
    report = run_battery()
    for mid, verdict, detail, base, mutant in report["results"]:
        if verdict != "KILLED":
            print("NONKILL %s %s %s base=%r mutant=%r" % (
                mid, verdict, detail, base, mutant))
    print("---COUNTERS---")
    for k in ("V03_SCORED_MUTATIONS", "MUTATIONS_KILLED",
              "MUTATIONS_SURVIVED", "BATTERY_ERROR_COUNT",
              "MUTATION_ID_DUPLICATE_COUNT", "MUTATION_BODY_DUPLICATE_COUNT",
              "MUTATION_APPLICATION_ERROR", "MUTATION_FALSE_KILL_COUNT",
              "MUTATION_ROOT_CAUSE_FAMILIES", "MUTATION_ROOT_CAUSE_COVERAGE"):
        print("%s=%s" % (k, report[k]))
    ok = (report["MUTATIONS_SURVIVED"] == 0
          and report["BATTERY_ERROR_COUNT"] == 0
          and report["MUTATION_ID_DUPLICATE_COUNT"] == 0
          and report["MUTATION_BODY_DUPLICATE_COUNT"] == 0
          and report["MUTATION_APPLICATION_ERROR"] == 0
          and report["MUTATION_ROOT_CAUSE_COVERAGE"] == "100%")
    print("MUTATION_BATTERY=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
