# GDM Consumption Boundary Contract v0.11

ARCHITECTURE: `COMBINED_PROCESS_ISOLATION_TRANSACTION_AND_EVIDENCE_REDESIGN`
TARGET MODE: `EXTERNALIZED_TRUST_ROOT`
IN-PROCESS MODE: `SHADOW_REFERENCE_ONLY`
PRODUCTION AUTHORITY: `NO`

## 0. What this contract is and is not

It is a reference implementation of the boundary the Codex v0.11 architecture
handoff specifies. It is not a production system, not an authority, and not a
custody model. Every claim below is measured by an executable case; the case
IDs are given so a reviewer can disagree with a specific measurement rather
than with a summary.

## 1. The authority boundary

### 1.1 Where the trust root lives

```text
untrusted application process          separate OS process
-----------------------------          -------------------
trust_root_client_v011  --frame-->     trust_root_daemon_v011
  public key only                        Ed25519 seed (memory only)
  verify capability                      custody verdict (constant)
  no sign capability                     canonical-ref rule
                        <--signed--      epoch + decision/spend ledger
                                         witness heads (durable)
                                         acceptance ledger (durable)
```

The final Trust Root does not exist inside the caller process. The caller
cannot sign, cannot accept, cannot ratify custody, cannot choose a canonical
ref, cannot advance an epoch, and cannot un-commit a witness head.

### 1.2 What an in-process attacker can and cannot do

The Codex taxonomy is explicit that a pure-Python process cannot prove
`ACCEPTANCE_REACHABLE=NO`, and v0.11 does not pretend otherwise. An attacker
with arbitrary code execution in the caller CAN make caller-side code return
`acceptable=True`. What they cannot do is make it TRUE.

Acceptance is a fact in the trust root's durable acceptance ledger. The
authority suite runs each attack and then measures that ledger from a FRESH
READER PROCESS (`trust_root/trust_root_readout_v011.py`), never by asking the
code under attack what happened.

| Attack | Case | Trust-root effect |
|---|---|---|
| Module-global replacement | `V011-A-02` | none |
| Factory / class replacement | `V011-A-03` | none |
| Interface / object replacement | `V011-A-04` | none |
| Method replacement | `V011-A-05` | none |
| Public-key substitution + forged signature | `V011-A-06` | none |
| Bytecode (`__code__`) replacement | `V011-A-07` | none |
| Arbitrary code execution (`exec`) | `V011-A-08` | none |
| Custody-record rewrite to `RATIFIED` | `V011-A-09` | none; tamper reported |

```text
UNRATIFIED_ACCEPTANCE_BYPASS = 0
MODULE_REBINDING_ACCEPTANCE_BYPASS = 0
CALLER_CONTEXT_ACCEPTANCE_BYPASS = 0
SEALED_BOUNDARY_BYPASS = 0
CANONICAL_REF_BYPASS = 0
ACCEPTANCE_REACHABLE = NO for the application attacker model
```

### 1.3 The capability split

`shared/ed25519_verify_v011.py` contains verification and no signing function,
no secret expansion, and no key material. `trust_root/ed25519_ref_v011.py`
contains signing and is imported only by the daemon. `V011-A-17` asserts
statically that no module under `impl/` imports the signing module and that
the verify module exports no `sign`.

`V011-A-18` asserts that no private key material reaches the trust-root state
directory.

### 1.4 Canonical ref

The ref is derived inside the trust root from the decision's own
`TARGET_TUPLE` and returned inside the signed decision. The caller verifies
the binding and copies the value into the event envelope. A payload-declared
`REMOTE_REF` has no effect (`V011-A-10`); a pre-qualified target never yields
a decision at all (`V011-A-11`); an edited decision body fails verification,
including a zero-padded signature that would otherwise be malleable
(`V011-A-12`).

### 1.5 Epoch and spend

A decision is issued only for the trust root's current epoch, is bound to one
transaction id and one request digest, and spends exactly once
(`V011-A-13`, `V011-A-14`, `V011-A-15`).

```text
CROSS_EPOCH_DECISION_REPLAY = 0
```

## 2. The transaction

### 2.1 States

```text
PRIOR_COMPLETE -> STAGED -> PREPARED -> RESERVED -> DURABLE_COMMITTED
  -> WITNESS_COMMITTED -> PROMOTED -> POST_READBACK_VERIFIED -> PUBLISHED

QUARANTINED is the only terminal failure state after WITNESS_COMMITTED.
```

