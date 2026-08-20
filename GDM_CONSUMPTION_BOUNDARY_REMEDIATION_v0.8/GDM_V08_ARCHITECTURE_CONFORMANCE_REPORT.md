# GDM_V08_ARCHITECTURE_CONFORMANCE_REPORT

PREPARED_AT: 2026-08-20T11:48:56Z
ARCHITECTURE_AUTHORITY: Codex v0.8 Architecture Handoff (sha 9673d3cc...)
DECISION IMPLEMENTED: C — COMBINED_EVENT_IDENTITY_AND_LEDGER_REDESIGN
HANDOFF_SHA: PASS (identical at source and in codex_inputs/)

Builder evidence only — NOT Independent QA.

## 1. Codex v0.8 acceptance matrix (section 11)

| ID | Required hostile case | Regression | Measured |
|---|---|---|---|
| V08-AC-01 | modify event + recompute chain/manifest/sidecar | V08AC-01 | authenticated-root failure (EVENT_BYTES_CHANGED); never acceptable |
| V08-AC-02 | delete/truncate/reorder/fork/rollback | V08AC-02a..e | explicit finding each; never green |
| V08-AC-03 | omit each binding member | V08AC-03 | MISSING_DECISION_BINDING (4/4 result + 7/7 tuple) |
| V08-AC-04 | replay decision onto each tuple field | V08AC-04 | DECISION_SNAPSHOT_ALTERED (7/7) |
| V08-AC-05 | reuse decision id w/ changed fingerprint | V08AC-05 | DECISION_SNAPSHOT_ALTERED |
| V08-AC-06 | copy event into another ledger/epoch | V08AC-06 | identity/count failure |
| V08-AC-07 | duplicate event/request | V08AC-07a/b | DUPLICATE_EVENT_ID; REQUEST_ID idempotent |
| V08-AC-08 | retry after failure w/o entitlement | V08AC-08 | REAUTHORIZATION_MISSING / ATTEMPT_BEYOND_DECISION_LIMIT |
| V08-AC-09 | invalid/missing/non-UTC/backward time | V08AC-09 | NONEXACT_AT (7/7) + CHRONOLOGY_VIOLATION |
| V08-AC-10 | caller sink clear/mutate/copy/pickle/stale | V08AC-10 | committed evidence unchanged |
| V08-AC-11 | transport evidence presented as authority | V08AC-11 | AUTHORITY_EFFECT=NONE, binding BLOCKED |
| V08-AC-12 | valid positive control | V08AC-12 | acceptable evidence only, no promotion |

Extra Builder cases: V08X-01 fresh-process readback, V08X-02 wrong key,
V08X-03 event insertion, V08X-04 epoch mismatch.

## 2. Required measured values (section 11)

```
AUTHENTICATED_LEDGER_MUTATION_BYPASS = 0
MISSING_BINDING_ACCEPTED             = 0
DECISION_REPLAY_ACCEPTED             = 0
EVENT_ID_REPLAY_ACCEPTED             = 0
UNAUTHORIZED_RETRY_ACCEPTED          = 0
TIMESTAMP_VALIDATION_BYPASS          = 0
AUDIT_POST_DECISION_MUTATION_BYPASS  = 0
TRANSPORT_TO_AUTHORITY_BYPASS        = 0
LIVE_GDM_AUTHORITY_BINDING           = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP        = YES
P4                                   = FROZEN
```

Each zero is backed by a regression that RUNS the attack, and the
authenticated root is verified independently of the ledger's own mutable
bytes. A zero from a silenced instrument is impossible here — the wrong-key
and forged-anchor cases prove the verifier rejects when it should.

## 3. Preserved suites (all green vs v0.8)

CORE 108/108, V04_FRESH 11/11, V05_REGRESSION 21/21, V06_FAILURE 16/16,
v0.6 red team 42/42, V07_FAILURE 5/5, v0.7 red team 27/27, PRIOR_QA 27/27,
ADDITIONAL 25/25, Codex fresh 317/317 (bypass 0), Codex original v0.4 141/141.
No old test weakened. The tag-based MANDATORY_AUDIT_SINK_BYPASS=1 (STATE-014
artifact) is unchanged since v0.6 and analysed there.

## 4. Required handoff outputs (section 12)

1. frozen event+decision schema, no optional binding fields — GDM_V08_EVENT_SCHEMA.md
2. authenticated-root + external-anchor contract — GDM_V08_LEDGER_SCHEMA.md
3. new v0.8 ledger namespace; v0.7 history unchanged — impl/ledger_v08.py, reference_ledger/
4. fail-closed writer+verifier with explicit findings — impl/ledger_v08.py, impl/transport_v08.py
5. owner-held audit commitment w/ readback — carried in consumption_boundary_v08.py
6. independent-attack QA fixtures, no Builder truth substitution — qa_harness/, v08_adversarial_cases.py
7. separate QA report + CEO gate — QA's deliverable; this package stops for both

## 5. Fresh Builder-discovered defect

V08-BUILDER-01 (event digest omitted envelope fields): found by the red team,
fixed by committing the complete envelope, regression V08AC-01. Plus one
internal tuple/fingerprint consistency gap caught by v08_bind_001 before ship.
Both recorded in the contract and the runner output; neither hidden.

## 6. Unknowns explicitly deferred to Human CEO / architecture owner (section 13)

Key-custody service, canonical WORM/anchor, event-ID format, v0.7 import
policy, clock source/skew, key rotation and fork adjudication. The reference
ledger uses a process-held fixture key and states the substitution point; it
does not decide any of these for the CEO.
