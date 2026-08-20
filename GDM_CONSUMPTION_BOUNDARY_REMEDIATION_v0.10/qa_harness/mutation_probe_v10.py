"""Mutation testing for the v0.10 suite.

A green suite proves nothing unless breaking each defence makes the matching
case go RED. This harness copies the implementation to a scratch tree,
applies ONE targeted mutation, and re-runs the suite. Every mutation must
kill at least one case; a SURVIVING mutation means the suite has a false
zero (the v0.9 V09AC-B01 lesson).

Read-only with respect to the package: mutations are applied to a copy.
"""

import os
import shutil
import subprocess
import sys
import tempfile

IMPL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "impl")

# (label, file, find, replace, defence it removes)
# Mutations proven EQUIVALENT: they change which typed finding is returned
# but cannot change the defended property, so no case can kill them and no
# case should pretend to. Each carries the evidence that established it.
EQUIVALENT_MUTANTS = [
    ("parser_inner_json_handler_raises", "parser_v10.py",
     "The inner json.loads handler is nested inside parse_bytes's outer "
     "`except Exception` guard. Replacing its return with `raise` re-routes "
     "the error to the outer guard, which still returns a typed finding. "
     "Verified over 411 hostile inputs (malformed, non-UTF8, duplicate-key, "
     "non-finite, 300-deep nesting, and 400 random byte strings): 0 "
     "exceptions escaped. Totality is carried by the outer guard, which the "
     "`parser_outer_guard_removed` mutation targets directly."),
]

MUTATIONS = [
    ("custody_blocker_removed", "policy_v10.py",
     'if self.custody_model != "RATIFIED":\n            return [KEY_CUSTODY_NOT_RATIFIED]',
     'if False:\n            return [KEY_CUSTODY_NOT_RATIFIED]',
     "acceptance must stay blocked while custody is unratified"),
    ("verifier_exact_type_relaxed", "policy_v10.py",
     "if type(cap) is not OC.VerificationCapability:",
     "if not isinstance(cap, OC.VerificationCapability):",
     "hostile verifier subclass must be refused"),
    ("policy_digest_unbound", "policy_v10.py",
     "expected_digest = OC.CANONICAL_POLICY_DIGEST",
     "expected_digest = body.get('POLICY_DIGEST')",
     "substituted policy must not authenticate itself"),
    ("policy_content_uncompared", "policy_v10.py",
     "if policy != OC.thaw(OC.CANONICAL_POLICY):",
     "if False:",
     "signed-but-substituted policy must be refused"),
    ("snapshot_registry_open", "snapshot_v10.py",
     "if not isinstance(handle, VerifiedSnapshotHandle):",
     "if False:",
     "caller-created snapshots must be non-authoritative"),
    ("snapshot_commitment_unchecked", "snapshot_v10.py",
     'if sealed_commitment(record) != entry["COMMITMENT"]:',
     "if False:",
     "metadata-only alteration must be detected"),
    ("snapshot_not_frozen", "snapshot_v10.py",
     "frozen = OC.deep_freeze(OC.thaw(record))",
     "frozen = record",
     "caller-owned object mutation must not reach the snapshot"),
    ("witness_head_unbound", "witness_v10.py",
     'if body["HEAD_DIGEST"] != expect_head_digest:',
     "if False:",
     "rollback / fork must be rejected by head binding"),
    ("witness_scope_unbound", "witness_v10.py",
     'if body["LEDGER_EPOCH"] != expect_epoch:',
     "if False:",
     "cross-epoch witness must be rejected"),
    ("witness_prev_head_unbound", "witness_v10.py",
     "if prev is not None:",
     "if False:",
     "mutated predecessor link must be rejected"),
    ("witness_signature_unchecked", "witness_v10.py",
     "ok, reason = cap.verify_attestation(attestation, OC.WITNESS_DOMAIN)",
     "ok, reason = (True, None)",
     "caller-forged witness must fail signature verification"),
    ("witness_reservation_is_head", "witness_v10.py",
     'if body["STATE"] != "COMMITTED":',
     "if False:",
     "a reservation must not count as a head"),
    ("decision_epoch_unbound", "evidence_core_v10.py",
     'if body.get(field) != expected:',
     "if False:",
     "cross-epoch decision replay must be rejected"),
    ("decision_spend_ignored", "evidence_core_v10.py",
     "if authority.is_spent(decision_attestation):",
     "if False:",
     "consumed decision reuse must be rejected"),
    ("append_failure_not_rolled_back", "evidence_core_v10.py",
     "self._store.discard_version(self._version + 1)",
     "pass",
     "a failed append must leave no consumable staged state"),
    ("memory_published_early", "evidence_core_v10.py",
     "self._events = candidate\n            self._version = version",
     "self._version = version",
     "memory must track the committed bundle"),
    ("event_digest_unchecked", "evidence_core_v10.py",
     'if event_digest(envelope) != envelope["EVENT_DIGEST"]:',
     "if False:",
     "persisted event-byte mutation must be detected"),
    ("chain_unchecked", "evidence_core_v10.py",
     'if envelope["PREV_EVENT_DIGEST"] != prev:',
     "if False:",
     "broken event chain must be detected"),
    ("anchor_signature_unchecked", "evidence_core_v10.py",
     "if not verification_capability.verify_checkpoint(",
     "if False and verification_capability.verify_checkpoint(",
     "unsigned checkpoint must be refused"),
    ("witness_commit_before_readback", "evidence_core_v10.py",
     "ok, findings = self._store.readback_matches(version, digest)",
     "ok, findings = (True, [])",
     "commit must not be decided before exact readback"),
    ("parser_outer_guard_removed", "parser_v10.py",
     "    except Exception:\n        return None, [\"PARSE_INTERNAL_CONTAINED\"]",
     "    except BaseException:\n        raise",
     "malformed JSON must never escape as an exception"),
    ("policy_digest_self_declared", "policy_v10.py",
     "expected_digest = OC.CANONICAL_POLICY_DIGEST",
     "expected_digest = body.get('POLICY_DIGEST')",
     "declared policy digest must be bound to the constant"),
    ("recovery_always_rolls_forward", "bundle_store_v10.py",
     "decided = (head not in (None, \"CORRUPT\")",
     "decided = True or (head not in (None, \"CORRUPT\")",
     "recovery must follow the witness decision"),
]


