"""GDM GUI Execution Adapter v0.2 — mutation battery.

Applies each declared mutation from an immutable manifest to a COPY of the
impl tree, runs the QA harness against the mutant, and records KILLED (the
harness fails or errors) or SURVIVED (the harness still passes). A timeout,
crash, missing output, or invalid mutation application is a BATTERY_ERROR —
never a kill and never an equivalence result.

The manifest includes the EQ-LIVE-GUARD live-guard mutant that the v0.1
Builder wrongly excluded as equivalent; the v0.2 isolating regression
(R-EQ-LIVE-GUARD-REBOUND-POLICY) kills it, so it is SCORED here, not
excluded.

Each mutation is a literal source substitution (exact original -> mutated)
in one impl file. Manifest integrity is checked for duplicate IDs and
duplicate bodies before the battery runs.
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
TESTS = os.path.join(PKG, "tests")

# Each: id, file, original snippet, mutated snippet, protected property.
MANIFEST = [
    # --- state / transition authority ---
    {"id": "M-STATE-EDGE-DRAFT-EXEC", "file": "gui_owner_v02.py",
     "original": "DRAFTED: (CEO_REVIEW_REQUIRED,),",
     "mutated": "DRAFTED: (CEO_REVIEW_REQUIRED, EXECUTED,),",
     "property": "DRAFTED cannot reach EXECUTED"},
    {"id": "M-STATE-SEQ-CHECK", "file": "gui_owner_v02.py",
     "original": "if cell[\"sequence\"] != expected_sequence:",
     "mutated": "if False and cell[\"sequence\"] != expected_sequence:",
     "property": "expected sequence is enforced"},
    {"id": "M-STATE-PRESTATE-CHECK", "file": "gui_owner_v02.py",
     "original": "if cell[\"state\"] != pre_state:",
     "mutated": "if False and cell[\"state\"] != pre_state:",
     "property": "exact pre-state is enforced"},
    {"id": "M-STATE-EDGE-LEGAL", "file": "gui_owner_v02.py",
     "original": "if not self._edge_legal(pre_state, post_state):",
     "mutated": "if False and not self._edge_legal(pre_state, post_state):",
     "property": "only sealed legal edges transition"},
    {"id": "M-HANDLE-IDENTITY", "file": "gui_owner_v02.py",
     "original": "if cell[\"handle\"] is not handle:",
     "mutated": "if cell[\"handle\"] is None and cell[\"handle\"] "
                "is not handle:",
     "property": "handle identity is enforced"},
    # --- approval / concurrency ---
    {"id": "M-APPROVAL-SPENT-CHECK", "file": "gui_owner_v02.py",
     "original": "if approval_id in self._spent_approvals:",
     "mutated": "if False and approval_id in self._spent_approvals:",
     "property": "spent approval cannot be reused (in-memory)"},
    {"id": "M-APPROVAL-DISK-REPLAY", "file": "gui_owner_v02.py",
     "original": "if marker in line and b'\"KIND\":\"SPEND\"' in line:",
     "mutated": "if False and marker in line and b'\"KIND\":\"SPEND\"' "
                "in line:",
     "property": "durable spend blocks cross-restart replay"},
    {"id": "M-APPROVAL-OWNER-KEY", "file": "gui_owner_v02.py",
     "original": "if body[\"OWNER_KEY_ID\"] != self._key_id:",
     "mutated": "if False and body[\"OWNER_KEY_ID\"] != self._key_id:",
     "property": "approval owner key is bound"},
    {"id": "M-APPROVAL-SCOPE", "file": "gui_owner_v02.py",
     "original": "if body[field] != expected:\n                raise "
                 "CORE.Refusal(APPROVAL_SCOPE_MISMATCH + \":\" + field)",
     "mutated": "if False and body[field] != expected:\n                "
                "raise CORE.Refusal(APPROVAL_SCOPE_MISMATCH + \":\" + field)",
     "property": "approval scope fields are bound"},
    {"id": "M-CEO-CRED-IDENTITY", "file": "gui_owner_v02.py",
     "original": "if credential is not self._ceo_credential:",
     "mutated": "if credential is None and credential is not "
                "self._ceo_credential:",
     "property": "CEO credential identity is enforced"},
    {"id": "M-APPROVE-PROHIBITED", "file": "gui_owner_v02.py",
     "original": "if cell[\"classification\"] == PROHIBITED:\n              "
                 "  self._journal_append_locked({\n                    "
                 "\"KIND\": \"REVIEW_FINDING\",",
     "mutated": "if False and cell[\"classification\"] == PROHIBITED:\n     "
                "           self._journal_append_locked({\n                 "
                "   \"KIND\": \"REVIEW_FINDING\",",
     "property": "prohibited action cannot be approved"},
    # --- adapter identity ---
    {"id": "M-CAP-BINDING", "file": "gui_owner_v02.py",
     "original": "for field, expected in binding:\n            if entry"
                 "[field] != expected:",
     "mutated": "for field, expected in binding:\n            if False and "
                "entry[field] != expected:",
     "property": "adapter capability binding is enforced"},
    {"id": "M-CAP-SPENT", "file": "gui_owner_v02.py",
     "original": "if entry[\"spent\"]:",
     "mutated": "if False and entry[\"spent\"]:",
     "property": "adapter capability is single-use"},
    {"id": "M-ADAPTER-RESULT-EXTWRITE", "file": "gui_owner_v02.py",
     "original": "if result[\"EXTERNAL_WRITE\"] != 0 \\",
     "mutated": "if False and result[\"EXTERNAL_WRITE\"] != 0 \\",
     "property": "adapter result external write must be zero"},
    {"id": "M-ADAPTER-RESULT-SIM", "file": "gui_owner_v02.py",
     "original": "if result[\"SIMULATED\"] is not True:",
     "mutated": "if False and result[\"SIMULATED\"] is not True:",
     "property": "adapter result must be simulated"},
    # --- policy / live gate (includes the EQ-LIVE-GUARD shape) ---
    {"id": "EQ-LIVE-GUARD", "file": "gui_owner_v02.py",
     "original": "if self._live_permitted():\n                raise "
                 "CORE.Refusal(LIVE_EXECUTION_REFUSED)",
     "mutated": "if False:\n                raise "
                "CORE.Refusal(LIVE_EXECUTION_REFUSED)",
     "property": "execute refuses when live permission is true "
                 "(v0.1 wrongly excluded this as equivalent)"},
    {"id": "M-POLICY-ALLOWLIST-GATE", "file": "gui_owner_v02.py",
     "original": "if self._allowlist() != ():",
     "mutated": "if False and self._allowlist() != ():",
     "property": "empty allowlist is enforced at execute"},
    {"id": "M-LIVE-PROHIBITED", "file": "gui_owner_v02.py",
     "original": "if verb in PROHIBITED_VERB_CLASS:\n            return "
                 "False",
     "mutated": "if verb in PROHIBITED_VERB_CLASS:\n            return "
                "True",
     "property": "prohibited verb never live-permitted"},
    # --- evidence ---
    {"id": "M-EVID-CONTENT-ID", "file": "gui_owner_v02.py",
     "original": "if body[\"EVIDENCE_ID\"] != _content_evidence_id(body):",
     "mutated": "if False and body[\"EVIDENCE_ID\"] != "
                "_content_evidence_id(body):",
     "property": "evidence ID is content-derived"},
    {"id": "M-EVID-MAC", "file": "gui_owner_v02.py",
     "original": "if not CORE.mac_equal(mac, entry[\"mac\"]):",
     "mutated": "if False and not CORE.mac_equal(mac, entry[\"mac\"]):",
     "property": "evidence provenance MAC is enforced"},
    {"id": "M-EVID-PAIR-PHASE", "file": "gui_owner_v02.py",
     "original": "if before[\"PHASE\"] != BEFORE or after[\"PHASE\"] != "
                 "AFTER:",
     "mutated": "if False and (before[\"PHASE\"] != BEFORE or "
                "after[\"PHASE\"] != AFTER):",
     "property": "evidence pair phase order enforced"},
    {"id": "M-EVID-TIME-REVERSAL", "file": "gui_owner_v02.py",
     "original": "if CORE.timestamp_key(after[\"CREATED_AT\"]) \\",
     "mutated": "if False and CORE.timestamp_key(after[\"CREATED_AT\"]) \\",
     "property": "evidence pair timestamp order enforced"},
    {"id": "M-EVID-PROMOTE", "file": "gui_api_v02.py",
     "original": "def promote_to_authority(evidence_anything):",
     "mutated": "def promote_to_authority(evidence_anything, _dead=1):\n"
                "    return CORE.ok(\"PROMOTED\")\n\n\n"
                "def _promote_to_authority_dead(evidence_anything):",
     "property": "GUI evidence can never be promoted to authority"},
    # --- total input boundary ---
    {"id": "M-CANON-CYCLE-DICT", "file": "gui_core_v02.py",
     "original": "if id(node) in seen:\n                return error_code "
                 "+ \":CYCLE\"",
     "mutated": "if False and id(node) in seen:\n                return "
                "error_code + \":CYCLE\"",
     "property": "cycles are detected before recursion (dict branch)",
     "occurrence": 0},
    {"id": "M-CANON-CYCLE-LIST", "file": "gui_core_v02.py",
     "original": "if id(node) in seen:\n                return error_code "
                 "+ \":CYCLE\"",
     "mutated": "if False and id(node) in seen:\n                return "
                "error_code + \":CYCLE\"",
     "property": "cycles are detected before recursion (list branch)",
     "occurrence": 1},
    {"id": "M-CANON-DEPTH", "file": "gui_core_v02.py",
     "original": "if depth > MAX_DEPTH:",
     "mutated": "if False and depth > MAX_DEPTH:",
     "property": "nesting depth is bounded"},
    {"id": "M-TYPE-IDENTITY", "file": "gui_core_v02.py",
     "original": "return type(value) is str and len(value) <= max_len",
     "mutated": "return isinstance(value, str) and len(value) <= max_len",
     "property": "exact type identity, not isinstance (subclass evasion)"},
    {"id": "M-ASCII-TOKEN", "file": "gui_core_v02.py",
     "original": "if not (\"A\" <= first <= \"Z\"):\n        return False",
     "mutated": "if not (\"A\" <= first <= \"Z\"):\n        return True",
     "property": "verb token must start with an ASCII letter"},
    {"id": "M-TIMESTAMP-STRICT", "file": "gui_core_v02.py",
     "original": "if type(value) is not str or len(value) != "
                 "_TIMESTAMP_LEN:",
     "mutated": "if type(value) is not str or len(value) < 0:",
     "property": "canonical timestamp length is exact"},
    {"id": "M-OUTCOME-OK-DEFAULT", "file": "gui_core_v02.py",
     "original": "def refused(*codes):",
     "mutated": "def refused(*codes):\n    return Outcome(True, (), None)  "
                "# mutant\n\n\ndef _refused_dead(*codes):",
     "property": "a refusal is never a silent allow"},
]


def load_source(name):
    with open(os.path.join(IMPL, name), "rb") as handle:
        return handle.read().decode("utf-8")


def check_manifest_integrity():
    ids = [m["id"] for m in MANIFEST]
    dup_ids = len(ids) - len(set(ids))
    bodies = [(m["file"], m["original"], m["mutated"], m.get("occurrence"))
              for m in MANIFEST]
    dup_bodies = len(bodies) - len(set(bodies))
    apply_errors = 0
    sources = {}
    for mutation in MANIFEST:
        name = mutation["file"]
        if name not in sources:
            sources[name] = load_source(name)
        occ = sources[name].count(mutation["original"])
        want = mutation.get("occurrence")
        if occ == 0:
            print("APPLY_ERROR %s: original not found in %s"
                  % (mutation["id"], name))
            apply_errors += 1
        elif occ > 1 and want is None:
            print("APPLY_ERROR %s: original ambiguous (%d) in %s"
                  % (mutation["id"], occ, name))
            apply_errors += 1
    return dup_ids, dup_bodies, apply_errors


def apply_mutation(work_impl, mutation):
    path = os.path.join(work_impl, mutation["file"])
    with open(path, "rb") as handle:
        source = handle.read().decode("utf-8")
    occ = source.count(mutation["original"])
    if occ == 0:
        return False
    want = mutation.get("occurrence")
    if occ > 1 and want is None:
        return False
    if want is not None:
        # replace only the chosen occurrence
        idx = -1
        for _ in range(want + 1):
            idx = source.index(mutation["original"], idx + 1)
        mutated = (source[:idx] + mutation["mutated"]
                   + source[idx + len(mutation["original"]):])
    else:
        mutated = source.replace(mutation["original"], mutation["mutated"], 1)
    with open(path, "wb") as handle:
        handle.write(mutated.encode("utf-8"))
    return True


def run_harness(work_dir, timeout):
    env = dict(os.environ)
    env["GDM_GUI_V02_STORE"] = tempfile.mkdtemp(prefix="mut_store_")
    try:
        proc = subprocess.run(
            [sys.executable, os.path.join(work_dir, "tests",
                                          "qa_harness_v02.py")],
            capture_output=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", ""
    except Exception as exc:                       # noqa: BLE001
        return "ERROR", repr(exc)
    output = proc.stdout.decode("utf-8", "replace")
    if "---SUMMARY---" not in output:
        return "NO_OUTPUT", output
    return ("PASS" if proc.returncode == 0 else "FAIL"), output


def run_battery(timeout=180):
    dup_ids, dup_bodies, apply_errors = check_manifest_integrity()
    results = []
    battery_errors = 0
    killed = 0
    survived = 0

    for mutation in MANIFEST:
        work = tempfile.mkdtemp(prefix="mutant_")
        try:
            shutil.copytree(IMPL, os.path.join(work, "impl"))
            shutil.copytree(TESTS, os.path.join(work, "tests"))
            shutil.copy(os.path.join(PKG, "failure_map_v02.json"),
                        os.path.join(work, "failure_map_v02.json"))
            applied = apply_mutation(os.path.join(work, "impl"), mutation)
            if not applied:
                battery_errors += 1
                results.append((mutation["id"], "BATTERY_ERROR",
                                "apply failed"))
                continue
            verdict, _ = run_harness(work, timeout)
            if verdict in ("TIMEOUT", "ERROR", "NO_OUTPUT"):
                battery_errors += 1
                results.append((mutation["id"], "BATTERY_ERROR", verdict))
            elif verdict == "FAIL":
                killed += 1
                results.append((mutation["id"], "KILLED", ""))
            else:
                survived += 1
                results.append((mutation["id"], "SURVIVED", ""))
        finally:
            shutil.rmtree(work, ignore_errors=True)

    scored = len(MANIFEST)
    report = {
        "MANIFEST_COUNT": scored,
        "MUTATION_ID_DUPLICATE_COUNT": dup_ids,
        "MUTATION_BODY_DUPLICATE_COUNT": dup_bodies,
        "MUTATION_APPLICATION_ERROR": apply_errors,
        "FRESH_V02_SCORED_MUTATIONS": scored,
        "MUTATIONS_KILLED": killed,
        "MUTATIONS_SURVIVED": survived,
        "BATTERY_ERROR_COUNT": battery_errors,
        "EQ_LIVE_GUARD_SCORED": True,
        "results": results,
    }
    return report


def main():
    report = run_battery()
    for mutation_id, verdict, detail in report["results"]:
        if verdict != "KILLED":
            print("NONKILL %s %s %s" % (mutation_id, verdict, detail))
    print("---COUNTERS---")
    for key in ("MANIFEST_COUNT", "MUTATION_ID_DUPLICATE_COUNT",
                "MUTATION_BODY_DUPLICATE_COUNT", "MUTATION_APPLICATION_ERROR",
                "FRESH_V02_SCORED_MUTATIONS", "MUTATIONS_KILLED",
                "MUTATIONS_SURVIVED", "BATTERY_ERROR_COUNT"):
        print("%s=%s" % (key, report[key]))
    ok = (report["MUTATIONS_SURVIVED"] == 0
          and report["BATTERY_ERROR_COUNT"] == 0
          and report["MUTATION_ID_DUPLICATE_COUNT"] == 0
          and report["MUTATION_BODY_DUPLICATE_COUNT"] == 0
          and report["MUTATION_APPLICATION_ERROR"] == 0)
    print("MUTATION_BATTERY=%s" % ("PASS" if ok else "FAIL"))
    with open(os.path.join(HERE, "last_battery.json"), "w") as handle:
        json.dump(report, handle, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
