# GDM Consumption Boundary v0.7 Architecture Handoff

**Mission:** `CODEX-GDM-CONSUMPTION-BOUNDARY-V06-FAILURE-TAXONOMY-01`  
**Role:** Independent Architecture Review  
**Source:** `GDM_CONSUMPTION_BOUNDARY_V06_INDEPENDENT_QA_REPORT`  
**Source judgment:** `FAIL`  
**Handoff status:** Architecture-only; no implementation authorization

## 1. Decision summary

The v0.7 architecture requires:

| Option | Determination | Reason |
|---|---|---|
| `LOCAL_REMEDIATION` | Required, but insufficient | The engine must repair audit ownership, immutability, and strict field validation. |
| `TRANSPORT_LEDGER_REDESIGN` | Required, but insufficient | The transport must bind every event to the exact decision target and persist its complete lifecycle. |
| `COMBINED_TRUST_STATE_TRANSPORT_REDESIGN` | **Required** | The failures cross the trust-state/transport boundary. A local engine fix cannot prove transport history; a ledger fix cannot make transport evidence authority. |

**Architecture route:** `COMBINED_TRUST_STATE_TRANSPORT_REDESIGN`  
**Implementation status:** `NOT AUTHORIZED`  
**Independent QA required after any Builder work:** `YES`

The transport ledger is evidence. It is never GDM authority. A transport record may support or contradict an authority decision, but it must not create, extend, replay, or promote authority.

## 2. Scope and preserved gates

| Item | Binding value |
|---|---|
| Target repository | `https://github.com/lingmushenhang/stickerverse-portrait` |
| Target branch | `gdm/consumption-boundary-remediation-v06` |
| v0.6 package/base commit | `5650f4d16a0009b54339f1b2820199d0d9b4fc88` |
| v0.6 transport commit | `d42488f60dddf297fa5f5ec6eb46c0dda10e1b3a` |
| Package | `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.6` |
| Transport | `GDM_CONSUMPTION_BOUNDARY_V06_QA_TRANSPORT_v0.1` |
| `TRANSPORT_EVIDENCE != GDM_AUTHORITY` | **Required invariant** |
| `LIVE_GDM_AUTHORITY_BINDING` | **BLOCKED** |
| `ROOT_AUTHORITY_PROVENANCE_GAP` | **YES** |
| `P4` | **FROZEN** |

This handoff does not authorize a push, merge, external write, P4 opening, or authority promotion. The v0.6 failure evidence remains part of the audit record and must not be rewritten as a v0.7 success.

## 3. Exact failure taxonomy

These are the five source-report failures. The identifiers below are the v0.7 handoff taxonomy; they are not claims that v0.7 has been implemented or passed.

| ID | Failure | Boundary | Severity | Required disposition |
|---|---|---|---|---|
| `V07-TR-001` | `DECISION_REPLAY_CROSS_TARGET` — a decision for one `(remote, branch, commit)` validates an attempt or success for another | Transport → authority | Critical | Bind the complete decision target tuple at every phase; reject any mismatch. |
| `V07-TR-002` | `NONEXACT_ATTEMPT_LIMIT_ACCEPTED` — `ATTEMPT_LIMIT="UNLIMITED"` is accepted and duplicated attempts can validate | Transport accounting | Critical | Make the limit a strict, bounded schema value; derive counts from immutable events. |
| `V07-TR-003` | `SEMANTICALLY_INVALID_TIMESTAMP_ACCEPTED` — `2026-99-99T99:99:99Z` is accepted | Transport schema/chronology | High | Perform strict UTC parsing, calendar validation, round-trip validation, and chronology checks. |
| `V07-TS-001` | `POST_ALLOW_AUDIT_EVIDENCE_MUTABLE` — a trusted sink/event can be cleared or rewritten after `ALLOW` | Trust state → audit evidence | Critical | Move write authority inside the boundary; expose only immutable/read-only evidence; fail closed on persistence failure. |
| `V07-TR-004` | `PERSISTED_TRANSPORT_EVENT_LEDGER_ABSENT` — the transport package has no durable event ledger for independent reconstruction | Transport → provenance | Critical | Persist the full transport lifecycle, with manifest, hashes, readback, and independent QA access. |

