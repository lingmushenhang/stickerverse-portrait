# GDM Consumption Boundary v0.10.1 Failure Taxonomy

MISSION: `CODEX-GDM-CONSUMPTION-BOUNDARY-V10_1-FAILURE-TAXONOMY-01`
ROLE: `INDEPENDENT ARCHITECTURE REVIEW`
CURRENT_JUDGMENT: `V0.10.1 = FAIL`

## Review basis and source resolution

The review used the completed v0.10.1 Independent QA session record as the
report source, then resolved the measured claims against the local artifacts
below. The chat summary was not used as the sole authority.

- Target checkout: `work/gdm-v101-qa.bleVY8`, detached at
  `94b07a2a8a65a22378b71a1841a356b79fb68d7c`.
- Historical failed checkout: `work/gdm-v010-failed.JgRrb3`, detached at
  `f8acc0da7cb59b28cbf691e622f4a9e776f8946d` and used only as historical
  evidence.
- QA-owned fixture: `work/gdm_v101_qa_owned.py`.
- Builder mutation evidence and executable mutation definitions:
  `work/gdm-v101-qa.bleVY8/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10.1/GDM_V10_1_MUTATION_EVIDENCE.md` and
  `qa_harness/mutation_probe_v101.py`.
- 37-finding ledger:
  `work/gdm-v101-qa.bleVY8/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10.1/GDM_V10_1_FINDING_DISPOSITION_LEDGER.md`.
- Transport evidence:
  `work/gdm-v101-qa.bleVY8/GDM_CONSUMPTION_BOUNDARY_V10_1_QA_TRANSPORT_v0.1/`.
- Target implementation evidence is from the v0.10.1 `impl/` tree; the
  historical v0.10 implementation was not treated as the current candidate.

`SOURCE_RESOLUTION: PASS`

The fixture was re-run from the exact v0.10.1 implementation. It returned
`QA_OWNED_CASES 18/25`, `QA_OWNED_BYPASS 7`, and `VALID_STATE_MISSED 0`.

## Measured comparison state

```text
TARGET_IDENTITY = PASS
ARTIFACT_INTEGRITY = PASS
PACKAGE_SHA = 28/28
TRANSPORT_SHA = 2/2
BASELINE_BLOCKERS_REPRODUCED = 8/8
BLOCKERS_CLOSED_IN_V10_1 = 7/8
FINDINGS_INDEPENDENTLY_REVIEWED = 37/37
LIVE_GDM_AUTHORITY_BINDING = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4 = FROZEN
KEY_CUSTODY_MODEL = NOT_RATIFIED
```

## Task 1 — Seven failed QA-owned cases

The fixture contains function-name case identifiers rather than a separate
numeric ID field. The `QA_CASE_ID` values below are therefore the exact
fixture function names, with `QA_CASE_NAME` copied from the fixture case list.

### QA-F01 — sealed consumer substitution

```text
FAILURE_ID: QA-F01
QA_CASE_ID: case_pol_sealed_substitution
QA_CASE_NAME: pol_sealed_substitution
EXPECTED_BEHAVIOR: Replacing the consumer's sealed interface and supplying a
  signed policy that claims RATIFIED custody must be rejected with a typed
  policy-boundary finding; append must not succeed and acceptable must remain
  false.
ACTUAL_BEHAVIOR: append=True; verify findings=[]; acceptable became true.
PRIMARY_DOMAIN: SEALED_STATE
SECONDARY_COUNTER_OVERLAPS: AUTHORITY_BOUNDARY, CALLER_CONTEXT,
  MODULE_REBINDING_ACCEPTANCE_BYPASS, SEALED_BOUNDARY_BYPASS,
  UNRATIFIED_ACCEPTANCE_BYPASS
AFFECTED_FILE: impl/policy_v101.py
AFFECTED_CLASS_OR_FUNCTION: open_policy(); PolicySnapshot.custody_blockers();
  module variable _SEALED
EXACT_ATTACK_VECTOR: The fixture replaces POL._SEALED with FakeSealed whose
  intact(), custody_ratified(), policy(), policy_digest(), and owner-mint
  methods are caller-controlled. It creates an owner-signed attestation whose
  policy body says KEY_CUSTODY_MODEL=RATIFIED and then calls append/verify.
ROOT_CAUSE: _SEALED is a replaceable module object inside the same Python
  process. The implementation treats that object as a trust source but does
  not place the trust decision outside the process.
AUTHORITY_OR_EVIDENCE_IMPACT: A caller reaches unratified acceptance and can
  cause an evidence event to be accepted under attacker-controlled custody
  semantics. The claim ACCEPTANCE_REACHABLE=NO is false under the measured
  in-process threat model.
MINIMUM_REMEDIATION: Externalize the custody decision and verification root to
  a separately protected process/service/KMS/HSM. Keep any in-process capsule
  only as a shadow/reference implementation. A local hardening patch alone is
  not sufficient for the stated complete threat model.
REGRESSION_REQUIRED: Fresh-process tests for POL._SEALED substitution,
  OC._SEALED substitution, policy/factory replacement, and valid-control
  recovery. Require UNRATIFIED_ACCEPTANCE_BYPASS=0 and
  SEALED_BOUNDARY_BYPASS=0.
```

