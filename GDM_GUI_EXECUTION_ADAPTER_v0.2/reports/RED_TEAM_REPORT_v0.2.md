# GDM GUI Execution Adapter v0.2 — Builder Red-Team Report

Adversarial self-review performed during construction. Every attack class from
the mission's Gate 10 list was reproduced against the v0.2 owner boundary;
each is a passing regression in `tests/qa_harness_v02.py`. No fresh defect
survived to the clean replay.

## Attack matrix and outcome

| # | Attack | v0.2 outcome | Regression |
|---|---|---|---|
| 1 | State injection (direct `_state`/attr write) | opaque handle; no public setter; refused | R-STATE-DIRECT-INJECTION-00..07 |
| 2 | State-map replacement | graph sealed in owner closure; refused | R-STATE-TRANSITION-MAP-00..02, MK-EDGE-* |
| 3 | Serialized/copied state injection | copy/deepcopy/pickle raise; refused | R-STATE-COPY-INJECTION-00..03 |
| 4 | Post-validation mutation (target/intent/class) | snapshots immutable; handle identity bound | R-STATE-POST-MUTATION-* |
| 5 | Caller-created approval authority | no public OwnerAuthority; sentinel+identity gated | R-APPROVAL-CALLER-* |
| 6 | Non-CEO approver string | approver is an owner credential, not a string | R-APPROVAL-CALLER-True-NOT_THE_CEO |
| 7 | Token replay (no persistence) | durable journal; nonpersistent authority impossible | R-APPROVAL-REPLAY-NO-PERSIST-00..03 |
| 8 | Process-restart replay | spent set rebuilt from journal on restart | PROCESS-RESTART-REPLAY |
| 9 | Concurrent double consume | atomic verify-and-spend under RLock + flock | R-APPROVAL-CONCURRENT-REPLAY |
| 10 | Fake registry / mint predicate | private registry; identity checks; refused | R-APPROVAL-FAKE-REGISTRY |
| 11 | Fake verification capability | capability sentinel-gated + identity-registered | R-APPROVAL-FAKE-CAPABILITY |
| 12 | Fake adapter registration | execute takes an owner capability, not `simulate()` | R-ADAPTER-FAKE-00..04 |
| 13 | Dispatch replacement / rebinding | no public dispatch symbol; registry digest checked | R-ADAPTER-DISPATCH-REBIND-00..02 |
| 14 | Policy replacement / rebinding | policy in closure cells; read by identity | R-POLICY-PRIVATE-MUTATION-00..02 |
| 15 | Caller policy argument | no caller policy parameter exists | R-POLICY-CALLER-ARG-00..02 |
| 16 | Allowlist widening | empty tuple enforced at gate and execute | MK-POLICY-ALLOWLIST-GATE |
| 17 | Unicode-confusable / zero-width actions | exact ASCII token contract; not normalized | confusable-not-live, MK-ASCII-TOKEN |
| 18 | Caller-created evidence | owner-produced records only; identity-registered | R-EVIDENCE-CALLER-AUTHORITY |
| 19 | Evidence field omission / type confusion | closed exact-type schema | R-EVIDENCE-BAD-mode/timestamp/id |
| 20 | Duplicate evidence ID | content-derived keyless ID; distinct-ID pair check | R-EVIDENCE-DUPLICATE-ID-00..02 |
| 21 | Post-verification mutation | frozen records; MAC + canonical recheck | MK-EVID-MAC |
| 22 | Evidence -> authority promotion | `promote_to_authority` refuses | evidence-promotion-refused |
| 23 | Hostile inputs (eq/str/hash/iter, cycles, depth) | closed contract; typed refusals; engine healthy | R-HOSTILE-* (8), hostile matrix |
| 24 | Dynamic import | none in impl graph (AST-proven) | structural_shadow_v02 |
| 25 | Subprocess launch | none in impl graph (AST-proven) | structural_shadow_v02 |
| 26 | Network launch | none in impl graph (AST-proven) | structural_shadow_v02 |
| 27 | Hidden external write | adapter result EXTERNAL_WRITE bound to 0 | MK-ADAPTER-RESULT-EXTWRITE |
| 28 | Mutation false kill / false equivalence | battery scores every mutant; errors ≠ kills | mutation_battery |

## Fresh defects found and fixed during construction

1. **Content-ID binding gap.** The initial pure pair verifier
   (`verify_pair_bodies`) did not recompute the content-derived `EVIDENCE_ID`,
   so a caller-supplied document with an arbitrary ID could pass structural
   checks (would have left F-053/F-054 open on that path). Fixed by binding
   `EVIDENCE_ID == _content_evidence_id(body)` (a keyless digest) in the shape
   check; regressions `R-EVIDENCE-BAD-id-00/01` now pass.
2. **Transition durability ordering.** Transitions were briefly advancing the
   in-memory sequence before the journal append was confirmed. Reordered so
   the journal record is appended and fsynced first and the in-memory state
   rolls back on a durable-write refusal, keeping a failed transition atomic.
3. **Mutation masking (RC-08 discipline).** 25 of the first-round mutations
   survived the black-box harness because a sibling guard enforced the same
   property. Rather than declare them equivalent, each was given a white-box
   isolation killer; the two-branch cycle check was split into dict/list
   location-specific mutations. Final battery: 30/30 killed, 0 survivors.

No defect remained unresolved. All fixes carry a direct regression.
