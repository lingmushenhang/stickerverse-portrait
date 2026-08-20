# GDM_V07_TRANSPORT_EVENT_SCHEMA (frozen)

REQUIRED_HANDOFF_OUTPUT: 2 of 7 (Codex v0.7 handoff section 8)
IMPLEMENTS: handoff 5.3 (event-derived attempts), 5.4 (semantic time),
5.6 (persisted ledger); acceptance criteria AC-01, AC-03, AC-04, AC-06

This schema is FROZEN for v0.7. A change requires a superseding QA record.

---

## 1. Event envelope (every event)

| Field | Rule |
|---|---|
| PHASE | one of the eight lifecycle phases below |
| EVENT_ID | exact non-empty str, unique in the ledger (duplicate → append refused) |
| SEQ | ledger position, 0-based, verified on chain check and reload |
| ACTOR_ID | exact str, else `UNKNOWN` (measured omission) |
| AT | canonical UTC or `UNKNOWN` (measured omission; never guessed) |
| PREV_HASH | hash of the previous event (`GENESIS = 64*"0"` for the first) |
| EVENT_HASH | sha256(PREV_HASH + "|" + canonical_json(event-without-hash)) |

Phase-required fields are unchanged from v0.6 (`REQUIRED_FIELDS`) plus the
v0.7 binding fields: `DECISION_FINGERPRINT` and the target-tuple fields on
every downstream event (a missing binding field is a measured omission).

## 2. Lifecycle and state transitions

```
HUMAN_CEO_DECISION (= DECISION_BOUND)
  └─ LOCAL_TRANSPORT_PREPARATION   (DECISION_ID → the decision)
       └─ PUSH_ATTEMPT             (DECISION_ID + PREPARATION_ID; recorded
          │                         AFTER its decision, chronology checked)
          ├─ PUSH_FAILURE          (exactly-one terminal outcome rule)
          └─ PUSH_SUCCESS          (1:1 to attempt AND decision)
               └─ REMOTE_BRANCH_CREATION (1:1 to success, or explicitly
                  │                       INDEPENDENTLY_MEASURED)
                  └─ REMOTE_OBSERVATION  (read-only; authorizes nothing)
                       └─ QA_CONSUMPTION (AUTHORITY_BINDING_STATUS must be
                                          BLOCKED; measurement only)
```

Ordering rules (validated over semantically known times): decision ≤ attempt;
attempt ≤ its ENDED_AT; attempt ≤ its outcome. Violations are
`CHRONOLOGY_VIOLATION` findings. A decision recorded after the attempt it
authorizes is `DECISION_RECORDED_AFTER_ATTEMPT`.

## 3. Attempts (5.3 / AC-03)

- An attempt is a unique lifecycle with exactly one terminal outcome.
- `ATTEMPT_LIMIT` is a strict bounded int (1..100). `"UNLIMITED"`, bools,
  numeric strings, floats, missing and mutable substitutes authorize ZERO
  attempts (fail closed) and are measured (`NONEXACT_ATTEMPT_LIMIT`).
- Retry after a recorded failure requires `RETRY_ENTITLED` on the decision
  or a NEW decision recorded before the retry.
- Counts are derived only from persisted events (`accounting()`); a summary
  is cross-checked (`summary_reconciles()`) and disagreement is a measured
  failure (`SUMMARY_LEDGER_MISMATCH`), never a silent repair.

## 4. Time (5.4 / AC-04) — canonical UTC profile

Exactly `YYYY-MM-DDTHH:MM:SSZ`, and only when ALL hold:
1. `type(value) is str` (a str subclass is rejected);
2. the shape matches;
3. strict `strptime` parse succeeds (real Gregorian date, valid clock);
4. canonical round-trip equality (`strftime` reproduces the input).

`2026-99-99T99:99:99Z`, `2026-02-30…`, hour 24, non-UTC offsets, and every
malformed value are rejected → recorded `UNKNOWN` + counted
(`TIMESTAMP_REJECTED_COUNT`) + measured as an omission at validation. An
invalid time is never replaced with a guessed current time.

## 5. Durable contract (5.6 / AC-06)

`persist(dir, manifest_created_at)` writes:

| File | Content |
|---|---|
| `transport_events.jsonl` | one canonical JSON object per event, in sequence |
| `TRANSPORT_LEDGER_MANIFEST.json` | format id, event count, genesis, final ledger hash, caller-measured created-at, file list |
| `TRANSPORT_LEDGER_SHA256SUMS.txt` | sha256 of the jsonl and the manifest |

`load(dir)` re-verifies, FAIL CLOSED (raises `TransportLedgerError`): file
hashes vs the SHA file; manifest format and count; per-event SEQ,
PREV_HASH linkage and EVENT_HASH recomputation; final hash vs manifest.
Partial writes, missing files, reordering, byte tampering, deleted events
and manifest lies never become a zero count or a green reconciliation.

`readback_verify(dir)` proves the persisted artifact reproduces the
in-memory ledger: count, order, event bytes, final hash — including from a
fresh process (verified by regression `V7ADV-PER-01`).
