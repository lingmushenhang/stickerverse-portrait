# GDM Consumption Boundary v0.10.1 — Independent QA Handoff

FROM: Cloud Code (SCOPED CORRECTION BUILDER)
TO: Codex Independent QA
STATUS: `BUILDER_EVIDENCE_ONLY` — `INDEPENDENT_QA_REQUIRED`

BASE FAILED CANDIDATE: `f8acc0da7cb59b28cbf691e622f4a9e776f8946d`
(v0.10, preserved byte-for-byte as historical evidence — not amended, not
deleted, not rewritten)

ARCHITECTURE AUTHORITY: the Codex v0.10 handoff,
`codex_inputs/CODEX_GDM_CONSUMPTION_BOUNDARY_V10_ARCHITECTURE_HANDOFF.md`
(SHA-256 `32e018449457014476025e1ad5ac22b773184f4a9404c1ad40c8bb2411e0df27`,
byte-identical to source).

---

## 1. Why this package exists

The v0.10 five-lens pre-commit audit raised **37 findings**: 30 surviving,
8 blocking. The most serious, **F17**, showed that v0.10's central claim was
false — `ACCEPTANCE_REACHABLE = NO` was asserted while module-name rebinding
reached `acceptable=true` with `findings=[]`.

v0.10.1 closes all 37. It does not edit v0.10.

## 2. How to run everything

Both commands are given from **one** working directory — the package root.
(v0.10's handoff gave a `cd` into `impl/` and then a path relative to the
root; that inconsistency was finding F01/F29.)

```bash
cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10.1
python3 impl/run_tests_v101.py
python3 qa_harness/mutation_probe_v101.py
```

The runner replays the v0.9 suite from a **temporary copy**, so no prior
package is written to. It requires the v0.9 package to be present on disk —
that is a deliberate consequence of preserving the CORE and V04–V09 bands
(finding F07), not an oversight.

## 3. What changed, in one table

| Finding | v0.10 behaviour | v0.10.1 |
|---|---|---|
| F17 | module rebinding → `acceptable=true` | sealed capsule (closure cells) + identity-watched module names |
| F16 | caller-built capability defeated every HMAC check | owner-minted identity registries |
| F23 | stolen token forged a snapshot handle | registry binds the handle OBJECT |
| F24 | `reconcile` / store raised on hostile input | typed, guarded, measured by an independent crash probe |
| F08 | canonical-ref rule was dead code | derived on write, bound into the envelope, re-checked on read |
| F10 | no post-commit comparison | active version + bundle digest + witness head re-read before publish |
| F31 | immutability guard silent false-green | explicit verdicts, added-file detection, checker probed |
| F19/F22 | 23 mutations claimed, 22 distinct | unique IDs, preflight, separated counters |

Full detail: `GDM_V10_1_FINDING_DISPOSITION_LEDGER.md` (all 37) and
`GDM_V10_1_BLOCKER_REMEDIATION_MATRIX.md` (the 8).

## 4. Where to attack first

Stated plainly so QA does not spend its pass rediscovering what the Builder
already knows:

1. **In-process code replacement.** The sealed capsule makes *data* rebinding
   ineffective and *name* rebinding detected. It cannot stop an attacker who
   rewrites the capsule's compiled code. That residual is why custody must be
   ratified outside this process. Try to find a rebinding family the capsule
   does **not** detect.
2. **`POL._SEALED` / `OC._SEALED` substitution.** Both are caught today by the
   third condition in `custody_blockers()` (the snapshot body check). If you
   can construct a case where all three conditions are satisfied by caller
   action, that is a critical finding.
3. **Snapshot handle identity.** `object.__setattr__` can still kill a handle.
   The Builder claims it cannot forge or revive one. Please try.
4. **Fixture witness.** Still `FIXTURE_LOCAL_ONLY`, single-process,
   file-backed. Not production authority.
5. **Recovery under real crashes.** Faults are injected in-process;
   actual process kills, partial `fsync` and torn writes are not simulated.
   `os.replace` atomicity is assumed from POSIX.
6. **The crash probe's own coverage.** It runs 493 boundary probes. It found a
   real hang (see §5). Ask what it still does not reach.

## 5. A defect the Builder's own hardening found

