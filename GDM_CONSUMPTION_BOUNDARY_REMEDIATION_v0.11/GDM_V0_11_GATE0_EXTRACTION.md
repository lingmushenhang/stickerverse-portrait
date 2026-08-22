# GDM v0.11 — Gate 0 Extraction Record

MISSION: `CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-V11-EXTERNALIZED-TRUST-ROOT-REDESIGN-01`
ROLE: `REFERENCE IMPLEMENTATION BUILDER`
GATE_0_RESULT: `PASS`

Gate 0 resolves the Codex originals, verifies their SHA ledger by measurement,
and extracts the counts and decisions the handoff requires — from the
originals only. The chat summary was not used as evidence, and no missing CEO
decision was inferred.

## 1. Source resolution

```text
REPOSITORY                stickerverse-portrait
REPOSITORY_PATH           /Users/suzukishingo/Documents/Codex/2026-08-19/v05-worktree-stickerverse-portrait
GIT_COMMON_DIR            /Users/suzukishingo/Documents/Codex/2026-08-19/qa-stickerverse-portrait-v04/.git
REMOTE                    https://github.com/lingmushenhang/stickerverse-portrait.git
BASE_TRANSPORT_COMMIT     94b07a2a8a65a22378b71a1841a356b79fb68d7c
COMMIT_RESOLVED           YES (git cat-file -t -> commit)
COMMIT_SUBJECT            gdm: v0.10.1 QA transport records v0.1 for Codex Independent QA
ISOLATED_WORKTREE         /Users/suzukishingo/Documents/Codex/2026-08-22/v11-worktree-stickerverse-portrait
WORKTREE_MODE             detached HEAD at 94b07a2a
PRIOR_PACKAGES_MODIFIED   0
SOURCE_RESOLUTION         PASS
```

## 2. SHA ledger verification (measured, not asserted)

The three Codex inputs were resolved and hashed with `shasum -a 256`, then
compared against the supplied ledger. Both ledgered files matched exactly.

```text
cf2c9cba0ed5515a79c6dd5ccda8356a9266493c20504e3e2e64201261db910d  GDM_CONSUMPTION_BOUNDARY_V0_10_1_FAILURE_TAXONOMY.md      OK
380888ea36a7c340e190ce191adc731c2ffdef402056fb005b79ba8f222f8b3b  GDM_CONSUMPTION_BOUNDARY_V0_11_ARCHITECTURE_HANDOFF.md    OK

LEDGER_FILE_SHA256 (not self-ledgered, recorded for completeness):
d37ea31c035a166a02447a7ba1f04ae409a1c90198e4a862de206997f077b672  GDM_CONSUMPTION_BOUNDARY_V0_10_1_FAILURE_HANDOFF_SHA256SUMS.txt

SHA_LEDGER_VERIFICATION = PASS (2/2)
```

Verified copies are carried in `codex_inputs/` and re-verify against the same
ledger in place.

## 3. Extracted counts

All values are read from the Codex originals. Nothing here is reconstructed.

### 3.1 Seven failed QA-owned cases (`FAILED_QA_CASES_ENUMERATED: 7/7`)

| ID | Fixture case | Primary domain | Measured actual behaviour |
|---|---|---|---|
| QA-F01 | `case_pol_sealed_substitution` | SEALED_STATE | `append=True`; verify findings `[]`; acceptable became true |
| QA-F02 | `case_policy_snapshot_factory_rebinding` | AUTHORITY_BOUNDARY | Wrapper `custody_blockers()` returned `[]`; `acceptable=True` |
| QA-F03 | `case_canonical_method_monkeypatch` | CANONICAL_REF | Attacker-selected `refs/heads/...`; `append=True`, findings `[]` |
| QA-F04 | `case_hostile_iterator_event_digest` | INPUT_TOTALITY | `RuntimeError` escaped `event_digest` |
| QA-F05 | `case_after_witness_commit` | TRANSACTIONAL_DURABILITY | Witness head committed, active none, memory old, staged bundles removed |
| QA-F06 | `case_integrity_duplicate` | INTEGRITY_GUARD | Duplicate ledger line -> 29/29 OK, 0 FAILED, `passed=True` |
| QA-F07 | `case_integrity_scratch` | INTEGRITY_GUARD | `__pycache__/x.pyc` -> 28/28 OK, 0 ADDED, `passed=True` |

### 3.2 Open baseline blocker (`OPEN_BASELINE_BLOCKERS_ENUMERATED: 1/1`)

```text
OPEN_BASELINE_BLOCKER_ID  F17
ORIGINAL_CLAIM            ACCEPTANCE_REACHABLE=NO; module-name rebinding cannot
                          remove the KEY_CUSTODY_NOT_RATIFIED blocker.
WHY_IT_REMAINS_OPEN       The complete in-process threat family is broader than
                          module-name rebinding. POL._SEALED substitution,
                          PolicySnapshot factory replacement, and canonical_ref
                          method replacement still change the decision path.
NOTE                      The v0.10.1 blocker matrix calls this F17 while the
                          ledger row titled F17 is the skipped private-storage
                          probe. That mismatch is itself a ledger identity error.
```

### 3.3 Six root-cause clusters (`ROOT_CAUSE_CLUSTERS: 6`)

