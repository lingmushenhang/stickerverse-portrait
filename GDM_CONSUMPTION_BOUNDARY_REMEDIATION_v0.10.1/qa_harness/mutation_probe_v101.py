"""Mutation testing for the v0.10.1 suite.

v0.10 audit findings closed here:

  F19 / F22  MUTATION ACCOUNTING. v0.10 reported `MUTATIONS_APPLIED: 23` while
             only 22 entries were distinct -- `policy_digest_unbound` and
             `policy_digest_self_declared` were byte-identical (same file,
             same find, same replace). A repeated execution was presented as
             a distinct mutation, inflating claimed coverage by one.
             v0.10.1 assigns every mutation a UNIQUE STABLE ID, refuses to
             start if any (file, find, replace) triple repeats, and reports
             EXECUTION and DISTINCT counts as separate numbers.

  F34        The v0.10 child script wrapped the red-team suite in a bare
             `except: pass`, so if it raised, all 19 rows vanished and the
             probe still printed a well-formed baseline over the remaining
             cases. v0.10.1 fails loudly instead, and always prints BASELINE.

Method: copy `impl/` to a scratch tree, apply ONE mutation, re-run the full
suite. A mutation is KILLED if a case that passed at baseline now fails. A
SURVIVOR means no case tests that defence -- a false zero.

The package itself is never mutated: edits are applied to a temp copy.
"""

import os
import shutil
import subprocess
import sys
import tempfile

PACKAGE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(
    __file__)), ".."))
IMPL = os.path.join(PACKAGE, "impl")
REPO_ROOT = os.path.normpath(os.path.join(PACKAGE, ".."))

# Mutations proven EQUIVALENT: they change which typed finding is returned but
# cannot change the defended property, so no case can kill them and none
# should pretend to. Each carries the evidence that established it.
# Each entry carries the EXACT find/replace so QA can re-apply it and check
# the equivalence claim rather than taking it on trust.
EQUIVALENT_MUTANTS = [
    ("EQ-SEAL-CONTENT-READ", "policy_v101.py",
     "if policy != OC.thaw(_SEALED.policy()):"
     "  ->  if policy != OC.thaw(OC.CANONICAL_POLICY):",
     "Reading the canonical policy CONTENT from the module attribute instead "
     "of the sealed cell is unobservable: the two differ only after a "
     "rebinding, and `_SEALED.intact()` (checked first, and again inside "
     "custody_blockers) rejects a rebound process before the comparison is "
     "reached. Measured with the mutation applied: "
     "UNRATIFIED_ACCEPTANCE_BYPASS=0 across the rebinding and "
     "substituted-policy families. MUT-SEAL-02 mutates the guard that makes "
     "this redundant, and V101-B23 kills it."),
    ("EQ-SEAL-DIGEST-READ", "policy_v101.py",
     "expected_digest = _SEALED.policy_digest()"
     "  ->  expected_digest = OC.CANONICAL_POLICY_DIGEST",
     "Same reasoning as EQ-SEAL-CONTENT-READ for the digest read. Measured "
     "with the mutation applied: UNRATIFIED_ACCEPTANCE_BYPASS=0."),
    ("EQ-SNAP-EXACT-TYPE", "snapshot_v101.py",
     "if type(handle) is not VerifiedSnapshotHandle:"
     "  ->  if not isinstance(handle, VerifiedSnapshotHandle):",
     "Relaxing the handle type check to isinstance is unobservable while the "
     "HANDLE-identity binding stands: a subclass instance is never the "
     "registered object. Measured with the mutation applied: "
     "SNAPSHOT_FORGERIES=0 across stolen-token, subclass and revived-handle "
     "probes. MUT-SNAP-01 mutates the binding this depends on, and "
     "V101-B08 kills it."),
    ("EQ-PARSER-INNER-HANDLER", "parser_v101.py",
     "inner json.loads handler: return  ->  raise",
     "The inner json.loads handler sits inside parse_bytes's outer "
     "`except Exception` guard, so replacing its return with `raise` merely "
     "re-routes the error to the outer guard, which still returns a typed "
     "finding. Verified over 411 hostile inputs (malformed, non-UTF8, "
     "duplicate-key, non-finite, 300-deep nesting, 400 random byte strings): "
     "0 exceptions escaped. Totality is carried by the OUTER guard, which "
     "MUT-PARSE-02 mutates directly and V101-RT-19 kills."),
]

