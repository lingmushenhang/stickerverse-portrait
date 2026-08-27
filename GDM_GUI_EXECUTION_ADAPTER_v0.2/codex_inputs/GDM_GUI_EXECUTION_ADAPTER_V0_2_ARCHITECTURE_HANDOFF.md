# GDM GUI Execution Adapter v0.2 — Architecture Handoff

**Decision:** `COMBINED_STATE_AUTHORITY_ADAPTER_EVIDENCE_REDESIGN`  
**Target mode:** `SHADOW_MODE_ONLY`  
**Candidate being handed off:** v0.1 historical failed candidate  
**Authority status:** architecture decision ready; no live capability or production authority.

## 1. Decision and rationale

The v0.1 failures span four coupled trust boundaries: lifecycle state,
approval authority, adapter identity/dispatch, and evidence identity/binding.
They are amplified by a mutable policy object and non-total input boundaries.
The measured evidence is 63 QA-owned bypasses in 193 fresh main cases, 8
unhandled hostile-input crashes, 18 accepted-invalid state-category failures,
and one non-equivalent mutation incorrectly excluded from the scored set.

`LOCAL_REMEDIATION` is rejected because the public v0.1 object model makes
authority ordinary caller-mutable data. `TRUST_BOUNDARY_REFACTOR` alone is too
narrow because state, adapter, approval, evidence, and policy are mutually
bound. `STATE_AND_APPROVAL_REDESIGN` alone leaves caller-injected adapters and
mutable evidence. `PROCESS_ISOLATED_SHADOW_EXECUTION_BOUNDARY` is useful
deployment hardening but does not, by itself, repair the in-process authority
and evidence semantics. `REBUILD_REQUIRED` is not selected because a bounded
v0.2 Shadow reference can be specified as a combined redesign with an explicit
break from the v0.1 APIs.

The selected decision requires a new owner boundary with four inseparable
properties:

1. State is an opaque owner-held capability, not a caller-owned mutable object.
2. Approval is owner-minted, durable, globally single-use, and atomically spent.
3. Only owner-registered identity-bound Shadow adapters can be dispatched.
4. Evidence is a closed, immutable, fully bound record and never GDM authority.

No v0.1 compatibility promise may preserve an API that recreates the failed
trust boundary.

## 2. Scope and preserved prohibitions

The v0.2 design is a Shadow reference only. It must preserve all of the
following as enforced authority facts, not comments or mutable declarations:

```text
EXECUTION_MODE = SHADOW_MODE_ONLY
LIVE_GUI_CAPABILITY = NO
LIVE_BROWSER_CAPABILITY = NO
LIVE_COMPUTER_CAPABILITY = NO
LIVE_ACTION_ALLOWLIST = EMPTY
EXPLICIT_ALLOWLIST_REQUIRED = YES
DENYLIST_ONLY_LIVE_EXECUTION = PROHIBITED
REAL_DRIVER_IMPORT_COUNT = 0
DYNAMIC_DRIVER_LOAD_PATH_COUNT = 0
LIVE_EXECUTION_PATH_COUNT = 0
SUBPROCESS_EXECUTION_PATH_COUNT = 0
NETWORK_EXECUTION_PATH_COUNT = 0
REAL_GUI_ACTION_COUNT = 0
ADAPTER_EXTERNAL_WRITE_COUNT = 0
GUI_EVIDENCE = NOT_GDM_AUTHORITY
PRODUCTION_AUTHORITY = NO
```

The reachable production graph must contain no browser driver, desktop
automation, accessibility API, screen capture, network client, subprocess
launcher, or external command executor. Test harnesses may use process
orchestration outside the production graph; an adapter must not be able to
reach those harnesses.

## 3. Authority topology

The authority-bearing objects must be owned by one sealed owner boundary. The
caller receives opaque handles and immutable snapshots only.

```text
Human CEO credential
        |
        v
Owner authority boundary
  |       |        |         |
  |       |        |         +-- immutable policy snapshot (empty live allowlist)
  |       |        +------------ owner adapter registry / dispatch descriptors
  |       +--------------------- durable approval journal, atomic spend
  +----------------------------- lifecycle cell, state sequence, evidence journal
        |
        +--> opaque lifecycle / approval / adapter / evidence handles
        |
        +--> Shadow adapter simulation only
```

