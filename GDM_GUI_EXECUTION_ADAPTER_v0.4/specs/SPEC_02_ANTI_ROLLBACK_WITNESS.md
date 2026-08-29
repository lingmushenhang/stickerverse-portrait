# Spec 02 — External anti-rollback monotonic witness

**Closes:** `FT-013`..`FT-024` (RCA-08)
**Status:** `SHADOW_REFERENCE_ONLY`.

## The v0.3 defect, stated exactly

v0.3 authenticated its journal with an HMAC chain. That proved the presented
snapshot was **well-formed**, not that it was **current**. Twelve copied
pre-execution stores were restored and replayed to `EXECUTED`.

**Integrity is not freshness.** A perfectly authentic old state is still an old
state, and nothing inside a store can tell you the store is the latest one —
because whatever it says about itself was copied along with it.

## The v0.4 rule

Freshness comes from a record held **outside** the thing it protects and keyed
by a secret the protected thing does not contain.

The witness record is
`(OWNER_INSTANCE, RELEASE_DIGEST, POLICY_DIGEST, EPOCH, JOURNAL_SEQUENCE, HEAD_HASH)`,
stored in a supervisor-owned witness root in a different directory from the
store, MACed with a witness key at 0600 that is never written into the store
and never given to the caller.

`ANTI_ROLLBACK_WITNESS_SELF_AUTHENTICATED_ONLY = 0`.

## Refusals

| Presented state vs witness | Refusal |
|---|---|
| sequence lower | `WITNESS_ROLLBACK_REFUSED` |
| sequence higher | `WITNESS_HEAD_FORK_REFUSED:UNWITNESSED_ADVANCE` |
| sequence equal, head different | `WITNESS_HEAD_FORK_REFUSED` |
| unknown owner instance | `WITNESS_UNKNOWN_OWNER` |
| release digest differs | `WITNESS_RELEASE_MISMATCH` |
| policy digest differs | `WITNESS_POLICY_MISMATCH` |
| epoch differs | `WITNESS_EPOCH_MISMATCH` |
| record unreadable or MAC invalid | `WITNESS_RECORD_CORRUPT:*` |

Every one of these quarantines the store. There is no branch that accepts a
state it cannot match exactly.

## What the witness does NOT defend against — measured, not assumed

`CONTRACT-STALE-CHECKPOINT` restores the owner store from an earlier
checkpoint in three shapes and confirms all of them are refused. Two shapes
genuinely regressed the store (journal sequence 16 back to 8) and both were
refused; the third was a no-op after WAL checkpointing and is reported
INAPPLICABLE rather than counted as a pass, because a restore that changes
nothing tests nothing.

`CONTRACT-FULL-SNAPSHOT-RESIDUAL` measures the case the witness **cannot**
refuse, and reports it rather than omitting it:

```text
FULL_SYSTEM_SNAPSHOT_RESTORE_REFUSED: NO
```

A **consistent snapshot of the store AND the witness root together**, restored
together, is accepted: the anchor was captured with the thing it anchors. No
file-based witness can refuse this, and claiming otherwise would be false.

Two things make this precise rather than alarming:

1. **It is not a caller-reachable attack under the production boundary.** It
   requires filesystem access to the supervisor-owned roots (0700/0600). Under
   handoff §3D's separate OS account the untrusted caller has no such access,
   and the attack is simply unavailable to it. Under the *same-UID reference
   deployment* the caller does share the account — so this residual and the
   `SO_PEERCRED` residual in Spec 01 are **the same root cause**, closed by the
   same production control.
2. **Against an actor who already holds owner privileges**, the control is
   handoff §9D's external monotonic witness *service* — state that lives
   somewhere a filesystem snapshot cannot capture. That is a production
   decision this package does not make, and does not pretend to have made.

The witness as built defends the property it claims: a store restored,
truncated, replaced, or copied **independently of its anchor** is refused. It
does not claim to defend against a snapshot that captures both.

## Order of operations at startup

1. bind the transport epoch from the bootstrap (so a quarantined owner can
   still **say** it is quarantined);
2. self-measure the running image;
3. register with the witness and confirm the epoch the supervisor opened;
4. **settle any in-flight transaction first** — its disposition is what the
   witness/prepare comparison says it is, and a pending roll-forward would
   otherwise look like a rollback;
5. only then require the settled store to match the witness exactly.

Running (5) before (4) would quarantine every legitimate roll-forward. The
order is load-bearing.
