# GDM_V07_TRUST_STATE_DECISION_SCHEMA (frozen)

REQUIRED_HANDOFF_OUTPUT: 1 of 7 (Codex v0.7 handoff section 8)
IMPLEMENTS: handoff 5.1 (authority vs evidence), 5.2 (immutable decision
snapshot), 5.5 (audit write authority inside the boundary)

This schema is FROZEN for v0.7. A change requires a superseding QA record.

---

## 1. The two domains (5.1)

| Domain | Owner | May do | May never do |
|---|---|---|---|
| AUTHORITY | owner-held GDM decision state (sealed engine capsule; Human CEO decisions) | authorize an action; refuse an action | be minted, extended, replayed or promoted by evidence |
| EVIDENCE | append-only transport + audit records (`transport_events_v07`, the engine's audit commitment store) | report what was attempted, persisted, failed, observed; carry a decision fingerprint for binding | mint a decision, alter its scope, raise its limit, turn transport success into GDM authority |

Enforcement points: `trust_transport_protocol_v07.reconcile()` returns the
constants `AUTHORITY_EFFECT = "NONE"` and
`LIVE_GDM_AUTHORITY_BINDING = "BLOCKED"` for every input; the sealed engine
rejects transport repository identity as authority
(`TRANSPORT_REPOSITORY_NOT_AUTHORITY`).

## 2. The decision snapshot (5.2) — exact types

Constructor: `transport_events_v07.bind_decision(...)`. Every field is
type-strict; ANY non-canonical value makes the snapshot unbindable
(returns `None`) rather than a coerced alias.

| Field | Exact type rule |
|---|---|
| decision_id | `type(x) is str`, non-empty |
| remote | `type(x) is str`, non-empty |
| branch | `type(x) is str`, non-empty |
| target_commit | `type(x) is str`, non-empty |
| target_parent | `type(x) is str`, non-empty |
| package_sha | `type(x) is str`, non-empty |
| transport_manifest_sha | `type(x) is str`, non-empty |
| action_scope | `type(x) is str`, non-empty |
| attempt_limit | `isinstance(x, int) and not isinstance(x, bool) and 1 <= x <= 100` |
| retry_policy | exact str, one of `NO_RETRY_STOP_ON_FAILURE`, `RETRY_ENTITLED` |
| created_at / validity | canonical UTC per the timestamp profile (event `AT`) |

`decision_fingerprint = sha256(canonical_json(all fields above))`.
A str subclass, a bool, a numeric string, `"UNLIMITED"`, a float, or a
mutable substitute yields NO fingerprint. Rebinding a caller-held mapping
after fingerprinting is detected: the validator recomputes the fingerprint
from the recorded decision fields and reports
`DECISION_SNAPSHOT_ALTERED` on mismatch.

## 3. Target-binding rule (AC-02)

`TARGET_TUPLE_FIELDS = (REMOTE, BRANCH, TARGET_COMMIT, TARGET_PARENT,
PACKAGE_SHA, MANIFEST_SHA, ACTION_SCOPE)`

Every preparation, attempt, success, branch event and observation must carry
the decision fingerprint and must exactly match the decision's tuple on
every tuple field it carries. Comparison is canonical and type-strict
(`type(x) is str` on both sides, `==` on exact str only). A mismatch is
`TARGET_TUPLE_MISMATCH`; the chain never validates. Aliases, coercions and
mutable mappings cannot create a match because normalization strips
subclasses at append and the fingerprint covers the canonical values.

## 4. Audit trust state (5.5)

- The boundary owns the append: every authoritative decision is committed to
  the sealed audit commitment store with `RECORD_SEQ`, `PREV_HASH`,
  `RECORD_HASH`, `REQUEST_FINGERPRINT`, decision and reason.
- The store is append-only BY CONSTRUCTION: no reset, clear, delete or
  rewrite operation exists.
- Public readback (`read_committed_audit`) returns deep-copied snapshots;
  `committed_audit_hash()` is the chain head.
- An authoritative result requires caller-sink write acknowledgement AND
  commitment append + readback acknowledgement; failure of either is
  `NO_DECISION` (`AUDIT_SINK_WRITE_FAILED` / `AUDIT_PERSISTENCE_FAILED`),
  never `ALLOW`.
- The published `_decide_inner` name is a GUARD returning
  `REJECT:INTERNAL_DECISION_SURFACE_NOT_SUPPORTED`; the sealed core is
  reachable only through `decide()`. A private name is not an authority
  boundary — so the private name no longer reaches the core at all.