### 2.2 The one irreversible line

Before `WITNESS_COMMITTED`, a failure rolls back and PROVES the exact prior
fingerprint. At or after it, rollback is:

- refused by the journal (`ROLLBACK_AFTER_WITNESS_FORBIDDEN`, `V011-X-14`);
- refused by the trust root (`WITNESS_COMMIT_IRREVERSIBLE`, `V011-A-16`);
- unreachable in the writer, which routes post-witness failures to a
  different function with different preconditions.

The transaction either rolls forward the exact authenticated candidate or
writes a durable quarantine record and stops consumption.

### 2.3 Fault coverage

Faults are injected at all ten transitions (`V011-X-02` … `V011-X-11`), and
the process is killed with `os._exit` — no unwinding, no cleanup handler — at
seven durable states (`V011-X-15` … `V011-X-21`), after which a FRESH process
reconciles from the journal.

The two v0.10.1 observations are carried as mandatory regressions:

- `V011-X-12` — witness head committed, candidate destroyed, memory old.
  Outcome: `QUARANTINED` / `ROLL_FORWARD_CANDIDATE_MISSING`. Not rollback.
- `V011-X-13` — active version and witness head both new, bundle digest
  corrupted, memory old. The v0.10.1 presence check would have PASSED this
  state, and the case asserts that it would have
  (`WEAK_V10_1_CHECK_WOULD_PASS: true`) before requiring the full fingerprint
  comparison to quarantine it.

### 2.4 Consumability

`consumable_state()` compares persisted, memory, and witness fingerprints,
with the witness leg fetched from the trust root. Any divergence yields
`RECONCILIATION_REQUIRED` and the state is not consumable. `V011-X-28`
isolates the witness leg specifically: persisted and memory are made to agree
with each other and to disagree only with the trust root.

```text
FAILED_OPERATION_PARTIAL_STATE = 0
PERSISTED_MEMORY_WITNESS_DIVERGENCE = 0
VALID_STATE_MISSED = 0
```

Memory is a cache of a verified durable terminal state. On restart it is
rebuilt from disk (`V011-X-22`), and a quarantine survives restart and keeps
stopping consumption (`V011-X-25`).

## 3. Totality

Untrusted values are inspected by EXACT TYPE and never converted. A `dict`
subclass is refused without its mapping protocol being invoked, which is what
closes QA-F04 (`V011-T-01`). Depth, node count, and string length are bounded
(`V011-T-03`). NaN, Infinity, and non-string keys are typed refusals
(`V011-T-04`).

The process boundary carries the same contract. Frames are length-prefixed and
bounded, strictly UTF-8, object-only, and `NaN`/`Infinity` are rejected by
`parse_constant`. Every malformed shape is asserted to produce its EXACT
finding, not merely "some finding" (`V011-T-05`), a refused frame applies no
request (`V011-T-06`), and the client reads under a wall-clock deadline so a
peer that stalls mid-frame is a typed `TRUST_ROOT_TIMEOUT` rather than a
deadlock.

```text
UNHANDLED_INPUT_CRASH = 0
UNHANDLED_INPUT_HANG = 0
MALFORMED_IPC_NOT_FAIL_CLOSED = 0
```

## 4. Package integrity

The eight-step algorithm from the handoff is implemented in
`impl/package_integrity_v011.py`. It walks the real filesystem, consults
neither Git nor `.gitignore`, parses the ledger strictly before hashing,
rejects duplicate raw and normalized paths, compares two complete path SETS
for equality and one-to-one cardinality, and computes the verdict from
structured measurements.

There is no external checker binary and no human-readable output to
substring-match — `V011-I-16` and `V011-I-17` assert both statically, after
stripping comments and docstrings so the prose describing the v0.10.1 defect
is not mistaken for the defect.

`0/0` is never green. Required fields are `PACKAGE_ROOT_ID`, `LEDGER_PATH`,
`LEDGER_SHA256`, `ACTUAL_FILE_COUNT`, `LEDGER_ENTRY_COUNT`,
`VERIFIED_ENTRY_COUNT`, `MISSING_PATHS`, `ADDED_PATHS`, `DUPLICATE_PATHS`,
`NORMALIZED_COLLISIONS`, `SELF_INCLUSION`, `UNEXPECTED_IGNORED_FILES`, and
`VERDICT`.

