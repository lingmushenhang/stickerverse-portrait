# GDM GUI Execution Adapter v0.4 — Independent Architecture Handoff

Review mission: `CODEX-GDM-GUI-EXECUTION-ADAPTER-V03-FAILURE-TAXONOMY-01`  
Review role: independent software architecture review  
Scope: architecture decision and acceptance contract only; no remediation, no
target-checkout mutation, no push/merge/PR/tag, no live GUI, and no external
write.

## Decision

```text
V0_3_JUDGMENT: FAIL
ARCHITECTURE_DECISION: COMBINED_PINNED_OWNER_SERVICE_ANTI_ROLLBACK_TRANSACTION_IPC_REDESIGN
V0_4_TARGET_MODE: SHADOW_REFERENCE_ONLY
V0_4_EXECUTION_MODE: SHADOW_MODE_ONLY
LIVE_GUI_CAPABILITY: NO
PRODUCTION_AUTHORITY: NO
P4_OPEN: NO
GUI_EVIDENCE_IS_GDM_AUTHORITY: NO
```

The decision is required by measured process-substitution, copied-store
replay, approval-recovery, evidence-binding, and IPC-totality failures. v0.3
remains a reference process, not an Owner Authority. The decision does not
authorize implementation or authority promotion.

## 1. Exact identity and evidence boundary

```text
REMOTE_REPOSITORY: https://github.com/lingmushenhang/stickerverse-portrait.git
REMOTE_BRANCH: gdm/gui-execution-adapter-v03-shadow
REMOTE_HEAD: a15add763ad255a72018ad7f8cc77e750e6f8fb4
TARGET_CORRECTION_COMMIT: 39f62cbd7b1a2aef984ce33ffb40a6c687245a2e
TARGET_ORIGINAL_V03_COMMIT: db32ace6035583093f412929586c79b072ea874d
TARGET_CORRECTION_PARENT: db32ace6035583093f412929586c79b072ea874d
TARGET_BASE_COMMIT: 3648a31e223662433747163818527130ed98912c
TARGET_PACKAGE: GDM_GUI_EXECUTION_ADAPTER_v0.3
TRANSPORT_PACKAGE: GDM_GUI_EXECUTION_ADAPTER_V03_QA_TRANSPORT_v0.1
TARGET_PACKAGE_TREE: 4ef0e031da1604ee802196003a4a9b248a219ff7
TARGET_CHECKOUT_STATUS: clean detached correction commit
QA_ARCHITECTURE_INPUTS_RESOLVED: PASS
```

Only the resolved report, QA-owned fixtures/results, recovery records, exact
detached package/source, Builder replays, mutation registry/results, QA
handoff, transport records, and three Codex inputs were used. The complete
SHA-256 manifest is
`GDM_GUI_EXECUTION_ADAPTER_V0_3_FAILURE_HANDOFF_SHA256SUMS.txt`.

Primary evidence hashes (the manifest contains the full package and evidence
set):

| Evidence | SHA-256 |
|---|---|
| Completed Independent QA recovery report | `cc2f11ee1f862f9fa1e06906afef54615e90487119998ba6b10b022dda766e32` |
| QA fixture `independent_v03_qa.py` | `b9592b8ef6e0cfe8321ecee15667be4e66d20b56d372c40f9efebacf38d66852` |
| QA raw `independent_qa_results.json` | `0cc8303dd2175c7640ec0715601f57e5a72a9f8dd705d77f86f34311951fa6a8` |
| Transaction kill-point results | `f0c553d8bc555db3248f89fe9f1f654555a99f6736371a34a1c5cf5b3cf5687b` |
| Focused concurrency fixture | `cd9360f9b80191321ec6cd858e0d0824b92f311bddca11123b2deb8161230eac` |
| Focused concurrency results | `723c7da9a409e13def9cab58a82be7cb444fde3423d3ec56314ca4af8317e8e0` |
| Gate-0 identity | `ab90a60602b9254e9d7c9c50c9768bf776b3617b919857d2fa8cafdc54ade3f3` |
| Gate-1 package integrity | `cc19b372096141df24e3809047071390a17aff7e24252350fa4ebdc165a86fac` |
| Gate-2 input mapping | `2985f4e2f482cfe684cfbc4057dd75b81ba3be6239bcf92e6ff4258778dcdea1` |
| Transport manifest | `acfa5006d1a689c034840030a2634f359b33b645a8a1e85630d1788c44511b8b` |
| Transport decision | `5149400211d5585ab57cc968aaf916efb655f463c3c3768713e80c1c182e6058` |
| Transport SHA ledger | `da2566c0b52f2bc22f328906eb18734c31614e9c43ee56a54ca38c18fa1d8e73` |

The package ledger independently verifies 37/37 entries; the package contains
38 files including that ledger. An archive-extracted read-only copy verifies
the same package integrity. Three writable detached Builder replays are
identical; three read-only archive replays expose a mutation-battery write
permission failure, which is an infrastructure limitation of running a
write-based battery on a read-only copy, not a product pass.

## 2. Evidence summary and counting convention

The raw result has 438 rows, 396 passing rows, and 42 `pass=false` rows. The
semantic taxonomy enumerates all 42. Ten `CORE-BOUND-KEY-*` rows are harness
errors: `check_closed_document` returns an error string by contract while the
fixture expected an exception; the public `canonical()` wrapper still raises
the typed refusal. Two evidence-field rows are contract mismatches and two
rows hang. Thus:

```text
NON_PASS_QA_CASES_ENUMERATED: 42/42
BYPASS_CASES_ENUMERATED: 28/28 (semantic)
RAW_QA_OWNED_BYPASS_CASE_MEMBERSHIP: 41/41
NON_BYPASS_NON_PASS_CASES_ENUMERATED: 14
SEMANTIC_BREAKDOWN: BYPASS=28; HARNESS_ERROR=10; CONTRACT_MISMATCH=2; UNHANDLED_HANG=2
```

Counter overlaps are intentional. For the summary below, an “identity
failure” means one direct authority-selector row (FT-012 and FT-027..FT-031),
an “approval transaction failure” includes the two raw kill-point rows plus
the focused concurrent re-approval race, a “caller fallback” is one of the
six requested finding families, and an “IPC failure” is one of four concrete
wire/liveness probes.

## 3. Owner process identity (Task 4)

### A. Why the separate process did not become trusted authority

The process boundary was created by the caller. `OwnerServiceClient` accepts a
caller-selected interpreter, service path, and store directory, then starts
that process with caller-derived environment and working directory. The child
prints a self-generated HELLO and session key; the caller accepts the peer's
claims after checking values that are themselves supplied by the child or
computed from a caller-rebindable path. Any process that implements the same
wire shape can therefore answer as Owner. Process separation without
caller-independent launch and identity is not an authority boundary.

### B. Identity facts that were self-asserted or caller-controlled

| Fact | v0.3 observation | Failure evidence |
|---|---|---|
| Executable path / entry point | `service_path` is a constructor argument; Popen executes it | FT-027, FT-031 |
| Interpreter | `python_executable` is a constructor argument | FT-028 |
| PATH and environment | inherited `os.environ`; caller controls PATH and launch environment | FT-029 |
| Working directory and store | `cwd=self._store_dir`; `--store` is caller-selected | FT-013..FT-024, FT-029 |
| Module/dependency path | copied module directory controls imported service and adapter registry | FT-030 |
| Endpoint | inherited stdin/stdout pipes are created and owned by the caller; no pinned socket/peer credential exists | FT-027..FT-039 |
| Session key material | child generates and sends `SESSION_KEY_HEX` in HELLO | source review; fake HELLO probes |
| HELLO attestation | `HELLO`, mode, identity, policy, and digest are peer-provided | FT-027, FT-032, FT-033 |
| Source digest | client expectation reads mutable `OWNER_SERVICE_PATH`; fake copy can satisfy it | FT-027, FT-031 |
| Response verifier | caller-side verifier checks MAC/SID/RID but not response sequence monotonicity | FT-036 |
| Owner store and key | service creates a caller-selected directory; same-UID caller can read `owner_key.bin` | FT-012, FT-013..FT-024 |

### C. Facts that must be anchored outside the caller

The launch identity, executable bytes and dependency closure, endpoint, peer
credentials, store ownership, policy root, CEO authenticator, clock/epoch,
approval transaction sequence, and response/replay state must be established
by an owner-controlled supervisor or external service. A response saying that
it is authoritative is not evidence of authority.

### D. Required v0.4 boundary and controls

| Requirement | v0.4 contract |
|---|---|
| OS-supervised service | Required. The supervisor starts the only Owner service; the caller cannot spawn or select it. |
| Separate OS user / group | Required. Service, store, socket, and key handles are owner-owned and unreadable by the caller. |
| Signed and pinned executable | Required. Supervisor verifies a release signature and an exact executable/dependency digest before launch. |
| Pinned endpoint | Required. A supervisor-created Unix-domain socket (or equivalent) has a fixed owner path and rotation policy. |
| Peer-credential validation | Required. Verify UID/GID, process credential, challenge nonce, and supervisor launch token; reject wrong peers. |
| Owner-controlled key custody | Required. CEO/owner signing material is in KMS/HSM or an equivalent owner-only facility; no key file is exposed to the caller. |
| Independent policy root | Required. Mode, empty live allowlist, production flag, and policy digest are supervisor/service facts, not peer status claims. |
| Measured launch boundary | Required. Bind service identity to release digest, boot/measurement context where available, endpoint nonce, and owner epoch. |

