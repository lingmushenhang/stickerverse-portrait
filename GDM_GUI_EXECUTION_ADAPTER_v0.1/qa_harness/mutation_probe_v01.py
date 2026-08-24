"""Mutation testing for the GUI adapter v0.1 suite.

A green suite proves nothing unless breaking each defence turns a case red.
Every mutation below removes ONE defence; each must be KILLED. A SURVIVOR
means no case is actually testing that defence — a false zero.

Accounting rules carried from the v0.10.1 audit (findings F19/F22): every
mutation has a UNIQUE STABLE ID, the probe refuses to start if any ID or any
(file, find, replace) body repeats, and execution count and distinct count are
reported as separate numbers so a repeat can never read as coverage.

The package is never mutated: edits are applied to a temp copy.
"""

import os
import shutil
import subprocess
import sys
import tempfile

PACKAGE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(
    __file__)), ".."))
IMPL = os.path.join(PACKAGE, "impl")

# Proven EQUIVALENT: applied and re-measured, with the exact text so QA can
# re-apply and check the claim rather than taking it on trust.
EQUIVALENT_MUTANTS = [
    ("EQ-LIVE-GUARD", "gui_state_machine_v01.py",
     "if _SEALED.live_permitted():  ->  if False:",
     "The execute-time `live_permitted()` refusal is UNREACHABLE while the "
     "sealed policy says LIVE_EXECUTION_PERMITTED=False, so removing it "
     "cannot change behaviour. Measured with the mutation applied: the full "
     "lifecycle still reaches VERIFIED with REAL_ACTION_PERFORMED=False, "
     "EXTERNAL_WRITE=0, AUTHORITY_EFFECT=NONE, and prohibited classes are "
     "still refused. It is retained as defence in depth for a future policy. "
     "The DERIVATION that would make it reachable is tested directly by "
     "V01-IS01, which builds a capsule with LIVE_EXECUTION_PERMITTED=True "
     "and asserts live_permitted() returns True; the sealed value itself is "
     "asserted by the runner's shadow assertions."),
]

# EXPECTED_MUTATION_IDS is a DECLARED manifest, checked by preflight.
#
# It exists because of a real incident during this build: a regex used to move
# one mutation into EQUIVALENT_MUTANTS also deleted the entry immediately
# after it (`MUT-MINT-01`). The battery then ran a 29-mutation list, reported
# every one killed, and nothing in the output said coverage had shrunk. A
# mutation that silently leaves the scored set is coverage inflation of the
# same family as a duplicate counted twice -- so the set is now declared
# explicitly and any drift is a hard stop.
EXPECTED_MUTATION_IDS = (
    "MUT-SHADOW-01", "MUT-SHADOW-02", "MUT-SHADOW-03", "MUT-SHADOW-04",
    "MUT-MINT-01", "MUT-MINT-02", "MUT-MINT-03",
    "MUT-TARGET-01", "MUT-TARGET-02", "MUT-TARGET-03",
    "MUT-APPROVAL-01", "MUT-APPROVAL-02", "MUT-APPROVAL-03",
    "MUT-APPROVAL-04",
    "MUT-PROHIB-01", "MUT-PROHIB-02", "MUT-PROHIB-03", "MUT-PROHIB-04",
    "MUT-EVID-01", "MUT-EVID-02", "MUT-EVID-03", "MUT-EVID-04", "MUT-EVID-05",
    "MUT-STATE-01", "MUT-STATE-02", "MUT-STATE-03",
    "MUT-DISPATCH-01",
    "MUT-TOTAL-01", "MUT-TOTAL-02", "MUT-TOTAL-03",
    "MUT-ALLOW-01", "MUT-ALLOW-02", "MUT-ALLOW-03", "MUT-ALLOW-04",
)

EXPECTED_EQUIVALENT_IDS = ("EQ-LIVE-GUARD",)

MUTATIONS = [
    # ---- sealed shadow gate -------------------------------------------
    ("MUT-SHADOW-01", "gui_capability_v01.py",
     "    _SHADOW_ONLY = (policy_source.get(\"EXECUTION_MODE\") == \"SHADOW_ONLY\")",
     "    _SHADOW_ONLY = True if policy_source else True",
     "shadow verdict must derive from the sealed policy content"),
    ("MUT-SHADOW-02", "gui_capability_v01.py",
     "            if g.get(\"SEALED_POLICY_DIGEST\") != _POLICY_DIGEST:\n                return False",
     "            if False:\n                return False",
     "a rebound policy digest must be detected"),
    ("MUT-SHADOW-03", "gui_capability_v01.py",
     "                if g.get(name) is not original:\n                    return False",
     "                if False:\n                    return False",
     "a rebound accessor function must be detected"),
    ("MUT-SHADOW-04", "browser_adapter_shadow_v01.py",
     "            if not _SEALED.intact():\n                return None, [C.BOUNDARY_TAMPERED]",
     "            if False:\n                return None, [C.BOUNDARY_TAMPERED]",
     "the browser adapter must refuse on a tampered boundary"),
    ("MUT-MINT-01", "gui_identity_v01.py",
     "        if not _SEALED.minted_capability(capability):",
     "        if type(capability) is not C.VerificationCapability:",
     "target resolution needs an OWNER-MINTED capability"),
    ("MUT-MINT-02", "gui_capability_v01.py",
     "            if not _SEALED[\"is_owner_minted_record\"](record):\n                return False, \"RECORD_NOT_OWNER_MINTED\"",
     "            if not isinstance(record, _SealedRecord):\n                return False, \"RECORD_NOT_OWNER_MINTED\"",
     "a caller-constructed sealed record must be refused"),
    ("MUT-MINT-03", "gui_approval_v01.py",
     "        if not _SEALED.minted_record(token):\n            return None, [APPROVAL_NOT_OWNER_ISSUED]",
     "        if False:\n            return None, [APPROVAL_NOT_OWNER_ISSUED]",
     "an approval token must be owner-minted"),
    # ---- target identity ------------------------------------------------
    ("MUT-TARGET-01", "gui_identity_v01.py",
     "        if registered is not target_record:",
     "        if registered is None:",
     "registry membership must compare by IDENTITY, not presence"),
    ("MUT-TARGET-02", "gui_identity_v01.py",
     "        registered = registry.lookup(body[\"TARGET_ID\"]) if registry else None",
     "        registered = target_record",
     "an unregistered target must not resolve"),
    ("MUT-TARGET-03", "gui_state_machine_v01.py",
     "            if findings:\n                return self._refuse(findings)      # rule 5: fail closed",
     "            if False:\n                return self._refuse(findings)      # rule 5: fail closed",
     "unknown target identity must fail closed at OBSERVE"),
    # ---- approval single-use and scope ---------------------------------
    ("MUT-APPROVAL-01", "gui_approval_v01.py",
     "        if authority.is_spent(spend_key(body)):\n            return None, [APPROVAL_ALREADY_SPENT]",
     "        if False:\n            return None, [APPROVAL_ALREADY_SPENT]",
     "a spent approval must not be replayable"),
    ("MUT-APPROVAL-02", "gui_approval_v01.py",
     "            if body.get(field) != expected:\n                return None, [APPROVAL_SCOPE_MISMATCH + \":\" + field]",
     "            if False:\n                return None, [APPROVAL_SCOPE_MISMATCH + \":\" + field]",
     "an approval must be bound to exactly one action scope"),
    ("MUT-APPROVAL-03", "gui_approval_v01.py",
     "        authority.record_spend(spend_key(body))",
     "        pass",
     "consuming an approval must durably spend it"),
    ("MUT-APPROVAL-04", "gui_approval_v01.py",
     "        if body[\"SINGLE_USE\"] is not True:\n            return None, [APPROVAL_INVALID + \":NOT_SINGLE_USE\"]",
     "        if False:\n            return None, [APPROVAL_INVALID + \":NOT_SINGLE_USE\"]",
     "a non-single-use token must be refused"),
    # ---- prohibited classes (rule 7) -----------------------------------
    ("MUT-PROHIB-01", "gui_approval_v01.py",
     "    if ACT.live_execution_forbidden(classification):",
     "    if False:",
     "a prohibited class must never be consumable for execution"),
    ("MUT-PROHIB-02", "gui_action_v01.py",
     "            if token in verb:\n                return PROHIBITED, klass, []",
     "            if False:\n                return PROHIBITED, klass, []",
     "a prohibited token inside a compound verb must be caught"),
    ("MUT-PROHIB-03", "gui_action_v01.py",
     "        return IRREVERSIBLE_EXTERNAL, None, [UNCLASSIFIED_ACTION + \":\" + verb]",
     "        return REVERSIBLE_INTERNAL, None, []",
     "an unknown verb must be classified conservatively"),
    ("MUT-PROHIB-04", "gui_state_machine_v01.py",
     "            if ACT.live_execution_forbidden(self._classification):\n                return self._refuse([C.PROHIBITED_ACTION_CLASS])",
     "            if False:\n                return self._refuse([C.PROHIBITED_ACTION_CLASS])",
     "the execute transition must refuse a prohibited class"),
    # ---- evidence (rules 4 and 8) --------------------------------------
    ("MUT-EVID-01", "gui_evidence_v01.py",
     "        if body.get(\"SURFACE_DIGEST\") != surface_digest(\n                body.get(\"SURFACE_SUMMARY\")):",
     "        if False:",
     "evidence surface digest must match its summary"),
    ("MUT-EVID-02", "gui_evidence_v01.py",
     "        if body.get(\"AUTHORITY_EFFECT\") != \"NONE\" \\\n                or body.get(\"CANONICAL_GDM_AUTHORITY\") != \"NO\":",
     "        if False:",
     "evidence claiming authority must be refused"),
    ("MUT-EVID-03", "gui_evidence_v01.py",
     "    return None, [EVIDENCE_PROMOTION_REFUSED,\n                  \"GUI_EVIDENCE_IS_NOT_CANONICAL_GDM_AUTHORITY\"]",
     "    return evidence_record, []",
     "evidence must never be promotable to authority"),
    ("MUT-EVID-04", "gui_evidence_v01.py",
     "        if before[\"PHASE\"] != BEFORE or after[\"PHASE\"] != AFTER:",
     "        if False:",
     "before/after ordering must be enforced"),
    ("MUT-EVID-05", "gui_state_machine_v01.py",
     "            pair, findings = EV.verify_pair(\n                self._evidence.get(EV.BEFORE), self._evidence.get(EV.AFTER),\n                self._capability, self._intent[\"INTENT_ID\"])\n            if findings:\n                return self._refuse(findings)",
     "            pair, findings = ({}, [])",
     "VERIFIED must require a complete evidence pair"),
    # ---- state machine graph -------------------------------------------
    ("MUT-STATE-01", "gui_state_machine_v01.py",
     "    DRAFTED: (CEO_REVIEW_REQUIRED,),",
     "    DRAFTED: (CEO_REVIEW_REQUIRED, EXECUTED),",
     "there must be no path from DRAFTED to EXECUTED"),
    ("MUT-STATE-02", "gui_state_machine_v01.py",
     "        if target_state not in LEGAL_TRANSITIONS.get(self._state, ()):\n            return False",
     "        if False:\n            return False",
     "illegal transitions must be refused"),
    ("MUT-STATE-03", "gui_state_machine_v01.py",
     "            if self._state != APPROVED_FOR_SINGLE_ACTION:",
     "            if self._state not in (APPROVED_FOR_SINGLE_ACTION,\n                                   CEO_REVIEW_REQUIRED):",
     "execution must require prior approval"),
    # ---- dispatch and totality -----------------------------------------
    ("MUT-DISPATCH-01", "execution_dispatch_v01.py",
     "        return None, [EXECUTION_CLASS_UNKNOWN + \":\" + str(execution_class)]",
     "        return _NonGuiShadowAdapter(execution_class), []",
     "an unknown execution class must be refused, not defaulted"),
    ("MUT-TOTAL-01", "parser_v01.py",
     "    if type(path) is not str:\n        return None, [\"FILE_PATH_INVALID\"]",
     "    if False:\n        return None, [\"FILE_PATH_INVALID\"]",
     "a non-string path must not become a file descriptor"),
    ("MUT-TOTAL-02", "parser_v01.py",
     "    except Exception:\n        return None, [\"PARSE_INTERNAL_CONTAINED\"]",
     "    except BaseException:\n        raise",
     "malformed input must never escape as an exception"),
    ("MUT-TOTAL-03", "gui_action_v01.py",
     "    except Exception:\n        return IRREVERSIBLE_EXTERNAL, None, [INTENT_INVALID + \":CONTAINED\"]",
     "    except BaseException:\n        raise",
     "classification must never raise outward"),
    # ---- live-action allowlist (shadow-closure Gate 3) -----------------
    ("MUT-ALLOW-01", "gui_action_v01.py",
     "        if verb_upper not in allowlisted:\n            return False",
     "        if False:\n            return False",
     "live execution must require an EXPLICIT allowlist entry"),
    ("MUT-ALLOW-02", "gui_action_v01.py",
     "        if not gate.live_permitted():\n            return False",
     "        if False:\n            return False",
     "an allowlist entry alone must not enable live execution"),
    ("MUT-ALLOW-03", "gui_action_v01.py",
     "        if _live_prohibited(verb_upper):\n            return False",
     "        if False:\n            return False",
     "the denylist is preserved: an allowlist entry cannot override it"),
    ("MUT-ALLOW-04", "gui_capability_v01.py",
     "    \"LIVE_ACTION_ALLOWLIST\": (),",
     "    \"LIVE_ACTION_ALLOWLIST\": (\"OBSERVE\",),",
     "the sealed v0.1 allowlist must be EMPTY"),
]


