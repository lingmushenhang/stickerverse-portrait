# GUI v0.3 — Evidence Model Spec (RCA-07)

**Owner:** `impl/owner_service_v03.py` · **Mode:** `SHADOW_MODE_ONLY`
**Status:** REFERENCE_PROCESS_ONLY. **`GUI_EVIDENCE != GDM_AUTHORITY`.**

Evidence is a non-authoritative owner attestation that a Shadow transition
occurred. It is never GDM authority; every record and every verification result
carries `AUTHORITY_EFFECT = NONE` and `GUI_EVIDENCE = NOT_GDM_AUTHORITY`.

## 1. Service-minted identity

Evidence is minted only by the owner service (`_mint_evidence`). The
`EVIDENCE_ID` (`EV-<digest>`) is derived from the canonical body and registered
in the service store; a duplicate id is refused (`EVIDENCE_INVALID:DUPLICATE_ID`,
`DUPLICATE_EVIDENCE_ID_ACCEPTED=0`). `PRODUCER_IDENTITY` is the service
identity `GDM_GUI_V03_OWNER_SERVICE:<key_id>`, not a caller field. `CREATED_AT`
is service-stamped; the caller cannot submit it.

The bound contract is:

```
EVIDENCE_ID ACTION_ID TARGET_IDENTITY INTENT_FINGERPRINT EXECUTION_CLASS
GUI_MODE PHASE PRE_STATE POST_STATE LIFECYCLE_ID STATE_VERSION EVIDENCE_SEQ
SIMULATED(=True) AUTHORITY_EFFECT(=NONE) CREATED_AT PRODUCER_IDENTITY
POLICY_DIGEST SURFACE_DIGEST SURFACE_SUMMARY SCHEMA_VERSION
```

## 2. A self-consistent caller document is not evidence (RCA-07 fix)

`op_VERIFY_EVIDENCE` and `op_VERIFY_PAIR_DOCUMENTS` accept **only owner-minted,
registered evidence ids**. A caller-supplied dictionary — however
self-consistent — is refused `EVIDENCE_INVALID:NOT_OWNER_MINTED`, closing the
v0.2 synthetic-pair acceptance (FQA-047).

## 3. Pair verification binds the full identity

`_verify_pair(before_id, after_id, action_id)` refuses unless:

- both ids are owner-minted and distinct;
- `PHASE` is BEFORE then AFTER;
- action, target, intent, execution class, GUI mode, policy digest, producer,
  and lifecycle all match across the pair;
- `after.EVIDENCE_SEQ > before.EVIDENCE_SEQ` (monotonic);
- **producer binding**: both producers equal *this* service's identity
  (`V03-MK-EVIDENCE-PRODUCER`, closes FQA-047 producer forgery);
- **trusted-clock band**: both `CREATED_AT` fall in the service clock window
  (year 2000–2100) and `after ≥ before` — a future-dated record is refused
  `EVIDENCE_PAIR_INCOMPLETE:TIME_BAND` (`V03-MK-EVIDENCE-FUTURE-TIME`, closes
  FQA-048);
- **legal-edge binding**: BEFORE is exactly `DISCOVERED → OBSERVED` and AFTER
  is exactly `APPROVED_FOR_SINGLE_ACTION → EXECUTED`, so a
  `DISCOVERED → VERIFIED` pair is refused `:AFTER_EDGE`
  (`V03-MK-EVIDENCE-LEGAL-EDGE`, closes FQA-049).

## 4. Evidence never becomes authority

`op_PROMOTE_TO_AUTHORITY` unconditionally refuses `EVIDENCE_PROMOTION_REFUSED`.
There is no path by which GUI evidence is promoted to GDM authority, and no
snapshot, evidence, or verification result ever reports a non-NONE authority
effect.

## 5. Counters

```
GUI_EVIDENCE_MUTATION_BYPASS = 0
EVIDENCE_FIELD_BINDING_BYPASS = 0
DUPLICATE_EVIDENCE_ID_ACCEPTED = 0
AUTHORITY_EFFECT_FROM_GUI_EVIDENCE = 0
GUI_EVIDENCE = NOT_GDM_AUTHORITY
```
