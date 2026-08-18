# GDM_PROVENANCE_CLOSURE_CONTRACT_v0.2

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-02
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
PARENT: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md

---

## 1. Current state

```
ROOT_AUTHORITY_PROVENANCE_GAP = YES   (PRESERVED)
```

Nothing in this package closes, narrows, or reinterprets the gap. The v0.1
Independent QA FAIL does not change the gap; the v0.2 remediation does not
change the gap; passing tests do not change the gap.

## 2. Closure conditions (Gate 5 — all seven, simultaneously)

ROOT_AUTHORITY_PROVENANCE_GAP may become NO only when ALL exist:

1. exact canonical GDM root identity (repository id + root, non-transport)
2. path-bound provenance result
3. provenance result SHA256 match (well-formed, matching actual bytes)
4. Independent QA judgment PASS (path- and SHA-bound record)
5. Human CEO closure decision
6. Human CEO decision path and SHA256 (resolving, well-formed)
7. no UNKNOWN field anywhere in the chain

Explicitly insufficient: chat text · repository presence · tests passing ·
a transport branch · summaries · interpretation · "the system works".

## 3. Enforcement

- Caller-asserted evidence (boolean flags, narrative dictionaries — the exact
  shape v0.1 accepted) → REJECT INTERPRETIVE_PROVENANCE_CLOSURE (case R03,
  ported case T20). A malformed (non-dict) context is treated as no evidence
  (case R17).
- Evidence must be strict-manifest entries referenced by SOURCE_ID, each fully
  valid with STATUS = PASS AND with underlying bytes that exist and
  hash-match ARTIFACT_SHA256 — closure is a higher-trust act than a read and
  applies the full read-path integrity check; a registry pointer whose bytes
  do not resolve is rejected UNDERLYING_ARTIFACT_MISSING / SHA_MISMATCH
  (case R18). The CEO decision record must be path- and SHA-bound with
  VALUE = APPROVED → anything less → REJECT
  PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE / MALFORMED_CEO_DECISION.
- Non-CEO requesters → REJECT OPERATION_NOT_ALLOWED_FOR_CONSUMER.
- With the real manifest EMPTY (AUTHORITY_BINDING_STATE = BLOCKED), closure is
  structurally unreachable in v0.2.

Required (verified by the Gate 9 suite):
PROVENANCE_BYPASS = 0, INTERPRETIVE_PROVENANCE_CLOSURE = 0 (as an accepted
outcome; the reason code fires only as a rejection).

INDEPENDENT_QA_REQUIRED. No self-approval. P4 = FROZEN.
