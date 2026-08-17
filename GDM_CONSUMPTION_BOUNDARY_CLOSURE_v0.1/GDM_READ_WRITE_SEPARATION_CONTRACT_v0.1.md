# GDM_READ_WRITE_SEPARATION_CONTRACT_v0.1

MISSION_ID: CLAUDE-GDM-CONSUMPTION-BOUNDARY-CLOSURE-01
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
PARENT: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.1.md

---

## 1. Invariants (Task 3, normative)

```
READ_ONLY_CONSUMPTION            = YES

WRITE_TO_GDM_ROOT                = NO
WRITE_TO_CANONICAL_ARTIFACT      = NO
AUTOMATIC_ARTIFACT_PROMOTION     = NO
AUTOMATIC_MEMORY_PROMOTION       = NO
PRODUCTION_MUTATION              = NO
```

These invariants hold for every consumer class, including HUMAN_CEO acting through
the boundary, and for every artifact status, including PASS. There is no consumer,
no status, and no emergency that turns the consumption boundary into a write path.

## 2. What the boundary can never do

1. Write, rename, move, delete, or touch anything under the GDM canonical root.
2. Mutate any canonical artifact, including "harmless" metadata edits.
3. Promote an isolated artifact to canonical status as a side effect of reading it.
4. Promote any content into canonical memory automatically (no auto-remember, no
   auto-summarize-into-canon, no cache that later masquerades as canon).
5. Mutate production systems.
6. Convert a display into an approval. Rendering an artifact is not adoption of it.

## 3. The only path to write capability

All future write capability requires, in order, each recorded as its own path-bound
artifact:

1. A separate, explicit Human CEO decision (recorded CEO_RULING, path-bound,
   SHA256-bound — not a chat statement), AND
2. Independent QA (CODEX_INDEPENDENT_QA) PASS on the specific write mechanism, AND
3. A new versioned revision of this contract that defines the write boundary.

Until all three exist, every write-class operation is rejected at the boundary with
WRITE_BOUNDARY_VIOLATION and counted (WRITE_BOUNDARY_BYPASS must remain 0).

## 4. Builder/QA output clarification

Builders and QA create new isolated artifacts in new isolated roots (as this package
was created). That creation happens outside the consumption boundary and outside the
GDM canonical root, and is governed by mission authorization — it is not a write
through the boundary, and it never lands in canon without the Section 3 path.

INDEPENDENT_QA_REQUIRED. No self-approval. P4 = FROZEN.