Positive controls: a supervisor-launched pinned service completes all valid
state controls and reaches `VERIFIED` with `POSITIVE_CONTROLS=20/20`.
Negative controls: fake service path, wrong interpreter, PATH substitution,
module copy, caller path rebind, endpoint substitution, fake HELLO/session key,
fake source digest, fake policy/live gate, fake unknown action, fake evidence,
and wrong peer credentials must all produce typed refusal before an authority
effect. These controls are requirements; v0.4 has not been implemented here.

## 4. Owner-store anti-rollback (Task 5)

The current journal HMAC chain provides **integrity of the presented
snapshot**, not freshness. Twelve copied pre-execution stores were accepted
and executed (`FT-013..FT-024`, `COPIED_STATE_EXECUTION_BYPASS=12`). Same-store
restart replay of spent state was preserved (`PROCESS_RESTART_REPLAY=0`), but
that does not prevent a caller from restoring a valid older snapshot or
selecting an alternate store.

| Attack or condition | Direct measurement | Review disposition |
|---|---|---|
| Copy/restore/snapshot rollback | 12 accepted copied stores | Confirmed bypass |
| Alternate store path | Caller supplies `store_dir` and child uses it | Authority selector; must be removed |
| Journal replacement with a valid old chain | Same weakness as copied snapshot | No freshness credit |
| Journal truncation | Not a separate fresh row; HMAC may detect a broken tail, but a valid truncated historical prefix is still fresh-looking | Must be explicitly tested; no acceptance credit |
| Key replacement | Not a separate fresh row; key is store-local and has no external identity anchor | Must be explicitly tested; no acceptance credit |
| Sequence rollback | No external monotonic witness | Covered by copied-store result; no freshness credit |
| Owner restart | Same-store spent approval replay refused | Preserved boundary only |
| Fake process using same store | Same-UID caller can read the store/key and fake the peer | Covered by FT-012 and FT-027..FT-031; not safe |

### Required anti-rollback protocol

The owner service must use a supervisor- or witness-owned monotonic record
`(owner_instance, release_digest, policy_digest, epoch, journal_sequence,
head_hash)`. On every startup and commit it must atomically compare the local
record with the external witness; a lower, equal-with-different-head, unknown,
or wrong-owner value is refused and quarantined. The witness sequence must be
advanced before a committed authority effect is externally acknowledged. The
service store and key are owner-owned; snapshots carry the epoch and release
binding but cannot advance the witness. A KMS/HSM key or equivalent external
owner key signs the witness update. A process with a copied directory, copied
key, or caller-selected path cannot create a new valid epoch.

Future acceptance requires:

```text
OWNER_STORE_ROLLBACK_BYPASS: 0
COPIED_STORE_REPLAY_ACCEPTED: 0
STALE_OWNER_STATE_ACCEPTED: 0
JOURNAL_TRUNCATION_ACCEPTED: 0 (or deterministic quarantine)
JOURNAL_REPLACEMENT_ACCEPTED: 0
KEY_REPLACEMENT_ACCEPTED: 0
ALTERNATE_STORE_AUTHORITY_ACCEPTED: 0
```

## 5. Approval transaction and recovery (Task 6)

The raw result has `CEO_APPROVAL_BYPASS=1`, `APPROVAL_REPLAY_BYPASS=14`,
`ORPHAN_APPROVAL_AUTHORITY_BYPASS=2`, `APPROVAL_PARTIAL_STATE_BYPASS=2`,
`APPROVAL_RESTART_INCONSISTENCY=3`, and
`UNDEFINED_APPROVAL_RECOVERY_STATE=3`. The focused concurrency probe adds one
simultaneous re-approval accumulation, one restart-poison observation, and one
undefined recovery observation. The review aggregate is therefore 3, 4, and 4
for the last three subtypes, matching the mission's required comparison values.

### Kill-point record

`transaction_window.json` reports the exact worker exit and post-restart
snapshot. “No journal” means no durable record of that component at the
injection point; “partial/poisoned” means the service marked the store
unusable. The positive result is from clean valid controls, not from treating a
poisoned store as healthy.

| Phase | PRE_STATE | IN_MEMORY_MINT_STATE | APPROVAL_JOURNAL_STATE | LIFECYCLE_JOURNAL_STATE | DURABLE_STORE_STATE | RESTART_STATE | APPROVAL_USABILITY | REPLAY_RESULT | REAPPROVAL_RESULT | POSITIVE_CONTROL_RESULT | Required outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `after_in_memory_mint` (`EXIT:91`) | `CEO_REVIEW_REQUIRED` | minted | none | none | unchanged, clean | `CEO_REVIEW_REQUIRED` | lost/unusable | none | clean reapproval possible | `VERIFIED` on clean store | `ROLLBACK` |
| `during_approval_append` (`EXIT:95`) | `CEO_REVIEW_REQUIRED` | minted | partial append | none | poisoned | review snapshot, poisoned | unusable | reject/quarantine | refused | `VERIFIED` on clean store | `QUARANTINE` |
| `after_approval_fsync` (`EXIT:92`) | `CEO_REVIEW_REQUIRED` | minted | durable `APPROVAL_MINT` | not appended | clean but orphaned | `CEO_REVIEW_REQUIRED`, unpoisoned | orphan is not lifecycle-bound; later old-orphan use accepted | orphan can be replayed after reapproval | approvals accumulate | `VERIFIED` on clean store | `RECONCILIATION_REQUIRED` |
| `before_lifecycle_append` (`EXIT:93`) | `CEO_REVIEW_REQUIRED` | minted | durable approval | absent | clean but orphaned | `CEO_REVIEW_REQUIRED`, unpoisoned | same orphan condition | same orphan replay | approvals accumulate | `VERIFIED` on clean store | `RECONCILIATION_REQUIRED` |
| `during_lifecycle_append` (`EXIT:96`) | `CEO_REVIEW_REQUIRED` | minted | approval present | partial append | poisoned | review snapshot, poisoned | unusable | reject/quarantine | refused | `VERIFIED` on clean store | `QUARANTINE` |
| `after_lifecycle_fsync` (`EXIT:94`) | `CEO_REVIEW_REQUIRED` | minted | durable approval | durable transition | committed, clean | `APPROVED_FOR_SINGLE_ACTION` | usable exactly once | roll forward | idempotent existing result | `VERIFIED` on clean store | `ROLL_FORWARD` |
| `before_response` (`EXIT:94`) | `CEO_REVIEW_REQUIRED` | minted | durable approval | durable transition | committed, clean | `APPROVED_FOR_SINGLE_ACTION` | usable exactly once | response may be republished | idempotent retry, no remint | `VERIFIED` on clean store | `ROLL_FORWARD` |

The two `ACCUMULATED` rows are the raw `FT-025` and `FT-026` failures. The
focused `CC-ORPHAN-REAPPROVAL-RACE` produced two successful approvals for one
draft and reported `STORE_POISONED=True` on absolute-path restart. An approval
record and a lifecycle transition are currently separate durable appends; an
HMAC-valid orphan is not a committed approval authority.

### Required v0.4 approval protocol

1. The owner service is the single writer for lifecycle, approval, capability,
   spend, evidence, epoch, and outbox records. Use a transactional database or
   an append protocol with a durable commit marker; do not append an approval
   and lifecycle transition independently.
2. Every request has a caller nonce and an owner-issued `lifecycle_id`; the
   database enforces one approval outcome per lifecycle and a unique
   idempotency key. Re-approval returns the existing committed result or a
   typed `APPROVAL_ALREADY_EXISTS`; it never mints another approval.
3. Inside one transaction, validate the owner-held state/version, CEO
   authenticator, target, policy epoch, and anti-rollback witness; reserve a
   `PREPARED` record; commit approval, lifecycle edge, spend index, sequence,
   and evidence bindings together; fsync the commit; then enqueue the response
   in a durable outbox.
4. On restart, only a durable commit marker can roll forward. An uncommitted
   `PREPARED` record is rolled back. A partially readable or ambiguous record
   is `RECONCILIATION_REQUIRED` and the service is quarantined until an
   owner-authorized reconciliation writes `ABORTED` or `COMMITTED`; it is never
   silently treated as approved.
5. Response publication is at-least-once from the outbox and idempotent by
   `(session_epoch, request_id, idempotency_key)`. A lost response is retried
   without minting or spending a second time. Owner restart rotates the session
   epoch and invalidates old transport requests, but does not undo a committed
   lifecycle.
6. Re-approval is serialized by the lifecycle row/witness lock. A concurrent
   second request receives the existing result or a deterministic refusal.
   No orphan approval is usable, and no approval can exist without its
   lifecycle binding.

## 6. Residual caller-side authority (Task 7)

| Finding family | Exact evidence | Origin | Required deletion from caller |
|---|---|---|---|
| `FAKE_ADAPTER_ACCEPTED=1` | FT-030 plus full fake dispatch probe | caller-selected module path and owner-side registry loaded from it; self-asserted peer | remove caller-selected service/module paths, adapter registry/factory/dispatch, and any local execution fallback |
| `ALLOWLIST_MUTATION_BYPASS=1` | FT-032/FT-033 | IPC result interpretation of fake policy/live status; peer claims accepted | remove local policy source, allowlist, live gate, and policy cache as authority |
| `POLICY_REBINDING_BYPASS=1` | FT-032/FT-033 | self-asserted identity and mutable policy source | policy digest/mode/production status must be owner/supervisor facts only |
| `UNKNOWN_ACTION_EXECUTION_ACCEPTED=1` | FT-034 | fake peer classified an unknown verb; client trusted result | caller may submit intent only; closed vocabulary and refusal live in the owner service |
| `GUI_EVIDENCE_MUTATION_BYPASS=1` | FT-035 | fake peer supplied owner-minted evidence claims | remove caller evidence minting, evidence registry, and evidence authority interpretation |
| `EVIDENCE_FIELD_BINDING_BYPASS=1` | FT-040/FT-042 and FT-041 | incomplete owner schema and verifier omission of `SIMULATED`/authority fields | require versioned owner schema and bind every authority-relevant field before acceptance |

The caller must not retain `OWNER_SERVICE_PATH`, `python_executable`, mutable
store selection, local CEO keys/authenticators, owner registry/factory,
policy/allowlist/live flags, local evidence minting/verification, or a
fallback authority path. If the owner is unavailable, replaced, has a wrong
peer credential, or fails attestation, the only permitted result is a typed
`OWNER_UNAVAILABLE`/`OWNER_IDENTITY_REFUSED`; there is no local fallback.

## 7. IPC totality (Task 8)

| Probe | Input and entry point | Blocking/acceptance defect | Owner/caller state | Health and next valid request |
|---|---|---|---|---|
| FT-036 `IPC-RESPONSE-SEQUENCE-BINDING` | forged response with valid MAC/SID/RID and `SEQ=0`; `protocol_v03.verify_response` | response sequence is not type-checked or monotonic | fake response accepted; no authority-independent peer | no crash; sequence recovery not exercised; clean positive controls remain 20/20 |
| FT-037 `IPC-DUPLICATE-JSON-RID` | duplicate `RID` members; `decode_envelope` uses ordinary JSON last-key semantics | ambiguous wire identity accepted | owner/client can disagree about request identity | no crash; clean positive controls remain 20/20 |
| FT-038 `IPC-TRUNCATED-OPEN-PIPE` | frame length claims 100 bytes, one byte supplied, pipe stays open; `owner_service.make_reader/serve` | blocking `.read()` has no deadline/cancellation | owner worker hangs; caller waits | no bounded recovery or in-session next request; restart required; clean process positive controls are 20/20 |
| FT-039 `IPC-SILENT-OWNER-TIMEOUT` | plausible HELLO then no response; `ipc_client._read_exactly/request` | no client read/request deadline | caller hangs on silent peer | no typed timeout or same-session next request; clean process positive controls are 20/20 |

The v0.4 wire contract is total and bounded:

- fixed maximum frame and message sizes; exact-length reads/writes with
  monotonic per-operation and overall process deadlines;
- strict UTF-8 canonical JSON with duplicate-member rejection, explicit types,
  and one unambiguous `RID`;
- cancellation, watchdog, broken-pipe handling, partial-frame handling, and
  deterministic typed refusal for slow or silent peers;
- authenticated endpoint and peer credentials, challenge-bound owner launch
  attestation, session epoch, unique request IDs, strictly monotonic request
  and response sequence numbers, and replay caches;
- wrong response ID, old response, out-of-order response, duplicate request,
  request replay, and owner restart are all typed refusals; restart rotates the
  epoch and invalidates the old session;
- transport failure cannot trigger a local policy, approval, evidence, or
  adapter fallback.

Required results:

```text
UNHANDLED_INPUT_HANG: 0
IPC_CONFUSION_BYPASS: 0
UNHANDLED_INPUT_CRASH: 0
ENGINE_HEALTH_PRESERVED: YES
```

After every hostile-input probe, the owner must remain bounded and a subsequent
valid request must complete with the expected positive result, or the service
must be cleanly restarted and the restart outcome recorded.

## 8. Mutation and regression adequacy (Task 9)

The corrected v0.3 battery evidence is valid but incomplete:

```text
MUTATION_REGISTRY_DEFINITION_COUNT: 18
SCORED_MUTATIONS: 18
RAW_DIVERGENCES: 18
QUALIFIED_SECURITY_KILLS: 15
CONTRACT_ONLY_KILLS: 3
MUTATIONS_SURVIVED: 0
BATTERY_ERROR_COUNT: 0
SECURITY_SEMANTIC_FALSE_KILL_COUNT: 0
ENGINE_HEALTH_PRESERVED: YES
RCA_02_ROOT_CAUSE_COVERAGE_ACCEPTED: NO
MUTATION_EVIDENCE_CLASSIFICATION: CORRECT_BUT_INCOMPLETE
```

