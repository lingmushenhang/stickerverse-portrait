# GUI Approval Token Model v0.1

Rule 1: `APPROVED_FOR_SINGLE_ACTION` must be single-use.
Rule 2: no approval token may be replayed.

## Token shape

| Field | Purpose |
|---|---|
| `APPROVAL_ID`, `APPROVAL_NONCE` | identity; the durable spend key is derived from these two |
| `INTENT_FINGERPRINT` | binds the token to EXACTLY one action |
| `TARGET_ID`, `EXECUTION_CLASS`, `GUI_MODE` | scope |
| `ACTION_CLASSIFICATION` | what the CEO was told they were approving |
| `APPROVED_BY`, `APPROVED_AT` | provenance |
| `SINGLE_USE` | must be exactly `True` |
| `ROOT_KEY_ID`, `SCHEMA` | mint binding |

The token is a `_SealedRecord`: immutable, HMAC-signed by the owner root, and
registered in the owner mint registry by object identity.

## Four independent defences

Each alone has a known bypass, which is why all four are present.

**1 — Owner-minted.** A caller-constructed `_SealedRecord` is refused with
`RECORD_NOT_OWNER_MINTED`, even if it is exactly the right type.

**2 — Not clonable.** A *clone* of a genuine token — same body, same owner
signature, same domain — has a digest that genuinely verifies. The signature
check cannot refuse it. The mint registry can, because the clone is not the
registered object (`V01-RT04`). Reconstruction is the realistic replay
vector once a token has been seen; this is what closes it.

**3 — Scope-bound.** `INTENT_FINGERPRINT`, `TARGET_ID`, `EXECUTION_CLASS`,
`GUI_MODE` and `ACTION_CLASSIFICATION` are each compared **independently**, so
a reviewer sees the exact field that diverged. Changing the verb, the intent
id, the mode or even the payload summary produces a different fingerprint and
the token no longer applies (`V01-R02B`).

**4 — Durably spent.** `record_spend` writes the spend key to an owner-held
file with `fsync` and an atomic rename. `V01-R02A` replays the exact consumed
token against a **brand-new** `OwnerAuthority` over the same file — what a new
process would see — and it is refused with `APPROVAL_TOKEN_ALREADY_SPENT`,
while a genuinely new token still works.

A corrupt spend record fails **closed**: `_load_spent` returns `None` and
`is_spent` reports `True` for everything. Corruption can never re-open a spend.

## Consumption happens at APPROVE, not at EXECUTE

An approval that is verified but never executed is still spent. This prevents
holding a verified-but-unused token and replaying it against a later action.

## Approval does not override rule 7

A prohibited class can be approved *for the record* — so the decision is
visible and auditable — but `consume()` refuses it with
`PROHIBITED_ACTION_CLASS` and **leaves the token unspent** (`V01-RT06`). There
is no argument, flag or capability that makes a prohibited action consumable.

This is the sharpest line in the model: a valid CEO approval is not permission
to send, post, purchase, delete or pay. The adapter refuses its own owner.

## Isolation evidence

`V01-IS04` presents an owner-minted, correctly-scoped, unspent token whose
`SINGLE_USE` flag is `False`. Every other check passes; only the flag check can
refuse. Mutations `MUT-APPROVAL-01..04` remove each defence in turn and are
killed.