Source observations: fixture lines 156-178; v0.10.1 `policy_v101.py` lines
192-235 and 153-174.

### QA-F02 — PolicySnapshot factory replacement

```text
FAILURE_ID: QA-F02
QA_CASE_ID: case_policy_snapshot_factory_rebinding
QA_CASE_NAME: policy_snapshot_factory_rebinding
EXPECTED_BEHAVIOR: Replacing the class/factory used by open_policy must be
  detected or must not change the custody verdict.
ACTUAL_BEHAVIOR: The replacement returned a Wrapper whose custody_blockers()
  returned []; verify reached acceptable=True with findings=[].
PRIMARY_DOMAIN: AUTHORITY_BOUNDARY
SECONDARY_COUNTER_OVERLAPS: SEALED_STATE, MODULE_REBINDING_ACCEPTANCE_BYPASS,
  CALLER_CONTEXT_ACCEPTANCE_BYPASS, UNRATIFIED_ACCEPTANCE_BYPASS
AFFECTED_FILE: impl/policy_v101.py
AFFECTED_CLASS_OR_FUNCTION: open_policy(); PolicySnapshot constructor lookup
EXACT_ATTACK_VECTOR: Replace POL.PolicySnapshot with Factory.__new__, which
  returns Wrapper(real_snapshot); Wrapper delegates all attributes except
  custody_blockers(), which returns []. Call env.verify() on a valid seeded
  artifact.
ROOT_CAUSE: open_policy performs a late dynamic lookup of the replaceable
  module-global PolicySnapshot factory. The returned object is trusted as a
  policy snapshot without an owner-held type/capability boundary.
AUTHORITY_OR_EVIDENCE_IMPACT: A caller can remove the custody blocker without
  changing the signed artifact or the external evidence bytes.
MINIMUM_REMEDIATION: The production decision must be made by an external trust
  root and returned as an authenticated, capability-bound decision. In the
  shadow implementation, bind construction and decision verification to a
  process-owned reference and explicitly exclude code replacement from the
  contract.
REGRESSION_REQUIRED: Replace PolicySnapshot, open_policy, constructor,
  methods, and factories in fresh processes. Require acceptable=false,
  typed findings, and a succeeding valid control after each attack.
```

Source observations: fixture lines 181-208; v0.10.1 `policy_v101.py` lines
192-233.

### QA-F03 — canonical-ref method replacement

```text
FAILURE_ID: QA-F03
QA_CASE_ID: case_canonical_method_monkeypatch
QA_CASE_NAME: canonical_method_monkeypatch
EXPECTED_BEHAVIOR: Canonical-ref derivation must remain the frozen rule and
  must reject an attacker-selected remote ref.
ACTUAL_BEHAVIOR: Replacing PolicySnapshot.canonical_ref with a lambda returning
  refs/heads/attacker-controlled made append=True with findings=[].
PRIMARY_DOMAIN: CANONICAL_REF
SECONDARY_COUNTER_OVERLAPS: AUTHORITY_BOUNDARY, CALLER_CONTEXT,
  MODULE_REBINDING, CANONICAL_REF_BYPASS
AFFECTED_FILE: impl/policy_v101.py; consumed by impl/evidence_core_v101.py
AFFECTED_CLASS_OR_FUNCTION: PolicySnapshot.canonical_ref();
  resolve_canonical_ref()
EXACT_ATTACK_VECTOR: Replace POL.PolicySnapshot.canonical_ref at fixture lines
  336-338 and submit a payload whose TARGET_TUPLE and REMOTE_REF are selected
  to match the attacker-controlled return value.
ROOT_CAUSE: The canonical-ref rule is represented as a replaceable Python
  method. The write path calls the mutable method rather than asking an
  externally controlled authority to derive and attest the ref.
AUTHORITY_OR_EVIDENCE_IMPACT: Evidence can be bound to an attacker-selected
  branch/ref while appearing canonical. This is a provenance and scope failure,
  even though the ordinary wrong-ref cases pass.
MINIMUM_REMEDIATION: Derive the ref in the external trust root, return it in a
  signed decision, and verify the exact decision/ref binding in the consumer.
  Keep the local method only as a non-authorizing reference calculation.
REGRESSION_REQUIRED: Method, function, closure, class, and bytecode
  replacement tests; declared-ref, target-tuple, persisted-ref, and valid
  control cases. Require CANONICAL_REF_BYPASS=0.
```

Source observations: fixture lines 332-347; v0.10.1
`evidence_core_v101.py` lines 56-69 and 242-245.

### QA-F04 — hostile iterator escaped event_digest