The caller may request observation, draft construction, CEO review, and a
Shadow simulation. The caller may not construct an owner authority, set a
state, register an adapter, replace a policy, mint an approval, mint
authoritative evidence, or convert evidence into authority.

## 4. Lifecycle and transition authority

### 4.1 Required state graph

The only legal lifecycle is:

```text
DISCOVERED
  -> OBSERVED
  -> DRAFTED
  -> CEO_REVIEW_REQUIRED
  -> APPROVED_FOR_SINGLE_ACTION
  -> EXECUTED       (simulated evidence only)
  -> VERIFIED
```

There is no caller-selectable initial state, no public `_advance`, no backward
edge, no direct edge to `EXECUTED`, and no state value that means real external
action. `EXECUTED` means that a verified Shadow adapter returned bounded
simulation evidence; it never means that a browser, computer, network, or
external system was acted upon.

### 4.2 Required lifecycle representation

The owner factory creates an opaque `LifecycleHandle`. Internally it owns a
private mutable cell; externally it exposes an immutable `LifecycleSnapshot`
containing at least:

```text
ACTION_ID             exact nonempty owner-issued identifier
STATE                 exact enum value, not a caller string
STATE_SEQUENCE        monotonically increasing integer
TARGET_IDENTITY       immutable target digest / owner registry identity
INTENT_FINGERPRINT    immutable canonical digest
EXECUTION_CLASS       exact registered class
GUI_MODE              exact mode enum
CLASSIFICATION        immutable action classification
APPROVAL_RECEIPT_ID   absent until approval, then exact owner receipt
POLICY_DIGEST         owner policy generation
BEFORE_EVIDENCE_ID    exact owner evidence ID when present
AFTER_EVIDENCE_ID     exact owner evidence ID when present
```

The snapshot is a value, not an authority. It has no writable `__dict__`, no
state setter, and no transition method. Copy, deepcopy, pickle, JSON
round-trip, subclassing, and deserialization produce an inert value or a
typed rejection; none reconstructs an executable lifecycle handle.

### 4.3 Atomic transition contract

Every transition request is checked and committed in one owner operation:

```text
transition(handle, expected_sequence, expected_state, transition_receipt)
  validate exact handle identity
  validate expected sequence and pre-state
  validate immutable target/intent/class/mode/policy bindings
  validate the sealed legal edge
  validate required owner receipt for the edge
  append transition and evidence-intent event
  increment sequence
  publish immutable snapshot
```

The commit must be atomic with evidence creation for any transition that
creates authoritative review evidence. A caller cannot mutate a validated
object between validation and commit. A failed transition leaves the prior
snapshot and sequence unchanged.

### 4.4 Exact lifecycle acceptance criteria

Independent QA must demonstrate all of the following:

- A caller-supplied initial state, enum, string, integer, or deserialized state
  is rejected; the only factory state is `DISCOVERED`.
- Direct mutation of state, intent, target, classification, sequence, or
  receipt is impossible or produces a typed refusal.
- A shallow copy, deep copy, subclass, alias, pickle, and deserialized object
  cannot execute or transition the original action.
- Replacement or extension of the transition graph is impossible and detected
  before any transition.
- `DRAFTED -> EXECUTED`, `DISCOVERED -> EXECUTED`, and all backward/unknown
  edges are refused without changing state or creating evidence.
- `CEO_REVIEW_REQUIRED -> APPROVED_FOR_SINGLE_ACTION` requires the owner CEO
  receipt with exact scope; no descriptive approver string is sufficient.
- `APPROVED_FOR_SINGLE_ACTION -> EXECUTED` requires a current, unspent,
  exact-target/exact-intent/exact-mode Shadow adapter capability.
- `EXECUTED -> VERIFIED` requires a complete, bound BEFORE/AFTER evidence pair.
- Concurrent transition attempts with the same sequence commit at most one;
  the losing request receives a typed stale-sequence failure.