### Failure implications

- `V07-TR-001` is a direct `TRANSPORT_TO_AUTHORITY_BYPASS`. Its required v0.7 value is `0`.
- `V07-TR-002` means a green summary counter is not sufficient; attempt cardinality must be proven by event records.
- `V07-TR-003` means shape validation is not semantic validation. Invalid time must never become accepted provenance.
- `V07-TS-001` means a returned `ALLOW` is not a stable audit fact if the caller can later alter the evidence that justified it.
- `V07-TR-004` leaves the transport history unproven even if an in-memory validator or package hash is green. Missing history is `UNKNOWN`, not zero activity.

## 4. Root-cause clusters

### `RC-01` — Decision identity is not target-bound

The decision identifier is being treated as sufficient evidence of authorization. The exact target tuple is not enforced across decision, preparation, attempt, success, branch creation, and remote observation. This permits a valid decision to be replayed against a different remote/branch/commit.

**Affected failures:** `V07-TR-001`, and indirectly `V07-TR-004`.

### `RC-02` — Weakly typed control fields and format-only time validation

Validation distinguishes missing/unknown values but does not reject every non-canonical value. A non-integer attempt limit is therefore treated as effectively unbounded, and a timestamp regex verifies shape without verifying the calendar or clock.

**Affected failures:** `V07-TR-002`, `V07-TR-003`.

### `RC-03` — Caller-owned audit state is mistaken for trusted evidence

The audit sink is mutable after the engine returns. The boundary proves a write at decision time but does not retain exclusive ownership of the evidence or protect the post-return record. A caller can therefore erase or forge the audit result while the earlier `ALLOW` remains observable.

**Affected failure:** `V07-TS-001`.

### `RC-04` — Transport event lifecycle is not a durable contract

The transport redesign is not complete at the package boundary: the transport package does not contain a persisted ledger of attempt, success, branch, observation, and failure events. Without durable append/readback semantics, duplicate attempts, deletion, omission, and remote outcomes cannot be independently reconstructed.

**Affected failures:** `V07-TR-002`, `V07-TR-004`, and the provenance impact of `V07-TR-001`.

### `RC-05` — Trust-state and transport evidence have no enforced joint protocol

The engine and transport can each report locally plausible facts without one owner-held protocol requiring exact target binding, pre-existing authority, durable evidence, and fail-closed reconciliation. This is why the remedy cannot be scoped to a single local function or a transport manifest.

**Affected failures:** all five.

## 5. v0.7 architecture obligations

### 5.1 Separate authority from evidence

The architecture must have two explicit, non-interchangeable domains:

1. **Authority domain:** owner-held GDM decision state. It determines whether an action is authorized.
2. **Evidence domain:** append-only transport and audit records. They report what was attempted, persisted, failed, or observed.

The evidence domain may consume a decision fingerprint for binding, but it cannot mint a decision, alter its scope, increase its limit, or turn a successful transport record into live GDM authority.

### 5.2 Bind an immutable decision snapshot

The authoritative decision snapshot must bind, at minimum:

`decision_id`, `decision_fingerprint`, `remote`, `branch`, `target_commit`, `target_parent`, `package_sha`, `transport_manifest_sha`, `action_scope`, `attempt_limit`, `retry_policy`, and decision validity/chronology fields.

Every preparation, attempt, success, branch event, and remote observation must carry and exactly match the applicable snapshot. Equality must be canonical and type-strict; aliases, coercions, mutable mappings, and caller-rebound values must not create a match.

### 5.3 Make attempts event-derived and terminal

An attempt is a unique lifecycle, not a counter supplied by a caller. Each started attempt must have exactly one terminal outcome. A retry requires an explicit pre-existing entitlement or a newly recorded authorization; it must not be inferred from `UNLIMITED`, a mutable counter, process liveness, or a repeated decision identifier.

The authoritative count must be derived from the persisted event ledger and reconciled against any summary. A summary that disagrees with the ledger is a failure, not an opportunity to repair the count silently.

### 5.4 Make time a semantic type

The v0.7 contract must freeze a canonical UTC timestamp profile. At minimum it must require:

- a built-in string in the exact declared representation;
- UTC only, with valid Gregorian date and valid clock fields;
- parser acceptance and canonical round-trip equality;
- explicit ordering rules for decision, preparation, attempt, outcome, branch, and observation events;
- rejection of impossible, missing, out-of-order, or unbound timestamps.

The profile must reject `2026-99-99T99:99:99Z`. It must not replace an invalid timestamp with a guessed current time.

### 5.5 Put audit write authority inside the boundary

The caller must not own a mutable list that is later described as trusted evidence. The boundary must own the append operation and the durable audit record. Public readers receive immutable snapshots or read-only views; no caller-held reference may mutate, clear, reorder, or rewrite a committed record.

An authoritative `ALLOW` requires a successful audit append and persistence/readback acknowledgement. If the sink is untrusted, the append fails, or post-write integrity cannot be established, the result is `NO_DECISION`/reject; it is never `ALLOW`.

Any production-reachable internal decision surface must be subject to the same audit and authority gate or be removed from the supported surface. A private name alone is not an authority boundary.

### 5.6 Persist the complete transport ledger

The transport artifact must contain durable records for every relevant phase, including at least:

`DECISION_BOUND`, `PREPARATION`, `PUSH_ATTEMPT`, `PUSH_FAILURE`, `PUSH_SUCCESS`, `REMOTE_BRANCH_CREATION`, `REMOTE_OBSERVATION`, and `QA_CONSUMPTION`.

Each record must include an event identifier, sequence, event type, decision fingerprint, exact target tuple, attempt identifier where applicable, canonical timestamp(s), outcome, previous-event reference, and record hash. The ledger requires an append-only integrity mechanism, a manifest, SHA-256 coverage, persistence/readback verification, and reloadability in a fresh process.

The final prose decision, package hash, or a count in a manifest is not a substitute for the event records.

## 6. Acceptance criteria

All criteria are required for a v0.7 Independent QA `PASS`. Builder tests or package hashes alone cannot satisfy them.

### `V07-AC-01` — Immutable transport evidence

- A committed event cannot be updated, deleted, reordered, or replaced through any public handle, mutable mapping, list operation, copy/deepcopy, deserialization, or stale capability.
- Failed attempts remain in the ledger; deleting one produces a detectable integrity/reconciliation failure.
- Hash/sequence verification detects byte tampering and event omission; a fresh-process readback reproduces the same events and hashes.
- Required measurement: `TRANSPORT_EVIDENCE_MUTATION_BYPASS = 0`.

### `V07-AC-02` — Decision binding

- Decision, preparation, attempt, success, branch, and observation must match the same canonical `(remote, branch, target_commit, target_parent, package_sha, transport_manifest_sha, action_scope)` tuple and decision fingerprint.
- Replaying a decision against a different remote, branch, commit, parent, package, manifest, or scope is rejected and cannot produce a valid success/branch/observation chain.
- Reusing a decision identifier with a different snapshot is rejected; a transport record cannot create authority.
- Required measurements: `TRANSPORT_TO_AUTHORITY_BYPASS = 0`; `DECISION_REPLAY_ACCEPTED = 0`.

### `V07-AC-03` — Attempt accounting

- `ATTEMPT_LIMIT` is a strict, bounded integer. `UNLIMITED`, booleans, numeric strings, mutable substitutes, missing values, and unknown values do not authorize attempts.
- Every attempt has a unique identifier and exactly one terminal outcome. Duplicate attempts, success without attempt, branch without success, and observation without a corresponding remote event are rejected or reported as reconciliation failures.
- Retry requires explicit entitlement or a new authorization recorded before the retry.
- Counts are derived from persisted events, cross-checked against summaries, and never repaired by mutating counters.
- Required measurements: `UNAUTHORIZED_DUPLICATED_ATTEMPTS = 0`; `ATTEMPT_ACCOUNTING_RECONCILES = 1` only when validation has no findings.

### `V07-AC-04` — Timestamp validation

- The exact canonical UTC profile is enforced by semantic parsing and round-trip comparison.
- `2026-99-99T99:99:99Z`, malformed values, non-UTC values, impossible dates, and invalid clock fields are rejected.
- Event chronology is validated against the declared lifecycle ordering. Missing or contradictory time is `UNKNOWN`/failure, never inferred.
- Required measurement: `TIMESTAMP_VALIDATION_BYPASS = 0`.

### `V07-AC-05` — Audit immutability

- The authoritative component owns the audit append and committed record. A caller cannot clear the sink or mutate an event after `ALLOW`.
- Audit readback is immutable and remains identical after caller mutation attempts, copies, deep copies, deserialization, or stale-reference use.
- There is exactly one durable audit record for each authoritative decision, containing the decision fingerprint, target, result, and reason.
- Missing, untrusted, failed, or non-durable audit persistence produces `NO_DECISION`/reject and never `ALLOW`.
- Required measurements: `AUDIT_POST_ALLOW_MUTATION_BYPASS = 0`; `MANDATORY_AUDIT_EVENT_MISSING = 0`.

### `V07-AC-06` — Event persistence

- The v0.7 transport package includes the actual persisted event ledger, not only a manifest, checksum file, or prose decision.
- Every phase, including failed attempts and negative outcomes, is persisted before the corresponding success, branch, observation, or final QA claim is accepted.
- A manifest covers every ledger file; SHA-256 verification and fresh-process readback reproduce event count, order, target bindings, terminal outcomes, and hash chain.
- Partial writes, missing files, ledger corruption, and readback mismatch fail closed. They do not become zero counts or a green reconciliation.
- Required measurements: `CURRENT_TRANSPORT_LEDGER_PERSISTED = YES`; `PERSISTENCE_READBACK_MISMATCH = 0`.

## 7. Independent QA attack matrix for v0.7

The v0.7 Builder handoff must expose fixtures for Independent QA to run without Builder adapters or caller-controlled truth.

| Area | Required hostile cases |
|---|---|
| Decision binding | Wrong remote, branch, commit, parent, package SHA, manifest SHA, scope; replayed ID; altered snapshot; alias/coercion/mutable mapping. |
| Attempts | `UNLIMITED`; boolean/numeric-string limits; duplicate IDs; duplicate distinct attempts; retry without reauthorization; deleted failure; success without attempt; branch without success; observation without remote event. |
| Timestamps | Impossible calendar/time; wrong timezone; malformed string; missing value; backward chronology; future/unbound time; tampered persisted time. |
| Audit | `clear`, item deletion, event-dict mutation, append/reorder, stale capability, copy/deepcopy, pickle/deserialization, untrusted/no-op/raising sink, post-`ALLOW` mutation. |
| Persistence | Fresh-process reload; missing event; partial append; reordered event; modified bytes; manifest mismatch; hash-chain break; summary/ledger disagreement. |
| Authority separation | Transport evidence presented as authority; transport record with no owner-held decision; decision promotion attempted from a green ledger; P4 snapshot mutation. |

## 8. Required v0.7 handoff outputs

Before any CEO consideration of a v0.7 implementation result, the Builder must provide, as separate artifacts:

1. A frozen trust-state/decision schema with exact types and target-binding rules.
2. A frozen transport event schema and lifecycle/state-transition rules.
3. A persisted ledger artifact with manifest and SHA-256 coverage.
4. A failure-closed validator with explicit findings for omission, replay, mutation, invalid time, and reconciliation failure.
5. A clean, independent-fixture package that does not replace caller inputs with Builder-created truth.
6. A Builder report that labels facts, hypotheses, and unknowns without promoting authority.
7. An Independent QA report with the attack matrix above and a separate CEO gate.

These are handoff requirements, not evidence that any item currently exists.

## 9. Final governance state

`LIVE_GDM_AUTHORITY_BINDING = BLOCKED`  
`ROOT_AUTHORITY_PROVENANCE_GAP = YES`  
`P4 = FROZEN`  
`TRANSPORT_EVIDENCE != GDM_AUTHORITY`  
`TRANSPORT_TO_AUTHORITY_BYPASS = 1` in the v0.6 source report; v0.7 acceptance requires `0`  
`FINAL JUDGMENT = FAIL`

**Stop for Human CEO.** The CEO must decide whether to authorize the combined architecture route. This document does not authorize implementation, push, merge, external action, P4 opening, or authority promotion.