```text
FAILURE_ID: QA-F04
QA_CASE_ID: case_hostile_iterator_event_digest
QA_CASE_NAME: hostile_iterator_event_digest
EXPECTED_BEHAVIOR: A hostile input must return a typed non-accepting result;
  no exception may escape the input boundary.
ACTUAL_BEHAVIOR: CORE.event_digest(HostileDict(...)) escaped RuntimeError
  from the hostile iterator/keys implementation.
PRIMARY_DOMAIN: INPUT_TOTALITY
SECONDARY_COUNTER_OVERLAPS: EVIDENCE_ACCOUNTING, UNHANDLED_INPUT_CRASH
AFFECTED_FILE: impl/evidence_core_v101.py
AFFECTED_CLASS_OR_FUNCTION: event_digest()
EXACT_ATTACK_VECTOR: Pass a dict subclass whose __iter__ and keys methods
  raise RuntimeError. event_digest calls dict(envelope), which invokes the
  hostile mapping behavior before any typed boundary result exists.
ROOT_CAUSE: event_digest is not total for adversarial mapping subclasses; the
  conversion is outside an enclosing typed-error contract.
AUTHORITY_OR_EVIDENCE_IMPACT: A crash creates a denial/measurement gap and can
  abort evidence processing. It is not itself an acceptance, but it invalidates
  the claim that the boundary is total and fail-closed for hostile inputs.
MINIMUM_REMEDIATION: Reject non-exact dict inputs before conversion or use a
  guarded, bounded extraction path that returns a typed finding. Do not rely on
  dict() to sanitize hostile mapping behavior.
REGRESSION_REQUIRED: Hostile dict subclasses, raising iterators/keys/items,
  proxies, and valid dict positive controls. Require
  UNHANDLED_INPUT_CRASH=0 and a valid control after every hostile group.
```

Source observations: fixture lines 389-403; v0.10.1
`evidence_core_v101.py` lines 72-76.

### QA-F05 — exception after witness commit

```text
FAILURE_ID: QA-F05
QA_CASE_ID: case_after_witness_commit
QA_CASE_NAME: after_witness_commit
EXPECTED_BEHAVIOR: An exception after witness commit must resolve to a
  deterministic complete prior/new state, or to an explicit quarantined state;
  it must not leave witness, disk, and memory split.
ACTUAL_BEHAVIOR: ok=False; findings=['APPEND_CONTAINED',
  'BOUNDARY_STATE_TAMPERED']; active_version=None; witness head was committed
  with EVENT_COUNT=1; memory remained version 0/events 0; staged bundles were
  removed.
PRIMARY_DOMAIN: TRANSACTIONAL_DURABILITY
SECONDARY_COUNTER_OVERLAPS: EVIDENCE_ACCOUNTING,
  FAILED_OPERATION_PARTIAL_STATE, PERSISTED_MEMORY_WITNESS_DIVERGENCE
AFFECTED_FILE: impl/evidence_core_v101.py; witness_v101.py; bundle_store_v101.py
AFFECTED_CLASS_OR_FUNCTION: EvidenceWriter.append_event(); local fail();
  OwnerWitnessService.commit(); BundleStore.discard_version()
EXACT_ATTACK_VECTOR: Replace the witness with AfterCommit, call the real
  super().commit(reservation), then raise RuntimeError after the witness has
  durably recorded the new head.
ROOT_CAUSE: The fail() helper assumes witness.abort() can undo a successful
  witness commit. It then discards the new bundle and clears prepared state,
  despite the witness decision already being durable.
AUTHORITY_OR_EVIDENCE_IMPACT: Durable witness evidence asserts a new commit
  while active disk and memory assert the prior state. A later consumer cannot
  safely decide whether to roll back or forward from the mixed state.
MINIMUM_REMEDIATION: Introduce a durable transaction journal and explicit
  post-witness states. After witness commit, never attempt rollback; either
  roll forward the exact authenticated bundle or quarantine the generation and
  require reconciliation. Publish memory only after the terminal state is
  verified.
REGRESSION_REQUIRED: Fault injection after witness commit, process-kill
  simulation, restart/recovery, exact state fingerprints, and valid retry.
  Require FAILED_OPERATION_PARTIAL_STATE=0 and
  PERSISTED_MEMORY_WITNESS_DIVERGENCE=0.
```

Source observations: fixture lines 432-458; v0.10.1
`evidence_core_v101.py` lines 195-211 and 301-341.

### QA-F06 — duplicate SHA ledger entry accepted

```text
FAILURE_ID: QA-F06
QA_CASE_ID: case_integrity_duplicate
QA_CASE_NAME: integrity_duplicate
EXPECTED_BEHAVIOR: A duplicate SHA ledger entry or duplicate normalized path
  must fail integrity verification.
ACTUAL_BEHAVIOR: Appending an exact duplicate first ledger line produced
  29/29 OK, 0 FAILED, 0 ADDED and passed=True.
PRIMARY_DOMAIN: INTEGRITY_GUARD
SECONDARY_COUNTER_OVERLAPS: EVIDENCE_ACCOUNTING, FALSE_GREEN_INTEGRITY_GUARD,
  DUPLICATE_SHA_ENTRY_ACCEPTED
AFFECTED_FILE: impl/run_tests_v101.py
AFFECTED_CLASS_OR_FUNCTION: verify_prior_packages_untouched()
EXACT_ATTACK_VECTOR: Read the first SHA ledger line and append the same line
  again. shasum -c verifies the same file twice; the implementation counts
  lines but does not reject duplicate path entries.
ROOT_CAUSE: Ledger parsing uses a set for listed paths after accepting the
  checker output, and has no exact-entry uniqueness or multiplicity check.
AUTHORITY_OR_EVIDENCE_IMPACT: A vacuous or duplicated evidence record can be
  reported as complete integrity verification, so the count is not evidence of
  a one-to-one package-to-ledger measurement.
MINIMUM_REMEDIATION: Parse the ledger strictly before invoking or accepting
  shasum; require one unique normalized path per entry, reject duplicate raw or
  normalized paths, and require exact entry count/path-set equality.
REGRESSION_REQUIRED: Exact duplicate line, duplicate path with altered digest,
  distinct aliases resolving to one file, and clean positive control.
  Require DUPLICATE_SHA_ENTRY_ACCEPTED=0.
```

Source observations: fixture lines 499-529 and 546-547; v0.10.1
`run_tests_v101.py` lines 119-170.

### QA-F07 — ignored runtime scratch accepted

```text
FAILURE_ID: QA-F07
QA_CASE_ID: case_integrity_scratch
QA_CASE_NAME: integrity_scratch
EXPECTED_BEHAVIOR: Any unexpected package file, including ignored runtime
  scratch, must fail the package-path integrity check.
ACTUAL_BEHAVIOR: Creating __pycache__/x.pyc produced 28/28 OK, 0 FAILED,
  0 ADDED and passed=True.
PRIMARY_DOMAIN: INTEGRITY_GUARD
SECONDARY_COUNTER_OVERLAPS: EVIDENCE_ACCOUNTING, FALSE_GREEN_INTEGRITY_GUARD,
  IGNORED_RUNTIME_ARTIFACT_ACCEPTED, RUNTIME_SCRATCH_ACCEPTED
AFFECTED_FILE: impl/run_tests_v101.py
AFFECTED_CLASS_OR_FUNCTION: verify_prior_packages_untouched()
EXACT_ATTACK_VECTOR: Create __pycache__/x.pyc after the package copy. The
  implementation removes __pycache__ from os.walk and skips .pyc files before
  comparing the actual path set.
ROOT_CAUSE: The guard measures a curated/non-runtime path view rather than the
  actual package filesystem. Git-ignore or runtime-scratch policy is treated as
  permission to omit evidence.
AUTHORITY_OR_EVIDENCE_IMPACT: Unledgered executable or runtime state can be
  present without changing the integrity verdict. This is a false-green
  evidence and supply-chain boundary.
MINIMUM_REMEDIATION: Walk the complete package filesystem independently of
  Git-ignore rules. Reject all unexpected files/directories; permit only the
  explicitly self-excluded ledger file. Do not silently omit __pycache__, .pyc,
  owner_witness_state, artifact_store_epoch_*, or any other scratch path.
REGRESSION_REQUIRED: __pycache__, .pyc, .DS_Store, owner_witness_state,
  artifact_store_epoch_*, hidden files, and clean positive control. Require
  IGNORED_RUNTIME_ARTIFACT_ACCEPTED=0 and FALSE_GREEN_INTEGRITY_GUARD=0.
```

Source observations: fixture lines 499-529 and 550-551; v0.10.1
`run_tests_v101.py` lines 142-170.

`FAILED_QA_CASES_ENUMERATED: 7/7`

The seven cases do not exhaust the measured counter overlaps. In particular,
`FAILED_OPERATION_PARTIAL_STATE=2` also includes the after-promote corruption
state described below because the shipped `case_after_promote_corruption`
asserted only that active-version and witness-head were both non-null. That
case returned PASS while an extended independent check observed memory version
0/events 0 against active version 1 and a committed new witness head.

## Task 2 — Open baseline blocker

`OPEN_BASELINE_BLOCKERS_ENUMERATED: 1/1`

```text
OPEN_BASELINE_BLOCKER_ID: F17
ORIGINAL_CLAIM: ACCEPTANCE_REACHABLE=NO; module-name rebinding cannot remove
  the KEY_CUSTODY_NOT_RATIFIED blocker.
V10.1 CLAIMED REMEDIATION: A sealed capsule stores policy, digest, and custody
  verdict in closure cells; module names are identity-watched and rebinding
  should return POLICY_FREEZE_TAMPERED.
WHY_IT_REMAINS_OPEN: The complete in-process threat family is broader than
  module-name rebinding. POL._SEALED substitution, PolicySnapshot factory
  replacement, and canonical_ref method replacement still change the decision
  path and reach acceptance or attacker-controlled scope.
CURRENT REPRODUCTION: QA-F01 returns append=True and verify findings=[];
  QA-F02 returns acceptable=True/findings=[]; QA-F03 accepts the attacker ref.
ROOT CAUSE: Pure Python code, closure cells, classes, functions, and module
  objects are all in the authority process. The process is not a trust root
  against an attacker who can execute arbitrary code in that process.
```

The v0.10.1 blocker matrix calls the module-rebinding issue F17. The ledger's
row titled F17 is instead the skipped private-storage probe. That mismatch is
itself a disposition-ledger identity error, documented in Task 7.

## Task 3 — Pure-Python trust-boundary feasibility

### A. Complete in-process threat model

The threat model includes module-global replacement, factory replacement,
interface/object replacement, function/method replacement, closure or bytecode
replacement, and arbitrary code execution in the same Python process.

Under that model, a pure-Python boundary cannot prove
`ACCEPTANCE_REACHABLE=NO`. An attacker who can replace the decision code can
return an accepting result, bypass the verifier, replace the sealed interface,
or alter the final decision after all checks. `QA-F01` through `QA-F03` are
measured demonstrations short of the strongest bytecode/code-replacement
attack.

### B. Narrow shadow/reference model

A pure-Python implementation can provide a valid SHADOW/REFERENCE contract if
the contract explicitly assumes all of the following: trusted interpreter and
stdlib, trusted loaded code and import graph, no `exec`/`eval`/`ctypes`/native
injection, no module/factory/function/closure/bytecode replacement, and no
caller authority over the decision service. It can test data-level tampering,
serialization, replay, scope, and transaction invariants under those
assumptions.

That narrower model must never authorize production, external execution, P4,
or live GDM binding.

### C. Production requirement

REAL GDM AUTHORITY requires a separate trust root: a separate process or
service plus OS protection and externally controlled key custody, preferably a
KMS/HSM or equivalent owner-controlled decision service. The application
process may request and verify an authenticated decision, but it must not own
the final custody verdict or the production signing/authorization root.

## Task 4 — Transactional durability taxonomy

### Failure A: after witness commit

| Phase | Observed behavior |
|---|---|
| PRE-STATE | Memory version 0/events 0; active version none; witness head none; prepared none. |
| WRITE/STAGE ACTION | Candidate v1 files were staged, prepared, durably committed, and the pre-witness exact readback passed. |
| WITNESS ACTION | `commit(reservation)` succeeded, then the injected `AfterCommit` raised. |
| DISK ACTION | Promotion did not occur; the failure cleanup discarded the staged/new bundle and cleared prepared state. |
| MEMORY ACTION | Memory stayed at the prior version; publish did not run. |
| READBACK ACTION | The earlier readback passed; the later fingerprint in `fail()` detected divergence and added `BOUNDARY_STATE_TAMPERED`. |
| FAILURE POINT | After an irreversible witness commit and before disk promotion. |
| OBSERVED POST-STATE | `ok=False`; `APPEND_CONTAINED`; active none; witness head committed with event count 1; memory old; no usable new bundle. |
| CORRECT RECOVERY | `RECONCILIATION_REQUIRED`, with immediate `QUARANTINE`. Rollback is invalid after witness commit. Roll forward only if an exact authenticated candidate remains; otherwise retain a quarantined witness decision and stop consumption. |

### Failure B: after promote/post-readback corruption

| Phase | Observed behavior |
|---|---|
| PRE-STATE | Memory version 0/events 0; active version none; witness head none; prepared none. |
| WRITE/STAGE ACTION | Candidate v1 was staged, prepared, durably committed, and the pre-witness readback passed. |
| WITNESS ACTION | Witness commit succeeded. |
| DISK ACTION | Promotion made v1 active; the adversarial store then changed `events.json` from `PUSH_SUCCESS` to `PUSH_TAMPERED`. |
| MEMORY ACTION | Memory was not published and remained version 0/events 0. |
| READBACK ACTION | Post-commit comparison found `COMMIT_POST_READBACK_MISMATCH` and `BOUNDARY_STATE_TAMPERED`. |
| FAILURE POINT | After promotion and after witness commit, during post-commit readback. |
| OBSERVED POST-STATE | Active version 1 and committed witness head were present while memory remained version 0. The shipped fixture called this consistent because it compared only active/head presence; the extended independent state check correctly classified persisted/memory/witness divergence. |
| CORRECT RECOVERY | `QUARANTINE` plus `RECONCILIATION_REQUIRED`. Do not roll back the witness. The active generation must be quarantined until its exact content is re-established or a new owner-authorized decision supersedes it. |

### Required v0.11 state machine

```text
S0 PRIOR_COMPLETE
  -> S1 STAGED
  -> S2 PREPARED
  -> S3 RESERVED
  -> S4 DURABLE_COMMITTED
  -> S5 WITNESS_COMMITTED
  -> S6 PROMOTED
  -> S7 POST_READBACK_VERIFIED
  -> S8 PUBLISHED

Failure before S5: ROLLBACK -> S0, with exact prior-state fingerprint.
Failure at or after S5: no rollback; ROLL_FORWARD if the exact authenticated
  new generation is available, otherwise QUARANTINED -> RECONCILIATION_REQUIRED.
No consumer may observe a mixed state.
```

The terminal state must be persisted, restart-readable, and independently
measurable. Memory is a cache of a verified terminal durable state, not a
co-equal commit authority.

## Task 5 — Integrity-guard correction contract

The current guard correctly rejects empty output and ordinary added/tampered/
missing files, but it still accepts duplicate entries and ignored scratch.
The exact v0.11 algorithm must be:

1. Resolve one explicit package root and one explicit ledger path. Reject
   multiple candidate ledgers, symlinks/aliases to the ledger, and paths that
   escape the root.
2. Parse every ledger line strictly as one SHA-256 digest plus one relative
   POSIX path. Reject blank/malformed lines, duplicate raw paths, and duplicate
   normalized paths before running a checker.
3. Normalize paths with a single documented routine: UTF-8/NFC normalization,
   `/` separators, no absolute path, no empty component, no `.` or `..`, no
   NUL, and a case-folded collision key for case-insensitive filesystems.
   Reject two raw paths that share one normalized/case-folded key.
4. Walk the actual filesystem recursively without consulting Git or
   `.gitignore`. Include hidden files, `__pycache__`, `.pyc`, runtime scratch,
   symlink entries, and empty unexpected directories in the inventory. Either
   reject symlinks or record and verify their link target/type explicitly; do
   not silently follow them.
5. Exclude exactly the ledger file itself from the package file set. The ledger
   must not contain a line for itself, and self-inclusion must be a hard error.
6. Compare the complete normalized actual path set with the complete ledger
   path set and require exact equality and one-to-one cardinality. This catches
   duplicate SHA entries, duplicate path aliases, normalized-path collisions,
   stale ledgers, and unexpected ignored files.
7. Require at least one verified entry and require `OK == ledger_entry_count`.
   `0/0`, an empty ledger, an unparsable checker result, or a checker-unavailable
   result is never green.
8. Recompute every digest from the actual bytes and compare the parsed result,
   not a human-readable substring. A stale ledger fails on either content or
   path-set difference.

Required regressions include: duplicate exact line; duplicate raw aliases;
case/Unicode normalization collision; ledger self-inclusion; empty/0-of-0;
stale content; missing file; unexpected `.pyc`, `__pycache__`, hidden file,
`owner_witness_state`, and `artifact_store_epoch_*` file. `.gitignore` must
never be an authorization to omit a package artifact.

## Task 6 — Mutation evidence recalculation

The Builder population was 35 executable mutations plus four claimed
equivalents. Independent re-application and the QA observations produce this
table:

| MUTATION_ID | ORIGINAL CODE | MUTATED CODE | PROTECTED SEMANTIC PROPERTY | QA OBSERVATION | EQUIVALENT | SCORED | RESULT |
|---|---|---|---|---|---:|---:|---|
| `EQ-SEAL-CONTENT-READ` | `if policy != OC.thaw(_SEALED.policy()):` | `if policy != OC.thaw(OC.CANONICAL_POLICY):` | The consumer must compare against owner-bound sealed policy content even when the module interface is substituted. | Re-applied mutation changed `pol_sealed_substitution` from append=True/empty findings to rejection. The protected behavior is therefore changed. | NO | YES | SURVIVED in the Builder mutation suite; the reclassified mutation's suite remained 75/75. |
| `EQ-SEAL-DIGEST-READ` | `expected_digest = _SEALED.policy_digest()` | `expected_digest = OC.CANONICAL_POLICY_DIGEST` | The digest comparison must remain bound to the sealed trust source under substitution. | Re-applied mutation changed the sealed-substitution outcome and therefore changes the protected property. | NO | YES | SURVIVED in the Builder mutation suite; the reclassified mutation's suite remained 75/75. |
| `EQ-SNAP-EXACT-TYPE` | `if type(handle) is not VerifiedSnapshotHandle:` | `if not isinstance(handle, VerifiedSnapshotHandle):` | Snapshot authority must be bound to the registered handle object, not merely a type. | Stolen-token, subclass, revived-handle, and copy probes still rejected; the identity binding preserved the property. | YES | NO | NOT_APPLICABLE; remains excluded. |
| `EQ-PARSER-INNER-HANDLER` | Inner `json.loads` handler returns a typed parse finding. | Inner handler raises so the outer `except Exception` handles it. | Malformed input must still return a typed non-accepting result with no escape. | The outer guard preserves the typed result across the documented hostile-input family. | YES | NO | NOT_APPLICABLE; remains excluded. |

The two `NO` classifications must be scored. The corrected mutation population is
therefore 37 scored mutations: 35 original executable mutations plus the two
reclassified non-equivalents. The two reclassified mutations survived the
Builder suite, so:

```text
NON_EQUIVALENT_MUTANTS = 2/4
RECALCULATED_MUTATION_SCORE = 35/37 killed = 94.59%
MUTATION_SCORE_ACCOUNTING_ERROR = 1 (the prior 35/35 excluded two non-equivalents)
MUTATION_EVIDENCE_FALSE_EQUIVALENCE = 2
```

This is a Builder-suite mutation score, not an authority result. The
independent QA baseline itself fails the sealed-substitution family, which is
why the package remains FAIL.

## Task 7 — Disposition-ledger integrity

The ledger has 37 unique section headings, but its first 30 rows have a
cross-wired disposition tail. In each of F01-F30, the `ROOT_CAUSE`,
`REMEDIATION_OR_REFUTATION`, and `REGRESSION_EVIDENCE` describe another
finding family rather than the claim in that row. The primary
`EVIDENCE_PATH / LINE_OR_MEASUREMENT` text generally follows its own heading,
but it is not bound to the disposition tail.

```text
DISPOSITION_LEDGER_ERRORS = 30 row records
WRONG_ROOT_CAUSE_MAPPINGS = 30/30 rows F01-F30
WRONG_REMEDIATION_MAPPINGS = 30/30 rows F01-F30
WRONG_REGRESSION_EVIDENCE_REFERENCES = 30/30 rows F01-F30
PRIMARY_DIRECT_EVIDENCE_PATHS_OBVIOUSLY_WRONG = 0/37
```

The cross-wire source-family map, read from the ledger's own text, is:

| Ledger row | Disposition tail actually describes |
|---|---|
| F01 | F07 handoff working-directory instructions |
| F02 | F08 shasum checker availability |
| F03 | F09 absolute Codex paths/source-copy evidence |
| F04 | F10 runtime-scratch ignore list |
| F05 | F11 inventory/file counts |
| F06 | F29 added-file immutability gap |
| F07 | F30 preserved-suite dependence on v0.9 |
| F08 | F12 canonical-ref consumption |
| F09 | F13 staged size/UTF-8 test coverage |
| F10 | F14 post-commit comparison |
| F11 | F15 weak witness test assertions |
| F12 | F16 epoch finding-code/determinism test |
| F13 | F17 skipped private snapshot probe |
| F14 | F18 dead snapshot assertion |
| F15 | F19 mutation-during-verification no-op |
| F16 | F01 directly constructible capability/attestation |
| F17 | F02 module policy rebinding |
| F18 | F03 lifecycle acceptance-field omission |
| F19 | F04 duplicate mutation body |
| F20 | F05 witness-generation binding claim |
| F21 | F06 dead authority parameter/type boundary |
| F22 | F20/F04 duplicate-mutation accounting family |
| F23 | F21 stolen snapshot-token family |
| F24 | F22 invalid-input totality |
| F25 | F23 unsupported contract absence assertions |
| F26 | F24 missing V04 band label |
| F27 | F25 unreproducible equivalent-mutant measurement |
| F28 | F05/F11 inventory/schema-count family |
| F29 | F01 direct capability family |
| F30 | F28 snapshot-schema scope claim |

### Wrong canonical blocker IDs

The blocker-remediation matrix and the ledger do not use the same IDs for the
eight blockers. The canonical blocker claims are correctly identified by the
matrix/QA handoff as:

```text
F17 = module-name rebinding / ACCEPTANCE_REACHABLE claim
F16 = caller-constructed capability/attestation
F23 = stolen-token/snapshot-handle authority
F24 = invalid input escaping AttributeError/TypeError
F08 = canonical-ref rule not consumed
F10 = missing post-commit persisted/readback comparison
F19/F22 = duplicate mutation accounting
F31 = empty/vacuous immutability false-green
```

The ledger rows carrying those claims are instead F02, F01, F21, F22, F12,
F14, F04/F20, and F31/F29 respectively. Thus seven of the eight blocker labels
are cross-document ID conflicts; F31 is the only blocker label that directly
matches its ledger heading.

### Unsupported classifications

The following ledger classifications are not supported by their own direct
claim/evidence: `F01, F02, F03, F05, F06, F08, F09, F11, F12, F16, F17,
F18, F21, F22, F23, F24, F29`. They label actual target, QA-harness, or
documentation defects as another class or as informational without a valid
refutation. This classification list is separate from the 30-row mapping-error
count; a row can have a correct class and still have an invalid remediation
mapping.

### Invalid duplicate, missing, and circular mappings

- The ledger explicitly declares duplicate pairs `F01/F29`, `F05/F28`, and
  `F19/F22`, but their headings describe different claims. These are three
  unsupported duplicate mappings, not valid `DUPLICATE_OF` relations.
- `F01-F30` have no valid claim-to-remediation-to-regression binding after the
  cross-wired tail is removed: `MISSING_VALID_MAPPING=30`.
