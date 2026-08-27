# GUI v0.2 — Evidence Model Redesign Spec (RC-05)

**Domain:** `EVIDENCE_MODEL_REDESIGN`
**Implements:** `impl/gui_owner_v02.py` (`_mint_evidence_locked`,
`verify_evidence`, `verify_pair_bodies`, `_content_evidence_id`,
`EvidenceRecord`).
**Closes:** F-044–F-055, root cause RC-05.

## Closed schema, owner-produced

Every authoritative evidence record is an owner-produced immutable
`EvidenceRecord` with a closed, exact-type schema:

```
EVIDENCE_ID, ACTION_ID, TARGET_IDENTITY, INTENT_FINGERPRINT, EXECUTION_CLASS,
GUI_MODE, PHASE, PRE_STATE, POST_STATE, EVIDENCE_SEQ, SIMULATED,
AUTHORITY_EFFECT, CREATED_AT, PRODUCER_IDENTITY, POLICY_DIGEST,
SURFACE_DIGEST, SURFACE_SUMMARY, SCHEMA_VERSION
```

`EVIDENCE_ID` is **content-derived** by a keyless digest over the body
(excluding the ID itself), so a caller cannot supply an arbitrary or
duplicated ID; anyone can recompute and check it (`_content_evidence_id`,
kills `M-EVID-CONTENT-ID`, closes F-046–F-048, F-053, F-054). `CREATED_AT`
is a canonical `YYYY-MM-DDTHH:MM:SSZ` timestamp paired with a monotonic
owner `EVIDENCE_SEQ`. `GUI_MODE` must be an exact enum value; a numeric or
wrong-type mode is refused (F-049–F-052).

## Provenance and immutability

Records are HMAC-signed with the owner key and identity-registered.
`verify_evidence` recomputes the canonical bytes, compares to the stored
bytes, and checks the MAC — a tampered record or a caller-minted record is
refused (`R-EVIDENCE-CALLER-AUTHORITY`, `MK-EVID-MAC`). `body()` returns a
frozen view; mutating a caller copy cannot mutate the authoritative record.

## Complete pair binding

`verify_pair_bodies` binds action, target, intent, execution class, GUI mode,
policy generation, producer and schema across BEFORE/AFTER, enforces phase
order, monotonic `EVIDENCE_SEQ`, non-reversed timestamps, distinct IDs, and
content-derived IDs (`R-EVIDENCE-PAIR-mode`, `R-EVIDENCE-PAIR-timestamp`,
`R-EVIDENCE-DUPLICATE-ID-00..02`, `MK-EVID-PAIR-PHASE`,
`MK-EVID-TIME-REVERSAL`).

## Evidence is never authority

`promote_to_authority` exists and **refuses**, so "GUI evidence is not GDM
authority" is an observable refusal, not an absence:

```
GUI_EVIDENCE = NOT_GDM_AUTHORITY
AUTHORITY_EFFECT = NONE
AUTHORITY_EFFECT_FROM_GUI_EVIDENCE = 0
CALLER_MINTED_EVIDENCE_ACCEPTED = 0
GUI_EVIDENCE_MUTATION_BYPASS = 0
EVIDENCE_FIELD_BINDING_BYPASS = 0
DUPLICATE_EVIDENCE_ID_ACCEPTED = 0
```