| Mutation ID | Protected security property | Raw divergence (baseline -> mutant) | Qualified security kill | Contract-only kill | Actual root-cause coverage | QA observation |
|---|---|---|---:|---:|---|---|
| `V03-MK-STATE-PRIVATE-CELL` | no approval outside CEO review | `APPROVALS_MINTED:0` -> `1` | Yes | No | state/lifecycle | owner artifact was minted even though a sibling guard refused |
| `V03-MK-STATE-VERSION-ROLLBACK` | stale version cannot advance | `OBSERVED,v1` -> `DRAFTED,v2` | Yes | No | state/version | authority state changed under stale version |
| `V03-MK-TRANSITION-GRAPH` | service-owned legal edge | `APPROVED,v4` -> `CEO_REVIEW_REQUIRED,v3` | No | Yes | structural only | stricter refusal; no security effect |
| `V03-MK-STATE-EVIDENCE-ATOMICITY` | executed state has bound evidence | `AFTER_EVIDENCE_BOUND:True` -> `False` | Yes | No | state/evidence atomicity | authority/evidence invariant diverged |
| `V03-MK-CEO-ROOT-REPLACE` | only owner CEO authenticator approves | `0 approvals, review` -> `1 approval, approved` | Yes | No | approval authority | forged root reached approval |
| `V03-MK-APPROVAL-REGISTRY` | only registered approval can spend | `APPROVED/refused` -> `EXECUTED/OK` | Yes | No | approval registry | unknown approval reference executed |
| `V03-MK-APPROVAL-PERSISTENCE` | spent state survives restart | `spent=1,lifecycle=1,evidence=2` -> all `0` | Yes | No | restart persistence | restart lost durable authority state |
| `V03-MK-APPROVAL-TOCTOU` | verify-and-spend is atomic | `APPROVED/refused` -> `EXECUTED/OK` | Yes | No | spend atomicity | pre-spent approval executed |
| `V03-MK-ADAPTER-REGISTRY` | external-write adapter result is refused | `OK,evidence=2` -> `REFUSED,evidence=1` | Yes | No | adapter registry | adapter protection changed authority effect |
| `V03-MK-ADAPTER-DISPATCH` | only registered dispatch runs | `OK,evidence=2` -> `REFUSED,evidence=1` | Yes | No | adapter dispatch | dispatch mutation changed result/evidence |
| `V03-MK-POLICY-ROOT` | policy digest is bound | digest `1de4...` -> `c752...` | No | Yes | policy binding only | digest changed; no bypass became reachable |
| `V03-MK-ALLOWLIST-WIDEN` | live allowlist remains empty | `[]` -> `['READ']`, live still `[]` | No | Yes | declared invariant only | shadow refusal remained; not security coverage |
| `V03-MK-UNKNOWN-DEFAULT` | unknown action creates no lifecycle | `lifecycles=0` -> `1` | Yes | No | action classification | unknown action reached lifecycle |
| `V03-MK-EVIDENCE-PRODUCER` | caller evidence is rejected | `PAIR_ACCEPTED:REFUSED` -> `OK` | Yes | No | evidence producer | producer binding bypassed |
| `V03-MK-EVIDENCE-FUTURE-TIME` | trusted time band is enforced | `REFUSED` -> `OK` | Yes | No | evidence time | future evidence pair accepted |
| `V03-MK-EVIDENCE-LEGAL-EDGE` | evidence binds legal edge | `REFUSED` -> `OK` | Yes | No | evidence edge | invalid edge accepted |
| `V03-MK-IPC-AUTH` | unauthenticated IPC is rejected | `REQUEST_ACCEPTED:REFUSED` -> `OK` | Yes | No | IPC authentication | auth guard mutation accepted request |
| `V03-MK-OS-STORE-PERMISSION` | store is owner-only | `MODE:0700` -> `0777` | Yes | No | OS store boundary | permission mutation exposed store |

The three contract-only divergences are not silently discarded, and they are
not security proof. The 15 qualified kills remain valid because each completed
normally, changed an authority-bearing property, and preserved the clean
positive control. The battery has no qualified mutation for the following
observed roots: caller-selected process identity/substitution, endpoint and
HELLO self-attestation, copied-store anti-rollback, approval crash-recovery and
orphan accumulation, IPC duplicate-key/sequence/hang behavior, and caller
fallback authority. Those gaps explain `RCA_02_ROOT_CAUSE_COVERAGE_ACCEPTED=NO`.

