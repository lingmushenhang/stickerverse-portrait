# GDM_V08_LEDGER_SCHEMA (frozen)

REQUIRED_HANDOFF_OUTPUT: 2 of 7 (authenticated-root + external-anchor contract)
IMPLEMENTS: handoff 5 (ledger integrity), 8 (replay prevention)
IMPLEMENTATION: impl/ledger_v08.py (AuthenticatedLedger, verify)

This schema is FROZEN.

---

## 1. Why the v0.7 model failed (V08-LEDGER-001)

v0.7 protected a JSONL file with an in-file hash chain + manifest + SHA
sidecar. An attacker who rewrites the whole artifact re-chains every event,
updates the manifest root and rewrites the sidecar; load() then accepted it.
The sidecar authenticated nothing — the ledger proved itself from its own
mutable bytes.

## 2. Authenticated ledger identity (handoff 5.1)

```
LEDGER_ID           opaque, unique for one history
LEDGER_SCHEMA       GDM_V08_AUTHENTICATED_EVENT_LEDGER/1
LEDGER_EPOCH        owner-issued monotonic epoch
ROOT_KEY_ID         pinned owner-held evidence-signing key id
GENESIS_COMMITMENT  authenticated commitment to the empty ledger
CREATED_AT          canonical UTC
```

LEDGER_ID and LEDGER_EPOCH are in every event and every checkpoint; a copied
event is not portable across ledgers, targets or epochs.

## 3. Authenticated checkpoint (the trust root, handoff 5.3)

On every append the writer issues a checkpoint over:

```
(SCHEMA, LEDGER_ID, LEDGER_EPOCH, ROOT_KEY_ID, FIRST_SEQ, LAST_SEQ,
 EVENT_COUNT, LAST_EVENT_DIGEST, PREV_CHECKPOINT_DIGEST,
 GENESIS_COMMITMENT, CREATED_AT)
CHECKPOINT_DIGEST    = SHA256("GDM-V08-CHECKPOINT" || canonical(body))
CHECKPOINT_SIGNATURE = HMAC-SHA256(ROOT_KEY, CHECKPOINT_DIGEST)
```

The checkpoint chains to its predecessor (`PREV_CHECKPOINT_DIGEST`) and is
stored in an INDEPENDENT append-only anchor (impl `_AnchorStore`, persisted
as `ANCHOR.jsonl`). The trust root is the SIGNED, ANCHORED checkpoint — never
the JSONL bytes. Rewriting the JSONL changes `LAST_EVENT_DIGEST`, which no
longer matches the signed checkpoint, and the attacker cannot re-sign without
`ROOT_KEY`. Deleting/truncating the artifact leaves the anchored sequence
interval unsatisfiable → fail-closed, never a zero-count green ledger.

## 4. Verifier findings (handoff 5.4) — all fail-closed

`EVENT_BYTES_CHANGED`, `EVENT_HASH_CHAIN_BROKEN`,
`CHECKPOINT_SIGNATURE_INVALID`, `CHECKPOINT_DIGEST_MISMATCH`,
`CHECKPOINT_ROLLBACK`, `CHECKPOINT_FORK`, `SEQUENCE_GAP`,
`EVENT_COUNT_MISMATCH`, `LEDGER_ID_MISMATCH`, `LEDGER_EPOCH_REUSE`,
`ANCHOR_MISSING`, `MISSING_DECISION_BINDING`, `TARGET_TUPLE_MISMATCH`,
plus file-presence failures. `verify()` returns
`{acceptable, findings, event_count}` and never raises for a measured
condition.

## 5. Append-only writer authority (handoff 5.5)

One owner-held append capability (`AuthenticatedLedger.append_event`). Public
callers get deep copies and read-only `verify()`; there is no mutable event
list, no reset, no delete. The writer commits event + checkpoint + anchor +
readback before returning. The v0.7 ledgers remain immutable historical
inputs; v0.8 is a new namespace and does not migrate them.

## 6. Replay prevention (handoff 8)

EVENT_ID uniqueness; contiguous monotonic SEQ (no gap/insert/reorder/tail-
replace); one DECISION_ID → one fingerprint+tuple; one ATTEMPT_ID → one
lifecycle with one terminal outcome; one PUSH_SUCCESS → at most one branch;
retry requires RETRY_ENTITLED or a new prior decision; REQUEST_ID idempotency;
cross-ledger/epoch copies fail on identity + checkpoint. Result fields must
equal the bound target (`RESULT_COMMIT_SHA == TARGET_COMMIT`, etc.).

## 7. Threat model and its honest edge (handoff 13 / stated limit)

The attacker reads and rewrites the ledger artifact and anchor file bytes and
calls the public API; the attacker does NOT hold ROOT_KEY. Key custody is an
explicit Human-CEO/architecture-owner decision (handoff 13 unknowns); here the
key is a process-held fixture and a production deployment substitutes the
chosen KMS/HSM without changing the verifier contract. Anyone who can read
this process memory or edit this source can forge a checkpoint — the same
pure-Python edge stated in every prior version, outside the Codex threat
model. Stated, not implied away.
