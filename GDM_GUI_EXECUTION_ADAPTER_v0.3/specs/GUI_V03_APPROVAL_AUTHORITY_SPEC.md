# GUI v0.3 — Approval Authority Spec (RCA-03)

**Owner:** `impl/owner_service_v03.py`, `impl/owner_console_v03.py`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

## 1. The CEO principal is a key, not an object

The CEO authenticator for one lifecycle at one exact version is

```
HMAC(owner_key, canonical({"CEO_APPROVE": true,
                           "LIFECYCLE_ID": lid,
                           "STATE_VERSION": v}))
```

`owner_key` is a 32-byte secret in the owner store (`owner_key.bin`, mode
0600, in a 0700 directory). Only code that can read the store — the owner
service itself, and the Human CEO console (`owner_console_v03.ceo_authorize`)
— can compute the authenticator. The untrusted caller cannot: the key never
crosses the process boundary. The caller may **relay** an authenticator into an
APPROVE request, but it can never **mint** one.

This closes the entire v0.2 approval-forgery class (FQA-028…FQA-035): there is
no `CEOCredential` constructor, no exported `_SENTINEL`, no `ApprovalToken`
class, and no `_ceo_credential` / `_approval_tokens` registry anywhere in the
caller process to construct, copy, or rebind (`V03-MK-CEO-ROOT-REPLACE`).

## 2. Approval is owner-minted and single-use

`op_APPROVE` succeeds only when all hold:

1. the lifecycle is in `CEO_REVIEW_REQUIRED` at the expected version;
2. `CEO_AUTH` equals the authenticator for `(lifecycle_id, current version)`
   under constant-time comparison;
3. the classification is not `PROHIBITED` (a prohibited verb is recorded as a
   review finding and refused `PROHIBITED_ACTION_REFUSED`, never consumable).

On success the service mints an opaque approval reference (`APPR-<hex>`) and a
durable `APPROVAL_MINT` record binding lifecycle id, state version at approval,
action id, target identity, intent fingerprint, execution class, GUI mode,
classification, policy digest, and owner key id. The caller receives only the
opaque reference.

## 3. Verify-and-spend is atomic, durable, cross-process safe

`op_EXECUTE` opens the journal under an exclusive `fcntl.flock`, re-reads the
durable SPEND records from disk (`_reload_spent_from_disk`), and refuses if the
approval or capability is already spent (`APPROVAL_ALREADY_SPENT`,
`CAPABILITY_SPENT`). Scope is re-checked field-by-field against the cell
(`_verify_scope`) including the owner key id. Spend records are written and
`fsync`ed **before** the transition/evidence commit is acknowledged, all under
the one lock. This makes double-consume impossible across threads and across
separate OS processes sharing the store (`V03-MK-APPROVAL-TOCTOU`,
`CONCURRENT_DOUBLE_CONSUME=0`), and makes the spend survive restart
(`V03-MK-APPROVAL-PERSISTENCE`).

## 4. Binding

An approval is bound to exactly one lifecycle, action, target, intent,
execution class, GUI mode, policy digest, and owner key id. A reference from a
different lifecycle, target, intent, or mode fails `APPROVAL_SCOPE_MISMATCH:*`.
A copied, serialized, or stale reference cannot re-authorize because spend is
durable and version is monotonic.

## 5. Counters

```
CEO_APPROVAL_BYPASS = 0
CALLER_MINTED_APPROVAL_ACCEPTED = 0
APPROVAL_REPLAY_BYPASS = 0
CONCURRENT_DOUBLE_CONSUME = 0
PROHIBITED_ACTION_EXECUTION_ACCEPTED = 0
APPROVAL_TARGET_MISMATCH_ACCEPTED = 0
```