```text
RC-01  IN_PROCESS_TRUST_ROOT_SUBSTITUTION
RC-02  CANONICAL_SCOPE_DECISION_REPLACEMENT
RC-03  NON_TOTAL_HOSTILE_OBJECT_HANDLING
RC-04  NON_ATOMIC_POST_DECISION_DURABILITY
RC-05  INCOMPLETE_FILESYSTEM_INTEGRITY_MEASUREMENT
RC-06  EVIDENCE_ACCOUNTING_AND_REFERENTIAL_INTEGRITY
```

### 3.4 Two non-equivalent mutants and the recalculated score

```text
NON_EQUIVALENT_MUTANTS            2/4
  EQ-SEAL-CONTENT-READ            reapplication changed the protected behaviour
  EQ-SEAL-DIGEST-READ             reapplication changed the protected behaviour
REMAINING_EQUIVALENT              EQ-SNAP-EXACT-TYPE, EQ-PARSER-INNER-HANDLER
SCORED_MUTATIONS                  37   (35 executable + 2 reclassified)
KILLED                            35
SURVIVED                          2
EQUIVALENT_AND_EXCLUDED           2
RECALCULATED_MUTATION_SCORE       35/37 = 94.59%
MUTATION_SCORE_ACCOUNTING_ERROR   1
MUTATION_EVIDENCE_FALSE_EQUIVALENCE 2
```

### 3.5 Thirty disposition-ledger errors

```text
DISPOSITION_LEDGER_ERRORS               30 row records (F01-F30)
WRONG_ROOT_CAUSE_MAPPINGS               30/30
WRONG_REMEDIATION_MAPPINGS              30/30
WRONG_REGRESSION_EVIDENCE_REFERENCES    30/30
PRIMARY_DIRECT_EVIDENCE_PATHS_OBVIOUSLY_WRONG  0/37
MISSING_VALID_MAPPING                   30
UNSUPPORTED_DUPLICATE_DECLARATIONS      3   (F01/F29, F05/F28, F19/F22)
CIRCULAR_REFERENCE_COMPONENTS           1   (21-node cycle)
MANUALLY_ENTERED_ZERO_TOTALS            3   (SURVIVING/UNRESOLVED/BLOCKING _FINAL)
CROSS_DOCUMENT_BLOCKER_ID_CONFLICTS     7 of 8
```

The cross-wire was independently confirmed against the artifact itself, not
only read from the taxonomy: row F01's disposition tail describes F07's
working-directory instructions, and row F02's describes F08's `shasum`
availability, exactly as the taxonomy's map states.

## 4. Human CEO decisions required by the handoff

The handoff names five explicit CEO decisions plus four preserved gate values.
Each is classified below by whether it blocks the v0.11 REFERENCE
implementation, blocks production only, or is non-blocking.

| # | Decision required by the handoff | Classification |
|---|---|---|
| 1 | Trust-root service / key naming | `BLOCKING_PRODUCTION_ONLY` |
| 2 | Production witness provider | `BLOCKING_PRODUCTION_ONLY` |
| 3 | Owner transaction authority | `BLOCKING_PRODUCTION_ONLY` |
| 4 | Epoch lifecycle and decision-spend record | `BLOCKING_PRODUCTION_ONLY` |
| 5 | Acceptance of any residual shadow/reference model | `NONBLOCKING_REFERENCE_IMPLEMENTATION` |

| Preserved gate | Value | Classification |
|---|---|---|
| `LIVE_GDM_AUTHORITY_BINDING` | BLOCKED | `BLOCKING_PRODUCTION_ONLY` — preserved unchanged |
| `ROOT_AUTHORITY_PROVENANCE_GAP` | YES | `BLOCKING_PRODUCTION_ONLY` — preserved unchanged |
| `P4` | FROZEN | `BLOCKING_PRODUCTION_ONLY` — preserved unchanged |
| `KEY_CUSTODY_MODEL` | NOT_RATIFIED | `BLOCKING_PRODUCTION_ONLY` — preserved unchanged |

Reasoning, stated so the classification can be disputed on its merits:

- Decisions 1–4 fix the IDENTITY of production components (which KMS, which
  witness provider, which owner holds transaction authority, what the
  production epoch and spend policy is). The reference needs the SHAPE of the
  boundary, not those identities, and the handoff itself says the in-process
  code may remain useful "as a non-authorizing reference and test oracle
  after the trust root and persistence architecture are replaced". v0.11
  therefore implements the shape and asserts `PRODUCTION_AUTHORITY = NO`.
- Decision 5 is an acceptance decision about the OUTPUT. Building the
  reference does not require it; relying on the reference does. It is
  therefore non-blocking for the build and is left open for the CEO.
- The four gate values are preserved unchanged. v0.11 contains no code path
  that alters any of them, and the authority suite asserts that
  `KEY_CUSTODY_MODEL` stays `NOT_RATIFIED` even when the on-disk custody
  record is rewritten.

```text
IMPLEMENTATION_BLOCKING_DECISIONS_OUTSTANDING = 0
GATE_0_RESULT = PASS
```

Because no implementation-blocking decision is outstanding, the v0.11
reference implementation proceeded as the Codex handoff specifies. Nothing in
this package promotes authority, ratifies custody, opens P4, or binds live
GDM authority.
