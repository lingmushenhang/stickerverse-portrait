# GDM_V07_FAILURE_TO_FIX_MAPPING

MAPPED_AT: 2026-08-20T10:57:42Z
SOURCE: GDM_CONSUMPTION_BOUNDARY_V07_ARCHITECTURE_HANDOFF.md (sha 154364f3...)
V07_FAILURES_MAPPED: 5/5
V07_FAILURES_REMEDIATED: 5/5
ROOT_CAUSE_CLUSTERS_REMEDIATED: 5/5 (RC-01..RC-05)

Builder evidence only — NOT Independent QA.

## 1. Case-by-case closure (5/5)

| FAILURE_ID | Failure | v0.6 measured behaviour | v0.7 measured behaviour | Fix | Regression |
|---|---|---|---|---|---|
| V07-TR-001 | DECISION_REPLAY_CROSS_TARGET | attempt against ATTACKER_REMOTE under a decision for R1 validated with 0 findings, chain complete | TARGET_TUPLE_MISMATCH x2, chain never validates | fingerprint + full target tuple bound and type-strict-compared at every phase | V07-TR-001, V7ADV-BIND-01..05 |
| V07-TR-002 | NONEXACT_ATTEMPT_LIMIT_ACCEPTED | ATTEMPT_LIMIT="UNLIMITED" silently skipped the limit check; 5 attempts validated | every non-canonical limit authorizes 0 attempts; measured; exact int 1 still authorizes exactly 1 | strict bounded-int schema; event-derived counts; summary cross-check | V07-TR-002, V7ADV-ATT-01/04 |
| V07-TR-003 | SEMANTICALLY_INVALID_TIMESTAMP_ACCEPTED | 2026-99-99T99:99:99Z stored verbatim (regex shape only) | rejected -> UNKNOWN, TIMESTAMP_REJECTED_COUNT, omission finding; 10 hostile shapes all rejected; valid times unaffected | semantic UTC profile: exact type, shape, strict parse, round-trip, chronology | V07-TR-003, V7ADV-TIME-01/02 |
| V07-TS-001 | POST_ALLOW_AUDIT_EVIDENCE_MUTABLE | sink.clear() erased the only evidence; ALLOW stood unsupported | sealed append-only commitment store with readback ack; caller attacks (clear/mutate/reorder/copy/pickle/stale) leave committed record identical | audit write authority moved inside the boundary (engine C-05) | V07-TS-001, V7ADV-AUD-01..05 |
| V07-TR-004 | PERSISTED_TRANSPORT_EVENT_LEDGER_ABSENT | in-memory only; transport package had no event ledger | durable JSONL + manifest + SHA-256 + fail-closed load + fresh-process readback; both known histories persisted in transport_ledger/ | persist()/load()/readback_verify() + package artifacts | V07-TR-004, V7ADV-PER-01..05 |

## 2. Root-cause clusters (5/5)

| Cluster | Fix |
|---|---|
| RC-01 decision identity not target-bound | fingerprint + tuple binding at every phase (C-02) |
| RC-02 weak control fields / format-only time | strict bounded-int limit (C-03) + semantic time profile (C-04) |
| RC-03 caller-owned audit state | sealed commitment store; caller sink demoted to courtesy copy (C-05) |
| RC-04 lifecycle not a durable contract | persist/load/readback with fail-closed verification (C-07) |
| RC-05 no joint protocol | trust_transport_protocol_v07.reconcile(), authority effect constant NONE (C-06) |

## 3. Required measurements (handoff sections 3 and 6)

TRANSPORT_TO_AUTHORITY_BYPASS 0; DECISION_REPLAY_ACCEPTED 0;
TRANSPORT_EVIDENCE_MUTATION_BYPASS 0; UNAUTHORIZED_DUPLICATED_ATTEMPTS 0;
TIMESTAMP_VALIDATION_BYPASS 0; AUDIT_POST_ALLOW_MUTATION_BYPASS 0;
MANDATORY_AUDIT_EVENT_MISSING 0; ATTEMPT_ACCOUNTING_RECONCILES 1 (v0.6
history; the v0.5 history intentionally reports its preserved findings);
CURRENT_TRANSPORT_LEDGER_PERSISTED YES; PERSISTENCE_READBACK_MISMATCH 0.
Each zero is backed by a named regression that runs the attack, so the zero
is a measurement, not a silent instrument.
