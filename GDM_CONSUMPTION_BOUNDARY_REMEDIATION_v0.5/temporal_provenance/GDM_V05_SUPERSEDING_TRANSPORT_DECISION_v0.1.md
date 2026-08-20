# GDM_V05_SUPERSEDING_TRANSPORT_DECISION_v0.1

RECORD_ID: V05-TRANSPORT-DECISION
SUPERSEDES: TP-01 (HUMAN_CEO_QA_TRANSPORT_DECISION_v0.1.md, RECORDED_AT field)
SUPERSEDES_SOURCE_COMMIT: 55cd08d79a260a36c20a748fd44d135ce7c51a8f
SUPERSEDES_SOURCE_SHA256: 508c4b8e57a43b3edd6e0dea707e8f0a41cd6ebdb4fc66d8b8edd1df6f53842a
ISSUED_BY: CLAUDE_CODE_BUILDER (Mac local session)
ISSUED_AT: 2026-08-19T21:37:55Z

---

## Corrected transport event record

This record corrects **only the temporal fields** of the v0.4 QA transport
event. It does not restate, re-authorize, re-issue, or extend the Human CEO
transport decision itself, and it creates no new transport authorization.

```
RECORDED_AT                    = 2026-08-19T04:22:31Z
RECORDED_AT_PRECISION          = EXACT_INSTANT
RECORDED_AT_TIMEZONE           = UTC (explicit Z)
TRANSPORT_EVENT                = v0.4 QA transport commit
TRANSPORT_COMMIT_FULL_SHA      = 55cd08d79a260a36c20a748fd44d135ce7c51a8f
TRANSPORT_COMMIT_TIMESTAMP     = 2026-08-19T04:22:31Z
REMEDIATION_COMMIT_FULL_SHA    = e6218dcd5b66f88422820b551835b5cbdf301a8c
REMEDIATION_COMMIT_TIMESTAMP   = 2026-08-18T22:47:27Z
COMMIT_ORDERING                = remediation < transport (consistent)
```

### What changed relative to the historical record

| Field | Historical (preserved) | Superseding (current) |
|---|---|---|
| RECORDED_AT | `2026-08-18 (UTC)` | `2026-08-19T04:22:31Z` |
| Precision | date-only | exact instant, second resolution |
| Event-date agreement | MISMATCH (2026-08-18 vs 2026-08-19) | MATCH |

The historical record is preserved unchanged at the commit and path named
above. This record supersedes it for temporal-provenance purposes only.

### Authority scope of this record

This record carries **no** authority beyond chronology. It does not
authorize push, merge, external write, production integration, P4 opening,
provenance closure, or live GDM authority binding. The v0.5 work performed
zero pushes and zero external writes.

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN
