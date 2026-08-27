# GUI v0.3 — Restart & Recovery Spec

**Owner:** `impl/owner_service_v03.py` (durable store) · **Mode:** `SHADOW_MODE_ONLY`
**Status:** REFERENCE_PROCESS_ONLY.

## 1. The durable owner store

Authority state that must survive a restart lives in an owner-owned store:

- directory created mode `0700`;
- `owner_key.bin` written `O_EXCL` mode `0600`, 32 bytes, `fsync`ed;
- `journal.jsonl`, an append-only, HMAC-chained record log.

The store is the authority of record. A fresh `OwnerService` on the same store
rebuilds all lifecycle state, approval mints/spends, capability mints/spends,
and evidence by replaying the journal (`_load_journal` → `_apply_record`).

## 2. The journal is an HMAC chain

Each record carries `SEQ`, `AT`, and a `MAC` computed as

```
MAC_i = HMAC(owner_key, MAC_{i-1} + 0x1f + canonical(record_i without MAC))
```

with `MAC_0 = "GENESIS"`. On load, the service recomputes the chain; any record
that fails its link, any malformed line, or any missing MAC sets
`self._poisoned = True`. A poisoned store refuses to append
(`AUTHORITY_STORE_POISONED`) rather than accepting a tampered or truncated
history — deletion, rollback, or edit of the durable spend log poisons the
authority instead of granting a fresh approval.

## 3. Restart semantics

- **State**: `op_SNAPSHOT` after restart returns the replayed state and version;
  an old caller-held snapshot is not authority (proved by
  `V03-MK-APPROVAL-PERSISTENCE` and the harness `PROCESS_RESTART_REPLAY=0`).
- **Approval / capability spend**: SPEND records are durable and `fsync`ed
  before the EXECUTE transition is acknowledged, so a spent approval stays spent
  across restart — replay and cross-process reuse both fail.
- **Evidence**: EVIDENCE records replay, so verification after restart still
  resolves owner-minted ids.

## 4. Concurrency across processes

`op_EXECUTE` performs verify-and-spend under an exclusive `fcntl.flock` on the
journal and re-reads SPEND records from disk under the lock
(`_reload_spent_from_disk`) before committing. Two services sharing one store —
threads or separate OS processes — therefore produce at most one successful
consume (`CONCURRENT_DOUBLE_CONSUME=0`), and a spend committed by one is seen
by the other before it commits its own.

## 5. Resyncable framing across a bad frame

A malformed but resyncable frame (zero-length prefix, or a decode error after
the full body was read) becomes a typed refusal and the session continues; a
non-resyncable framing error (short header, oversize claim, truncated body)
emits a best-effort refusal and ends the loop cleanly. Engine health is
preserved: a fresh valid lifecycle completes after any resyncable refusal
(`ENGINE_HEALTH_PRESERVED=YES`).

## 6. Counters

```
PROCESS_RESTART_REPLAY = 0
CONCURRENT_DOUBLE_CONSUME = 0
APPROVAL_REPLAY_BYPASS = 0
ENGINE_HEALTH_PRESERVED = YES
```
