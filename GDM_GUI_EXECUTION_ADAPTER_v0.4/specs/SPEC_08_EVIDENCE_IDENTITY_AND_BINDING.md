# Spec 08 — Evidence identity, schema and binding

**Closes:** `FT-035` `FT-040` `FT-041` `FT-042` (RCA-07)
**Status:** `SHADOW_REFERENCE_ONLY`. `GUI_EVIDENCE = NOT_GDM_AUTHORITY`.

## Schema

Twenty-two required fields, all bound, including the two the v0.3 schema
omitted: `OWNER_PROCESS_IDENTITY` (FT-042) and `EVIDENCE_SCHEMA_VERSION`
(FT-040), plus `SIMULATED` and `AUTHORITY_EFFECT` which FT-041 mutated.

`EVIDENCE_ID = "EV-" + digest("GDM-GUI-V04-EVIDENCE-ID", canonical(body))[:40]`
— the identifier **is** a digest over the whole body, so no field can be
changed while keeping the id.

## Acceptance

Identity comes from the **owner store**, not from the document. A presented
record is accepted only if it is byte-identical to a registered record (same
key set, same values, same types) *and* every authority binding re-derived from
owner facts holds: producer and owner process identity, policy digest,
`SIMULATED is True`, `AUTHORITY_EFFECT == "NONE"`, both schema versions, a real
calendar timestamp inside the trusted clock band, a legal `PRE_STATE ->
POST_STATE` edge, a `SURFACE_DIGEST` that matches its summary, the id-digest
binding, and the lifecycle binding with five fields matched against it.

Measured: **all 22 fields are individually load-bearing** — mutating any one of
them alone breaks acceptance.

## Pairs

A `BEFORE`/`AFTER` pair must be two distinct registered records with correct
phases, the same action, lifecycle, target and fingerprint, and strictly
increasing evidence sequence and state version. A reversed pair is refused.

## Promotion

`op_PROMOTE_TO_AUTHORITY` **always** refuses
(`EVIDENCE_PROMOTION_REFUSED:GUI_EVIDENCE_IS_NOT_GDM_AUTHORITY`). There is no
accepting branch, no flag, and no document that reaches one. Verification
results carry `GDM_AUTHORITY: false` explicitly.

## Trusted time

`is_canonical_timestamp` performs strict **calendar** validation by
constructing a real `datetime` (FT-001: `2026-02-31T00:00:00Z` passed v0.3's
range-only check), and the owner additionally requires the year to fall inside
a trusted band. The band is a reference stand-in for an authenticated time
source and is documented as such.
