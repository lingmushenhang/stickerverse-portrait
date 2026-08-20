# GDM_IMMUTABILITY_REPORT_v0.6

REPORTED_AT: 2026-08-20T09:54:35Z
METHOD: `git status --porcelain -uall` per package directory, `git diff`
  against the v0.5 lineage, plus direct SHA-256 re-verification of the v0.5
  package ledger and the Codex source inputs.

## Measured values

```
V0_1_MUTATION              = 0
V0_2_MUTATION              = 0
V0_3_MUTATION              = 0
V0_4_MUTATION              = 0
V0_5_MUTATION              = 0
QA_TRANSPORT_v0_1_MUTATION = 0
V03_QA_TRANSPORT_MUTATION  = 0
V05_QA_TRANSPORT_MUTATION  = 0
CODEX_INPUT_MUTATION       = 0
GDM_CANONICAL_MUTATION     = 0
PRODUCTION_MUTATION        = 0
REAL_EXTERNAL_WRITE        = 0
REMOTE_PUSH                = 0
MERGE                      = 0
QA_PUSH                    = 0
```

## Evidence

1. **Per-package measurement.** `git status --porcelain -uall` reports 0
   changed files for every one of
   `GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1`, `..._REMEDIATION_v0.2`,
   `..._v0.3`, `..._v0.4`, `..._v0.5`, `..._QA_TRANSPORT_v0.1`,
   `..._V03_QA_TRANSPORT_v0.1` and `..._V05_QA_TRANSPORT_v0.2`.
   The only change in the worktree is the addition of the new, previously
   non-existent directory `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.6/`.

2. **v0.5 ledger re-verified in place.** The v0.5 package's own 21-entry
   SHA-256 ledger still verifies 21/21 OK, so v0.5 is byte-identical, not
   merely "unchanged according to git".

3. **Codex inputs.** The three authoritative inputs were copied read-only into
   `codex_inputs/`. The Codex-supplied 2/2 ledger verifies OK against both the
   originals at their source location and the copies in this package. The
   originals in
   `2026-08-20/files-pasted-by-the-user-mission-2/outputs/` were read only.

4. **QA fixtures.** The Codex fresh 317-case fixture, the prior 27+25 fixture
   and the Codex original v0.4 141-case fixture were all executed **in place
   and unmodified**. The v0.6 harness redirects module resolution via
   `sys.modules` and never edits a fixture. All three retain their original
   SHA-256 values.

5. **No network.** No push, fetch, remote branch creation, package install or
   external request was performed during this mission. Only the Python 3
   standard library already present was used. The transport event model is
   pure: it takes measured timestamps as inputs and performs no I/O.

6. **v0.6 is additive only.** Every file in this package is new. No file
   outside `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.6/` was created,
   modified or deleted.

7. **Not yet committed.** At the time of this report the v0.6 package exists
   as new untracked files in the worktree. No commit, branch, merge, tag or
   push was created, because this mission authorized none.
