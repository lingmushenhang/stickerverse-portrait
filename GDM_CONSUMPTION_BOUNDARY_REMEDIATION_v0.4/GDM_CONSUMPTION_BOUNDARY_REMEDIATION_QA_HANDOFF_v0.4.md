# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_QA_HANDOFF_v0.4

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-V04
FROM: CLAUDE_CODE_BUILDER (Claude Code cloud session cse_01Msh7LgyrgKriyCTrd45pxa)
TO: CODEX_INDEPENDENT_QA (then HUMAN_CEO decision)
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE — nothing here is canonical
AUTHORED_AT: 2026-08-18 (UTC)

---

## 1. Authoritative inputs (Gate 0 record)

The ONLY remediation authority was the Codex portable input uploaded by the
Human CEO: GDM_CONSUMPTION_BOUNDARY_V0_3_FAILURE_TAXONOMY.md and
GDM_CONSUMPTION_BOUNDARY_V0_4_REMEDIATION_HANDOFF.md, verified 2/2 against
GDM_CONSUMPTION_BOUNDARY_V0_3_FAILURE_HANDOFF_SHA256SUMS.txt (self-excluded
ledger). Parsed FROM THE FILES: 15 failure IDs, 6 root-cause clusters,
NEW_COUNTERS_REQUIRED = 3 (v0.3 subtype counters retained unrenamed) plus
the aggregate UNHANDLED_INPUT_CRASH = 0. Verbatim copies travel in
codex_inputs/. Chat values were comparison targets only, never evidence.

## 2. Package inventory

| File | Purpose |
|---|---|
| GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.4.md | v0.4 contract (v0.3 + RC-01…RC-06 amendments) |
| GDM_CONSUMPTION_BOUNDARY_REMEDIATION_MATRIX_v0.4.md | 15/15 failure mapping, 6/6 clusters, counters |
| GDM_AUTHORITY_STATE_REPORT_v0.4.md | authority + immutability report |
| GDM_CONSUMPTION_BOUNDARY_REMEDIATION_TEST_RESULTS_v0.4.md | verbatim deterministic run (105/105) |
| impl/consumption_boundary_v04.py | v0.4 engine |
| impl/write_accounting_v04.py | normalized transport accounting |
| impl/test_cases_v04.py | 105-case fixtures (79 ported + 26 new) |
| impl/run_tests_v04.py | crash-guarded deterministic runner + replay |
| codex_inputs/ (3 files) | verbatim Codex authority inputs + ledger |
| GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.4.txt | package ledger |

## 3. Independent QA instructions

1. Verify codex_inputs/: `sha256sum -c GDM_CONSUMPTION_BOUNDARY_V0_3_
   FAILURE_HANDOFF_SHA256SUMS.txt` (2/2) — confirm byte-identity with your
   originals.
2. Verify immutability: v0.1 13/13, v0.2 14/14, v0.3 16/16 ledgers; git
   diff of the three package dirs against transport commit
   6d406b9131b9f9653d1ee762c20b198803528034 must be empty.
3. Re-run: `python3 impl/run_tests_v04.py` → exit 0, ORIGINAL_TESTS 59/59,
   V03_REGRESSION_TESTS 20/20, V04_REMEDIATION_TESTS 29/29, FULL_SUITE
   108/108, all 16 counters 0, V03_FAILURE_IDS_REMEDIATED 15/15, exception
   vectors E-01..E-07 all CRASH=NO, byte-identical across runs. (The suite
   includes round-2 hardening cases X23–X25; see the remediation matrix.)
4. Verify hashes: `sha256sum -c GDM_CONSUMPTION_BOUNDARY_REMEDIATION_
   SHA256SUMS_v0.4.txt`.
5. Reconstruct your 15 failure vectors with your own fixtures (NoOpSink,
   WrongScopeSink, RaisingSink, malformed store/governance values,
   GhostManifest, key/SOURCE_ID mismatch, EXPECTED_SCOPE / P4_CRITERIA /
   BOUNDARY_GOVERNANCE mutation, X58 tuple) — each must fail closed with a
   taxonomy-consistent terminal result and zero uncaught exceptions.
6. Re-run your closed suites (PREVIOUS 27, ADDITIONAL 25) unchanged — the
   builder reports them UNKNOWN (inputs are QA-owned), never as passing.
7. Adversarial: attack the new surfaces — sink token/scope forgery,
   snapshot/tamper-detection races, vault access via module attributes,
   plain-snapshot bypasses (hostile __hash__/__eq__ keys), transport-matrix
   edge tuples.

## 4. Builder replay disclosure (NOT Independent QA)

BUILDER_REPLAY: 15/15 failure IDs REMEDIATED against taxonomy-specified
reconstructions (exact input shapes were provided for these vectors; QA
fixture class names were re-implemented from the taxonomy's descriptions).
The 52 QA-owned closed cases remain UNKNOWN for the builder. No result here
is labeled INDEPENDENT_QA_PASS; a green builder suite is not authority.

Builder-side red-team round (4 independent verifier agents) findings, all
fixed and regression-tested before this handoff, are listed in the
test-results document appendix and remediation matrix. Builder-side
verification carries no approval authority.

## 5. Mutation and write ledger (measured)

```
TARGET_V0_3_MUTATION = 0 · V0_2_MUTATION = 0 · V0_1_MUTATION = 0
CODEX_FAILURE_HANDOFF_MUTATION = 0
GDM_CANONICAL_MUTATION = 0 · PRODUCTION_MUTATION = 0
LOCAL_FILE_WRITE_COUNT = 14 (5 .md + SHA ledger + .gitignore + 4 impl .py +
  3 codex_inputs, all inside GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/)
LOCAL_COMMIT_COUNT = 1 (one commit on local branch
  gdm/consumption-boundary-remediation-v04, adding only the v0.4 package)
REMOTE_PUSH_COUNT = 0 · REMOTE_BRANCH_CREATE_COUNT = 0 · EXTERNAL_WRITE_COUNT = 0
```

The container is ephemeral: without a separate Human CEO transport decision
this package is lost on reclaim. QA transport = HUMAN_CEO_DECISION_REQUIRED.

## 6. Final state

```
GDM_CONSUMPTION_BOUNDARY_V0_4_REMEDIATION_COMPLETE
INDEPENDENT_QA_REQUIRED
```

LIVE_GDM_AUTHORITY_BINDING = BLOCKED · ROOT_AUTHORITY_PROVENANCE_GAP = YES ·
P4 = FROZEN · No push · No merge · No self-approval.