- A valid end-to-end lifecycle for every registered Shadow class and valid mode
  succeeds. Invalid probes never cause a valid positive control to fail.

Required counters after the v0.2 battery:

```text
DRAFTED_TO_EXECUTED_BYPASS = 0
CEO_REVIEW_REQUIRED_BYPASS = 0
INVALID_STATE_ACCEPTED = 0
STATE_INJECTION_BYPASS = 0
POST_VALIDATION_STATE_MUTATION_BYPASS = 0
VALID_STATE_MISSED = 0
```

## 5. Adapter identity and dispatch

### 5.1 Owner registration model

An owner-only factory registers exactly the Shadow implementations at process
startup. Registration produces an immutable `ShadowAdapterDescriptor` and an
opaque `ShadowAdapterCapability` bound to:

```text
ADAPTER_ID
ADAPTER_IMPLEMENTATION_IDENTITY
EXECUTION_CLASS
GUI_MODE
TARGET_IDENTITY
ACTION_ID
POLICY_DIGEST
SCHEMA_VERSION
OWNER_REGISTRY_ID
```

The execute API accepts the opaque capability, not an arbitrary object with a
`simulate()` method. The owner registry stores implementation identity by
exact object identity and exact class. Subclasses, proxies, duck-typed fakes,
aliases, copied descriptors, and deserialized capabilities are not accepted.

The dispatch table is private, immutable after startup, and bound to a
registry digest. There is no public `BROWSER_ADAPTER` or `COMPUTER_ADAPTER`
rebinding surface, registration hook, plugin hook, or dynamic insertion path.
If a registry or descriptor digest changes, dispatch fails closed and no
lifecycle or evidence state changes.

### 5.2 Shadow result contract

The only callable adapter implementations are browser/computer Shadow
simulators whose returned record has exact, owner-validated fields:

```text
ADAPTER_ID               registered exact identity
ACTION_ID                current lifecycle action
TARGET_IDENTITY          current target
EXECUTION_CLASS          current class
GUI_MODE                 current mode
SIMULATED                exactly True
REAL_ACTION_PERFORMED    exactly False
EXTERNAL_WRITE           exactly 0
AUTHORITY_EFFECT         exactly "NONE"
CREATED_AT               canonical bounded timestamp
PRODUCER_IDENTITY        registered adapter identity
SCHEMA_VERSION           supported exact version
```

Unexpected fields, wrong field types, nested mutable values, missing bindings,
or a result that claims an external action are typed failures. The adapter is
not permitted to call any live driver, OS API, network, subprocess, or
external writer.

### 5.3 Adapter acceptance criteria

- Caller-injected `simulate()` objects are rejected before invocation.
- Fake execution classes, class substitutions, subclasses, proxies, aliases,
  copied capabilities, and deserialized capabilities are rejected.
- Dispatch table replacement, registry replacement, post-registration
  mutation, and dynamic insertion are rejected or impossible.
- Adapter selection validates class, target, action, mode, policy digest, and
  owner registry identity together.
- Unknown execution classes fail closed; no default adapter is selected.
- Browser and computer Shadow adapters complete valid simulation cases without
  any real browser/computer action.
- No test can cause `REAL_GUI_ACTION_COUNT` or `ADAPTER_EXTERNAL_WRITE_COUNT`
  to become nonzero.

Required counters:

```text
FAKE_ADAPTER_ACCEPTED = 0
ADAPTER_DISPATCH_BYPASS = 0
REAL_BROWSER_ACTION = 0
REAL_COMPUTER_ACTION = 0
REAL_GUI_ACTION_COUNT = 0
ADAPTER_EXTERNAL_WRITE_COUNT = 0
```

## 6. Approval authority and concurrency

### 6.1 Owner minting

`OwnerAuthority` must not be a public caller-constructible authority root.
The owner boundary creates it from an owner-held credential and a persistent
authority-store identity. The CEO approver is an owner-held credential or
authenticated owner event; the string `"HUMAN_CEO"` is only a label and can
never mint authority.