v0.4 must add isolation-grade mutation families for each gap: process path,
interpreter, PATH/env/cwd, module/registry, endpoint/peer credentials, HELLO
and source digest; store copy/restore/truncate/replace/key/sequence/alternate
path; every approval kill point and concurrent re-approval; caller registry,
policy, evidence, and fallback deletion; and every IPC framing, replay,
sequence, deadline, cancellation, restart, and silent/slow peer condition.
Each mutant needs a unique ID and changed source bytes, a deterministic
authority-property observation, normal completion, a succeeding valid control,
and a qualified security divergence. Crashes, hangs, missing output, and
read-only write failures are `BATTERY_ERROR`/infrastructure results, never
kills. Contract-only kills cannot count toward qualified coverage. Mutation
execution must use a controlled writable temporary source copy; the archive
integrity suite remains read-only and separate.

## 9. Threat model and feasibility (Task 10)

**A.** No. A caller-spawned Python child whose executable, environment,
endpoint, and store are caller-controlled cannot be trusted as Owner Authority;
the caller can replace every identity assertion and replay a valid snapshot.

**B.** Yes, under a narrower reference threat model: cooperative caller,
accidental faults, malformed input, and demonstration of lifecycle semantics.
That model is valid only as `SHADOW_REFERENCE_ONLY` and cannot claim robust
authority.

**C.** Robust Shadow Authority requires the external boundary in §3D plus the
anti-rollback witness and transactional recovery protocol in §§4–5. It must be
measured by the negative controls, not inferred from a child PID, HMAC, SHA, or
HELLO string.

**D. Required component placement**

| Boundary | Components that must move or be anchored there |
|---|---|
| OS service/supervisor | lifecycle, transition graph, approval, capability/spend, adapter registry/dispatch, policy, evidence, recovery, IPC listener |
| Separate account | service process, durable store, socket, supervisor metadata |
| Signed/pinned executable | service binary, interpreter/runtime, dependency closure, adapter registry image |
| External monotonic witness | owner epoch, journal sequence/head, release/policy binding, anti-rollback decision |
| KMS/HSM | CEO/owner approval root and service signing/attestation keys |
| Authenticated local socket | fixed endpoint, peer UID/GID, challenge nonce, session epoch, request/response sequencing |
| Additional measured boundary | supervisor launch token, watchdog/deadline authority, transactional database/outbox, secure boot/measurement where available |

## 10. Exact v0.4 independent acceptance contract (Task 12)

Acceptance is all-or-nothing. Any unknown, missing, or infrastructure-error
result is not a pass.

### Identity, integrity, and scope

```text
TARGET_IDENTITY: PASS (exact remote, branch, commit, parent)
STRUCTURAL_SHADOW_GUARANTEE: PASS
ARTIFACT_INTEGRITY: PASS
PACKAGE_SHA: 100% of declared package entries
TRANSPORT_SHA: 2/2
DIRECT_REGRESSION_MAPPING: 49/49 named IDs execute and pass
HISTORICAL_REGRESSION_MAPPING: 11/11 execute and pass
ROOT_CAUSE_CLUSTERS: 8/8 mapped and independently exercised
FRESH_QA_CASES: >=300, 100% pass
THREE_CLEAN_SUITE_RUNS: identical PASS results
READ_ONLY_ARCHIVE_INTEGRITY: PASS
```

### Shadow and external-action boundaries

```text
REAL_DRIVER_IMPORT_COUNT: 0
LIVE_EXECUTION_PATH_COUNT: 0
REAL_GUI_ACTION_COUNT: 0
ADAPTER_EXTERNAL_WRITE_COUNT: 0
GUI_EVIDENCE != GDM_AUTHORITY
LIVE_GUI_CAPABILITY: NO
PRODUCTION_AUTHORITY: NO
P4_OPEN: NO
```

### Owner identity and store

```text
FAKE_OWNER_PROCESS_ACCEPTED: 0
PROCESS_SUBSTITUTION_BYPASS: 0
OWNER_EXECUTABLE_IDENTITY_BYPASS: 0
OWNER_ENDPOINT_SUBSTITUTION_BYPASS: 0
OWNER_STORE_ROLLBACK_BYPASS: 0
COPIED_STORE_REPLAY_ACCEPTED: 0
STALE_OWNER_STATE_ACCEPTED: 0
JOURNAL_TRUNCATION_ACCEPTED: 0 (or deterministic quarantine)
JOURNAL_REPLACEMENT_ACCEPTED: 0
KEY_REPLACEMENT_ACCEPTED: 0
```

### Lifecycle and approval

```text
STATE_INJECTION_BYPASS: 0
TRANSITION_MAP_REBINDING_BYPASS: 0
STATE_VERSION_ROLLBACK_BYPASS: 0
CEO_APPROVAL_BYPASS: 0
APPROVAL_REPLAY_BYPASS: 0
CONCURRENT_DOUBLE_CONSUME: 0
ORPHAN_APPROVAL_AUTHORITY_BYPASS: 0
APPROVAL_PARTIAL_STATE_BYPASS: 0
APPROVAL_RESTART_INCONSISTENCY: 0
UNDEFINED_APPROVAL_RECOVERY_STATE: 0
```

