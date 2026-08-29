# Spec 03 — Atomic approval transaction and total recovery

**Closes:** `FT-025` `FT-026` (RCA-02, RCA-03)
**Status:** `SHADOW_REFERENCE_ONLY`.

## The v0.3 defect, stated exactly

The approval record and the lifecycle transition were two independent durable
appends. Killing the process between them left a durable approval with no
lifecycle binding; approvals accumulated for one lifecycle; several restart
states had no defined outcome at all.

## The v0.4 transaction

```
  dispatch   durable ATTEMPTED marker for this idempotency key
             (before ANY authority object is minted)
  Phase A    BEGIN IMMEDIATE; validate; write the PREPARED intent carrying the
             exact (from_sequence, from_head, to_sequence, new_head) and the
             whole resolved payload; COMMIT; fsync.
  Phase B    Advance the EXTERNAL WITNESS from (from_*) to (to_*).
             ---- THIS IS THE COMMIT POINT ----
  Phase C    BEGIN IMMEDIATE; apply the effects; advance the store sequence;
             mark the intent COMMITTED; enqueue the response in the durable
             outbox; COMMIT.
  publish    write the response frame, then mark the outbox row delivered.
```

Nothing is published before Phase B. The commit point is **outside** the store,
so recovery never has to ask the store whether it committed.

## Replay determinism

Every mutating operation resolves **all** non-determinism — identifiers,
timestamps, evidence bodies, adapter records — *before* Phase A and embeds it
in `payload_json`. `_apply_intent` reconstructs the committed effect from the
payload alone. No closure, in-memory object or wall-clock read participates,
which is exactly what makes `ROLL_FORWARD` deterministic across a **real
process restart** rather than only across an in-process retry.

## Total recovery

| Durable state | Witness | Disposition |
|---|---|---|
| no in-flight row, nothing undelivered | — | `CLEAN` |
| no in-flight row, undelivered outbox row | — | `ROLL_FORWARD` (republish) |
| `ATTEMPTED` | — | `ROLLBACK` |
| `PREPARED` | still at `from_*` | `ROLLBACK` |
| `PREPARED` | at `to_*` | `ROLL_FORWARD` (apply + publish) |
| `PREPARED` | anywhere else | `RECONCILIATION_REQUIRED` + quarantine |
| database unreadable | — | `QUARANTINE` |
| witness record unreadable | — | `QUARANTINE` |
| bootstrap epoch the witness did not open | — | `FATAL_STOP` |

There is no branch that treats an ambiguous record as approved.

## Structural guarantees

* `approvals.lifecycle_id` is `NOT NULL UNIQUE` — the database itself refuses a
  second approval for one lifecycle, so accumulation is impossible rather than
  merely unlikely.
* `intents.idem_key` is the primary key — a retried request republishes from
  the outbox and never re-mints.
* The service is a single writer and serves requests strictly one at a time to
  completion, so re-approval is serialised by construction.
