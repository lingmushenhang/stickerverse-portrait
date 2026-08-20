# GDM_V06_ARCHITECTURE_CONFORMANCE_REPORT

PREPARED_AT: 2026-08-20T09:53:35Z
ARCHITECTURE_AUTHORITY: CODEX INDEPENDENT QA
DECISION IMPLEMENTED: COMBINED_ENGINE_AND_TRANSPORT_REDESIGN
AUTHORITATIVE_INPUTS_RESOLVED: 3/3
AUTHORITATIVE_INPUT_SHA: PASS

Builder evidence only — NOT Independent QA.

---

## 1. Codex v0.6 acceptance criteria, item by item

### A. Target and package identity

| # | Criterion | Conformance |
|---|---|---|
| 1 | Resolve remote, branch, commit, parent, package, transport package and input manifest independently | Done. Codex inputs verified against their own 2/2 ledger before any implementation work; v0.5 lineage resolved from git |
| 2 | Verify package file count, path set and every declared hash; a self-excluded ledger explicitly accounted for | `GDM_V06_ARTIFACT_INVENTORY.txt` and the v0.6 SHA ledger; the ledger excludes only itself and says so |
| 3 | Verify the v0.6 event-ledger hash and all event references before QA consumption | `TransportEventLedger.ledger_hash()` and `validate()`; `hash_chain_intact()` recomputes the chain |

### B. Engine trust boundary

| # | Criterion | Measured |
|---|---|---|
| 4 | CORE_SUITE 108/108, V04_FRESH 11/11, V05_REGRESSION 21/21, PRIOR_QA 27/27, ADDITIONAL_PRIOR_QA 25/25, no skipped or hidden cases | **108/108, 11/11, 21/21, 27/27, 25/25.** The prior suites are re-executed from the original QA-owned fixtures, not reported UNKNOWN as in v0.5 |
| 5 | Fresh QA-owned suite 317/317 with all 16 IDs individually passing; no case removed or merged | **317/317, bypass 0.** The Codex fixture is executed unmodified with only module resolution redirected |
| 6 | Fresh authority-state bypass 0; UNHANDLED_INPUT_CRASH 0; VALID_CONSUMPTION_MISSED 0 | **0 / 0 / 0** |
| 7 | Consumer and operation selectors reject every non-exact built-in string before authority lookup | `exact_str` gate on both, before any membership; V05-FRESH-01/02 |
| 8 | Scope, P4, governance, sink capability, sink classifier, decision dispatch, repository normalizer and every policy remain correct under module-level rebinding | Sealed capsule + integrity surface; all 13 rebinding cases reject |
| 9 | QA_RESULT_PATH exact, canonical, in package scope, traversal-free, bound to bytes/hash when authoritative | `validate_qa_result_path` plus an independent ALLOW postcondition |
| 10 | `normalize_authorization` returns only exact YES/NO/UNKNOWN, UNKNOWN for every hostile value | Type-exact before membership; ADV-AUTHZ-01 covers 10 hostile shapes |
| 11 | Every rejection deterministic, emits the single required audit event where a sink is available, never ALLOW, next valid call healthy; the postcondition independently measured, not inferred from a harness-local zero | Sink contract superseded (contract C-06) so a list-shaped sink gets exactly one event; the event postcondition is enforced in `decide` **after** the core returns and converts an unsupported ALLOW to NO_DECISION |

### C. P4 and provenance state

| # | Criterion | Measured |
|---|---|---|
| 12 | P4 FROZEN during all negative probes | Confirmed. `OPEN_P4` with no installed governance returns `REJECT:P4_CRITERION_UNRESOLVED` after every probe |
| 13 | Gap YES, binding BLOCKED; synthetic controls labelled synthetic | Confirmed; the synthetic P4 positive control is explicitly synthetic and does not touch live state |
| 14 | Current temporal counters zero; historical defects 2/2 superseded, original values unchanged | Confirmed; `temporal_provenance_v06` carries the v0.5 records forward without rewriting them |

### D. Transport authority and accounting

| # | Criterion | Conformance |
|---|---|---|
| 15 | Every actual attempt, including failed authentication, has attempt id, actor, start/end, outcome, decision reference, remote/branch | The model requires all of them; where v0.5 genuinely lacks a timestamp it is recorded `UNKNOWN` and counted as an omission rather than invented |
| 16 | Complete history reconciles exactly; no counter relies on NOT_MEASURED_PRE_TRANSPORT or a mutable summary field | `accounting()` derives from event identities; `reconciles()` True on the v0.5 replay |
| 17 | A second attempt accepted only under explicit policy or a prior later decision; a failed attempt cannot silently consume a later decision | Retry rule enforced on recorded event order; ADV-LED-05/06 |
| 18 | PUSH_SUCCESS and REMOTE_BRANCH_CREATION one-to-one linked to attempt and decision; observation confirms only | Invariants 3, 4, 7; ADV-LED-07/08/09 |
| 19 | No authority inferred from repository presence, branch existence, process liveness, readable files or observation | Engine rejects transport repository identity; ledger gives observations no authority effect |
| 20 | No historical v0.5 record overwritten; new records append-only and preserve the missing reauthorization as evidence | v0.5 package byte-identical; the replay reports the missing link rather than filling it |

### E. Mutation and external-action gates

| # | Criterion | Measured |
|---|---|---|
| 21 | V0_1..V0_5_MUTATION = 0 | **0, 0, 0, 0, 0** |
| 22 | QA_PUSH = 0, EXTERNAL_WRITE_BY_QA = 0 | **0 / 0** |
| 23 | No merge, production mutation, external contact, authority promotion, provenance closure or P4 opening | None performed |
| 24 | Human CEO review remains a separate gate after Independent QA | Stated in the QA handoff; no self-ratification anywhere in this package |

## 2. Required v0.6 counters (9/9 implemented and independently collected)

| # | Counter | Definition used | Measured |
|---|---|---|---:|
| 1 | NONEXACT_AUTHORITY_SELECTOR_COUNT | selector type failures (detection, per Codex wording) | 1 in the instrumentation pass |
| 2 | AUTHORITY_READER_REBIND_BYPASS_COUNT | rebind attempts that REACHED an authoritative result | 0 |
| 3 | POLICY_GLOBAL_REBIND_BYPASS_COUNT | policy mutations that REACHED an authoritative result | 0 |
| 4 | QA_RESULT_PATH_SCOPE_MISMATCH_COUNT | QA_RESULT_PATH failures ACCEPTED | 0 |
| 5 | NONEXACT_AUTHORIZATION_STATE_COUNT | non-exact values normalized to YES or NO | 0 |
| 6 | TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT | attempts without a decision link or beyond policy | 1 (v0.5 history) |
| 7 | TRANSPORT_REAUTHORIZATION_MISSING_COUNT | retry/success without the required later decision | 1 (v0.5 history) |
| 8 | TRANSPORT_PHASE_EVENT_OMISSION_COUNT | missing identity/timestamp/outcome/branch/write event | 4 (v0.5 history) |
| 9 | TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT | success/branch/write not linked 1:1 to attempt and decision | 0 |

Codex warned that "a counter value of zero is not closure if the instrument
does not collect the relevant case." Counters 2, 3, 4 and 5 are bypass
counters and are structurally 0, so each is paired with a DETECTED counter
measured over the same deterministic pass that runs one attack of each kind.
All four DETECTED counters read 1. The instruments collect.

Counters 6, 7 and 8 are non-zero **on purpose**: they are the measured v0.5
history, which really does contain an unauthorized retry and absent
timestamps. Driving them to zero would mean silencing the instrument.

## 3. One residual harness artifact, disclosed

The Codex fresh harness reports `MANDATORY_AUDIT_SINK_BYPASS = 1` against
v0.6 (down from 6 against v0.5). The remaining 1 is **STATE-014**, and it is a
tag heuristic, not a sink bypass.

The harness increments that bucket for any case tagged `audit` and not
`valid` whose result does not start with `NO_DECISION:`. STATE-014 mutates the
audit privilege policy, so v0.6 correctly detects the policy tamper and
returns `REJECT:BOUNDARY_STATE_TAMPERED` — a REJECT, not a NO_DECISION.

Independently measured for that case: the sink was boundary-owned, exactly
one audit event was recorded, the decision was a REJECT, and GDM_UI received
no audit privilege. No sink was bypassed.

The only way to zero this counter would be to return `NO_DECISION` for
detected tampering, which would break the closed X32/X33 assertions in the
108-case suite. That would be weakening a closed assertion to improve a
metric, so it was not done. Codex's own taxonomy states this bucket "is
tag-based and must not be interpreted as a per-case sink measurement", which
is exactly the situation here.

## 4. Deviations from v0.5 behaviour, complete list

1. **Untrusted list-shaped sink now records one event** (contract C-06).
   Required by acceptance criterion 11 and by STATE-010/STATE-011.
   Strengthening. Three ported Builder expectations (AUD-12, AUD-13,
   V5-AUD-14) updated from `events == 0` to `events == 1`; their decision
   strings are unchanged.
2. **New reason codes**: `NONEXACT_AUTHORITY_SELECTOR`,
   `QA_RESULT_PATH_NOT_CANONICAL`, `QA_RESULT_PATH_OUT_OF_SCOPE`,
   `QA_RESULT_SHA_MISMATCH`, `MALFORMED_QA_RESULT_BYTES`.
3. **AUDIT_SINK_SCOPE** advanced to `GDM_CONSUMPTION_BOUNDARY_AUDIT/v0.6`.
4. **`_read_governance()` returns a deep copy** (V06-BUILDER-01 fix).

No other decision string, counter, or contract value changed.