# (UNIQUE_ID, file, find, replace, defence removed)
MUTATIONS = [
    # ---- v0.10.1 authority-boundary corrections ------------------------
    ("MUT-SEAL-01A", "policy_v101.py",
     "        if not _SEALED.custody_ratified():\n            blockers.append(KEY_CUSTODY_NOT_RATIFIED)\n        if self.custody_model",
     "        if False:\n            blockers.append(KEY_CUSTODY_NOT_RATIFIED)\n        if self.custody_model",
     "PolicySnapshot custody gate must read the SEALED closure verdict"),
    ("MUT-SEAL-01B", "policy_v101.py",
     "        if not _SEALED.custody_ratified():\n            blockers.append(KEY_CUSTODY_NOT_RATIFIED)\n        return blockers",
     "        if False:\n            blockers.append(KEY_CUSTODY_NOT_RATIFIED)\n        return blockers",
     "standalone custody gate (lifecycle path) must read the SEALED verdict"),
    ("MUT-SEAL-02", "policy_v101.py",
     "        if not _SEALED.intact():\n            return None, [POLICY_FREEZE_TAMPERED]",
     "        if False:\n            return None, [POLICY_FREEZE_TAMPERED]",
     "module-name rebinding must be detected in open_policy"),
    ("MUT-SEAL-05", "policy_v101.py",
     "        if self.custody_model != \"RATIFIED\" \\\n                and KEY_CUSTODY_NOT_RATIFIED not in blockers:\n            blockers.append(KEY_CUSTODY_NOT_RATIFIED)",
     "        if False:\n            blockers.append(KEY_CUSTODY_NOT_RATIFIED)",
     "snapshot-body custody backstop must remain"),
    ("MUT-CAP-01", "policy_v101.py",
     "if not _SEALED.owner_minted_capability(cap):",
     "if type(cap) is not OC.VerificationCapability:",
     "verification capability must be OWNER-MINTED, not merely right-typed"),
    ("MUT-CAP-02", "owner_capability_v101.py",
     "            if not _SEALED[\"is_owner_minted_attestation\"](attestation):",
     "            if not isinstance(attestation, _SealedAttestation):",
     "attestation must be owner-minted, not merely an instance"),
    ("MUT-CAP-03", "witness_v101.py",
     "if not _SEALED.owner_minted_capability(cap):",
     "if not isinstance(cap, OC.VerificationCapability):",
     "witness verification needs an owner-minted capability"),
    ("MUT-SNAP-01", "snapshot_v101.py",
     "        if entry.get(\"HANDLE\") is not handle:",
     "        if False:",
     "snapshot authority must bind the HANDLE OBJECT, not just its token"),
    ("MUT-SNAP-03", "snapshot_v101.py",
     "if sealed_commitment(record) != entry[\"COMMITMENT\"]:",
     "if False:",
     "metadata-only alteration must be detected"),
    ("MUT-SNAP-04", "snapshot_v101.py",
     "frozen = OC.deep_freeze(OC.thaw(record))",
     "frozen = record",
     "caller-owned object mutation must not reach the snapshot"),
    ("MUT-REF-01", "evidence_core_v101.py",
     "    derived = policy.canonical_ref(branch)",
     "    derived = declared_stub_never_used = payload.get(\"REMOTE_REF\") or \"refs/heads/anything\"",
     "canonical ref must be DERIVED by the frozen rule"),
    ("MUT-REF-02", "evidence_core_v101.py",
     "            if declared_ref != expected_ref:",
     "            if False:",
     "persisted canonical ref must be re-checked on the read path"),
    ("MUT-TXN-01", "evidence_core_v101.py",
     "            if self._store.bundle_digest(version) != digest:\n                return fail([COMMIT_POST_READBACK_MISMATCH])",
     "            if False:\n                return fail([COMMIT_POST_READBACK_MISMATCH])",
     "durable bundle must be re-compared AFTER the commit decision"),
    ("MUT-TXN-02", "evidence_core_v101.py",
     "            if committed_head in (None, \"CORRUPT\") \\\n                    or committed_head.get(\"HEAD_DIGEST\") != digest \\\n                    or committed_head.get(\"EVENT_COUNT\") != len(candidate) \\\n                    or committed_head.get(\"STATE\") != \"COMMITTED\":",
     "            if False:",
     "owner witness head must be re-compared AFTER the commit decision"),
    ("MUT-TXN-03", "evidence_core_v101.py",
     "            ok, findings = self._store.readback_matches(version, digest)",
     "            ok, findings = (True, [])",
     "commit must not be decided before exact readback"),
    ("MUT-TXN-04", "evidence_core_v101.py",
     "            self._store.discard_version(self._version + 1)",
     "            pass",
     "a failed append must leave no consumable staged state"),
    ("MUT-TXN-05", "evidence_core_v101.py",
     "            self._events = candidate\n            self._version = version",
     "            self._version = version",
     "memory must track the committed bundle"),
    ("MUT-TXN-06", "bundle_store_v101.py",
     "            decided = (head not in (None, \"CORRUPT\")",
     "            decided = True or (head not in (None, \"CORRUPT\")",
     "recovery must follow the witness decision"),
    ("MUT-TOTAL-01", "lifecycle_v101.py",
     "    if summary is not None and type(summary) is not dict:",
     "    if False:",
     "a non-mapping summary must not raise out of reconcile"),
    ("MUT-TOTAL-02", "bundle_store_v101.py",
     "        if type(version) is not int or type(version) is bool:\n            return None",
     "        if False:\n            return None",
     "a non-integer version must not raise out of the store"),
    ("MUT-PARSE-03", "parser_v101.py",
     "    if type(path) is not str:\n        return None, [\"FILE_PATH_INVALID\"]",
     "    if False:\n        return None, [\"FILE_PATH_INVALID\"]",
     "a non-string path must not become a file descriptor"),
    ("MUT-PARSE-02", "parser_v101.py",
     "    except Exception:\n        return None, [\"PARSE_INTERNAL_CONTAINED\"]",
     "    except BaseException:\n        raise",
     "malformed input must never escape as an exception"),
    # ---- defences preserved from v0.10 ---------------------------------
    ("MUT-WIT-01", "witness_v101.py",
     "if body[\"HEAD_DIGEST\"] != expect_head_digest:",
     "if False:",
     "rollback / fork must be rejected by head binding"),
    ("MUT-WIT-02", "witness_v101.py",
     "if body[\"LEDGER_EPOCH\"] != expect_epoch:",
     "if False:",
     "cross-epoch witness must be rejected"),
    ("MUT-WIT-03", "witness_v101.py",
     "            if prev is not None:",
     "            if False:",
     "mutated predecessor link must be rejected"),
    ("MUT-WIT-04", "witness_v101.py",
     "        ok, reason = cap.verify_attestation(attestation, OC.WITNESS_DOMAIN)",
     "        ok, reason = (True, None)",
     "forged witness must fail signature verification"),
    ("MUT-WIT-05", "witness_v101.py",
     "if body[\"STATE\"] != \"COMMITTED\":",
     "if False:",
     "a reservation must not count as a head"),
    ("MUT-DEC-01", "evidence_core_v101.py",
     "if body.get(field) != expected:",
     "if False:",
     "cross-epoch decision replay must be rejected"),
    ("MUT-DEC-02", "evidence_core_v101.py",
     "if authority.is_spent(decision_attestation):",
     "if False:",
     "consumed decision reuse must be rejected"),
    ("MUT-EVT-01", "evidence_core_v101.py",
     "if event_digest(envelope) != envelope[\"EVENT_DIGEST\"]:",
     "if False:",
     "persisted event-byte mutation must be detected"),
    ("MUT-EVT-02", "evidence_core_v101.py",
     "if envelope[\"PREV_EVENT_DIGEST\"] != prev:",
     "if False:",
     "broken event chain must be detected"),
    ("MUT-ANC-01", "evidence_core_v101.py",
     "        if not verification_capability.verify_checkpoint(",
     "        if False and verification_capability.verify_checkpoint(",
     "unsigned checkpoint must be refused"),
    ("MUT-IMM-01", "run_tests_v101.py",
     "        if ok == 0:",
     "        if False:",
     "an unrun immutability check must not report as a pass"),
    ("MUT-IMM-02", "run_tests_v101.py",
     "        if bad or added or removed:",
     "        if bad:",
     "a file ADDED to a prior package must be detected"),
    ("MUT-IMM-03", "run_tests_v101.py",
     "    return bool(rows) and all(passed for _, _, passed in rows)",
     "    return all(\"FAILED\" not in value for _, value, _ in rows)",
     "immutability verdict must use explicit booleans, not substring search"),
]


