# GDM_STRICT_AUTHORITY_MANIFEST_CONTRACT_v0.2

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-02
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
PARENT: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md

---

## 1. Principle (Gate 2)

Authority is enumerated, never discovered. A source is consumable only if it is
explicitly listed in the strict authority manifest with every field below
resolved. There is: no repository scan, no filename discovery, no nearest-name
matching, no fallback classification, and no authority from surrounding
repository files. Lookup is by exact SOURCE_ID only.

## 2. Manifest entry schema (all 12 fields mandatory)

| Field | Constraint |
|---|---|
| SOURCE_ID | unique key; exact-match lookup only |
| CANONICAL_REPOSITORY_ID | resolved; never a transport-only repository |
| CANONICAL_ROOT | resolved; never a transport-repository path |
| CANONICAL_PATH | resolved; must start with CANONICAL_ROOT |
| VERSION | resolved |
| STATUS | ∈ {PASS, CONDITIONAL_PASS, DRAFT, FAIL, BLOCKED}; anything else → UNKNOWN_STATUS_REJECTED |
| QA_RESULT_PATH | resolved |
| QA_RESULT_SHA256 | `^[0-9a-f]{64}$` |
| ARTIFACT_SHA256 | `^[0-9a-f]{64}$`; must equal the hash of the actual bytes |
| PROVENANCE_PATH | resolved |
| PROVENANCE_SHA256 | `^[0-9a-f]{64}$` |
| OBSERVED_AT | resolved |

"Resolved" means: present, a string, and — after stripping surrounding
whitespace and lowercasing — not in the closed sentinel set
{unknown, none, n/a, na, null, missing, tbd, ?, empty string}. Non-string
values of any type (including None, numbers, lists, dicts, bytes) are
sentinels by definition and are type-guarded before any hashing, regex, or
membership test, so they can neither validate nor crash the engine. A
sentinel anywhere invalidates the ENTRY (MALFORMED_AUTHORITY_ENTRY /
UNKNOWN_STATUS_REJECTED / MALFORMED_SHA). Sentinels are rejected before any
comparison — UNKNOWN can never equal UNKNOWN, in any casing (Gate 3;
regression cases R01, R02, R19, R20).

Defect ordering within entry validation: a present-but-unresolvable STATUS
carries its specific reason (UNKNOWN_STATUS_REJECTED) even when other fields
are also defective; all other field defects report MALFORMED_AUTHORITY_ENTRY,
then malformed SHA fields report MALFORMED_SHA.

Engine-internal extension fields: currency and builder state (`stale`,
`superseded_by`, `builder`) ride alongside the 12 schema fields. They are
supplied by the boundary's governance layer, not by consumers. A real
manifest MUST populate them explicitly; the reference implementation treats
their absence as "current / not own build", which is acceptable only because
entries reach the engine exclusively through the validated manifest — this
is flagged for Independent QA review.

## 3. The REAL manifest of this package

```
REAL_MANIFEST_ENTRIES   = 0
AUTHORITY_BINDING_STATE = BLOCKED
```

No durable GDM evidence is reachable from this runtime (transport repository
only; see GDM_CROSS_PROJECT_ISOLATION_CONTRACT_v0.2.md). The real manifest is
therefore EMPTY, and every consumption request against it is rejected with
AUTHORITY_MANIFEST_EMPTY_BLOCKED. No entries were invented (Gate 2). An empty
manifest is BLOCKED — it is never reported as PASS (regression case R11).

Test fixtures use a clearly synthetic manifest under the repository id
`SYNTHETIC://gdm-canonical-test-repo`, which cannot collide with any real
repository identity.

## 4. Fail-closed rejections (Gate 3)

missing status → MALFORMED_AUTHORITY_ENTRY · unknown/malformed status →
UNKNOWN_STATUS_REJECTED · missing authority source → MISSING_PROVENANCE ·
unknown authority source → MISSING_PROVENANCE · missing SHA → MISSING_SHA ·
unknown/malformed SHA → MALFORMED_SHA (never compared) · missing provenance →
MISSING_PROVENANCE / MALFORMED_AUTHORITY_ENTRY · missing repository identity →
MISSING_REPOSITORY_IDENTITY · repository identity mismatch →
REPOSITORY_IDENTITY_MISMATCH.

No implicit default to PASS exists anywhere in the engine.

Required: UNKNOWN_AUTHORITY_ACCEPTED = 0 — emitted directly by the Gate 9
suite as its umbrella counter, which subsumes MISSING_AUTHORITY_ACCEPTED = 0
and MALFORMED_AUTHORITY_ACCEPTED = 0: every missing/malformed-authority case
(T04, T09–T15, T27, T29, T31, T35, R01, R02, R16, R19, R20) is counted under
it and additionally pinned by an exact decision + reason assertion.

INDEPENDENT_QA_REQUIRED. No self-approval. P4 = FROZEN.