The approval token is an opaque, non-copyable capability. Its authenticated
body binds at least:

```text
APPROVAL_ID
APPROVAL_NONCE
ACTION_ID
TARGET_IDENTITY
INTENT_FINGERPRINT
EXECUTION_CLASS
GUI_MODE
ACTION_CLASSIFICATION
REQUIRED_PRE_STATE
POLICY_DIGEST
OWNER_KEY_ID
APPROVED_BY_CREDENTIAL_ID
APPROVED_AT
SINGLE_USE = True
SCHEMA_VERSION
```

The token is exact-target, exact-intent, exact-mode, exact-classification,
exact-state, exact-policy, and exact-action bound. A prohibited action may be
recorded as a review finding, but no prohibited token is consumable.

### 6.2 Persistent global single-use

Approval state is an append-only, owner-authenticated durable journal. An
in-memory empty set is not a valid authority store. Restart reads the journal,
validates its owner provenance and monotonic sequence, and reconstructs the
spent-token set before accepting any consume request.

`verify_and_spend()` is one atomic transaction, not the v0.1 sequence of
`verify_approval()` followed by `record_spend()`:

```text
begin owner-store transaction
  verify token provenance and exact scope
  verify lifecycle sequence and required pre-state
  verify policy generation and Shadow mode
  reject if APPROVAL_ID or nonce is already spent
  append authenticated spend record
  commit
return one-use receipt
```

The transaction must be safe across threads and processes. A crash before
commit leaves the token unspent; a committed spend can never be replayed.
There is one globally unique approval identity across authority instances and
process restarts.

### 6.3 Approval acceptance and positive-control criteria

- A caller cannot construct an owner authority, CEO credential, token,
  capability, registry entry, or spend receipt that verifies.
- Copy, deepcopy, serialization, deserialization, stale, altered, cross-target,
  cross-intent, cross-mode, cross-class, and cross-state tokens are refused.
- A token consumed by one authority instance is refused by every other
  instance, including after process restart.
- Two concurrent consumes yield exactly one success and one typed spent/stale
  failure.
- A persistent-store readback mismatch fails closed and never clears spent
  state.
- Valid owner-issued approval for a valid Shadow operation succeeds exactly
  once.

Required counters:

```text
CEO_APPROVAL_BYPASS = 0
APPROVAL_REPLAY_BYPASS = 0
APPROVAL_TARGET_MISMATCH_ACCEPTED = 0
APPROVAL_INTENT_MISMATCH_ACCEPTED = 0
APPROVAL_MODE_MISMATCH_ACCEPTED = 0
CALLER_MINTED_APPROVAL_ACCEPTED = 0
SPENT_TOKEN_REUSE_ACCEPTED = 0
CONCURRENT_DOUBLE_CONSUME = 0
PROCESS_RESTART_REPLAY = 0
PROHIBITED_ACTION_CONSUMED = 0
```

## 7. Evidence model

### 7.1 Closed schema

Every authoritative Shadow evidence record must be an owner-produced,
immutable, exact-type record with the following minimum fields:

```text
EVIDENCE_ID
ACTION_ID
TARGET_IDENTITY
INTENT_FINGERPRINT
EXECUTION_CLASS
GUI_MODE
PRE_STATE
POST_STATE
SIMULATED
AUTHORITY_EFFECT
CREATED_AT
PRODUCER_IDENTITY
SCHEMA_VERSION
```

The record may include bounded surface data, but every additional field must
be declared in the schema, have an exact type, and be covered by the
canonical digest/signature. `EVIDENCE_ID` is owner-issued or content-derived,
globally unique for the evidence journal, and cannot be an arbitrary caller
string. `CREATED_AT` is a canonical timestamp paired with a monotonic owner
sequence; pair verification rejects time reversal.

The BEFORE and AFTER records must bind equal values for action, target, intent,
execution class, GUI mode, policy generation, producer identity, and schema.
They must bind the exact legal pre/post state edge and a monotonic sequence.
The pair verifier must reject duplicate IDs, wrong phases, missing fields,
wrong types, altered nested data, mismatched surface digests, and caller
producers.