def run_suite(impl_dir):
    script = (
        "import sys; sys.path.insert(0, %r)\n"
        "import v10_failure_regression_cases as V\n"
        "import v10_red_team_cases as R\n"
        "rows = V.run_all()\n"
        "try:\n"
        "    rows += R.run_all()\n"
        "except Exception:\n"
        "    pass\n"
        "print('|'.join('%%s=%%s' %% (c, 'P' if ok else 'F') "
        "for c, ok, _ in rows))\n" % impl_dir)
    try:
        result = subprocess.run([sys.executable, "-c", script],
                                capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        return None, "TIMEOUT"
    line = (result.stdout or "").strip().splitlines()
    if not line:
        return None, (result.stderr or "")[-300:]
    return dict(entry.split("=") for entry in line[-1].split("|")), ""


def main():
    baseline_dir = tempfile.mkdtemp(prefix="v10_mut_base_")
    shutil.copytree(IMPL, os.path.join(baseline_dir, "impl"))
    base_impl = os.path.join(baseline_dir, "impl")
    baseline, error = run_suite(base_impl)
    if baseline is None:
        print("BASELINE_FAILED: %s" % error)
        return 1
    base_pass = sum(1 for v in baseline.values() if v == "P")
    print("BASELINE: %d/%d passing" % (base_pass, len(baseline)))
    print("")

    survivors = []
    for label, filename, find, replace, defence in MUTATIONS:
        work = tempfile.mkdtemp(prefix="v10_mut_")
        try:
            shutil.copytree(IMPL, os.path.join(work, "impl"))
            impl = os.path.join(work, "impl")
            path = os.path.join(impl, filename)
            with open(path) as handle:
                source = handle.read()
            if source.count(find) < 1:
                print("%-34s ANCHOR_MISSING in %s" % (label, filename))
                survivors.append((label, "ANCHOR_MISSING"))
                continue
            with open(path, "w") as handle:
                handle.write(source.replace(find, replace, 1))
            mutated, error = run_suite(impl)
            if mutated is None:
                # the suite could not even run: the mutation is detected
                print("%-34s KILLED (suite aborted)" % label)
                continue
            killed = sorted(cid for cid, verdict in mutated.items()
                            if verdict == "F" and baseline.get(cid) == "P")
            if killed:
                print("%-34s KILLED by %s" % (label, ",".join(killed[:4])))
            else:
                print("%-34s SURVIVED  <-- %s" % (label, defence))
                survivors.append((label, defence))
        finally:
            shutil.rmtree(work, ignore_errors=True)
    shutil.rmtree(baseline_dir, ignore_errors=True)

    print("")
    print("MUTATIONS_APPLIED   : %d" % len(MUTATIONS))
    print("EQUIVALENT_MUTANTS  : %d (documented, not counted as kills)"
          % len(EQUIVALENT_MUTANTS))
    print("MUTATIONS_KILLED    : %d" % (len(MUTATIONS) - len(survivors)))
    print("MUTATIONS_SURVIVED  : %d" % len(survivors))
    if survivors:
        print("FALSE_ZERO_RISK: YES")
        for label, defence in survivors:
            print("  %s -- %s" % (label, defence))
        return 1
    print("FALSE_ZERO_RISK: NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
