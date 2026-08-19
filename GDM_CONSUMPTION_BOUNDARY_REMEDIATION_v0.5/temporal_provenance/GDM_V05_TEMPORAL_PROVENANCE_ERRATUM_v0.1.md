# GDM_V05_TEMPORAL_PROVENANCE_ERRATUM_v0.1

ERRATUM_ID: V05-TEMPORAL-ERRATUM-01
ISSUED_BY: CLAUDE_CODE_BUILDER (Mac local session)
ISSUED_AT: 2026-08-19T21:37:55Z
CLUSTER: V05-RC-06
SOURCE_OBLIGATION: GDM_CONSUMPTION_BOUNDARY_V0_5_REMEDIATION_HANDOFF.md section 2, V05-RC-06
STATUS: RECORD_LEVEL_CORRECTION_ONLY — no implementation-code change

---

## 1. What this erratum does and does not do

This erratum **corrects the record, not the history**. Per the Codex
handoff:

- The historical v0.4 records are **not rewritten**. They are not even
  present in the v0.5 tree: the v0.5 branch is rooted at the v0.4
  remediation commit `e6218dcd5b66f88422820b551835b5cbdf301a8c`, whereas
  both defective records were introduced in the later transport commit
  `55cd08d79a260a36c20a748fd44d135ce7c51a8f`. The v0.5 package therefore
  **cannot** mutate them, accidentally or otherwise.
- Two superseding records are issued alongside this erratum, each linked
  back to the historical record it supersedes.
- The historical defects are **preserved as evidence**, marked
  `PRESERVED_AS_HISTORICAL_EVIDENCE`, and are not erased by the fact that
  all package hashes match.

This erratum is not an authority promotion, provenance closure, P4 opening,
merge authorization, or Independent QA judgment.

---

## 2. TP-01 — transport decision date precision and mismatch

| Field | Value |
|---|---|
| TEMPORAL_FAILURE_ID | TP-01 |
| HISTORICAL_SOURCE_COMMIT | 55cd08d79a260a36c20a748fd44d135ce7c51a8f |
| HISTORICAL_SOURCE_PATH | GDM_CONSUMPTION_BOUNDARY_V04_QA_TRANSPORT_v0.1/HUMAN_CEO_QA_TRANSPORT_DECISION_v0.1.md |
| HISTORICAL_SOURCE_SHA256 | 508c4b8e57a43b3edd6e0dea707e8f0a41cd6ebdb4fc66d8b8edd1df6f53842a |
| FIELD | RECORDED_AT |
| HISTORICAL_RECORDED_VALUE | `2026-08-18 (UTC)` |
| MEASURED_EVENT_INSTANT | `2026-08-19T04:22:31Z` (committer timestamp of 55cd08d…) |
| DEFECT | (a) date-only precision silently serving as an exact event timestamp; (b) the recorded date 2026-08-18 does not match the actual event date 2026-08-19 |
| SEVERITY | PROVENANCE_DEFECT (no observed authority promotion) |
| ACTION | PRESERVED unchanged; superseded by the record below |
| SUPERSEDED_BY | GDM_V05_SUPERSEDING_TRANSPORT_DECISION_v0.1.md |

The historical value is retained verbatim. The corrected value appears only
in the superseding record.

---

## 3. TP-02 — manifest creation precedes referenced remediation commit

| Field | Value |
|---|---|
| TEMPORAL_FAILURE_ID | TP-02 |
| HISTORICAL_SOURCE_COMMIT | 55cd08d79a260a36c20a748fd44d135ce7c51a8f |
| HISTORICAL_SOURCE_PATH | GDM_CONSUMPTION_BOUNDARY_V04_QA_TRANSPORT_v0.1/GDM_V04_QA_TRANSPORT_MANIFEST_v0.1.json |
| HISTORICAL_SOURCE_SHA256 | 885820ccf135fefdfe8c6af9f96b4f27911a54044a0d5bf4c68954e5a8028ed3 |
| FIELD | CREATED_AT |
| HISTORICAL_RECORDED_VALUE | `2026-08-18T00:00:00Z` |
| REFERENCED_ARTIFACT | REMEDIATION_COMMIT_FULL_SHA e6218dcd5b66f88422820b551835b5cbdf301a8c |
| MEASURED_REFERENCED_INSTANT | `2026-08-18T22:47:27Z` |
| DEFECT | the manifest claims creation 22h47m BEFORE the commit it describes as already created |
| SEVERITY | PROVENANCE_DEFECT (no observed authority promotion) |
| ACTION | PRESERVED unchanged; superseded by a new manifest version |
| SUPERSEDED_BY | GDM_V05_SUPERSEDING_TRANSPORT_MANIFEST_v0.1.json |

---

## 4. How the superseding generation avoids re-introducing TP-02

A manifest cannot honestly describe a commit that does not exist when the
manifest is authored — that is precisely the TP-02 defect. The superseding
manifest therefore:

- sets `CREATED_AT` to the **actual authoring instant** `2026-08-19T21:37:55Z`,
  with explicit `Z` timezone and full second precision;
- references only the **v0.4 remediation commit** `e6218dc…`
  (`2026-08-18T22:47:27Z`), which already existed at authoring time, so
  `CREATED_AT` is strictly **after** everything it references;
- deliberately does **not** claim to describe the v0.5 remediation commit.
  The v0.5 commit identity and its exact committer timestamp are reported
  **after** the commit exists, in the post-commit report to the Human CEO.

---

## 5. Current-record chronology after this erratum

Measured by `impl/temporal_provenance_v05.py` over the CURRENT
authoritative records only:

```
TRANSPORT_DATE_MISMATCH              = 0
CREATED_AT_BEFORE_REFERENCED_COMMIT  = 0
TEMPORAL_PROVENANCE_AMBIGUITY        = 0
FUTURE_REFERENCE_COUNT               = 0
TIMEZONE_MISSING_COUNT               = 0
TEMPORAL_PROVENANCE_DEFECT_COUNT     = 0
HISTORICAL_DEFECTS_SUPERSEDED        = 2/2
HISTORICAL_VALUES_UNCHANGED          = YES
COMMIT_ORDERING_CONSISTENT           = YES
```

TP-01 and TP-02 are therefore **explicitly and immutably superseded**, which
is the alternative closure condition the handoff permits at acceptance gate
19. The historical defects remain enumerable as history: they are recorded
as 2 preserved historical defects, not as 0.

---

FINAL_STATE: TEMPORAL_PROVENANCE_SUPERSEDED_PENDING_INDEPENDENT_QA
LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN
