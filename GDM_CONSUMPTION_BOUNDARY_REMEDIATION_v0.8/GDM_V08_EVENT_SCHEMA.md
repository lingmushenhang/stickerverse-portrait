# GDM_V08_EVENT_SCHEMA (frozen)

REQUIRED_HANDOFF_OUTPUT: 1 of 7 (v0.8 handoff section 12)
IMPLEMENTS: handoff 6 (event identity), 7 (decision binding), 9 (timestamps)
IMPLEMENTATION: impl/ledger_v08.py

This schema is FROZEN. There are NO optional binding-envelope fields.

---

## 1. Identity layers (handoff 6.1) — never substituted for one another

| Identity | Scope | Rule |
|---|---|---|
| LEDGER_ID | one durable history | owner-issued, part of every event digest; never reused across forks/epochs |
| EVENT_ID | one event | exact non-empty str, unique within the ledger; duplicate refused at append and on reload |
| DECISION_ID | one authority snapshot | one ID → one immutable fingerprint + tuple |
| ATTEMPT_ID | one transport attempt | one attempt → exactly one terminal outcome |
| REQUEST_ID | one boundary request | idempotency key; a repeat returns the prior committed event, never a second |
| EVIDENCE_ID | one audit commitment | in the carried audit commitment store |

An identifier is not authority. It is evidence only when it is in the
canonical event bytes, bound to LEDGER_ID, and covered by an authenticated
checkpoint.

## 2. Mandatory event envelope (handoff 6.2) — complete on EVERY event

```
SCHEMA_VERSION      GDM_V08_AUTHENTICATED_EVENT_LEDGER/1
LEDGER_ID, LEDGER_EPOCH
SEQ                 authoritative order, 0-based, contiguous
EVENT_ID, EVENT_TYPE
DECISION_ID, DECISION_FINGERPRINT
TARGET_TUPLE { REMOTE, BRANCH, TARGET_COMMIT, TARGET_PARENT,
               PACKAGE_SHA, TRANSPORT_MANIFEST_SHA, ACTION_SCOPE }
ACTOR_ID, ACTOR_ROLE
AT, RECORDED_AT     canonical UTC (section 4)
REQUEST_ID
PAYLOAD             type-strict; ATTEMPT_ID here when attempt-related
PREV_EVENT_DIGEST, EVENT_DIGEST
```

A missing envelope member is `MISSING_DECISION_BINDING` — never skipped,
defaulted, inferred or normalized because the v0.7 event type "did not use
that field". Applies to DECISION_BOUND, LOCAL_TRANSPORT_PREPARATION,
PUSH_ATTEMPT, PUSH_FAILURE, PUSH_SUCCESS, REMOTE_BRANCH_CREATION,
REMOTE_OBSERVATION, QA_CONSUMPTION alike.

## 3. Event commitment (handoff 5.2)

```
EVENT_DIGEST = SHA256( "GDM-V08-EVENT" || canonical(ENVELOPE_WITHOUT_DIGEST) )
```

The digest commits the COMPLETE envelope — a superset of the Codex-named
fields (LEDGER_ID, SEQ, EVENT_ID, EVENT_TYPE, DECISION_FINGERPRINT,
TARGET_TUPLE, PAYLOAD, PREV_EVENT_DIGEST) plus ACTOR_ID/ROLE and AT/RECORDED_AT.
REQUEST_ID and EVENT_DIGEST itself are excluded (the first is an idempotency
key, the second is the output). Canonical encoding is one frozen JSON form
(sorted keys, no whitespace, UTF-8, ASCII-safe), applied only to
type-validated data so no caller serializer, field omission, alias, coercion
or key order can affect the committed bytes. See V08-BUILDER-01 in the
conformance report for why the full envelope, not the literal field list, is
committed.

## 4. Timestamps (handoff 9) — semantic type

`AT` and `RECORDED_AT`: exactly `YYYY-MM-DDTHH:MM:SSZ`, requiring exact str,
shape match, strict Gregorian/clock parse, and canonical round-trip. Current
authoritative events reject missing/malformed/impossible/non-UTC/future
values at append — never substitute the clock, never store UNKNOWN as valid.
Chronology (handoff 9.2): DECISION_BOUND ≤ PREPARATION ≤ ATTEMPT ≤
FAILURE/SUCCESS ≤ BRANCH ≤ OBSERVATION ≤ QA_CONSUMPTION, with SEQ the
authoritative tie-breaker; an inversion is a measured CHRONOLOGY_VIOLATION.

## 5. Strict identity typing (handoff 6.3)

Identifiers, target strings, hashes and timestamps require exact built-in
str. bool, numeric strings, str subclasses, mutable mappings and sentinels
are rejected before any attacker-controlled `__hash__`/`__eq__`/encode/bool
runs. ATTEMPT_LIMIT is an exact bounded int (1..100).