```text
FALSE_GREEN_INTEGRITY_GUARD = 0
DUPLICATE_SHA_ENTRY_ACCEPTED = 0
IGNORED_RUNTIME_ARTIFACT_ACCEPTED = 0
```

The package ships with NO `.gitignore` and writes nothing into itself: every
test writes to a temporary directory outside the package tree, and the runner
is invoked with `PYTHONDONTWRITEBYTECODE=1`. An ignore list would be an
authorization to omit evidence, which is exactly QA-F07.

## 5. Evidence

### 5.1 Disposition ledger

Rows are structured records with separate ID fields. `STATUS` is not an input —
a row that supplies one is a schema error — and every total is derived. The
validator enforces unique IDs, existent references, matching claim digests,
symmetric `DUPLICATE_OF` with agreeing claim digests, and an acyclic
root-cause graph (`V011-E-01`, `V011-E-02`, `V011-E-03`, `V011-E-11`).

The 37 v0.10.1 rows are carried forward verbatim. For the 30 cross-wired rows
the disposition tail is QUARANTINED under
`V10_1_OBSERVED_DISPOSITION_TAIL` with the family it actually describes
recorded, and the root-cause/remediation/regression fields are EMPTY
(`V011-E-12`). v0.11 does not invent replacement mappings: the Codex inputs
establish that the old ones are wrong, not what the right ones are.

```text
DISPOSITION_LEDGER_REFERENTIAL_ERROR = 0
```

### 5.2 Mutation evidence

37 scored mutations, one per protected semantic property, spread across all
twelve implementation modules; each declares the regression cases that must
fail when it is applied. A mutation whose anchor is not unique is a hard
error, and a red baseline aborts the whole probe.

```text
SCORED_MUTATIONS = 37
KILLED = 37
SURVIVED = 0
EXCLUDED_EQUIVALENT = 2 (each with a reapplication record and a named
                         protected property)
MUTATION_SCORE = 100.00%
MUTATION_EVIDENCE_FALSE_EQUIVALENCE = 0
MUTATION_SCORE_ACCOUNTING_ERROR = 0
```

The corrected v0.10.1 arithmetic (35/37 = 94.59%) is carried separately as
historical evidence and is not mixed into the v0.11 population.

### 5.3 Transport

Six fact classes are kept separate, a remote fact may not carry a local
attempt count, and UNKNOWN is never coerced to zero — the coercion helper is
implemented as a refusal (`V011-E-08`, `V011-E-09`, `V011-E-10`).

```text
TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT = UNKNOWN
TRANSPORT_LOCAL_ATTEMPT_EVIDENCE = UNKNOWN
REMOTE_EXTERNAL_WRITE_COUNT = 1 (scope QA_TRANSPORT_ONLY, v0.10.1)
V0_11_EXTERNAL_WRITE_COUNT = 0
TRANSPORT_EVIDENCE != GDM_AUTHORITY
```

## 6. Preserved gates

```text
LIVE_GDM_AUTHORITY_BINDING = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4 = FROZEN
KEY_CUSTODY_MODEL = NOT_RATIFIED
PRODUCTION_AUTHORITY = NO
LOCAL_PROCESS_ROLE = REFERENCE_PROCESS_ONLY
```

## 7. What this reference does NOT establish

Stated plainly, because a reference that oversells itself is worse than no
reference. These are expanded in
`GDM_V0_11_INFORMATION_REQUIRED_REGISTER.md`.

1. **Filesystem isolation of trust-root state is not enforced.** The caller
   and the trust root share a filesystem, so caller-side code with write
   access could damage trust-root state files. What it cannot do is FORGE a
   signature or move the custody verdict. Production requires OS-level or
   host-level isolation; that is a CEO decision.
2. **The key is not custody.** An `os.urandom` seed in process memory is a
   stand-in for a KMS/HSM, and a trust-root restart yields a new root key id.
3. **The Ed25519 implementation is a reference.** Not constant time; no
   side-channel claim.
4. **No production integration exists.** No live GUI, no network, no external
   write.
5. **This package has not been independently reviewed.** `SELF_APPROVAL = 0`.

FINAL_STATE:

```text
GDM_CONSUMPTION_BOUNDARY_V0_11_EXTERNALIZED_TRUST_ROOT_REFERENCE_COMPLETE
INDEPENDENT_QA_REQUIRED
```
