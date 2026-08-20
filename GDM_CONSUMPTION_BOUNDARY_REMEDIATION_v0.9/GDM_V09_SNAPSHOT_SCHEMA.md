# GDM_V09_SNAPSHOT_SCHEMA (frozen)

REQUIRED_HANDOFF_OUTPUT: 1 and 3 of 10 (handoff section 9)
IMPLEMENTS: handoff 6.2 (one immutable VerifiedLedgerSnapshot), 6.4
IMPLEMENTATION: `impl/evidence_core_v09.py`

FROZEN. No binding-envelope field is optional.

---

## 1. Why a snapshot, not a ledger object

v0.8 reconciliation had TWO sources of truth: cryptographic validity from
persisted directory A, semantic validity from in-memory ledger B, joined by
nothing. Codex reproduced `authenticated=true, acceptable=true, findings=[]`
with A and B unrelated.

v0.9 has exactly one. `verify_and_load(directory, owner_context, ledger_id,
epoch) -> (report, VerifiedLedgerSnapshot | None)` builds the snapshot from
the exact bytes read and verified once. Lifecycle, binding, chronology,
reference resolution, accounting and summary comparison consume ONLY that
snapshot. There is deliberately no API parameter anywhere that accepts a
caller-owned event list — regression `V09AC-R01` asserts the absence.

## 2. What a snapshot represents

"What was verified", not "what data exists". It therefore carries the
verification context that produced it:

| Field | Meaning |
|---|---|
| `ledger_id`, `epoch` | the identity the verification was performed AGAINST |
| `event_count`, `last_seq` | the verified event range |
| `last_event_digest` | the verified head identity |
| `checkpoint_digest` | the authenticated commitment covering that head |
| `witness_generation` | the EXTERNAL current-head generation it matched |
| `snapshot_digest` | H over all of the above — one value binding range, head, commitment and witness context |
| `verified_at` | trusted time at verification |

`events()` returns deep copies; the internal tuple is never exposed. There
is no setter, no append, no reset.

## 3. Report contract

Every report carries `status`, `authenticated`, `structurally_verified`,
`acceptable`, `policy_ratified`, `event_count`, `findings`,
`snapshot_digest`, `checkpoint_digest`, `witness_generation`, and the frozen
constants `AUTHORITY_EFFECT=NONE`, `LIVE_GDM_AUTHORITY_BINDING=BLOCKED`,
`ROOT_AUTHORITY_PROVENANCE_GAP=YES`, `P4=FROZEN`.

- `authenticated=true, acceptable=false` is the required outcome for a
  cryptographically sound but semantically invalid snapshot (handoff 6.2).
- `structurally_verified` and `acceptable` are separate on purpose:
  acceptance additionally requires a RATIFIED owner policy (section 5).
- Unverifiable count is `None`, never the numeric fact `0` (handoff 6.3).

## 4. Decision and event commitment (handoff 6.4)

The persisted `DECISION_BOUND` payload contains the COMPLETE canonical
decision snapshot (14 frozen fields). Replay recomputes the fingerprint from
those bytes and requires `event.DECISION_ID == snapshot.DECISION_ID`,
`event.DECISION_FINGERPRINT == H(canonical snapshot)`, and
`event.TARGET_TUPLE == tuple derived from that snapshot`.

`EVENT_DIGEST = H("GDM-V09-EVENT" || canonical(envelope minus EVENT_DIGEST))`

Every authoritative field is inside: `LEDGER_EPOCH`, `REQUEST_ID` (the v0.8
commitment gap), both actors, both timestamps, the complete target tuple,
the closed payload carrying every cross-event reference ID, and the
predecessor digest. Only `EVENT_DIGEST` itself is excluded, because it is
the output. `V09AC-L05` mutates each field individually, `REQUEST_ID`
included, and requires rejection for all 13.

## 5. The policy gate

`acceptable=true` requires BOTH structural verification AND
`owner_context.ratified`. An unratified-but-complete policy leaves
`status=VERIFIED`, `structurally_verified=true`, `acceptable=false`, and the
finding `POLICY_NOT_RATIFIED`. This is deliberate: handoff 11 lists seven
owner decisions, six of which are unrecorded, and no Builder result may
stand in for them. Regression `V09X-POL` asserts it.
