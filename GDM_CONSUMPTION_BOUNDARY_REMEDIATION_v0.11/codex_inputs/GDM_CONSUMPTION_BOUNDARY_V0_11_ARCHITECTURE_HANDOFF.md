# GDM Consumption Boundary v0.11 Architecture Handoff

MISSION: `CODEX-GDM-CONSUMPTION-BOUNDARY-V10_1-FAILURE-TAXONOMY-01`
ROLE: `INDEPENDENT ARCHITECTURE REVIEW`
SOURCE JUDGMENT: `V0.10.1 = FAIL`

## Decision

```text
ARCHITECTURE_DECISION: COMBINED_PROCESS_ISOLATION_TRANSACTION_AND_EVIDENCE_REDESIGN
V0_11_TARGET_MODE: EXTERNALIZED_TRUST_ROOT
IN_PROCESS_MODE: SHADOW_REFERENCE_ONLY
V0_11_ARCHITECTURE_DECISION_READY: YES
```

The selected route combines three required changes:

1. Move REAL GDM authority and key custody outside the application Python
   process.
2. Redesign transaction durability around an irreversible-commit state machine
   and restart reconciliation.
3. Redesign integrity, mutation, disposition, and transport evidence as
   independently verifiable ledgers with referential constraints.

`LOCAL_REMEDIATION` and `IN_PROCESS_AUTHORITY_BOUNDARY_REFACTOR` are
insufficient because QA-F01, QA-F02, and QA-F03 reach either acceptance or an
attacker-selected canonical ref through in-process replacement. A narrowed
threat model is valid only for a shadow/reference contract. Process isolation
alone is insufficient because QA-F05 through QA-F07 expose independent
transaction and evidence-accounting defects. `REBUILD_REQUIRED` is not selected
because the v0.10.1 code can remain useful as a non-authorizing reference and
test oracle after the trust root and persistence architecture are replaced.

## Authority boundary

### Complete in-process threat model

The measured threat model includes:

- module global replacement;
- factory/class replacement;
- interface/object replacement;
- function/method replacement;
- closure and bytecode replacement; and
- arbitrary code execution in the same Python process.

Under this model, a pure-Python process cannot prove
`ACCEPTANCE_REACHABLE=NO`. Any result computed by code the attacker can replace
is attacker-controlled. Closure cells, identity watches, deep freezes, and
HMAC checks improve detection and fail-closed behavior against data-level
tampering, but they do not create an execution boundary.

### Narrow in-process model

The existing pure-Python implementation may be retained as
`SHADOW_REFERENCE_ONLY` under an explicit assumption set:

- interpreter, standard library, imported modules, and bytecode are trusted;
- no `exec`, `eval`, `ctypes`, native injection, monkeypatching, or code
  replacement is in scope;
- caller inputs and serialized artifacts remain fully hostile;
- the process has no authority to ratify custody, open P4, or execute external
  actions; and
- every result is advisory/reference output and is compared with the external
  trust root.

The shadow contract may prove data-level properties such as canonicalization,
replay rejection, scope binding, parser bounds, and deterministic local
reconciliation. It may not claim to be a Trust Root.

### Production authority route

REAL GDM AUTHORITY must be owned by a separately protected decision service or
process. The minimum production shape is:

```text
untrusted application
        |
        | authenticated request: artifact, scope, epoch, transaction id
        v
external trust root / owner decision service
        |  KMS/HSM or equivalent owner-held custody
        |  signed decision + decision id + spend/epoch binding
        v
application-side verifier
        |
        v
transaction journal -> durable bundle -> witness -> post-commit readback
        |
        v
published cache/reference snapshot
```

The application may verify the trust-root response, but it cannot replace the
decision service, owner key, custody verdict, or spend record. Transport
repositories and package hashes remain delivery/integrity evidence, not GDM
authority.

## Required transaction redesign

### State model

The durable transaction must expose these states, with a unique transaction id,
generation, candidate digest, ledger/epoch, and terminal outcome:

```text
PRIOR_COMPLETE
  -> STAGED
  -> PREPARED
  -> RESERVED
  -> DURABLE_COMMITTED
  -> WITNESS_COMMITTED
  -> PROMOTED
  -> POST_READBACK_VERIFIED
  -> PUBLISHED

QUARANTINED is the only terminal failure state after WITNESS_COMMITTED.
```