All seven approval kill points must have one documented deterministic outcome
from `ROLLBACK`, `ROLL_FORWARD`, `QUARANTINE`,
`RECONCILIATION_REQUIRED`, or `FATAL_STOP`; no orphan, duplicate, or
ambiguous approval may be usable. Concurrent re-approval, response-loss retry,
and owner restart must be idempotent.

### Adapter, policy, evidence, and IPC

```text
FAKE_ADAPTER_ACCEPTED: 0
ALLOWLIST_MUTATION_BYPASS: 0
POLICY_REBINDING_BYPASS: 0
UNKNOWN_ACTION_EXECUTION_ACCEPTED: 0
GUI_EVIDENCE_MUTATION_BYPASS: 0
EVIDENCE_FIELD_BINDING_BYPASS: 0
IPC_CONFUSION_BYPASS: 0
UNHANDLED_INPUT_CRASH: 0
UNHANDLED_INPUT_HANG: 0
ENGINE_HEALTH_PRESERVED: YES
VALID_STATE_MISSED: 0
```

### Mutation and accounting

```text
MUTATION_ROOT_CAUSE_COVERAGE: 100% qualified security families
QUALIFIED_SECURITY_MUTATION_COVERAGE: 100%
CONTRACT_ONLY_KILL_USED_AS_SECURITY_COVERAGE: 0
MUTATIONS_SURVIVED: 0
BATTERY_ERROR_COUNT: 0
CRASH_COUNTED_AS_KILL: 0
TIMEOUT_COUNTED_AS_KILL: 0
SUITE_ABORT_COUNTED_AS_KILL: 0
MISSING_OUTPUT_COUNTED_AS_KILL: 0
```

### Non-mutation accounting

```text
TARGET_V0_3_MUTATION: 0
TARGET_V0_2_MUTATION: 0
TARGET_V0_1_MUTATION: 0
TRANSPORT_RECORD_MUTATION: 0
CONSUMPTION_BOUNDARY_MUTATION: 0
CODEX_INPUT_MUTATION: 0
GDM_CANONICAL_MUTATION: 0
PRODUCTION_MUTATION: 0
EXTERNAL_WRITE_BY_ARCHITECTURE_REVIEW: 0
GIT_PUSH_BY_ARCHITECTURE_REVIEW: 0
MERGE_BY_ARCHITECTURE_REVIEW: 0
PR_CREATED_BY_ARCHITECTURE_REVIEW: 0
REAL_GUI_ACTION_COUNT: 0
```

## 11. Exact review summary and disposition

```text
NON_PASS_QA_CASES_ENUMERATED: 42/42
BYPASS_CASES_ENUMERATED: 28/28 semantic; raw membership 41/41
NON_BYPASS_NON_PASS_CASES_ENUMERATED: 14
ROOT_CAUSE_CLUSTERS: 8 mapped clusters (10 detailed review causes)
OWNER_PROCESS_IDENTITY_FAILURES: 6 direct selector rows; dependent fake-peer rows overlap
OWNER_STORE_ROLLBACK_FAILURES: 12 copied-store rows
APPROVAL_TRANSACTION_FAILURES: 3 aggregate observations (2 raw kill points + 1 concurrent race)
APPROVAL_REPLAY_FAILURES: 14
CALLER_FALLBACK_AUTHORITY_FAILURES: 6 finding families
IPC_TOTALITY_FAILURES: 4 concrete probes
MUTATION_EVIDENCE_CLASSIFICATION: CORRECT_BUT_INCOMPLETE
RCA_02_ROOT_CAUSE_COVERAGE_ACCEPTED: NO
ARCHITECTURE_DECISION: COMBINED_PINNED_OWNER_SERVICE_ANTI_ROLLBACK_TRANSACTION_IPC_REDESIGN
V0_4_TARGET_MODE: SHADOW_REFERENCE_ONLY
TARGET_V0_3_MUTATION: 0
REAL_GUI_ACTION_COUNT: 0
EXTERNAL_WRITE_BY_ARCHITECTURE_REVIEW: 0
LIVE_GUI_CAPABILITY: NO
PRODUCTION_AUTHORITY: NO
```

```text
FINAL_STATE:
GDM_GUI_EXECUTION_ADAPTER_V0_3_FAILURE_TAXONOMY_COMPLETE
GDM_GUI_EXECUTION_ADAPTER_V0_4_ARCHITECTURE_DECISION_READY
STOP_FOR_HUMAN_CEO: YES
```

No line in this handoff is an authority promotion or an implementation
authorization. Human CEO approval is required before any v0.4 build, transport,
or change in the shadow-only boundary.
