# GDM Consumption Boundary v0.10 — Independent QA Handoff

FROM: Cloud Code (BUILDER)
TO: Codex Independent QA
STATUS: `BUILDER_EVIDENCE_ONLY` — `INDEPENDENT_QA_REQUIRED`

HANDOFF IMPLEMENTED: `CODEX_GDM_CONSUMPTION_BOUNDARY_V10_ARCHITECTURE_HANDOFF.md`
HANDOFF_SHA256: `32e018449457014476025e1ad5ac22b773184f4a9404c1ad40c8bb2411e0df27`
(the copy in `codex_inputs/` is byte-identical to the source)

---

## 1. Read this first

Nothing in this package is a QA result. The Builder suite, the mutation
evidence and the package hashes are evidence of **bytes and intended
coverage only**. Per handoff section 5, a missing measurement is
`INDEPENDENT_QA_BLOCKED` — not zero and not PASS.

Two Builder claims are deliberately separated everywhere:

- `structurally_verified` — the mechanism is sound;
- `acceptable` — the owner has decided.

Under the standing CEO record `acceptable` is **false** on every path, and
it is unreachable by construction. If QA finds any input that reaches
`acceptable=true`, that is a critical finding regardless of anything else in
this package.

## 2. How to run the Builder suite

```
cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/impl
python3 run_tests_v10.py
```

Section 1 replays the entire v0.9 suite from a **temporary copy**, so the
immutable v0.9 package is never written to or imported. Expected:

```
PRESERVED_SUITE (FULL_SUITE)   : 108/108
V05..V09 regression bands      : all green
V10_FAILURE_REGRESSION         : 28/28
V10_BUILDER_RED_TEAM           : 19/19
UNHANDLED_INPUT_CRASH          : 0
PRESERVED_BOUNDARIES           : HELD
PRIOR_PACKAGES_UNMODIFIED      : YES
BUILDER_RESULT: PASS
```

Mutation evidence (proves the greens are load-bearing):

```
python3 qa_harness/mutation_probe_v10.py
```

Expected: `MUTATIONS_APPLIED: 23`, `MUTATIONS_KILLED: 23`,
`MUTATIONS_SURVIVED: 0`, `FALSE_ZERO_RISK: NO`.

## 3. Case-to-criterion map (handoff section 5)

Every acceptance-criterion ID has exactly one Builder case with the same ID
in `impl/v10_failure_regression_cases.py`:

| Handoff band | IDs |
|---|---|
| 5.1 custody and policy | `V10-KC-01..04`, `V10-POL-01..04` |
| 5.2 epoch and decision identity | `V10-EPOCH-01..04` |
| 5.3 verified snapshot | `V10-SNAP-01..04` |
| 5.4 witness | `V10-WIT-01..04` |
| 5.5 transaction and recovery | `V10-TXN-01..08` |

`impl/v10_red_team_cases.py` adds 19 Builder red-team cases (`V10-RT-01..19`)
whose purpose is **isolation** — see section 5 below.

## 4. Where to attack first

These are the places the Builder considers weakest, stated plainly so QA
does not have to rediscover them:

1. **In-process key reachability.** `OwnerAuthority` holds the signing key
   in a single Python process. Anyone executing arbitrary code in-process
   can reach it through closure cells. The capability CONTRACT is fixed;
   in-process memory access is not defended and is not claimed to be. This
   is the direct subject of handoff section 6 decision 1.
2. **`object.__setattr__` on the snapshot handle.** It bypasses
   `__setattr__` and kills the handle (`SNAPSHOT_NOT_AUTHORITATIVE`). The
   Builder asserts it cannot FORGE a valid handle. Please try to.
3. **Fixture witness.** `FIXTURE_LOCAL_ONLY`, single-process, file-backed.
   It models durability and monotonicity; it is not a real external service.
4. **Recovery under real crashes.** `V10-TXN-08` and `V10-RT-10/11` simulate
   crashes by injecting faults and re-running recovery in-process. Actual
   process kills, partial `fsync`, and filesystem-level torn writes are NOT
   simulated. `os.replace` atomicity is assumed from POSIX.
5. **`PREV_HEAD` binding when the predecessor is pruned.** Deliberately
   relaxed to structural rules when the predecessor bundle is absent, so
   verification does not depend on retention. Worth probing.
6. **Concurrency.** Locking is `threading.Lock` within one process. Multi
   process concurrent writers are not defended.

## 5. Why the red-team suite exists (please do not skip this)

The first mutation run killed only 13 of 22 mutations; **nine survived**.
Every survivor was a false zero caused by defence in depth: the hostile
input was rejected by a neighbouring check, so the named case could not tell
whether the check it targeted was alive. For example, a tampered event was
caught by the external witness head binding, so the per-event digest check
could have been deleted with the suite still green.

The red-team cases fix that by ISOLATION: each defeats every other defence —
re-signing the checkpoint, the anchor AND the owner witness head to match
the tampered bundle — leaving exactly one check standing. That is what makes
`MUTATIONS_SURVIVED: 0` meaningful.

If QA adds cases, the Builder recommends the same discipline: a case that
passes for the wrong reason is worse than a missing case, because it reads
as coverage.

## 6. Corrections the Builder made to its own work

Recorded because they are the kind of thing QA should verify independently:

- **Verifier held the signing key.** The first `VerificationCapability`
  stored the HMAC key, so "non-signing" was false. Rebuilt to hold verify
  closures only.
- **Private storage was mutable.** `_body` / `_frozen` nested dicts could be
  mutated through private attributes. Fixed with recursive `deep_freeze`.
- **`isinstance` admitted a hostile subclass.** Replaced with exact-type
  checks in policy, witness and core.
- **`CANONICAL_POLICY` was a mutable module dict.** Frozen at import and
  bound to a digest constant.
- **`PREV_HEAD` binding depended on retention.** A pruned predecessor made
  a valid artifact unverifiable; relaxed to structural rules when absent.
- **Test shape was wrong for post-decision failures.** Asserting "append
  must fail" at PROMOTE contradicted the handoff, which permits recovery to
  complete the commit. Corrected to assert a complete resolution.
- **Fixture masked hostile timestamps.** `at or default` made `""` and
  `None` fall back to a valid value, so those inputs were never tested.
  Replaced with an explicit sentinel.

## 7. Exact scope of this package

Created: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10` (new namespace).
Modified: nothing. v0.1–v0.9 are byte-identical; their SHA ledgers verify
with `0 FAILED`, asserted by section 5 of the runner.

NOT performed and NOT authorized by this package: push, merge, transport,
authority promotion, provenance closure, production integration, canonical
memory promotion, P4 opening, key-custody ratification.

## 8. Open Human CEO decisions (handoff section 6)

All four remain **unanswered**, and v0.10 does not answer them. They are
recorded in `GDM_V10_INFORMATION_REQUIRED_REGISTER.md`:

1. ratify or continue withholding the key-custody model;
2. name and authorize the production witness provider;
3. approve the owner transaction authority (or the documented recovery
   protocol);
4. approve the epoch lifecycle and owner-issued decision-spend record.

Until decision 1 is made, `acceptable=true` is unreachable — as required.

FINAL: `GDM_CONSUMPTION_BOUNDARY_V10_COMPLETE` · `INDEPENDENT_QA_REQUIRED`
