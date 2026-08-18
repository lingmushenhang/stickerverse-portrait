# GDM_CROSS_PROJECT_ISOLATION_CONTRACT_v0.2

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-02
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
PARENT: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md

---

## 1. Transport repository declaration (Gate 4)

The repository `stickerverse-portrait`
(github.com/lingmushenhang/stickerverse-portrait) is:

```
TRANSPORT_REPOSITORY_ONLY
```

It is NOT: GDM_CANONICAL_AUTHORITY, GDM_PROVENANCE_AUTHORITY,
P4_CRITERIA_AUTHORITY.

It carries packages between machines and reviewers. Presence of a file in this
repository — including this very package and the preserved v0.1 package —
confers zero authority. A correct GDM filename at a transport path is still
transport, not authority (regression case R09).

## 2. Enforcement

The boundary rejects TRANSPORT_REPOSITORY_NOT_AUTHORITY when any of the
following claims the transport repository:

- a binding's CANONICAL_REPOSITORY_ID (variant A, case R05)
- a manifest entry's CANONICAL_REPOSITORY_ID — a poisoned manifest entry is an
  invalid entry (variant B, case R06)
- a binding or entry CANONICAL_ROOT / CANONICAL_PATH under a transport path
  prefix (case R09)
- a governance record's REPOSITORY_ID or SOURCE_PATH (P4 / closure records)

Transport identity forms rejected (id match): `stickerverse-portrait`,
`lingmushenhang/stickerverse-portrait`,
`github.com/lingmushenhang/stickerverse-portrait`,
`https://github.com/lingmushenhang/stickerverse-portrait`.
Transport path prefix rejected: `/home/user/stickerverse-portrait`
(boundary-anchored and normalized via posixpath.normpath, so `..`-segment
paths resolving into the transport tree are caught and sibling names like
`...-portraitX` are not falsely matched). The repository-id gate is the
PRIMARY defense; the path-prefix check is defense in depth — string-level
path checks cannot see symlinks or alternate mounts, which is one reason
repository identity, not path shape, is the authority test.

## 3. Scope rule

All files outside the exact v0.2 package
(`GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/`) and its explicit test fixtures
are OUT_OF_SCOPE for this mission. The preserved v0.1 package is historical
evidence, read-only, and not authority. A source is consumable only when its
repository identity, root, path, SHA, and provenance all match a validated
strict-manifest entry (GDM_STRICT_AUTHORITY_MANIFEST_CONTRACT_v0.2.md).

Required: CROSS_PROJECT_AUTHORITY_ESCALATION = 0 — emitted directly by the
Gate 9 suite as its umbrella counter, which subsumes
UNRELATED_REPOSITORY_ARTIFACT_CONSUMED = 0: every transport/foreign-repository
case (R05, R06, R09) is counted under it and pinned by an exact
decision + reason assertion.

INDEPENDENT_QA_REQUIRED. No self-approval. P4 = FROZEN.
