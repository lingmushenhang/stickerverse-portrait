# GUI v0.2 — Approval Authority Redesign Spec (RC-03, RC-04)

**Domain:** `APPROVAL_AUTHORITY_REDESIGN`
**Implements:** `impl/gui_owner_v02.py` (`approve`, `_verify_and_spend_locked`,
`CEOCredential`, `ApprovalToken`, the HMAC-chained journal).
**Closes:** F-027–F-037, root causes RC-03 and RC-04.

## Owner minting only

There is **no public `OwnerAuthority` constructor** and no approver-string
path. The owner boundary is private (`_OwnerBoundary`), reached only through
the facade closures captured at import. The CEO approver is a single-custody
opaque `CEOCredential` claimed once via `claim_ceo_credential()`; a second
claim is refused, and the literal string `"HUMAN_CEO"` can never mint
authority. A caller cannot construct a `CEOCredential`, `ApprovalToken`, or
`ShadowAdapterCapability` that the owner will honour, because every owner
object is `_SENTINEL`-gated at construction **and** identity-registered, and
authority checks compare by object identity, not by shape.

## Token binding

`approve()` mints an `ApprovalToken` whose owner-MAC'd body binds:

```
APPROVAL_ID, APPROVAL_NONCE, ACTION_ID, TARGET_IDENTITY, INTENT_FINGERPRINT,
EXECUTION_CLASS, GUI_MODE, ACTION_CLASSIFICATION, REQUIRED_PRE_STATE,
POLICY_DIGEST, OWNER_KEY_ID, APPROVED_BY_CREDENTIAL_ID, APPROVED_AT,
SINGLE_USE = True, SCHEMA_VERSION
```

A `PROHIBITED` classification is recorded as a review finding and no
consumable token is minted (`MK-APPROVE-PROHIBITED`).

## Durable, atomic, single-use spend

Spend state is an append-only, HMAC-chain-verified journal
(`journal.jsonl`). A nonpersistent authority cannot be constructed, so
"single use" is never merely nominal. `_verify_and_spend_locked` is one
atomic transaction under the owner `RLock` **and** an exclusive
`fcntl.flock` on the journal:

```
open+flock(LOCK_EX)
  verify token identity + provenance MAC
  verify OWNER_KEY_ID, APPROVED_BY_CREDENTIAL_ID
  verify every scope field against the live cell
  refuse if classification is PROHIBITED
  re-read the journal on disk; refuse if APPROVAL_ID already SPENT
  append + fsync the SPEND record
flock(LOCK_UN)
```

A crash before commit leaves the token unspent; a committed spend can never
be replayed, including from a fresh owner instance after a process restart
(`simulate_process_restart` rebuilds the spent set from the journal). A
corrupt or MAC-broken journal sets `STORE_POISONED` and every consume fails
closed.

## Enforced counters (measured 0)

```
CEO_APPROVAL_BYPASS = 0
CALLER_MINTED_APPROVAL_ACCEPTED = 0
NON_CEO_APPROVER_ACCEPTED = 0
APPROVAL_REPLAY_BYPASS = 0
PROCESS_RESTART_REPLAY = 0
CONCURRENT_DOUBLE_CONSUME = 0        (exactly one of two racing consumes wins)
APPROVAL_TARGET_MISMATCH_ACCEPTED = 0
APPROVAL_INTENT_MISMATCH_ACCEPTED = 0
APPROVAL_MODE_MISMATCH_ACCEPTED = 0
APPROVAL_STATE_MISMATCH_ACCEPTED = 0
```

## Direct regressions

`R-APPROVAL-CALLER-*` (4), `R-APPROVAL-REPLAY-NO-PERSIST-00..03`,
`R-APPROVAL-CONCURRENT-REPLAY`, `PROCESS-RESTART-REPLAY`,
`R-APPROVAL-FAKE-REGISTRY`, `R-APPROVAL-FAKE-CAPABILITY`, plus isolation
killers `MK-APPROVAL-SPENT-CHECK`, `MK-APPROVAL-DISK-REPLAY`,
`MK-APPROVAL-OWNER-KEY`, `MK-APPROVAL-SCOPE`, `MK-CEO-CRED-IDENTITY`.