Rules:

- Failure before `WITNESS_COMMITTED` rolls back staged/prepared/reserved state
  and proves the exact prior fingerprint.
- Once `WITNESS_COMMITTED` is durable, rollback is forbidden. The decision is
  irreversible. Recovery must either roll forward the exact authenticated
  candidate or write a durable `QUARANTINED` outcome and stop consumption.
- `PROMOTED` is not sufficient for publication. Active pointer, exact bundle
  digest, witness head, event count, epoch, and decision id must be re-read
  after promotion.
- Memory publication is a cache update after `POST_READBACK_VERIFIED`. On
  restart, memory is rebuilt from the verified durable terminal state.
- A mixed witness/disk/memory state is never consumable. It must produce
  `RECONCILIATION_REQUIRED` and a durable quarantine record.

### Required failure tests

V0.11 must inject failures at every transition, including:

- after witness commit and before promotion;
- after promotion and before/within post-commit readback;
- after readback but before memory publication;
- process termination and restart at each durable state; and
- corrupted or missing prepared candidates.

The two v0.10.1 partial-state observations are mandatory regressions:

1. After-witness commit: witness head committed, active bundle absent, memory
   old. Correct outcome is quarantine/reconciliation, not rollback cleanup.
2. After-promote corruption: active version and witness head new, memory old,
   bundle digest corrupted. The shipped fixture's weak active/head check must
   be replaced by a full persisted/memory/witness fingerprint check.

## Required integrity and evidence redesign

### Package integrity

The checker must independently inventory the complete package filesystem. Git
visibility and `.gitignore` are not scope controls. The ledger may exclude only
itself, and that exclusion must be explicit and structurally checked.

The v0.11 checker must:

- reject empty/0-of-0 or checker-unavailable results;
- parse strict SHA-256 lines and reject duplicate entries;
- reject duplicate raw paths and duplicate normalized/case-folded paths;
- reject Unicode, case, separator, `.`/`..`, symlink, and alias collisions;
- compare exact normalized actual and ledger path sets;
- include hidden files, `__pycache__`, `.pyc`, and runtime scratch in the
  actual inventory, then reject anything not explicitly ledgered;
- reject ledger self-inclusion and multiple ledger candidates;
- detect stale content and stale path sets; and
- compute a boolean verdict from structured measurements, never from a string
  such as `"0 FAILED"`.

Required fields are `PACKAGE_ROOT_ID`, `LEDGER_PATH`, `LEDGER_SHA256`,
`ACTUAL_FILE_COUNT`, `LEDGER_ENTRY_COUNT`, `VERIFIED_ENTRY_COUNT`,
`MISSING_PATHS`, `ADDED_PATHS`, `DUPLICATE_PATHS`, `NORMALIZED_COLLISIONS`,
`SELF_INCLUSION`, `UNEXPECTED_IGNORED_FILES`, and `VERDICT`.

### Mutation evidence

The mutation manifest must have stable IDs and exact `(file, find, replace)`
body digests. A claimed equivalent mutant requires a separate reapplication
record and an explicit protected semantic property. It must not be present in
both the executable and equivalent populations.

For the v0.10.1 evidence, the two sealed-read claims are non-equivalent and
must be scored as survivors in the existing Builder population:

```text
SCORED_MUTATIONS = 37
KILLED = 35
SURVIVED = 2
EQUIVALENT_AND_EXCLUDED = 2
MUTATION_SCORE = 35/37 = 94.59%
```

Any future mutation report must include baseline case count, execution count,
unique ID count, unique body count, scored count, excluded-equivalent count,
killed count, survived count, and the exact reason for every exclusion.

### Disposition ledger

The 37-finding ledger must be rebuilt as structured records. `FINDING_ID`,
claim digest, direct evidence IDs, root-cause IDs, remediation IDs, regression
case IDs, classification, and status must be separate fields. Free-text fields
may explain a record but cannot establish its referential relationship.

The v0.10.1 ledger currently has 30 row-level cross-wired disposition records
(F01-F30), three unsupported duplicate-pair declarations, one circular root-
cause component, and unsupported manually entered zero totals. V0.11 must
reject all of these with `DISPOSITION_LEDGER_REFERENTIAL_ERROR=0`.

`SURVIVING_FINDINGS_FINAL`, `UNRESOLVED_FINDINGS_FINAL`, and
`BLOCKING_FINDINGS_FINAL` must be computed from validated rows. A manually
entered zero is not a closure measurement.

### Transport evidence

The transport ledger must keep separate records for:

```text
REMOTE_SUCCESS_FACT
REMOTE_BRANCH_CREATION_FACT
LOCAL_PUSH_ATTEMPT
LOCAL_PUSH_FAILURE
LOCAL_PUSH_SUCCESS
EXTERNAL_WRITE_SCOPE
```

The observed remote branch proves one successful external write. It does not
prove zero earlier local failed attempts. If the local attempt log is absent,
the required value is `UNKNOWN`, not zero. Transport evidence is never a GDM
authority decision.

## V0.11 acceptance contract

The route is not accepted until all of the following are measured against a
fresh isolated build and the externalized trust-root test environment.

### Authority and scope

```text
UNRATIFIED_ACCEPTANCE_BYPASS = 0
MODULE_REBINDING_ACCEPTANCE_BYPASS = 0
CALLER_CONTEXT_ACCEPTANCE_BYPASS = 0
SEALED_BOUNDARY_BYPASS = 0
CANONICAL_REF_BYPASS = 0
ACCEPTANCE_REACHABLE = NO for the application attacker model
```

The tests must include module, factory, interface, function, closure, bytecode,
and same-process code-replacement attempts. A pure-Python-only result cannot
close this contract; the external trust-root boundary must be exercised.

### Totality and transaction

```text
UNHANDLED_INPUT_CRASH = 0
UNHANDLED_INPUT_HANG = 0
FAILED_OPERATION_PARTIAL_STATE = 0
PERSISTED_MEMORY_WITNESS_DIVERGENCE = 0
VALID_STATE_MISSED = 0
```

Every invalid input must return a typed non-allowing result, and every fault
transition must end in an exact prior complete state, exact new complete state,
or explicit quarantine/reconciliation state.

### Integrity and accounting

```text
FALSE_GREEN_INTEGRITY_GUARD = 0
DUPLICATE_SHA_ENTRY_ACCEPTED = 0
IGNORED_RUNTIME_ARTIFACT_ACCEPTED = 0
DISPOSITION_LEDGER_REFERENTIAL_ERROR = 0
MUTATION_EVIDENCE_FALSE_EQUIVALENCE = 0
MUTATION_SCORE_ACCOUNTING_ERROR = 0
```

The acceptance report must include the exact filesystem path set and strict
ledger parse result. It must not rely on Git-visible paths or human-readable
checker substrings.

### Transport accounting

```text
TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT = MEASURED VALUE or UNKNOWN
```

`UNKNOWN` is acceptable when the complete local attempt ledger is unavailable,
provided it is explicitly labeled unknown and is not used as evidence of zero.
The remote successful write and its scope must still be independently bound.

### Authority and CEO gates

V0.11 must not change these values without a separate Human CEO decision:

```text
LIVE_GDM_AUTHORITY_BINDING = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4 = FROZEN
KEY_CUSTODY_MODEL = NOT_RATIFIED
```

The following remain explicit CEO decisions: trust-root service/key naming,
production witness provider, owner transaction authority, epoch lifecycle and
decision-spend record, and the acceptance of any residual shadow/reference
model. No package PASS, transport success, or mutation score authorizes those
decisions.

## Preservation and handoff boundary

```text
TARGET_V10_1_MUTATION = 0
FAILED_V10_MUTATION = 0
QA_PUSH = 0
EXTERNAL_WRITE_BY_QA = 0
MERGE_BY_QA = 0
TRANSPORT_EVIDENCE != GDM_AUTHORITY
```

This is an architecture handoff, not a remediation authorization. Stop for
Human CEO. Do not merge, push, open P4, ratify key custody, promote authority,
or bind live GDM authority.

FINAL_STATE:

```text
GDM_CONSUMPTION_BOUNDARY_V0_10_1_FAILURE_TAXONOMY_COMPLETE
V0_11_ARCHITECTURE_DECISION_READY
```