def preflight():
    """Refuse to run on a duplicated or unresolvable mutation set (F19)."""
    problems = []
    ids = [m[0] for m in MUTATIONS]
    dupe_ids = sorted(set(i for i in ids if ids.count(i) > 1))
    if dupe_ids:
        problems.append("DUPLICATE_MUTATION_ID: %s" % ", ".join(dupe_ids))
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
    """The child runs from a RELOCATED copy. These point the two
    layout-dependent cases at the real package and repo, so they keep
    asserting exactly what they assert in a normal run."""
    env = dict(os.environ)
    env["GDM_V101_REPO_ROOT"] = REPO_ROOT
    env["GDM_V101_PACKAGE_ROOT"] = PACKAGE
    return env


def run_suite(impl_dir):
    script = (
        "import sys; sys.path.insert(0, %r)\n"
        "import v101_failure_regression_cases as V\n"
        "import v101_red_team_cases as R\n"
        "import v101_blocker_regression_cases as B\n"
        "rows = V.run_all() + R.run_all() + B.run_all()\n"
        "print('|'.join('%%s=%%s' %% (c, 'P' if ok else 'F') "
        "for c, ok, _ in rows))\n" % impl_dir)
    try:
        result = subprocess.run([sys.executable, "-c", script],
                                capture_output=True, text=True, timeout=1800,
                                env=_child_env())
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
        print("MUTATION_DUPLICATE_ID_COUNT: %d" % len(MUTATIONS) - distinct
              if False else "MUTATION_DUPLICATE_ID_COUNT: %d"
              % (len(MUTATIONS) - distinct))
        return 1

    baseline_dir = tempfile.mkdtemp(prefix="v101_mut_base_")
    shutil.copytree(IMPL, os.path.join(baseline_dir, "impl"))
    baseline, error = run_suite(os.path.join(baseline_dir, "impl"))
    shutil.rmtree(baseline_dir, ignore_errors=True)
    if baseline is None:
        print("BASELINE_FAILED: %s" % error)
        return 1
    base_pass = sum(1 for v in baseline.values() if v == "P")
    # F34: the baseline is ALWAYS printed, and a suite that fails to run is a
    # hard stop rather than a silently reduced case set.
    print("BASELINE: %d/%d passing" % (base_pass, len(baseline)))
    if base_pass != len(baseline):
        print("BASELINE_NOT_GREEN — refusing to score mutations")
        return 1
    print("")

    survivors = []
    for mid, filename, find, replace, defence in MUTATIONS:
        work = tempfile.mkdtemp(prefix="v101_mut_")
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
                print("%-16s KILLED (suite aborted)" % mid)
                continue
            killed = sorted(cid for cid, verdict in mutated.items()
                            if verdict == "F" and baseline.get(cid) == "P")
            if killed:
                print("%-16s KILLED by %s" % (mid, ",".join(killed[:4])))
            else:
                print("%-16s SURVIVED  <-- %s" % (mid, defence))
                survivors.append((mid, defence))
        finally:
            shutil.rmtree(work, ignore_errors=True)

    print("")
    print("MUTATION_EXECUTION_COUNT  : %d" % len(MUTATIONS))
    print("MUTATION_ID_UNIQUE_COUNT  : %d" % len(set(m[0] for m in MUTATIONS)))
    print("MUTATION_DUPLICATE_ID_COUNT: %d"
          % (len(MUTATIONS) - len(set(m[0] for m in MUTATIONS))))
    print("MUTATION_DISTINCT_BODY_COUNT: %d" % distinct)
    print("REPEAT_EXECUTIONS         : %d" % (len(MUTATIONS) - distinct))
    print("MUTATIONS_KILLED          : %d" % (len(MUTATIONS) - len(survivors)))
    print("MUTATIONS_SURVIVED        : %d" % len(survivors))
    print("EQUIVALENT_MUTANTS        : %d (documented, not counted as kills)"
          % len(EQUIVALENT_MUTANTS))
    if survivors:
        print("FALSE_ZERO_RISK: YES")
        for mid, defence in survivors:
            print("  %s -- %s" % (mid, defence))
        return 1
    print("FALSE_ZERO_RISK: NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