def preflight():
    problems = []
    ids = [m[0] for m in MUTATIONS]
    declared = set(EXPECTED_MUTATION_IDS)
    present = set(ids)
    for missing in sorted(declared - present):
        problems.append("MUTATION_MISSING_FROM_SET: %s" % missing)
    for extra in sorted(present - declared):
        problems.append("MUTATION_NOT_DECLARED: %s" % extra)
    equivalents = set(e[0] for e in EQUIVALENT_MUTANTS)
    if equivalents != set(EXPECTED_EQUIVALENT_IDS):
        problems.append("EQUIVALENT_SET_DRIFT: %s" % sorted(equivalents))
    overlap = present & equivalents
    if overlap:
        problems.append("SCORED_AND_EQUIVALENT: %s" % sorted(overlap))
    for mid in sorted(set(i for i in ids if ids.count(i) > 1)):
        problems.append("DUPLICATE_MUTATION_ID: %s" % mid)
    seen = {}
    for mid, filename, find, replace, _ in MUTATIONS:
        key = (filename, find, replace)
        if key in seen:
            problems.append("DUPLICATE_MUTATION_BODY: %s == %s"
                            % (seen[key], mid))
        seen[key] = mid
    for mid, filename, find, _replace, _ in MUTATIONS:
        path = os.path.join(IMPL, filename)
        try:
            with open(path) as handle:
                source = handle.read()
        except Exception:
            problems.append("UNREADABLE: %s (%s)" % (filename, mid))
            continue
        hits = source.count(find)
        if hits != 1:
            problems.append("ANCHOR_HITS=%d for %s in %s"
                            % (hits, mid, filename))
    return problems, len(seen)


