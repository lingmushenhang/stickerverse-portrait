# GDM_V09_ARCHITECTURE_CONFORMANCE_REPORT

PREPARED_AT: 2026-08-20T13:23:00Z
ARCHITECTURE_AUTHORITY: Codex v0.9 Architecture Handoff (sha 99f1df48...)
ROUTE IMPLEMENTED: TARGETED_EVIDENCE_TRUST_CORE_REDESIGN —
  EXTERNALLY_WITNESSED_PERSISTED_VERIFIED_SNAPSHOT
HANDOFF_SHA: PASS (identical at source and in codex_inputs/)

Builder evidence only — NOT Independent QA.

## 1. The six failures, reproduced then closed

Every one was reproduced against v0.8 BEFORE any v0.9 code was written.

| ID | v0.8 reproduced behaviour | v0.9 measured | Closed by |
|---|---|---|---|
| V09-LEDGER-001 | coherent 3-file rollback accepted: `acceptable=True, count=2, findings=[]` | `CHECKPOINT_ROLLBACK` + `EVENT_COUNT_MISMATCH` | external monotonic witness; mandatory conjunctive head binding |
| V09-SOURCE-001 | persisted A + unrelated memory B: `authenticated=True, acceptable=True` | no API accepts caller events; report binds snapshot digest | one `VerifiedLedgerSnapshot` |
| V09-BIND-001 | wrong REMOTE_REF + ghost SUCCESS_ID + package mismatch all accepted | each refused at append with its isolated finding | closed per-event schemas + referential lifecycle graph |
| V09-REPLAY-001 | decision replay onto a different target accepted | 7/7 tuple-field replays refused; snapshot mutation detected | complete snapshot persisted + fingerprint recomputed on replay |
| V09-TIME-001 | year-2099 timestamps accepted | future refused; window and causal inversions refused; no clock -> fail closed | owner trusted clock + skew + full 6.6 equation set |
| V09-PARSE-001 | malformed checkpoint raised `JSONDecodeError`; failed append advanced count 1->2 and changed head | 18/18 malformation probes contained; `state_fingerprint` unchanged after failure | total bounded parser + transactional writer |

Plus the two completeness probes Codex raised:
`REQUEST_ID` is now inside `EVENT_DIGEST` (V09AC-L05 mutates all 13 fields),
and the malformed-anchor-during-append case leaves no partial state.

## 2. Codex acceptance matrix (section 7)

| ID | Regression | Measured |
|---|---|---|
| V09-AC-L01 | V09AC-L01 | `UNKNOWN`, acceptable=false, `event_count=null`, `EXPECTED_HEAD_UNAVAILABLE`, no exception |
| V09-AC-L02 | V09-LEDGER-001 | `CHECKPOINT_ROLLBACK` |
| V09-AC-L03 | V09-LEDGER-001b | `CHECKPOINT_FORK` via digest, not length |
| V09-AC-L04 | V09AC-L04 | delete/truncate/reorder/insert/rewrite — 5/5 typed findings |
| V09-AC-L05 | V09AC-L05 | 13/13 canonical fields incl. `REQUEST_ID` |
| V09-AC-L06 | V09AC-L06 | 3/3 checkpoint-arithmetic violations |
| V09-AC-L07 | V09AC-L07 | verifier has no signing surface; changed bytes stay unacceptable |
| V09-AC-R01 | V09AC-R01, V09-SOURCE-001 | no caller-owned event parameter exists |
| V09-AC-R02 | V09AC-R02 | same count, different bytes -> rejected |
| V09-AC-R03 | V09AC-R03 | no state advance; next valid call succeeds |
| V09-AC-B01 | V09AC-B01 | 9/9 isolated `REMOTE_REF_MISMATCH` across 3 phases x 3 forms |
| V09-AC-B02 | V09AC-B02 | ghost / wrong-type / future / reused SUCCESS_ID — 4/4 |
| V09-AC-B03 | V09AC-B03 | 7/7 target-tuple field mutations |
| V09-AC-B04 | V09AC-B04, V09-REPLAY-001 | `DECISION_SNAPSHOT_ALTERED` / `EVENT_BYTES_CHANGED` |
| V09-AC-B05 | V09AC-B04 | `authenticated=true, acceptable=false` with typed semantic finding |
| V09-AC-B06 | V09AC-B06 | extra / missing / wrong-type / str-subclass — 4/4 |
| V09-AC-B07 | V09AC-B07 | `PACKAGE_BINDING_MISMATCH` / `MANIFEST_BINDING_MISMATCH` — 3/3 |
| V09-AC-T01 | V09AC-T01 | boundary passes; +1s rejected |
| V09-AC-T02 | V09-TIME-001 | `CLOCK_POLICY_UNAVAILABLE`, no inferred time |
| V09-AC-T03 | V09AC-T03, V09AC-T04 | reversed window, outside window (isolated), AT>RECORDED_AT, causal inversion |
| V09-AC-M01 | V09AC-M01 | 18/18 (3 files x 6 malformation classes) |
| V09-AC-M02 | V09-PARSE-001 | malformed anchor during append: no partial advance |
| V09-AC-M03 | V09AC-M03 | valid artifact verifies again after each malformed case |
| V09-AC-P01 | V09AC-P01 | authenticated + acceptable + AUTHORITY_EFFECT=NONE + P4 FROZEN |