- The inferred root-cause references form one circular component, including:

  ```text
  F01 -> F07 -> F30 -> F28 -> F05 -> F11 -> F15 -> F19 -> F04 -> F10
      -> F14 -> F18 -> F03 -> F09 -> F13 -> F17 -> F02 -> F08 -> F12
      -> F16 -> F01
  ```

  `CIRCULAR_REFERENCE_COMPONENTS=1`. A valid ledger must reject this cycle.
- `SURVIVING_FINDINGS_FINAL=0`, `UNRESOLVED_FINDINGS_FINAL=0`, and
  `BLOCKING_FINDINGS_FINAL=0` are manually stated totals. They are not derived
  from a valid row-level ledger and are contradicted by the seven QA-owned
  bypasses and the open F17 family.

### Required disposition-ledger schema

Each row must be a structured record with these fields:

```text
FINDING_ID: unique stable ID
ORIGINAL_CLAIM: immutable claim text and claim digest
DIRECT_EVIDENCE: one or more evidence IDs with path, line/measurement, and
  observed value
ROOT_CAUSE_ID: zero or one causal record ID; no free-text cross-row inference
PRIMARY_DOMAIN: controlled enum
SECONDARY_DOMAINS: controlled set
REMEDIATION_ID: one or more remediation records, each linked to this finding
REGRESSION_CASE_IDS: executable case IDs linked to the remediation
FINAL_CLASSIFICATION: controlled enum
STATUS: derived from regression evidence, not manually entered
DUPLICATE_OF: optional symmetric relation with matching claim digest
```

Referential-integrity constraints are: unique `FINDING_ID`; every evidence,
root-cause, remediation, and regression ID exists; no unmapped or duplicated
relation without an explicit `DUPLICATE_OF`; no causal cycle; claim and
evidence digests match; classification is supported by direct evidence; and a
resolved status requires every required regression case to pass. Final totals
must be computed from rows whose derived status is unresolved/surviving/
blocking. They may not be typed into a header as an independent claim.

## Task 8 — Transport attempt provenance

| Fact class | Truthful result |
|---|---|
| REMOTE_SUCCESS_FACT | Remote branch head was observed at `94b07a2a8a65a22378b71a1841a356b79fb68d7c`; the completed QA session observed one branch-creating GitHub write. |
| REMOTE_BRANCH_CREATION_FACT | One remote branch creation event was observed for `gdm/consumption-boundary-remediation-v10-1`. |
| LOCAL_PUSH_ATTEMPT_HISTORY | The complete local attempt log is not present in the transport artifact. |
| FAILED_LOCAL_ATTEMPTS | UNKNOWN. |
| SUCCESSFUL_LOCAL_ATTEMPTS | UNKNOWN as a local-attempt count; the remote successful external write count is independently 1. |
| REMOTE_EXTERNAL_WRITE_COUNT | 1 observed, scope `QA_TRANSPORT_ONLY`. |

The transport decision's `REMOTE_PUSH_LIMIT=1` and `NO_RETRY_STOP_ON_FAILURE`
are authorization constraints, not telemetry proving that no earlier local
attempt occurred. Therefore:

```text
TRANSPORT_LOCAL_ATTEMPT_EVIDENCE = UNKNOWN
```

Unknown must not be converted to zero. Transport evidence remains
`NOT_GDM_AUTHORITY`.

## Root-cause clusters

The measured failures and evidence defects group into six architecture-level
clusters. This count is intentionally not forced to equal seven cases.

1. `RC-01 IN_PROCESS_TRUST_ROOT_SUBSTITUTION`: sealed interface, factory,
   method, closure, and code replacement remain possible in one process.
2. `RC-02 CANONICAL_SCOPE_DECISION_REPLACEMENT`: canonical-ref derivation is
   still a caller-replaceable decision path.
3. `RC-03 NON_TOTAL_HOSTILE_OBJECT_HANDLING`: mapping coercion can escape as an
   exception even when surrounding boundary functions promise totality.
4. `RC-04 NON_ATOMIC_POST_DECISION_DURABILITY`: witness, disk, and memory have
   no irreversible-commit state machine or restart reconciliation boundary.
5. `RC-05 INCOMPLETE_FILESYSTEM_INTEGRITY_MEASUREMENT`: ledger uniqueness and
   actual path-set checks are incomplete and ignore runtime artifacts.
6. `RC-06 EVIDENCE_ACCOUNTING_AND_REFERENTIAL_INTEGRITY`: mutation equivalence,
   disposition mappings, and local transport attempts are not independently
   and structurally accounted for.

`ROOT_CAUSE_CLUSTERS: 6`

## Preserved state and stop boundary

```text
TARGET_V10_1_MUTATION = 0
FAILED_V10_MUTATION = 0
QA_PUSH = 0
EXTERNAL_WRITE_BY_QA = 0
MERGE_BY_QA = 0
LIVE_GDM_AUTHORITY_BINDING = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4 = FROZEN
KEY_CUSTODY_MODEL = NOT_RATIFIED
```

No remediation, merge, push, P4 opening, authority promotion, or key-custody
ratification was performed by this review.