def _child_env():
    env = dict(os.environ)
    env["GDM_GUI_V01_PACKAGE_ROOT"] = PACKAGE
    return env


def run_suite(impl_dir):
    script = (
        "import sys; sys.path.insert(0, %r)\n"
        "import v01_rule_conformance_cases as R\n"
        "import v01_red_team_cases as T\n"
        "import v01_isolation_cases as I\n"
        "rows = R.run_all() + T.run_all() + I.run_all()\n"
        "print('|'.join('%%s=%%s' %% (c, 'P' if ok else 'F') "
        "for c, ok, _ in rows))\n" % impl_dir)
    try:
        result = subprocess.run([sys.executable, "-c", script],
                                capture_output=True, text=True, timeout=1800,
                                stdin=subprocess.DEVNULL, env=_child_env())
    except subprocess.TimeoutExpired:
        return None, "TIMEOUT"
    lines = (result.stdout or "").strip().splitlines()
    if not lines:
        return None, (result.stderr or "")[-400:]
    return dict(entry.split("=") for entry in lines[-1].split("|")), ""


def main():
    problems, distinct = preflight()
    if problems:
        print("PREFLIGHT_FAILED")
        for item in problems:
            print("  %s" % item)
        return 1

    base_dir = tempfile.mkdtemp(prefix="gui_v01_base_")
    shutil.copytree(IMPL, os.path.join(base_dir, "impl"))
    baseline, error = run_suite(os.path.join(base_dir, "impl"))
    shutil.rmtree(base_dir, ignore_errors=True)
    if baseline is None:
        print("BASELINE_FAILED: %s" % error)
        return 1
    base_pass = sum(1 for v in baseline.values() if v == "P")
    print("BASELINE: %d/%d passing" % (base_pass, len(baseline)))
    if base_pass != len(baseline):
        print("BASELINE_NOT_GREEN - refusing to score mutations")
        return 1
    print("")

    survivors = []
    battery_errors = []
    for mid, filename, find, replace, defence in MUTATIONS:
        work = tempfile.mkdtemp(prefix="gui_v01_mut_")
        try:
            shutil.copytree(IMPL, os.path.join(work, "impl"))
            impl = os.path.join(work, "impl")
            path = os.path.join(impl, filename)
            with open(path) as handle:
                source = handle.read()
            with open(path, "w") as handle:
                handle.write(source.replace(find, replace, 1))
            mutated, error = run_suite(impl)
            if mutated is None:
                # An aborted or timed-out suite is NOT a kill. It is an
                # undiagnosed battery error: nothing names the case that
                # died, a TIMEOUT may be a mutation-induced HANG mislabeled
                # as coverage, and a mutation whose only witness is silence
                # has no isolating test. Hard failure, never a green line.
                print("%-18s BATTERY_ERROR (suite aborted/timeout: %s)"
                      % (mid, (error or "no output")[:120]))
                battery_errors.append((mid, error or "no output"))
                continue
            killed = sorted(cid for cid, verdict in mutated.items()
                            if verdict == "F" and baseline.get(cid) == "P")
            if killed:
                print("%-18s KILLED by %s" % (mid, ",".join(killed[:4])))
            else:
                print("%-18s SURVIVED  <-- %s" % (mid, defence))
                survivors.append((mid, defence))
        finally:
            shutil.rmtree(work, ignore_errors=True)

    print("")
    print("EXPECTED_MUTATION_IDS      : %d" % len(EXPECTED_MUTATION_IDS))
    print("MUTATION_EXECUTION_COUNT   : %d" % len(MUTATIONS))
    print("MUTATION_ID_UNIQUE_COUNT   : %d" % len(set(m[0] for m in MUTATIONS)))
    print("MUTATION_DUPLICATE_ID_COUNT: %d"
          % (len(MUTATIONS) - len(set(m[0] for m in MUTATIONS))))
    print("MUTATION_DISTINCT_BODY_COUNT: %d" % distinct)
    print("REPEAT_EXECUTIONS          : %d" % (len(MUTATIONS) - distinct))
    print("MUTATIONS_KILLED           : %d"
          % (len(MUTATIONS) - len(survivors) - len(battery_errors)))
    print("MUTATIONS_SURVIVED         : %d" % len(survivors))
    print("EQUIVALENT_MUTANTS         : %d" % len(EQUIVALENT_MUTANTS))
    print("BATTERY_ERRORS             : %d" % len(battery_errors))
    if battery_errors:
        print("FALSE_ZERO_RISK: YES (undiagnosed aborts are not kills)")
        for mid, error in battery_errors:
            print("  %s -- %s" % (mid, error[:200]))
        return 1
    if survivors:
        print("FALSE_ZERO_RISK: YES")
        for mid, defence in survivors:
            print("  %s -- %s" % (mid, defence))
        return 1
    print("FALSE_ZERO_RISK: NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