The independent crash probe (added for finding F33) **hung** on its first run.
Cause: `open()` accepts an integer as a **file descriptor**, so
`read_object(0)` opened stdin and blocked forever. A boundary that blocks is
not total, and a hang is worse than a crash because no counter records it.

Fixed (`FILE_PATH_INVALID`), regression `V101-B21`, mutation `MUT-PARSE-03`.
Recorded here because it is exactly the class of defect a derived-counter
totality claim would have hidden — which was finding F33's point.

## 5b. Three more corrections the Builder made to its own work

Recorded because each is a way a suite can look green while proving less than
it claims — the same class of problem the audit found in v0.10.

1. **A malformed mutation.** `MUT-TXN-02` replaced
   `if committed_head in (None, "CORRUPT") \` with
   `if False and committed_head in (None, "CORRUPT") \`. Because the
   condition continues with `or ...`, Python evaluates
   `(False and X) or Y or Z` — the remaining clauses still fire, so the
   mutation changed nothing and "survived" for a reason that had nothing to
   do with test coverage. Retargeted at the whole condition.

2. **A test helper that only recognised its own predictions.**
   `_no_acceptance()` enumerated the finding codes it expected and then failed
   a case whose rejection was correct but differently typed
   (`POLICY_ATTESTATION_INVALID`). An allow-list of expected refusals tests
   the prediction, not the invariant. It now asserts the invariant directly:
   acceptance withheld **and** a reason present.

3. **Three mutations proven EQUIVALENT rather than left as survivors.**
   `EQ-SEAL-CONTENT-READ`, `EQ-SEAL-DIGEST-READ` and `EQ-SNAP-EXACT-TYPE` are
   redundant reads guarded by a neighbouring check. Each was applied and the
   full bypass family re-measured: `UNRATIFIED_ACCEPTANCE_BYPASS = 0` and
   `SNAPSHOT_FORGERIES = 0`. They are documented with that evidence and are
   NOT counted as kills. The guards they depend on are mutated separately
   (`MUT-SEAL-02`, `MUT-SNAP-01`) and are killed.

4. **A bookkeeping error of my own.** I first left the three equivalent
   mutations in BOTH the executable `MUTATIONS` list and the
   `EQUIVALENT_MUTANTS` list, so they were scored as survivors while also
   being documented as equivalent — a contradiction. They now appear only in
   `EQUIVALENT_MUTANTS`, each carrying its exact find/replace text so QA can
   re-apply it and check the claim rather than taking it on trust.

5. **A real gap that fix (2) uncovered.** Broadening `_no_acceptance()` made
   `V101-B06` stop discriminating on `MUT-CAP-01`, which had previously been
   killed only by accident — the narrow helper had rejected a correct but
   differently-typed refusal. The capability check was therefore never
   properly isolated. `V101-B28` now isolates it: an attestation issued by an
   ATTACKER `OwnerAuthority` (so it IS registered), carrying the exact
   canonical policy content and the correct sealed digest, with an intact
   boundary — everything satisfied except the signature — paired with a
   hand-built capability that approves every signature. Only the
   owner-minted-capability requirement can refuse it.

   This is worth dwelling on: fixing a test helper turned a passing mutation
   score into a failing one. The earlier green was partly luck, and the score
   only became meaningful once the helper stopped testing its own predictions.

If QA disagrees with any equivalence classification, the mutation text is in
`qa_harness/mutation_probe_v101.py` under `EQUIVALENT_MUTANTS` and can be
re-applied directly.

## 6. Counts, stated separately

`ACTUAL_PACKAGE_FILE_COUNT`, `SHA_LEDGER_ENTRY_COUNT` and `COMMIT_PATH_COUNT`
are three different measurements and are reported as three numbers. The SHA
ledger excludes only itself. v0.10's inventory conflated these (F05/F28).

## 7. What this package is not

Not Independent QA. Not authority promotion. Not provenance closure. Not
authorization to merge, push, open P4, or bind live GDM authority.

`KEY_CUSTODY_MODEL = NOT_RATIFIED`, so `acceptable=true` is unreachable — by
construction, and now demonstrably so. If QA finds **any** input reaching
`acceptable=true`, that is a critical finding regardless of everything else
in this package.

The four Human CEO decisions from handoff section 6 remain open and
unanswered.