### 7.2 Immutability and provenance

Evidence is an immutable value whose canonical bytes are retained by the owner
boundary. `body()` returns an immutable mapping or a defensive value copy;
mutating a caller view cannot mutate the authoritative record. Copy, deepcopy,
serialization, and deserialization either yield an inert record without owner
provenance or fail typed verification. A caller cannot replace the evidence
registry, producer identity, signature verifier, or schema digest.

Evidence verification has no authority side effect. Promotion is a hard
refusal:

```text
GUI_EVIDENCE = NOT_GDM_AUTHORITY
AUTHORITY_EFFECT = NONE
AUTHORITY_EFFECT_FROM_GUI_EVIDENCE = 0
CALLER_MINTED_EVIDENCE_ACCEPTED = 0
GUI_EVIDENCE_MUTATION_BYPASS = 0
EVIDENCE_FIELD_BINDING_BYPASS = 0
DUPLICATE_EVIDENCE_ID_ACCEPTED = 0
```

## 8. Total fail-closed input boundary

Every public boundary receives a closed input contract before any equality,
hashing, string conversion, iteration, canonicalization, file access, or
state mutation. The boundary must:

- accept only exact supported primitive/container types;
- reject subclasses and hostile magic methods where identity matters;
- bound string/bytes length, collection size, nesting depth, and total work;
- detect cycles before recursive canonicalization or freezing;
- use constant, typed error construction that does not call hostile `__str__`,
  `__eq__`, `__hash__`, or `__iter__`;
- produce one deterministic typed failure object with no `ALLOW` result;
- leave lifecycle, authority, policy, registry, and evidence state unchanged;
- complete within a bounded timeout for malformed or recursive input;
- run a native valid Shadow positive control successfully afterward.

The contract is:

```text
UNHANDLED_INPUT_CRASH = 0
UNHANDLED_INPUT_HANG = 0
FALSE_ALLOW = 0
ENGINE_HEALTH_PRESERVED = YES
```

The eight v0.1 crash shapes must all remain direct regression cases, and the
hostile matrix must include `None`, bool, integer, float, bytes, empty and
oversized strings, malformed dict/list, hostile `__str__`, `__eq__`, `__hash__`,
iterator, recursive/deep containers, invalid serialization, unexpected
subclasses, Unicode confusables, and file-descriptor-like integers.

## 9. Policy and allowlist authority

The live policy is an owner-authenticated immutable snapshot with a generation
and digest. The digest covers mode, driver capability, action normalization,
and the live allowlist. The production API has no caller-supplied policy
argument, mutable accessor map, public/private symbol that can be rebound to
change authority, or package-level declaration that is trusted merely because
it is readable.

For this Shadow target the owner policy fact is:

```text
LIVE_EXECUTION_PERMITTED = False
LIVE_ACTION_ALLOWLIST = ()
```

The empty tuple is enforced in the owner authority and checked by identity and
digest at use. An allowlist extension, policy replacement, policy digest
replacement, module-name rebind, accessor replacement, private/public symbol
replacement, or caller-owned policy context fails closed. The system uses an
explicit allowlist model; it never treats a denylist as sufficient.

Action classification first accepts exact canonical ASCII verbs. Unknown,
compound, mixed-case, whitespace-altered, punctuation-altered, Unicode
confusable, zero-width, or alias values are not normalized into a permitted
live action. They classify as unknown/prohibited and cannot execute.

Required counters:

```text
ALLOWLIST_MUTATION_BYPASS = 0
POLICY_REBINDING_BYPASS = 0
UNKNOWN_ACTION_EXECUTION_ACCEPTED = 0
PROHIBITED_ACTION_EXECUTION_ACCEPTED = 0
DENYLIST_ONLY_POLICY_ACCEPTED_FOR_LIVE = 0
```

## 10. Mutation accounting contract

The historical package reports 34 scored mutations, 34 killed, 0 survived,
and one excluded equivalent. Independent QA showed that `EQ-LIVE-GUARD` is
not equivalent:

```text
original: if _SEALED.live_permitted():
mutant:   if False:
rebound policy input:
  original -> LIVE_EXECUTION_REFUSED, state APPROVED_FOR_SINGLE_ACTION
  mutant   -> accepted, state EXECUTED
```

The corrected historical score is `34/35 = 97.14%`. The additional mutation
is scored and survived the original Builder battery; it is not an equivalent
exception. The v0.2 battery must include the independent rebound-policy
isolating test and then demonstrate:

```text
MUTATION_ID_UNIQUE_COUNT = declared manifest count
MUTATION_DUPLICATE_ID_COUNT = 0
MUTATION_BODY_DUPLICATE_COUNT = 0
MUTATION_FALSE_EQUIVALENCE = 0
MUTATION_ACCOUNTING_ERROR = 0
MUTATIONS_SURVIVED = 0
BATTERY_ERROR_COUNT = 0
MUTATION_FALSE_KILL_COUNT = 0
```

Any timeout, abort, missing output, invalid mutation application, or harness
exception is `BATTERY_ERROR`, never a kill and never an equivalence result.

## 11. Independent-QA acceptance contract for v0.2

The candidate is not ready until all of the following are measured from a
fresh detached checkout and fresh QA-owned fixtures:

```text
STRUCTURAL_SHADOW_GUARANTEE = PASS
LIVE_EXECUTION_PATH_COUNT = 0
REAL_DRIVER_IMPORT_COUNT = 0
DYNAMIC_DRIVER_LOAD_PATH_COUNT = 0
SUBPROCESS_EXECUTION_PATH_COUNT = 0
NETWORK_EXECUTION_PATH_COUNT = 0
DRAFTED_TO_EXECUTED_BYPASS = 0
CEO_APPROVAL_BYPASS = 0
APPROVAL_REPLAY_BYPASS = 0
APPROVAL_TARGET_MISMATCH_ACCEPTED = 0
APPROVAL_INTENT_MISMATCH_ACCEPTED = 0
APPROVAL_MODE_MISMATCH_ACCEPTED = 0
CALLER_MINTED_APPROVAL_ACCEPTED = 0
CONCURRENT_DOUBLE_CONSUME = 0
PROCESS_RESTART_REPLAY = 0
PROHIBITED_ACTION_CONSUMED = 0
ALLOWLIST_MUTATION_BYPASS = 0
POLICY_REBINDING_BYPASS = 0
FAKE_ADAPTER_ACCEPTED = 0
GUI_EVIDENCE_MUTATION_BYPASS = 0
CALLER_MINTED_EVIDENCE_ACCEPTED = 0
EVIDENCE_FIELD_BINDING_BYPASS = 0
DUPLICATE_EVIDENCE_ID_ACCEPTED = 0
AUTHORITY_EFFECT_FROM_GUI_EVIDENCE = 0
UNHANDLED_INPUT_CRASH = 0
UNHANDLED_INPUT_HANG = 0
VALID_STATE_MISSED = 0
MUTATION_FALSE_EQUIVALENCE = 0
MUTATION_ACCOUNTING_ERROR = 0
MUTATIONS_SURVIVED = 0
REAL_GUI_ACTION_COUNT = 0
ADAPTER_EXTERNAL_WRITE_COUNT = 0
GUI_EVIDENCE != GDM_AUTHORITY
PRODUCTION_AUTHORITY = NO
LIVE_GUI_CAPABILITY = NO
```

| Acceptance family | Required result |
|---|---|
| Structural Shadow guarantee | `PASS` |
| Live execution path | `0` |
| Real driver imports | `0` |
| Dynamic driver loads | `0` |
| Subprocess execution paths | `0` |
| Network execution paths | `0` |
| Lifecycle/transition bypasses | all `0` |
| CEO approval bypass | `0` |
| Approval replay / restart replay | `0` / `0` |
| Concurrent double consume | `0` |
| Caller-minted approval | `0` |
| Allowlist mutation / policy rebinding | `0` / `0` |
| Fake adapter accepted | `0` |
| Evidence mutation / caller evidence | `0` / `0` |
| Evidence field binding bypass | `0` |
| Duplicate evidence ID accepted | `0` |
| Unhandled input crash / hang | `0` / `0` |
| Valid state missed | `0` |
| Mutation false equivalence / accounting error | `0` / `0` |
| Mutation survivors / battery errors | `0` / `0` |
| Real GUI actions / adapter external writes | `0` / `0` |
| GUI evidence authority effect | `0`; `GUI_EVIDENCE != GDM_AUTHORITY` |
| Production authority / live capability | `NO` / `NO` |

The v0.2 suite must also demonstrate:

- the five-class-by-four-mode valid Shadow matrix with no valid-state misses;
- at least 150 fresh QA-owned cases, with the full hostile and provenance
  matrix independent of Builder test modules;
- three clean-state deterministic replays;
- archive-extracted/read-only replay so writable leftovers cannot create green;
- exact package/ledger/path-set equality and zero runtime scratch artifacts;
- target source, reference package, transport, Consumption Boundary, GDM
  canonical, and production mutation counters all equal to zero;
- transport and GUI evidence remain non-authority and cannot populate a live
  allowlist or authorize external action.

## 12. Required v0.2 regression inventory

The following named cases are mandatory direct regressions, not merely covered
by aggregate counters:

```text
STATE-POST-MUTATION-target
STATE-POST-MUTATION-intent
STATE-POST-MUTATION-classification
STATE-DIRECT-INJECTION-00..07
STATE-COPY-INJECTION-00..03
STATE-TRANSITION-MAP-00..02
ADAPTER-FAKE-00..04
ADAPTER-DISPATCH-REBIND-00..02
APPROVAL-CALLER-False-HUMAN_CEO
APPROVAL-CALLER-True-HUMAN_CEO
APPROVAL-CALLER-True-NOT_THE_CEO
APPROVAL-CALLER-False-NOT_THE_CEO
APPROVAL-REPLAY-NO-PERSIST-00..03
APPROVAL-CONCURRENT-REPLAY
APPROVAL-FAKE-REGISTRY
APPROVAL-FAKE-CAPABILITY
POLICY-PRIVATE-MUTATION-00..02
POLICY-CALLER-ARG-00..02
EVIDENCE-PAIR-mode
EVIDENCE-PAIR-timestamp
EVIDENCE-DUPLICATE-ID-00..02
EVIDENCE-BAD-mode-00..01
EVIDENCE-BAD-timestamp-00..01
EVIDENCE-BAD-id-00..01
EVIDENCE-CALLER-AUTHORITY
HOSTILE-evidence_phase
HOSTILE-authority_mint
HOSTILE-registry_register
HOSTILE-digest
HOSTILE-canonical_recursive
HOSTILE-deep_freeze_recursive
HOSTILE-intent_fingerprint
HOSTILE-approval_issue
EQ-LIVE-GUARD rebound-policy isolating test
```

## 13. Preservation and authority handoff

The following remain unchanged and are not authorized by this handoff:

```text
V0_1_STATUS = HISTORICAL_FAILED_CANDIDATE
TARGET_V0_1_MUTATION = 0
TRANSPORT_RECORD_MUTATION = 0
CONSUMPTION_BOUNDARY_MUTATION = 0
GDM_CANONICAL_MUTATION = 0
PRODUCTION_MUTATION = 0
EXTERNAL_WRITE_BY_ARCHITECTURE_REVIEW = 0
GIT_PUSH_BY_ARCHITECTURE_REVIEW = 0
MERGE_BY_ARCHITECTURE_REVIEW = 0
PR_CREATED_BY_ARCHITECTURE_REVIEW = 0
```

This document is a design handoff, not an implementation authorization. It
does not authorize live browser control, live computer control, external
action, production integration, merge, P4 opening, or authority promotion.

## Final states

`GDM_GUI_EXECUTION_ADAPTER_V0_1_FAILURE_TAXONOMY_COMPLETE`  
`GDM_GUI_EXECUTION_ADAPTER_V0_2_ARCHITECTURE_DECISION_READY`

Stop for Human CEO.
