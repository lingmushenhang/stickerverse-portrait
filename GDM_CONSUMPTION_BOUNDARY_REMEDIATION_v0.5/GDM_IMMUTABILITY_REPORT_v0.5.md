# GDM_IMMUTABILITY_REPORT_v0.5

REPORTED_AT: 2026-08-19T21:37:55Z
METHOD: `git diff e6218dcd5b66f88422820b551835b5cbdf301a8c` over the v0.5
worktree, plus `git status --porcelain`.

## Measured values

```
V0_4_MUTATION            = 0
V0_3_MUTATION            = 0
V0_2_MUTATION            = 0
V0_1_MUTATION            = 0
CODEX_INPUT_MUTATION     = 0
GDM_CANONICAL_MUTATION   = 0
PRODUCTION_MUTATION      = 0
QA_PUSH                  = 0
REMOTE_PUSH_COUNT        = 0
REMOTE_BRANCH_CREATE_COUNT = 0
EXTERNAL_WRITE_BY_BUILDER = 0
MERGE                    = 0
```

## Evidence

1. **Structural guarantee.** The v0.5 branch is rooted at the v0.4
   remediation commit `e6218dc…`. `git diff` against that commit reports
   **no modifications to any tracked file**; the only change is the addition
   of the new, previously non-existent directory
   `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/`.
2. **v0.1 / v0.2 / v0.3 / v0.4 packages** are byte-identical to their state
   at `e6218dc…` (`GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1`,
   `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2`, `…_v0.3`, `…_v0.4`,
   `GDM_CONSUMPTION_BOUNDARY_QA_TRANSPORT_v0.1`,
   `GDM_CONSUMPTION_BOUNDARY_V03_QA_TRANSPORT_v0.1`).
3. **Historical temporal records.** The two TP-01/TP-02 record files exist
   only in the later transport commit `55cd08d…` and are **not present in
   the v0.5 tree at all**, so they cannot have been rewritten. Their content
   SHA-256 values are recorded in `impl/temporal_provenance_v05.py` for
   Independent QA to re-verify against the git objects.
4. **Codex authoritative inputs.** The three files under `codex_inputs/` are
   unmodified copies; the 2/2 SHA-256 ledger supplied by Codex verifies OK
   against them inside this package. The Codex originals in
   `mission-codex-gdm-consumption-boundary-v04/outputs/` were read only.
5. **QA-owned fixture.** `qa_owned_adversarial_v04.py` was not modified.
   `impl/qa_replay_v05.py` is a separate new file; the diff against the
   original is limited to the import path, the two module names, and the
   banner label.
6. **Isolation.** Work was performed in a dedicated `git worktree`. The
   Codex QA checkout remains at detached HEAD `55cd08d…` with a clean
   working tree.
7. **No network.** No push, fetch, remote branch creation, package install,
   or external request was performed. Only the Python 3 standard library
   already present was used.