Aggregate measurements, all 0:
`LEDGER_MUTATION_BYPASS`, `COHERENT_PREFIX_ROLLBACK_ACCEPTED`,
`PERSISTED_READBACK_MISMATCH_ACCEPTED`, `REMOTE_REF_MISMATCH_ACCEPTED`,
`STALE_SUCCESS_ID_ACCEPTED`, `PACKAGE_PAYLOAD_MISMATCH_ACCEPTED`,
`DECISION_BINDING_BYPASS`, `REQUEST_ID_MUTATION_ACCEPTED`,
`TIMESTAMP_VALIDATION_BYPASS`, `MALFORMED_INPUT_CRASH`,
`PARTIAL_STATE_AFTER_FAILED_APPEND`.

Codex requires that "an empty loop, skip, caught crash, or Builder
declaration cannot produce zero". These zeros were **mutation-tested**: see
section 4.

## 3. Preserved regressions (handoff 10 and Gate 8)

CORE 108/108 · V04 11/11 · V05 21/21 · V06 16/16 + 42/42 ·
V07 5/5 + 27/27 · V08 3/3 + 21/21 · PRIOR_QA 27/27 ·
ADDITIONAL_PRIOR_QA 25/25 · Codex fresh 317/317 · Codex original v0.4
141/141. No test weakened.

The four preserved v0.8 QA passes re-run: `EVENT_ID_REPLAY_ACCEPTED=0`,
`UNAUTHORIZED_RETRY_ACCEPTED=0`, `AUDIT_POST_ALLOW_MUTATION_BYPASS=0`
(label frozen as requested; crosswalk in the INFORMATION_REQUIRED register),
`TRANSPORT_TO_AUTHORITY_BYPASS=0`.

## 4. Suite quality — mutation testing, and one Builder defect

Codex's warning about zeros from instruments that never run is the reason
the v0.9 suites were mutation-tested: four semantic checks were disabled in
turn and the suites had to fail.

- Disabling `REMOTE_REF_MISMATCH` and the stale-reference resolver made
  `V09AC-B01`, `V09AC-B02` and `V09-BIND-001` fail. Good.
- Disabling the decision-window equation initially made NOTHING fail. That
  exposed **V09-BUILDER-01**.

**V09-BUILDER-01 (Builder test defect, found and fixed).** `V09AC-B01`
originally appended a `PUSH_SUCCESS` reusing an already-terminated attempt,
so it was rejected for `ATTEMPT_MULTIPLE_TERMINAL_OUTCOMES` and passed
without ever exercising `REMOTE_REF_MISMATCH`. A test passing for the wrong
reason is a false zero — exactly what the handoff warns against. Fixed: the
case now builds the exact valid prerequisite chain for each phase and
asserts the ISOLATED finding (9/9 probes). A companion case `V09AC-T04` was
added to isolate the decision-window equation with a PAST timestamp so no
skew finding can mask it, and it too was mutation-verified.

Honest limit recorded rather than papered over: `FUTURE_TIMESTAMP:AT` cannot
be reached in isolation, because `AT <= RECORDED_AT` forces any beyond-skew
`AT` to carry a beyond-skew `RECORDED_AT`. It is defence in depth, not an
independently reachable finding, and is documented as such.

## 5. THE BLOCKING ITEM — owner policy (POST-FREEZE)

The Human CEO has now recorded five of the six open decisions
(`GDM_V09_HUMAN_CEO_POLICY_FREEZE.md`): witness FIXTURE_LOCAL_ONLY with
production authority withheld, clock EXPLICIT_REQUIRED, skew 300, validity
SINGLE_USE (replacing the proposed half-open interval), and canonical ref
refs/heads/<branch>.

**Key custody is recorded NOT_RATIFIED with disposition FAIL_CLOSED.** It is
therefore the sole remaining blocker, and `acceptable` is unreachable by the
CEO's own ruling. Every run reports:

```
status=VERIFIED  authenticated=true  structurally_verified=true
acceptable=false  findings=["KEY_CUSTODY_NOT_RATIFIED"]
```

Five new regressions (V09X-POL / CLOCK / FREEZE / SINGLE / REF) enforce the
frozen decisions, and the suites now assert `accepted_modulo_custody()` —
structurally verified AND custody the ONLY outstanding finding — which is
stricter than the pre-freeze `acceptable is True`.

**The mechanism is complete and mutation-tested. One policy question remains
open by decision, not by omission.** Register:
`GDM_V09_INFORMATION_REQUIRED_REGISTER.md`.

## 6. v0.8 historical-record policy (handoff 8)

All v0.8 bytes and its FAIL judgment are preserved unchanged. No Builder
counter was rewritten to look independently measured. The v0.8 trust-core
modules are carried UNMODIFIED as legacy regression targets with a header
marking them superseded, and no v0.8 event, checkpoint, signature or anchor
is migrated as current v0.9 evidence.
