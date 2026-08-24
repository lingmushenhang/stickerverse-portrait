# GUI Evidence Schema v0.1

Rule 4: GUI evidence is evidence ONLY, never canonical GDM authority.
Rule 8: record before/after evidence for every simulated GUI action.

## Record shape

| Field | Notes |
|---|---|
| `EVIDENCE_ID` | derived from intent, phase and capture time |
| `INTENT_ID`, `TARGET_ID`, `EXECUTION_CLASS`, `GUI_MODE` | binding |
| `PHASE` | exactly `BEFORE` or `AFTER` |
| `CAPTURED_AT` | UTC timestamp |
| `SURFACE_SUMMARY` | what the surface looked like |
| `SURFACE_DIGEST` | `sha256(EVIDENCE_DOMAIN, SURFACE_SUMMARY)` |
| `SIMULATED` | must be exactly `True` |
| `AUTHORITY_EFFECT` | must be exactly `NONE` |
| `EVIDENCE_CLASS` | `GUI_OBSERVATION_EVIDENCE_ONLY` |
| `CANONICAL_GDM_AUTHORITY` | must be exactly `NO` |

Each record is owner-minted and HMAC-signed. `verify_evidence` refuses a
record whose digest does not match its own summary (`V01-RT07`), and refuses a
record that claims authority even when it is otherwise perfectly valid
(`V01-RT08`).

## The pair requirement

`VERIFIED` is unreachable without a complete pair. `verify_pair` requires:

- both halves owner-minted and signature-valid;
- `PHASE` exactly `BEFORE` then `AFTER` — supplying them in the wrong order is
  refused (`V01-IS07`);
- identical `INTENT_ID`, `TARGET_ID` and `EXECUTION_CLASS`;
- the `INTENT_ID` matching the lifecycle asking to verify.

It reports `SURFACE_CHANGED` by comparing the two digests, and re-declares
`AUTHORITY_EFFECT: NONE` and `CANONICAL_GDM_AUTHORITY: NO` on the pair itself.

## Promotion is a refusal, not an absence

```python
def promote_to_authority(evidence_record):
    return None, [EVIDENCE_PROMOTION_REFUSED,
                  "GUI_EVIDENCE_IS_NOT_CANONICAL_GDM_AUTHORITY"]
```

This function exists so that rule 4 is something a test can **observe**. An
absent function proves nothing — a reader has to trust that no path exists
anywhere. A present function that always refuses can be asserted (`V01-R04`),
and `MUT-EVID-03` makes it return the record instead and is killed.

## What evidence is not

It is not proof that anything happened outside the process, because nothing
did. `SIMULATED: true` is not a caveat on the evidence — it is the whole
nature of it. A v0.1 evidence record says: *this is what the adapter would
have seen, given the surface description it was handed.*

Simulation fidelity is not claimed. Evidence records the adapter's control
flow, not the behaviour of any real application.
