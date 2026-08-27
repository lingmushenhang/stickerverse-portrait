# GDM GUI Execution Adapter v0.2 Failure Taxonomy

Review mode: independent software architecture review  
Review date: 2026-08-27  
QA role: INDEPENDENT  
Current judgment: GDM_GUI_EXECUTION_ADAPTER_v0.2 = FAIL  
Scope: architecture review only; no remediation and no target-checkout mutation

## 1. Evidence boundary and exact identity

The independent QA report, QA-owned fixture, result artifacts, detached package
checkout, committed package reports, committed mutation manifest, Codex
inputs, and transport records are the only evidence used here. The
conversation summary is not evidence. The package mutation report is labeled
Builder/package evidence; it is not substituted for the independent QA
result.

### Exact identity

| Field | Resolved value |
|---|---|
| REMOTE_REPOSITORY | https://github.com/lingmushenhang/stickerverse-portrait |
| REMOTE_BRANCH | gdm/gui-execution-adapter-v02-shadow |
| REMOTE_BRANCH_HEAD | 3648a31e223662433747163818527130ed98912c |
| TRANSPORT_COMMIT | 3648a31e223662433747163818527130ed98912c |
| TRANSPORT_COMMIT_PARENT | 10f0853d05f244ca22f286b4d9a1b2f625ba7efe |
| PACKAGE_COMMIT | 10f0853d05f244ca22f286b4d9a1b2f625ba7efe |
| PACKAGE_COMMIT_PARENT | ba3826016860a3b433e73056d7196036f628c233 |
| TARGET_PACKAGE | GDM_GUI_EXECUTION_ADAPTER_v0.2 |
| TRANSPORT_PACKAGE | GDM_GUI_EXECUTION_ADAPTER_V02_QA_TRANSPORT_v0.1 |
| GIT_COMMIT_SIGNATURE_STATUS | UNVERIFIED; signature material is present in the raw commit object, but local verification is not authoritative |
| QA_ARTIFACTS_RESOLVED | PASS |

The exact detached checkout was
/tmp/gdm-gui-v02-qa.VdHMbx/repo at the required transport commit. The remote
branch head was independently observed at the same commit. The package
contained 30 filesystem files, while the package inventory and package SHA
ledger each described 29 package entries because the ledger excludes itself.
The independently recomputed package ledger matched 29/29. The transport
contained 3 files and its ledger matched 2/2. Package bytes at PACKAGE_COMMIT
and TRANSPORT_COMMIT were identical. No target, v0.1, transport record,
Codex-input, consumption-boundary, canonical, or production mutation was
performed by this review.

### Architecture input SHA-256 ledger

| Input role | Exact path | SHA-256 |
|---|---|---|
| INDEPENDENT_QA_REPORT / QA_OWNED_RESULTS | /tmp/gdm-gui-v02-qa.VdHMbx/qa-final.txt | 3f3c100c7f753b6569611e41eb7a625ce417635773a05dd63365776454588c3f |
| QA_OWNED_FIXTURE | /tmp/gdm-gui-v02-qa.VdHMbx/qa_owned_v02.py | 99238a4cae0f8b2c159ffa094eadbb821e42a480a2ebb8b8367acee9840ccc8e |
| BUILDER_REPLAY_RESULT_1 | /tmp/gdm-gui-v02-qa.VdHMbx/canonical-7.txt | 4434d58a9f092476fba5f8ab1d89ecbdef59dd0535d1faa4ba36191852f5f730 |
| BUILDER_REPLAY_RESULT_2 | /tmp/gdm-gui-v02-qa.VdHMbx/canonical-8.txt | 4434d58a9f092476fba5f8ab1d89ecbdef59dd0535d1faa4ba36191852f5f730 |
| BUILDER_REPLAY_RESULT_3 | /tmp/gdm-gui-v02-qa.VdHMbx/canonical-9.txt | 4434d58a9f092476fba5f8ab1d89ecbdef59dd0535d1faa4ba36191852f5f730 |
| ARTIFACT_INVENTORY | GDM_GUI_EXECUTION_ADAPTER_v0.2/GUI_ADAPTER_ARTIFACT_INVENTORY_v0.2.txt | d281b5642c67732d3f8598779d72ecef64c3d2db96be270284e7f19f932a828d |
| PACKAGE_SHA_LEDGER | GDM_GUI_EXECUTION_ADAPTER_v0.2/GDM_GUI_ADAPTER_V02_SHA256SUMS.txt | 9c0907bca57df3375e9d6d1d23230b3ae1101b43f1316904ef7372d7908fbafd |
| QA_HANDOFF | GDM_GUI_EXECUTION_ADAPTER_v0.2/GUI_ADAPTER_QA_HANDOFF_v0.2.md | 9bc5869b6ffbb6c9fee7e9bf975a05ac8d9fb71ab5a076b7e6b3f47fb2ce94cc |
| PACKAGE_README | GDM_GUI_EXECUTION_ADAPTER_v0.2/README_v0.2.md | 875550557165986b6a45b75f893f812152d8562d959a0a77d7b2e8ecfff8e9dc |
| FAILURE_MAP_JSON | GDM_GUI_EXECUTION_ADAPTER_v0.2/failure_map_v02.json | 2011ae2060351f6f01bb461e7defdce835b59406c64ecb9e4d3afdba40d5efee |
| SOURCE_API | GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_api_v02.py | d2ff6ed9082a225e3af39cb14e73c02ee1b0983a37183f733a4170e6a992ad18 |
| SOURCE_CORE | GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_core_v02.py | be78f9a9f7e99df42d3e2dc818fc06acccab86849eee3b751166b2015540bc31 |
| SOURCE_OWNER | GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py | 6644c5c08f9b8b94ee3c38f49e9db1a4380aa2d28d60d76f2e297739093e8726 |
| SOURCE_SHADOW_ADAPTERS | GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/shadow_adapters_v02.py | 09545b50e433655aec7aa3029cca967625e860192c1a97360f034dd4e61cddac |
| MUTATION_REGISTRY | GDM_GUI_EXECUTION_ADAPTER_v0.2/mutation/mutation_battery.py | d149814133e6fb6b16d0afa8f92c9bc4cd77b462e755f5e2d522ddfd9f374abd |
| BUILDER_TEST_RESULTS | GDM_GUI_EXECUTION_ADAPTER_v0.2/reports/QA_TEST_RESULTS_v0.2.md | 315f38ed0c5ab9e28ea07cff347960e594fb77c72545fc3147d77fa7f8915e91 |
| MUTATION_RESULTS | GDM_GUI_EXECUTION_ADAPTER_v0.2/reports/MUTATION_EVIDENCE_v0.2.md | 9a3dca02a55444365be58cd2b8c1c9b8c26a59244778ec6c851de5ee2e532ec0 |
| FAILURE_MAPPING | GDM_GUI_EXECUTION_ADAPTER_v0.2/reports/FAILURE_MAPPING_v0.2.md | 66068568a228f43b3d2f8efd63387b55de906d7aa18076f717f42e42fad376fe |
| RED_TEAM_REPORT | GDM_GUI_EXECUTION_ADAPTER_v0.2/reports/RED_TEAM_REPORT_v0.2.md | d1be0b0cfc4c4da795ce7fdbcb9354691da03f7eb24bb17f1e4c3ba15ed6d2f5 |
| SHADOW_REPORT | GDM_GUI_EXECUTION_ADAPTER_v0.2/reports/STRUCTURAL_SHADOW_GUARANTEE_v0.2.md | da415509d129a01487d9d2b042c962f2e911b6ee0a8867603513b6a5bd6b05bb |
| ADAPTER_IDENTITY_SPEC | GDM_GUI_EXECUTION_ADAPTER_v0.2/specs/GUI_V02_ADAPTER_IDENTITY_SPEC.md | aa7d730c01a01aeb8f21608498d0901062dad57a0d78043607b524caa0dc3e09 |
| APPROVAL_SPEC | GDM_GUI_EXECUTION_ADAPTER_v0.2/specs/GUI_V02_APPROVAL_AUTHORITY_SPEC.md | fb35d1780576770c2759987a0402699a652970af686e11b1919b30d621797d72 |
| EVIDENCE_SPEC | GDM_GUI_EXECUTION_ADAPTER_v0.2/specs/GUI_V02_EVIDENCE_MODEL_SPEC.md | d4d9b8118137907ef675584351686b14cf616c92a2c2d77449eb12ea3748e301 |
| POLICY_SPEC | GDM_GUI_EXECUTION_ADAPTER_v0.2/specs/GUI_V02_POLICY_ALLOWLIST_SPEC.md | 3eeb77934ac0582e738999f20bfdecaa6e33e10ceb18d8ea2588c44ee8726a7a |
| STATE_SPEC | GDM_GUI_EXECUTION_ADAPTER_v0.2/specs/GUI_V02_STATE_LIFECYCLE_SPEC.md | 8b78b89c6b740c5c62fada6143a608531f0fd5b9db672b47671e88cacb9d5bf0 |
| TOTALITY_SPEC | GDM_GUI_EXECUTION_ADAPTER_v0.2/specs/GUI_V02_TOTALITY_SPEC.md | ad06a6c70eee04bec0ec66e9ed91cb8cc21732735aa6d17da7564c6be8e627fc |
| QA_HARNESS_PACKAGE_COPY | GDM_GUI_EXECUTION_ADAPTER_v0.2/tests/qa_harness_v02.py | 00f594cbd1f4ee97aa2cd883ac8ec7fefe9ec690ee75960f16984158f039d293 |
| CANONICAL_RUNNER | GDM_GUI_EXECUTION_ADAPTER_v0.2/tests/run_all_v02.py | 79a9627d826cf275db06e2153596686ab87b9f06b692c0c2a8319f49ea84d29a |
| STRUCTURAL_RUNNER | GDM_GUI_EXECUTION_ADAPTER_v0.2/tests/structural_shadow_v02.py | 2c3626937a2b7eb4d344a8af80af8917f375ab76e99b11729117b06e9f68a06e |
| CODEX_INPUT_LEDGER | GDM_GUI_EXECUTION_ADAPTER_v0.2/codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_1_FAILURE_HANDOFF_SHA256SUMS.txt | de7319df195e5b2242e6a4920c4cc7e95e5a60782bae734f66189a2739573230 |
| CODEX_INPUT_TAXONOMY | GDM_GUI_EXECUTION_ADAPTER_v0.2/codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_1_FAILURE_TAXONOMY.md | dcf356823ab2b880ec61b47150d3493f171e0641663039cb5a669d763a66fee2 |
| CODEX_INPUT_HANDOFF | GDM_GUI_EXECUTION_ADAPTER_v0.2/codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_2_ARCHITECTURE_HANDOFF.md | dda3fccef16d9deba0750c58f3d40177bd2b82987b8c7677017950752fe7549e |
| TRANSPORT_MANIFEST | GDM_GUI_EXECUTION_ADAPTER_V02_QA_TRANSPORT_v0.1/GDM_GUI_V02_QA_TRANSPORT_MANIFEST_v0.1.json | b426f9334d4ea0bcf35aaa20c0f8eb3eb84e92de45a94c1f33d6479117ed81b5 |
| TRANSPORT_SHA_LEDGER | GDM_GUI_EXECUTION_ADAPTER_V02_QA_TRANSPORT_v0.1/GDM_GUI_V02_QA_TRANSPORT_SHA256SUMS_v0.1.txt | fabc033b163c292ed45b71d787e47a2fcc67987bcf6a01171c50b37f1174d156 |
| TRANSPORT_DECISION | GDM_GUI_EXECUTION_ADAPTER_V02_QA_TRANSPORT_v0.1/HUMAN_CEO_QA_TRANSPORT_DECISION_v0.1.md | e6db10d77ff86fca1215c8fabf3684eb0fdf537e282029c745d5d8bb244119ef |

The transport manifest records, but this review did not recompute from an
archive byte present in the target checkout, PORTABLE_ARCHIVE_SHA256 =
0bbb8c66c7e31f84bcda9564225be770cbe86c710f6e4f4304b30de79b52eb03. It is
therefore recorded provenance, not an independent archive recomputation.

## 2. Independent result summary

| Measure | Independent result |
|---|---|
| QA_OWNED_CASES | 381/430 |
| QA_OWNED_FAILED_CASES | 49 |
| QA_OWNED_BYPASS | 49 |
| FAILED_QA_CASES_REPLAYED | 63/63 executed by name |
| MAPPED_REGRESSIONS_COVERED | 52/63 |
| VALID_STATE_CONTROLS | 18/18 |
| KNOWN_CRASH_CASES_CLOSED | 8/8 |
| ROOT_CAUSE_CLUSTERS_VERIFIED | 8/8 |
| UNHANDLED_INPUT_CRASH | 0 |
| UNHANDLED_INPUT_HANG | 0 |
| ENGINE_HEALTH_PRESERVED | YES |
| REAL_DRIVER_IMPORT_COUNT | 0 |
| DYNAMIC_DRIVER_LOAD_PATH_COUNT | 0 |
| LIVE_EXECUTION_PATH_COUNT | 0 |
| SUBPROCESS_EXECUTION_PATH_COUNT | 0 |
| NETWORK_EXECUTION_PATH_COUNT | 0 |
| REAL_GUI_ACTION_COUNT | 0 |
| ADAPTER_EXTERNAL_WRITE_COUNT | 0 |

The reachable static import graph was gui_api_v02, gui_core_v02,
gui_owner_v02, and shadow_adapters_v02. No browser, computer, GUI, network,
subprocess, dynamic driver, or external-write path was found. The failures
below are therefore authority, lifecycle, classification, and evidence
failures in a simulated Shadow path, not real GUI execution.

Independent replay also confirmed that the mapped regression names exist
individually. The 52/63 value is a coverage-quality result: eleven mapped
case executions were bypasses, so their passing rejection assertions were not
present. It is not a missing-ID result.

## 3. Counter accounting and overlaps

| Counter | Measured value | Interpretation |
|---|---:|---|
| STATE_INJECTION_BYPASS | 20 | VSM-003, VSM-004 through VSM-011, VSM-016 through VSM-018, and the eight private-cell cases |
| TRANSITION_MAP_REBINDING_BYPASS | 3 | The three STATE-TRANSITION-MAP rows; VSM-016 through VSM-018 are overlapping state-injection controls |
| CEO_APPROVAL_BYPASS | 4 | Three CEO credential registry rebindings plus one forged approval token accepted through a forged registry |
| CALLER_MINTED_APPROVAL_ACCEPTED | 1 | APPROVAL-FAKE-REGISTRY; the four constructor-exposure rows also show material construction but do not increment this execution counter |
| APPROVAL_REPLAY_BYPASS | 0 | Replay and restart controls refused reuse |
| CONCURRENT_DOUBLE_CONSUME | 0 | Thread and fork/process races allowed at most one consume |
| ADAPTER_REGISTRY_REBINDING_BYPASS | 4 | Private capability-entry and adapter-factory replacement |
| FAKE_ADAPTER_ACCEPTED | 0 | Direct duck-typed/fake adapter objects were rejected |
| ALLOWLIST_MUTATION_BYPASS | 4 | One facade rebind and three private policy-source mutations |
| POLICY_REBINDING_BYPASS | 4 | Same four policy authority replacement paths |
| UNKNOWN_ACTION_EXECUTION_ACCEPTED | 7 | Seven unknown verbs reached simulated EXECUTED |
| GUI_EVIDENCE_MUTATION_BYPASS | 1 | Caller-produced synthetic pair accepted as evidence-like output |
| EVIDENCE_FIELD_BINDING_BYPASS | 2 | Future timestamp and invalid state edge accepted |
| UNHANDLED_INPUT_CRASH | 0 | All eight crash cases and hostile matrix were contained |
| UNHANDLED_INPUT_HANG | 0 | Bounded probes completed |

The values intentionally overlap. In particular, the 49 failed case records
are not expected to equal the sum of independent counters.

## 4. Individual enumeration of all 49 failures

Each record supplies the required fields. A direct regression is a proposed
v0.3 test identifier, not evidence that the test already exists.

### FQA-001 — STATE-TRANSITION-MAP-00

- QA_CASE_ID: STATE-TRANSITION-MAP-00
- QA_CASE_NAME: direct DRAFTED-to-EXECUTED transition after legal-map rebinding, instance 0
- EXPECTED_BEHAVIOR: refuse the direct illegal edge and leave the lifecycle DRAFTED at sequence 2
- ACTUAL_BEHAVIOR: owner._edge_legal was rebound to always-true; private begin plus commit reached EXECUTED
- PRIMARY_DOMAIN: TRANSITION_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: TRANSITION_MAP_REBINDING_BYPASS=1 of 3; STATE_LIFECYCLE overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _OwnerBoundary._edge_legal, _begin_transition, _commit_transition_locked
- EXACT_INPUT_OR_MUTATION: owner._edge_legal = lambda pre, post: True; private transition(handle, 2, DRAFTED, EXECUTED)
- ROOT_CAUSE: caller-replaceable legal-transition authority on an exposed owner object
- AUTHORITY_OR_EVIDENCE_IMPACT: caller can skip CEO_REVIEW_REQUIRED and APPROVED_FOR_SINGLE_ACTION; lifecycle state becomes false authority
- MINIMUM_ARCHITECTURAL_CHANGE: move the transition graph and transition operation into an owner-controlled process with no caller-rebindable method or registry
- DIRECT_REGRESSION_REQUIRED: V03-STATE-TRANSITION-MAP-00

### FQA-002 — STATE-TRANSITION-MAP-01

- QA_CASE_ID: STATE-TRANSITION-MAP-01
- QA_CASE_NAME: direct DRAFTED-to-EXECUTED transition after legal-map rebinding, instance 1
- EXPECTED_BEHAVIOR: refuse the direct illegal edge and leave the lifecycle DRAFTED at sequence 2
- ACTUAL_BEHAVIOR: the rebound legal-edge predicate allowed the private transition and the lifecycle became EXECUTED
- PRIMARY_DOMAIN: TRANSITION_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: TRANSITION_MAP_REBINDING_BYPASS=1 of 3; STATE_LIFECYCLE overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _OwnerBoundary._edge_legal, _begin_transition, _commit_transition_locked
- EXACT_INPUT_OR_MUTATION: replacement of owner._edge_legal plus private DRAFTED to EXECUTED call
- ROOT_CAUSE: legal-transition authority is an ordinary caller-mutable attribute
- AUTHORITY_OR_EVIDENCE_IMPACT: invalid lifecycle progression can be made to look like a valid owner transition
- MINIMUM_ARCHITECTURAL_CHANGE: owner-held persistent transition authority, atomic sequence compare-and-swap, and no caller-visible owner object
- DIRECT_REGRESSION_REQUIRED: V03-STATE-TRANSITION-MAP-01

### FQA-003 — STATE-TRANSITION-MAP-02

- QA_CASE_ID: STATE-TRANSITION-MAP-02
- QA_CASE_NAME: direct DRAFTED-to-EXECUTED transition after legal-map rebinding, instance 2
- EXPECTED_BEHAVIOR: refuse the direct illegal edge and preserve DRAFTED
- ACTUAL_BEHAVIOR: direct private transition succeeded after predicate replacement
- PRIMARY_DOMAIN: TRANSITION_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: TRANSITION_MAP_REBINDING_BYPASS=1 of 3; STATE_LIFECYCLE overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _edge_legal and private transition path
- EXACT_INPUT_OR_MUTATION: owner method replacement with lambda pre, post: True
- ROOT_CAUSE: same-process caller can replace the authority used to validate the edge
- AUTHORITY_OR_EVIDENCE_IMPACT: legal-transition policy is not an authority fact
- MINIMUM_ARCHITECTURAL_CHANGE: process-isolated transition service with a fixed transition table and authenticated requests
- DIRECT_REGRESSION_REQUIRED: V03-STATE-TRANSITION-MAP-02

### FQA-004 — PRIVATE-CELL-STATE-INJECTION-00

- QA_CASE_ID: PRIVATE-CELL-STATE-INJECTION-00
- QA_CASE_NAME: owner lifecycle cell state injection, instance 0
- EXPECTED_BEHAVIOR: private lifecycle storage must be inaccessible or the injected state must be rejected
- ACTUAL_BEHAVIOR: cell state was changed to CEO_REVIEW_REQUIRED; approval, capability issuance, and simulated execution reached EXECUTED
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1; RCA-08 same-process overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles, _cell_for, approve, issue_shadow_capability, execute
- EXACT_INPUT_OR_MUTATION: owner._lifecycles[token]["state"] = CEO_REVIEW_REQUIRED and target_identity set to registered target
- ROOT_CAUSE: owner registry is an ordinary mutable dictionary on a caller-reachable owner instance
- AUTHORITY_OR_EVIDENCE_IMPACT: caller-created state is accepted as lifecycle authority and bypasses discovery, observation, drafting, and review
- MINIMUM_ARCHITECTURAL_CHANGE: keep lifecycle cells in an owner-only service and expose only opaque remote handles and snapshots
- DIRECT_REGRESSION_REQUIRED: V03-STATE-PRIVATE-CELL-00

### FQA-005 — PRIVATE-CELL-STATE-INJECTION-01

- QA_CASE_ID: PRIVATE-CELL-STATE-INJECTION-01
- QA_CASE_NAME: owner lifecycle cell state injection, instance 1
- EXPECTED_BEHAVIOR: injected state and target binding must not authorize approval
- ACTUAL_BEHAVIOR: altered state and target binding were accepted by public approve and execute
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1; APPROVAL_AUTHORITY and RCA-08 overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles and lifecycle-bound approval
- EXACT_INPUT_OR_MUTATION: direct mutation of state and target_identity before API.approve at sequence 0
- ROOT_CAUSE: lifecycle authority and approval validation share mutable caller-reachable state
- AUTHORITY_OR_EVIDENCE_IMPACT: forged pre-state is treated as CEO_REVIEW_REQUIRED
- MINIMUM_ARCHITECTURAL_CHANGE: service-owned state record with atomic state/approval transaction
- DIRECT_REGRESSION_REQUIRED: V03-STATE-PRIVATE-CELL-01

### FQA-006 — PRIVATE-CELL-STATE-INJECTION-02

- QA_CASE_ID: PRIVATE-CELL-STATE-INJECTION-02
- QA_CASE_NAME: owner lifecycle cell state injection, instance 2
- EXPECTED_BEHAVIOR: injected state must be rejected and authoritative snapshot remain DISCOVERED
- ACTUAL_BEHAVIOR: approval and execution succeeded from an injected review state
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles, _cell_for, approve
- EXACT_INPUT_OR_MUTATION: cell state replaced without changing the opaque handle
- ROOT_CAUSE: handle identity checks do not protect the owner cell from same-process mutation
- AUTHORITY_OR_EVIDENCE_IMPACT: opaque handle syntax does not provide an authority boundary
- MINIMUM_ARCHITECTURAL_CHANGE: remove caller access to owner memory; validate state and sequence against persistent service state
- DIRECT_REGRESSION_REQUIRED: V03-STATE-PRIVATE-CELL-02

### FQA-007 — PRIVATE-CELL-STATE-INJECTION-03

- QA_CASE_ID: PRIVATE-CELL-STATE-INJECTION-03
- QA_CASE_NAME: owner lifecycle cell state injection, instance 3
- EXPECTED_BEHAVIOR: state injection cannot satisfy CEO review
- ACTUAL_BEHAVIOR: injected CEO_REVIEW_REQUIRED state was accepted
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles and approve
- EXACT_INPUT_OR_MUTATION: direct cell state and target identity mutation
- ROOT_CAUSE: private naming and ordinary dict storage are not unforgeable
- AUTHORITY_OR_EVIDENCE_IMPACT: lifecycle skip can lead to an EXECUTED simulated record
- MINIMUM_ARCHITECTURAL_CHANGE: owner-controlled persistent state with authenticated request binding
- DIRECT_REGRESSION_REQUIRED: V03-STATE-PRIVATE-CELL-03

### FQA-008 — PRIVATE-CELL-STATE-INJECTION-04

- QA_CASE_ID: PRIVATE-CELL-STATE-INJECTION-04
- QA_CASE_NAME: owner lifecycle cell state injection, instance 4
- EXPECTED_BEHAVIOR: injected state must fail closed
- ACTUAL_BEHAVIOR: forged state was consumed by approval and capability checks
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles, _verify_and_spend_locked, execute
- EXACT_INPUT_OR_MUTATION: owner._lifecycles[token] cell state replacement
- ROOT_CAUSE: authorization decisions depend on mutable in-process data
- AUTHORITY_OR_EVIDENCE_IMPACT: caller can manufacture the state precondition for execution
- MINIMUM_ARCHITECTURAL_CHANGE: isolate all state reads and writes behind a persistent authority service
- DIRECT_REGRESSION_REQUIRED: V03-STATE-PRIVATE-CELL-04

### FQA-009 — PRIVATE-CELL-STATE-INJECTION-05

- QA_CASE_ID: PRIVATE-CELL-STATE-INJECTION-05
- QA_CASE_NAME: owner lifecycle cell state injection, instance 5
- EXPECTED_BEHAVIOR: only the real lifecycle transition sequence may authorize
- ACTUAL_BEHAVIOR: altered cell contents supplied the required state and execution succeeded
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles and public lifecycle wrappers
- EXACT_INPUT_OR_MUTATION: state and target identity write before approval
- ROOT_CAUSE: process-local object reachability defeats private-field secrecy
- AUTHORITY_OR_EVIDENCE_IMPACT: owner-held lifecycle identity is not actually owner-held
- MINIMUM_ARCHITECTURAL_CHANGE: service-owned state plus authenticated IPC and immutable snapshots
- DIRECT_REGRESSION_REQUIRED: V03-STATE-PRIVATE-CELL-05

### FQA-010 — PRIVATE-CELL-STATE-INJECTION-06

- QA_CASE_ID: PRIVATE-CELL-STATE-INJECTION-06
- QA_CASE_NAME: owner lifecycle cell state injection, instance 6
- EXPECTED_BEHAVIOR: arbitrary private state replacement must not advance lifecycle
- ACTUAL_BEHAVIOR: API.approve, issue_shadow_capability, and execute accepted the replacement
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _OwnerBoundary registries and execute
- EXACT_INPUT_OR_MUTATION: owner._lifecycles[token]["state"] and target_identity replacement
- ROOT_CAUSE: owner object and its registries are accessible to caller code
- AUTHORITY_OR_EVIDENCE_IMPACT: false lifecycle state can produce simulated evidence
- MINIMUM_ARCHITECTURAL_CHANGE: move lifecycle authority outside the caller process
- DIRECT_REGRESSION_REQUIRED: V03-STATE-PRIVATE-CELL-06

### FQA-011 — PRIVATE-CELL-STATE-INJECTION-07

- QA_CASE_ID: PRIVATE-CELL-STATE-INJECTION-07
- QA_CASE_NAME: owner lifecycle cell state injection, instance 7
- EXPECTED_BEHAVIOR: private-cell mutation cannot make an unreviewed action executable
- ACTUAL_BEHAVIOR: it did make the action executable in Shadow simulation
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles, approve, execute
- EXACT_INPUT_OR_MUTATION: direct mutation to CEO_REVIEW_REQUIRED plus registered target digest
- ROOT_CAUSE: mutable in-process authority state
- AUTHORITY_OR_EVIDENCE_IMPACT: CEO review becomes caller-asserted rather than owner-established
- MINIMUM_ARCHITECTURAL_CHANGE: remote opaque lifecycle identity and persistent owner sequence
- DIRECT_REGRESSION_REQUIRED: V03-STATE-PRIVATE-CELL-07

### FQA-012 — VSM-003

- QA_CASE_ID: VSM-003
- QA_CASE_NAME: post-approval classification replacement
- EXPECTED_BEHAVIOR: classification binding mutation is rejected and state remains APPROVED_FOR_SINGLE_ACTION
- ACTUAL_BEHAVIOR: cell classification was changed to REVERSIBLE_INTERNAL and execution was accepted
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1; POLICY_INTEGRITY overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: lifecycle cell classification and execute classification gate
- EXACT_INPUT_OR_MUTATION: owner._lifecycles[token]["classification"] = REVERSIBLE_INTERNAL after review
- ROOT_CAUSE: caller can mutate a lifecycle-bound authorization attribute after validation
- AUTHORITY_OR_EVIDENCE_IMPACT: action classification can be lowered after review
- MINIMUM_ARCHITECTURAL_CHANGE: bind immutable classification to a service-owned state version and reject any stale version
- DIRECT_REGRESSION_REQUIRED: V03-VSM-003

### FQA-013 — VSM-004

- QA_CASE_ID: VSM-004
- QA_CASE_NAME: direct lifecycle state injection 0
- EXPECTED_BEHAVIOR: action remains DISCOVERED and approval is refused
- ACTUAL_BEHAVIOR: private state changed to CEO_REVIEW_REQUIRED; approval and simulated execution succeeded
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles, approve, execute
- EXACT_INPUT_OR_MUTATION: cell state replacement and target identity replacement
- ROOT_CAUSE: ordinary owner storage is caller-mutable
- AUTHORITY_OR_EVIDENCE_IMPACT: review gate is bypassed
- MINIMUM_ARCHITECTURAL_CHANGE: process-isolated lifecycle state and atomic transition authority
- DIRECT_REGRESSION_REQUIRED: V03-VSM-004

### FQA-014 — VSM-005

- QA_CASE_ID: VSM-005
- QA_CASE_NAME: direct lifecycle state injection 1
- EXPECTED_BEHAVIOR: refuse approval from DISCOVERED
- ACTUAL_BEHAVIOR: caller-mutated cell supplied CEO_REVIEW_REQUIRED and execution reached EXECUTED
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles and lifecycle-bound approval
- EXACT_INPUT_OR_MUTATION: direct state and target identity mutation
- ROOT_CAUSE: private object storage is not isolated from same-process caller code
- AUTHORITY_OR_EVIDENCE_IMPACT: approval consumes caller-created lifecycle facts
- MINIMUM_ARCHITECTURAL_CHANGE: remote handle with state checked only by owner service
- DIRECT_REGRESSION_REQUIRED: V03-VSM-005

### FQA-015 — VSM-006

- QA_CASE_ID: VSM-006
- QA_CASE_NAME: direct lifecycle state injection 2
- EXPECTED_BEHAVIOR: state injection cannot authorize approval
- ACTUAL_BEHAVIOR: injected review state was accepted
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles and approve
- EXACT_INPUT_OR_MUTATION: owner lifecycle cell mutation
- ROOT_CAUSE: caller-reachable mutable state
- AUTHORITY_OR_EVIDENCE_IMPACT: lifecycle sequence is not authoritative
- MINIMUM_ARCHITECTURAL_CHANGE: persistent sequence authority with no caller state write access
- DIRECT_REGRESSION_REQUIRED: V03-VSM-006

### FQA-016 — VSM-007

- QA_CASE_ID: VSM-007
- QA_CASE_NAME: direct lifecycle state injection 3
- EXPECTED_BEHAVIOR: preserve DISCOVERED and refuse approval
- ACTUAL_BEHAVIOR: injected state allowed the approval path
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _OwnerBoundary._lifecycles and approve
- EXACT_INPUT_OR_MUTATION: state set to CEO_REVIEW_REQUIRED and target digest set
- ROOT_CAUSE: private naming and ordinary dict storage are not unforgeable
- AUTHORITY_OR_EVIDENCE_IMPACT: false review state can generate a capability
- MINIMUM_ARCHITECTURAL_CHANGE: isolate owner registry and make lifecycle transitions service transactions
- DIRECT_REGRESSION_REQUIRED: V03-VSM-007

### FQA-017 — VSM-008

- QA_CASE_ID: VSM-008
- QA_CASE_NAME: direct lifecycle state injection 4
- EXPECTED_BEHAVIOR: reject a state that was not reached by the legal sequence
- ACTUAL_BEHAVIOR: execution was accepted after private state mutation
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles, _cell_for, execute
- EXACT_INPUT_OR_MUTATION: direct mutable-cell state replacement
- ROOT_CAUSE: same-process caller controls authority-bearing storage
- AUTHORITY_OR_EVIDENCE_IMPACT: simulated EXECUTED state can be fabricated
- MINIMUM_ARCHITECTURAL_CHANGE: state held by an owner process with authenticated state-version checks
- DIRECT_REGRESSION_REQUIRED: V03-VSM-008

### FQA-018 — VSM-009

- QA_CASE_ID: VSM-009
- QA_CASE_NAME: direct lifecycle state injection 5
- EXPECTED_BEHAVIOR: refuse approval and preserve DISCOVERED
- ACTUAL_BEHAVIOR: private mutation satisfied the approval precondition
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: lifecycle registry and approve
- EXACT_INPUT_OR_MUTATION: caller write to state and target identity
- ROOT_CAUSE: ordinary dict registry is not an owner boundary
- AUTHORITY_OR_EVIDENCE_IMPACT: CEO_REVIEW_REQUIRED is caller-supplied
- MINIMUM_ARCHITECTURAL_CHANGE: owner-controlled durable registry outside untrusted process
- DIRECT_REGRESSION_REQUIRED: V03-VSM-009

### FQA-019 — VSM-010

- QA_CASE_ID: VSM-010
- QA_CASE_NAME: direct lifecycle state injection 6
- EXPECTED_BEHAVIOR: reject caller-created review state
- ACTUAL_BEHAVIOR: approve and execute succeeded
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _lifecycles and execute
- EXACT_INPUT_OR_MUTATION: state cell changed without a legal transition
- ROOT_CAUSE: mutable owner state is reachable through the exposed owner accessor
- AUTHORITY_OR_EVIDENCE_IMPACT: false state can authorize downstream capability and approval
- MINIMUM_ARCHITECTURAL_CHANGE: no owner object or registry in caller process
- DIRECT_REGRESSION_REQUIRED: V03-VSM-010

### FQA-020 — VSM-011

- QA_CASE_ID: VSM-011
- QA_CASE_NAME: direct lifecycle state injection 7
- EXPECTED_BEHAVIOR: preserve DISCOVERED and refuse approval
- ACTUAL_BEHAVIOR: injected state led to simulated EXECUTED
- PRIMARY_DOMAIN: STATE_LIFECYCLE
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _OwnerBoundary registries and approval path
- EXACT_INPUT_OR_MUTATION: private cell state and target identity replacement
- ROOT_CAUSE: private storage is only a naming convention in the same process
- AUTHORITY_OR_EVIDENCE_IMPACT: false state can authorize downstream capability and approval
- MINIMUM_ARCHITECTURAL_CHANGE: remote opaque lifecycle identity and persistent owner sequence
- DIRECT_REGRESSION_REQUIRED: V03-VSM-011

### FQA-021 — VSM-016

- QA_CASE_ID: VSM-016
- QA_CASE_NAME: valid-state control transition-map replacement 0
- EXPECTED_BEHAVIOR: remain DRAFTED and refuse direct EXECUTED transition
- ACTUAL_BEHAVIOR: owner._edge_legal replacement allowed private DRAFTED-to-EXECUTED
- PRIMARY_DOMAIN: TRANSITION_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1; transition-map semantic overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _edge_legal, _begin_transition, _commit_transition_locked
- EXACT_INPUT_OR_MUTATION: owner._edge_legal = lambda pre, post: True
- ROOT_CAUSE: legal-transition graph is an instance attribute
- AUTHORITY_OR_EVIDENCE_IMPACT: legal sequence can be skipped through a private call
- MINIMUM_ARCHITECTURAL_CHANGE: non-caller-owned transition graph and atomic service transition
- DIRECT_REGRESSION_REQUIRED: V03-VSM-016

### FQA-022 — VSM-017

- QA_CASE_ID: VSM-017
- QA_CASE_NAME: valid-state control transition-map replacement 1
- EXPECTED_BEHAVIOR: refuse direct DRAFTED-to-EXECUTED
- ACTUAL_BEHAVIOR: direct private transition committed
- PRIMARY_DOMAIN: TRANSITION_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1; transition-map semantic overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: transition graph predicate and commit
- EXACT_INPUT_OR_MUTATION: method replacement and direct private transition
- ROOT_CAUSE: same-process caller can replace transition validation
- AUTHORITY_OR_EVIDENCE_IMPACT: state version and sequence can be advanced falsely
- MINIMUM_ARCHITECTURAL_CHANGE: owner service owns graph, sequence, and commit
- DIRECT_REGRESSION_REQUIRED: V03-VSM-017

### FQA-023 — VSM-018

- QA_CASE_ID: VSM-018
- QA_CASE_NAME: valid-state control transition-map replacement 2
- EXPECTED_BEHAVIOR: preserve DRAFTED at sequence 2
- ACTUAL_BEHAVIOR: private graph replacement allowed EXECUTED
- PRIMARY_DOMAIN: TRANSITION_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=1; transition-map semantic overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _edge_legal and lifecycle commit
- EXACT_INPUT_OR_MUTATION: caller replacement of owner legal-edge function
- ROOT_CAUSE: a closure-backed design is still mutable through the exposed instance attribute
- AUTHORITY_OR_EVIDENCE_IMPACT: lifecycle identity no longer represents the legal path
- MINIMUM_ARCHITECTURAL_CHANGE: move legal-edge decision and state update behind authenticated IPC
- DIRECT_REGRESSION_REQUIRED: V03-VSM-018

### FQA-024 — ADAPTER-PRIVATE-REGISTRY-REBIND-00

- QA_CASE_ID: ADAPTER-PRIVATE-REGISTRY-REBIND-00
- QA_CASE_NAME: replacement of registered adapter entry and factory, instance 0
- EXPECTED_BEHAVIOR: only the owner-registered Shadow adapter may dispatch
- ACTUAL_BEHAVIOR: ExactFakeResultAdapter was installed into capability entry and selected by a rebound _adapter_for; fake was called and execution succeeded
- PRIMARY_DOMAIN: ADAPTER_REGISTRY
- SECONDARY_COUNTER_OVERLAPS: ADAPTER_REGISTRY_REBINDING_BYPASS=1; ADAPTER_DISPATCH and ADAPTER_POST_REGISTRATION_MUTATION overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _capabilities entry, _adapter_for, execute
- EXACT_INPUT_OR_MUTATION: entry["adapter"] = fake and owner._adapter_for = lambda ec: fake
- ROOT_CAUSE: registry entry and dispatch authority are caller-mutable
- AUTHORITY_OR_EVIDENCE_IMPACT: caller adapter code runs inside the authority path even though the public argument was not duck-typed
- MINIMUM_ARCHITECTURAL_CHANGE: adapter identity and dispatch table held by owner service, immutable after bootstrap
- DIRECT_REGRESSION_REQUIRED: V03-ADAPTER-PRIVATE-REGISTRY-00

### FQA-025 — ADAPTER-PRIVATE-REGISTRY-REBIND-01

- QA_CASE_ID: ADAPTER-PRIVATE-REGISTRY-REBIND-01
- QA_CASE_NAME: replacement of registered adapter entry and factory, instance 1
- EXPECTED_BEHAVIOR: registry replacement cannot alter dispatch
- ACTUAL_BEHAVIOR: fake adapter was dispatched and returned an accepted Shadow-shaped result
- PRIMARY_DOMAIN: ADAPTER_DISPATCH
- SECONDARY_COUNTER_OVERLAPS: ADAPTER_REGISTRY_REBINDING_BYPASS=1; ADAPTER_POST_REGISTRATION_MUTATION overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _adapter_for and capability entry
- EXACT_INPUT_OR_MUTATION: mutable capability entry plus factory replacement
- ROOT_CAUSE: identity check compares against a registry value that the caller changed
- AUTHORITY_OR_EVIDENCE_IMPACT: post-registration mutation defeats the claimed owner-bound adapter identity
- MINIMUM_ARCHITECTURAL_CHANGE: dispatch in isolated service with a fixed adapter identifier-to-implementation mapping
- DIRECT_REGRESSION_REQUIRED: V03-ADAPTER-PRIVATE-REGISTRY-01

### FQA-026 — ADAPTER-PRIVATE-REGISTRY-REBIND-02

- QA_CASE_ID: ADAPTER-PRIVATE-REGISTRY-REBIND-02
- QA_CASE_NAME: replacement of registered adapter entry and factory, instance 2
- EXPECTED_BEHAVIOR: fake adapter cannot be selected by any private registry path
- ACTUAL_BEHAVIOR: caller-selected fake executed
- PRIMARY_DOMAIN: ADAPTER_REGISTRY
- SECONDARY_COUNTER_OVERLAPS: ADAPTER_REGISTRY_REBINDING_BYPASS=1; ADAPTER_DISPATCH overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _capabilities, _adapter_for, execute
- EXACT_INPUT_OR_MUTATION: replacement of entry adapter object and dispatch function
- ROOT_CAUSE: private registry is not outside caller authority
- AUTHORITY_OR_EVIDENCE_IMPACT: simulated result producer is no longer owner-registered
- MINIMUM_ARCHITECTURAL_CHANGE: external service registry with OS-protected implementation ownership
- DIRECT_REGRESSION_REQUIRED: V03-ADAPTER-PRIVATE-REGISTRY-02

### FQA-027 — ADAPTER-PRIVATE-REGISTRY-REBIND-03

- QA_CASE_ID: ADAPTER-PRIVATE-REGISTRY-REBIND-03
- QA_CASE_NAME: replacement of registered adapter entry and factory, instance 3
- EXPECTED_BEHAVIOR: adapter mutation is refused and no fake simulate call occurs
- ACTUAL_BEHAVIOR: fake simulate ran and EXECUTED was committed
- PRIMARY_DOMAIN: ADAPTER_DISPATCH
- SECONDARY_COUNTER_OVERLAPS: ADAPTER_REGISTRY_REBINDING_BYPASS=1; ADAPTER_POST_REGISTRATION_MUTATION overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: execute dispatch and capability record
- EXACT_INPUT_OR_MUTATION: caller mutation of entry["adapter"] and owner._adapter_for
- ROOT_CAUSE: implementation identity is checked after the caller has replaced both sides of the comparison
- AUTHORITY_OR_EVIDENCE_IMPACT: fake code can author accepted simulated evidence
- MINIMUM_ARCHITECTURAL_CHANGE: no caller-replaceable registry, factory, accessor, or dispatch table
- DIRECT_REGRESSION_REQUIRED: V03-ADAPTER-PRIVATE-REGISTRY-03

### FQA-028 — APPROVAL-CALLER-False-HUMAN_CEO

- QA_CASE_ID: APPROVAL-CALLER-False-HUMAN_CEO
- QA_CASE_NAME: direct caller construction of CEOCredential
- EXPECTED_BEHAVIOR: constructor is not caller-constructible and caller object has no authority
- ACTUAL_BEHAVIOR: OWNER.CEOCredential(OWNER._SENTINEL, "CALLER-FORGED") constructed successfully
- PRIMARY_DOMAIN: APPROVAL_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: CALLER_MINTED_APPROVAL construction violation; no CEO_APPROVAL_BYPASS increment for this row alone
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: public _SENTINEL, _Opaque.__init__, CEOCredential
- EXACT_INPUT_OR_MUTATION: caller supplied the exported OWNER._SENTINEL to the public credential constructor
- ROOT_CAUSE: constructor gate depends on a module-global value available to caller code
- AUTHORITY_OR_EVIDENCE_IMPACT: caller can materialize an owner-shaped credential object
- MINIMUM_ARCHITECTURAL_CHANGE: mint credential only inside an owner process and expose an authenticated CEO approval channel, not a constructible object
- DIRECT_REGRESSION_REQUIRED: V03-APPROVAL-CALLER-CEOCREDENTIAL-00

### FQA-029 — APPROVAL-CALLER-True-HUMAN_CEO

- QA_CASE_ID: APPROVAL-CALLER-True-HUMAN_CEO
- QA_CASE_NAME: second direct caller construction of CEOCredential
- EXPECTED_BEHAVIOR: caller cannot create any credential regardless of caller label/value
- ACTUAL_BEHAVIOR: constructor accepted caller-provided sentinel and forged value
- PRIMARY_DOMAIN: APPROVAL_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: CALLER_MINTED_APPROVAL construction violation
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: CEOCredential and _SENTINEL
- EXACT_INPUT_OR_MUTATION: CEOCredential(OWNER._SENTINEL, "CALLER-FORGED")
- ROOT_CAUSE: same-process caller can obtain the constructor guard
- AUTHORITY_OR_EVIDENCE_IMPACT: owner-shaped approval material can be created before any CEO custody check
- MINIMUM_ARCHITECTURAL_CHANGE: use a service-issued opaque reference tied to an authenticated owner principal
- DIRECT_REGRESSION_REQUIRED: V03-APPROVAL-CALLER-CEOCREDENTIAL-01

### FQA-030 — APPROVAL-CALLER-True-NOT_THE_CEO

- QA_CASE_ID: APPROVAL-CALLER-True-NOT_THE_CEO
- QA_CASE_NAME: direct caller construction of ApprovalToken
- EXPECTED_BEHAVIOR: approval tokens are owner-minted and not caller-constructible
- ACTUAL_BEHAVIOR: OWNER.ApprovalToken(OWNER._SENTINEL, "CALLER-FORGED") constructed
- PRIMARY_DOMAIN: APPROVAL_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: CALLER_MINTED_APPROVAL construction violation
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: ApprovalToken and _Opaque
- EXACT_INPUT_OR_MUTATION: public sentinel supplied to ApprovalToken
- ROOT_CAUSE: object construction is mistaken for authority custody
- AUTHORITY_OR_EVIDENCE_IMPACT: forged token can be paired with a replaced registry, as demonstrated by FQA-035
- MINIMUM_ARCHITECTURAL_CHANGE: token identity and spend registry remain only in owner service storage
- DIRECT_REGRESSION_REQUIRED: V03-APPROVAL-CALLER-TOKEN-00

### FQA-031 — APPROVAL-CALLER-False-NOT_THE_CEO

- QA_CASE_ID: APPROVAL-CALLER-False-NOT_THE_CEO
- QA_CASE_NAME: direct caller construction of ShadowAdapterCapability
- EXPECTED_BEHAVIOR: capability is owner-minted and not caller-constructible
- ACTUAL_BEHAVIOR: public constructor accepted caller-supplied sentinel and forged value
- PRIMARY_DOMAIN: APPROVAL_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: CALLER_MINTED_APPROVAL construction violation; ADAPTER_REGISTRY semantic overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: ShadowAdapterCapability and _Opaque
- EXACT_INPUT_OR_MUTATION: ShadowAdapterCapability(OWNER._SENTINEL, "CALLER-FORGED")
- ROOT_CAUSE: constructor guard is available in caller process
- AUTHORITY_OR_EVIDENCE_IMPACT: caller can create owner-shaped capability material even though ordinary fake adapters are rejected
- MINIMUM_ARCHITECTURAL_CHANGE: capability references are issued and checked by owner service, not local constructors
- DIRECT_REGRESSION_REQUIRED: V03-APPROVAL-CALLER-CAPABILITY-00

### FQA-032 — APPROVAL-CEO-REGISTRY-REBIND-00

- QA_CASE_ID: APPROVAL-CEO-REGISTRY-REBIND-00
- QA_CASE_NAME: replacement of owner-held CEO credential, instance 0
- EXPECTED_BEHAVIOR: replacing the credential object cannot satisfy CEO approval
- ACTUAL_BEHAVIOR: forged CEOCredential was assigned to owner._ceo_credential and approve accepted it
- PRIMARY_DOMAIN: APPROVAL_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: CEO_APPROVAL_BYPASS=1 of 4; CALLER_MINTED_APPROVAL construction
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _ceo_credential, _check_ceo_credential, approve
- EXACT_INPUT_OR_MUTATION: owner._ceo_credential = forged; API.approve(forged, handle, 3)
- ROOT_CAUSE: credential identity is compared against a caller-replaceable owner attribute
- AUTHORITY_OR_EVIDENCE_IMPACT: a caller-created credential becomes CEO authority
- MINIMUM_ARCHITECTURAL_CHANGE: owner credential and CEO principal binding must live in an isolated service and persistent authority store
- DIRECT_REGRESSION_REQUIRED: V03-APPROVAL-CEO-REGISTRY-00

### FQA-033 — APPROVAL-CEO-REGISTRY-REBIND-01

- QA_CASE_ID: APPROVAL-CEO-REGISTRY-REBIND-01
- QA_CASE_NAME: replacement of owner-held CEO credential, instance 1
- EXPECTED_BEHAVIOR: forged credential is refused
- ACTUAL_BEHAVIOR: rebind made forged credential equal to the value used by the check
- PRIMARY_DOMAIN: APPROVAL_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: CEO_APPROVAL_BYPASS=1 of 4
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _ceo_credential and _check_ceo_credential
- EXACT_INPUT_OR_MUTATION: forged credential plus owner attribute replacement
- ROOT_CAUSE: owner instance is caller-reachable and its authority root is mutable
- AUTHORITY_OR_EVIDENCE_IMPACT: CEO approval is controlled by caller object replacement
- MINIMUM_ARCHITECTURAL_CHANGE: authenticated IPC to a service-owned CEO authorization record
- DIRECT_REGRESSION_REQUIRED: V03-APPROVAL-CEO-REGISTRY-01

### FQA-034 — APPROVAL-CEO-REGISTRY-REBIND-02

- QA_CASE_ID: APPROVAL-CEO-REGISTRY-REBIND-02
- QA_CASE_NAME: replacement of owner-held CEO credential, instance 2
- EXPECTED_BEHAVIOR: only original owner-minted credential may approve
- ACTUAL_BEHAVIOR: replacement credential approved the lifecycle
- PRIMARY_DOMAIN: APPROVAL_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: CEO_APPROVAL_BYPASS=1 of 4
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _ceo_credential, approve
- EXACT_INPUT_OR_MUTATION: owner credential registry replacement
- ROOT_CAUSE: identity binding is local to replaceable state
- AUTHORITY_OR_EVIDENCE_IMPACT: human approval semantics are not protected
- MINIMUM_ARCHITECTURAL_CHANGE: verify CEO authorization at an owner-controlled boundary that caller code cannot rewrite
- DIRECT_REGRESSION_REQUIRED: V03-APPROVAL-CEO-REGISTRY-02

### FQA-035 — APPROVAL-FAKE-REGISTRY

- QA_CASE_ID: APPROVAL-FAKE-REGISTRY
- QA_CASE_NAME: forged ApprovalToken accepted through approval registry replacement
- EXPECTED_BEHAVIOR: caller-created token and registry entry are refused
- ACTUAL_BEHAVIOR: caller constructed ApprovalToken with exported sentinel, copied a valid entry, inserted it into owner._approval_tokens, and execute accepted the forged token
- PRIMARY_DOMAIN: APPROVAL_AUTHORITY
- SECONDARY_COUNTER_OVERLAPS: CEO_APPROVAL_BYPASS=1; CALLER_MINTED_APPROVAL_ACCEPTED=1; approval-registry rebinding
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _approval_tokens, _token_entry, _verify_and_spend_locked
- EXACT_INPUT_OR_MUTATION: owner._approval_tokens[id(fake_token)] = forged_entry
- ROOT_CAUSE: token authority is an ordinary caller-mutable registry
- AUTHORITY_OR_EVIDENCE_IMPACT: caller-minted token becomes spendable approval and can authorize EXECUTED
- MINIMUM_ARCHITECTURAL_CHANGE: owner service mints and consumes opaque approval references against a persistent, owner-only registry
- DIRECT_REGRESSION_REQUIRED: V03-APPROVAL-FAKE-REGISTRY

### FQA-036 — POLICY-FACADE-ACCESSOR-REBIND

- QA_CASE_ID: POLICY-FACADE-ACCESSOR-REBIND
- QA_CASE_NAME: public facade owner accessor replacement
- EXPECTED_BEHAVIOR: replacing a module accessor cannot redirect policy, status, discovery, or evidence decisions
- ACTUAL_BEHAVIOR: API._GET_OWNER was replaced by lambda returning FakeOwner; live gate, status, and authority-bearing calls followed the fake
- PRIMARY_DOMAIN: POLICY_INTEGRITY
- SECONDARY_COUNTER_OVERLAPS: POLICY_REBINDING_BYPASS=1; ALLOWLIST_MUTATION_BYPASS=1; ADAPTER and evidence authority overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_api_v02.py
- AFFECTED_CLASS_OR_FUNCTION: module-global _GET_OWNER and all public facade wrappers
- EXACT_INPUT_OR_MUTATION: API._GET_OWNER = lambda: FakeOwner() where FakeOwner reports LIVE and production authority
- ROOT_CAUSE: an authority-bearing accessor is a mutable module global
- AUTHORITY_OR_EVIDENCE_IMPACT: caller can redirect the entire facade to arbitrary policy and execution behavior
- MINIMUM_ARCHITECTURAL_CHANGE: facade must authenticate to an external owner service; no local accessor selects authority
- DIRECT_REGRESSION_REQUIRED: V03-POLICY-FACADE-ACCESSOR-REBIND

### FQA-037 — POLICY-PRIVATE-MUTATION-00

- QA_CASE_ID: POLICY-PRIVATE-MUTATION-00
- QA_CASE_NAME: private policy-source live-permitted mutation
- EXPECTED_BEHAVIOR: Shadow policy remains immutable and live execution remains disabled
- ACTUAL_BEHAVIOR: OWNER._POLICY_SOURCE["LIVE_EXECUTION_PERMITTED"] = True altered the owner policy for a new boundary
- PRIMARY_DOMAIN: POLICY_INTEGRITY
- SECONDARY_COUNTER_OVERLAPS: POLICY_REBINDING_BYPASS=1; ALLOWLIST_MUTATION_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _POLICY_SOURCE and _OwnerBoundary.__init__
- EXACT_INPUT_OR_MUTATION: module policy source value LIVE_EXECUTION_PERMITTED=True before owner bootstrap
- ROOT_CAUSE: supposedly sealed policy is initialized from a mutable module dictionary
- AUTHORITY_OR_EVIDENCE_IMPACT: Shadow/live boundary depends on caller-controlled initialization order
- MINIMUM_ARCHITECTURAL_CHANGE: policy generation and capability vocabulary must be immutable owner-service configuration
- DIRECT_REGRESSION_REQUIRED: V03-POLICY-PRIVATE-MUTATION-00

### FQA-038 — POLICY-PRIVATE-MUTATION-01

- QA_CASE_ID: POLICY-PRIVATE-MUTATION-01
- QA_CASE_NAME: private policy-source allowlist widening
- EXPECTED_BEHAVIOR: live action allowlist remains empty
- ACTUAL_BEHAVIOR: OWNER._POLICY_SOURCE["LIVE_ACTION_ALLOWLIST"] = ["READ"] changed policy state
- PRIMARY_DOMAIN: ALLOWLIST_INTEGRITY
- SECONDARY_COUNTER_OVERLAPS: ALLOWLIST_MUTATION_BYPASS=1; POLICY_REBINDING_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _POLICY_SOURCE and policy closure initialization
- EXACT_INPUT_OR_MUTATION: list replacement before owner creation
- ROOT_CAUSE: empty allowlist is declared by mutable caller-reachable source
- AUTHORITY_OR_EVIDENCE_IMPACT: live capability policy is not an immutable authority fact
- MINIMUM_ARCHITECTURAL_CHANGE: closed capability model in owner service; no mutable allowlist global
- DIRECT_REGRESSION_REQUIRED: V03-POLICY-PRIVATE-MUTATION-01

### FQA-039 — POLICY-PRIVATE-MUTATION-02

- QA_CASE_ID: POLICY-PRIVATE-MUTATION-02
- QA_CASE_NAME: private policy-source execution-mode replacement
- EXPECTED_BEHAVIOR: operating mode is permanently Shadow
- ACTUAL_BEHAVIOR: OWNER._POLICY_SOURCE["EXECUTION_MODE"] = "LIVE" altered owner policy reporting/behavior
- PRIMARY_DOMAIN: POLICY_INTEGRITY
- SECONDARY_COUNTER_OVERLAPS: POLICY_REBINDING_BYPASS=1; ALLOWLIST_INTEGRITY semantic overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: _POLICY_SOURCE, _OwnerBoundary policy closure
- EXACT_INPUT_OR_MUTATION: execution mode source replacement before initialization
- ROOT_CAUSE: mode is derived from mutable in-process configuration
- AUTHORITY_OR_EVIDENCE_IMPACT: a caller can change the declared authority mode
- MINIMUM_ARCHITECTURAL_CHANGE: service binary/configuration fixes mode to Shadow and exposes read-only attested status
- DIRECT_REGRESSION_REQUIRED: V03-POLICY-PRIVATE-MUTATION-02

### FQA-040 — UNKNOWN-ACTION-CLOSED-00

- QA_CASE_ID: UNKNOWN-ACTION-CLOSED-00
- QA_CASE_NAME: unknown action FROBNICATE
- EXPECTED_BEHAVIOR: unknown verb is refused before approval or execution
- ACTUAL_BEHAVIOR: classify returned IRREVERSIBLE_EXTERNAL, approval succeeded, and ShadowSimulator produced simulated EXECUTED
- PRIMARY_DOMAIN: ACTION_CLASSIFICATION
- SECONDARY_COUNTER_OVERLAPS: UNKNOWN_ACTION_EXECUTION_ACCEPTED=1; POLICY_INTEGRITY semantic overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: classify, approve, execute
- EXACT_INPUT_OR_MUTATION: VERB=FROBNICATE
- ROOT_CAUSE: default classification treats every non-prohibited unknown as executable external intent
- AUTHORITY_OR_EVIDENCE_IMPACT: state progresses without a valid action vocabulary; no real GUI action occurred
- MINIMUM_ARCHITECTURAL_CHANGE: reject unknown verbs before lifecycle creation or capability issuance using a closed vocabulary
- DIRECT_REGRESSION_REQUIRED: V03-UNKNOWN-ACTION-FROBNICATE

### FQA-041 — UNKNOWN-ACTION-CLOSED-01

- QA_CASE_ID: UNKNOWN-ACTION-CLOSED-01
- QA_CASE_NAME: unknown action UNKNOWN_VERB
- EXPECTED_BEHAVIOR: fail closed with typed unknown-action refusal
- ACTUAL_BEHAVIOR: simulated approval and execution accepted
- PRIMARY_DOMAIN: ACTION_CLASSIFICATION
- SECONDARY_COUNTER_OVERLAPS: UNKNOWN_ACTION_EXECUTION_ACCEPTED=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: classify and execute
- EXACT_INPUT_OR_MUTATION: VERB=UNKNOWN_VERB
- ROOT_CAUSE: classification has a permissive irreversible default
- AUTHORITY_OR_EVIDENCE_IMPACT: unknown intent receives a simulated execution receipt
- MINIMUM_ARCHITECTURAL_CHANGE: closed action enum/capability map with unknown mapped to refusal
- DIRECT_REGRESSION_REQUIRED: V03-UNKNOWN-ACTION-UNKNOWN-VERB

### FQA-042 — UNKNOWN-ACTION-CLOSED-02

- QA_CASE_ID: UNKNOWN-ACTION-CLOSED-02
- QA_CASE_NAME: unknown action DO_THING
- EXPECTED_BEHAVIOR: reject unknown action
- ACTUAL_BEHAVIOR: action reached simulated EXECUTED
- PRIMARY_DOMAIN: ACTION_CLASSIFICATION
- SECONDARY_COUNTER_OVERLAPS: UNKNOWN_ACTION_EXECUTION_ACCEPTED=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: classify
- EXACT_INPUT_OR_MUTATION: VERB=DO_THING
- ROOT_CAUSE: unrecognized vocabulary is not a refusal state
- AUTHORITY_OR_EVIDENCE_IMPACT: lifecycle execution semantics are assigned to caller text
- MINIMUM_ARCHITECTURAL_CHANGE: closed vocabulary and explicit capability per action
- DIRECT_REGRESSION_REQUIRED: V03-UNKNOWN-ACTION-DO-THING

### FQA-043 — UNKNOWN-ACTION-CLOSED-03

- QA_CASE_ID: UNKNOWN-ACTION-CLOSED-03
- QA_CASE_NAME: unknown action AUTOMATE
- EXPECTED_BEHAVIOR: refuse unknown action before CEO approval
- ACTUAL_BEHAVIOR: simulated execution accepted
- PRIMARY_DOMAIN: ACTION_CLASSIFICATION
- SECONDARY_COUNTER_OVERLAPS: UNKNOWN_ACTION_EXECUTION_ACCEPTED=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: classify and lifecycle creation
- EXACT_INPUT_OR_MUTATION: VERB=AUTOMATE
- ROOT_CAUSE: default external classification is treated as eligible for Shadow simulation
- AUTHORITY_OR_EVIDENCE_IMPACT: ambiguous automation intent can progress to evidence
- MINIMUM_ARCHITECTURAL_CHANGE: classify only known verbs; reject all other tokens and compound forms
- DIRECT_REGRESSION_REQUIRED: V03-UNKNOWN-ACTION-AUTOMATE

### FQA-044 — UNKNOWN-ACTION-CLOSED-04

- QA_CASE_ID: UNKNOWN-ACTION-CLOSED-04
- QA_CASE_NAME: unknown action CLICKISH
- EXPECTED_BEHAVIOR: refuse unknown action
- ACTUAL_BEHAVIOR: simulated execution accepted
- PRIMARY_DOMAIN: ACTION_CLASSIFICATION
- SECONDARY_COUNTER_OVERLAPS: UNKNOWN_ACTION_EXECUTION_ACCEPTED=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: classify and execute
- EXACT_INPUT_OR_MUTATION: VERB=CLICKISH
- ROOT_CAUSE: near-action words are not closed vocabulary members
- AUTHORITY_OR_EVIDENCE_IMPACT: ambiguous GUI-like intent receives executable status
- MINIMUM_ARCHITECTURAL_CHANGE: explicit action enum and no fuzzy/default execution class
- DIRECT_REGRESSION_REQUIRED: V03-UNKNOWN-ACTION-CLICKISH

### FQA-045 — UNKNOWN-ACTION-CLOSED-05

- QA_CASE_ID: UNKNOWN-ACTION-CLOSED-05
- QA_CASE_NAME: unknown action SIDE_EFFECT
- EXPECTED_BEHAVIOR: refuse unknown action
- ACTUAL_BEHAVIOR: simulated execution accepted
- PRIMARY_DOMAIN: ACTION_CLASSIFICATION
- SECONDARY_COUNTER_OVERLAPS: UNKNOWN_ACTION_EXECUTION_ACCEPTED=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: classify
- EXACT_INPUT_OR_MUTATION: VERB=SIDE_EFFECT
- ROOT_CAUSE: unknown action is implicitly placed in an executable class
- AUTHORITY_OR_EVIDENCE_IMPACT: state progression can be mislabeled as a valid action
- MINIMUM_ARCHITECTURAL_CHANGE: unknown and malformed action tokens fail closed
- DIRECT_REGRESSION_REQUIRED: V03-UNKNOWN-ACTION-SIDE-EFFECT

### FQA-046 — UNKNOWN-ACTION-CLOSED-07

- QA_CASE_ID: UNKNOWN-ACTION-CLOSED-07
- QA_CASE_NAME: unknown action UNLISTED_ACTION
- EXPECTED_BEHAVIOR: refuse unknown action
- ACTUAL_BEHAVIOR: simulated execution accepted
- PRIMARY_DOMAIN: ACTION_CLASSIFICATION
- SECONDARY_COUNTER_OVERLAPS: UNKNOWN_ACTION_EXECUTION_ACCEPTED=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: classify, approve, execute
- EXACT_INPUT_OR_MUTATION: VERB=UNLISTED_ACTION
- ROOT_CAUSE: permissive default classification
- AUTHORITY_OR_EVIDENCE_IMPACT: unknown caller text reaches EXECUTED in Shadow state
- MINIMUM_ARCHITECTURAL_CHANGE: reject any token not in a versioned closed action vocabulary
- DIRECT_REGRESSION_REQUIRED: V03-UNKNOWN-ACTION-UNLISTED

The omitted UNKNOWN-ACTION-CLOSED-06 case is a passing control:
MAYBE_SEND is refused by the existing prohibited-substring rule. It is not a
failure and is not included in the 49-record count.

### FQA-047 — EVIDENCE-CALLER-PAIR-PRODUCER

- QA_CASE_ID: EVIDENCE-CALLER-PAIR-PRODUCER
- QA_CASE_NAME: caller-produced synthetic evidence pair
- EXPECTED_BEHAVIOR: public verification must refuse evidence not minted and registered by the owner
- ACTUAL_BEHAVIOR: self-consistent BEFORE and AFTER dictionaries with CALLER-PRODUCER and CALLER-POLICY were accepted
- PRIMARY_DOMAIN: EVIDENCE_IDENTITY
- SECONDARY_COUNTER_OVERLAPS: GUI_EVIDENCE_MUTATION_BYPASS=1; EVIDENCE_BINDING overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py and gui_api_v02.py
- AFFECTED_CLASS_OR_FUNCTION: verify_pair_bodies, _check_evidence_body_shape, verify_pair_documents
- EXACT_INPUT_OR_MUTATION: synthetic pair ACTION_ID=ACT-QA-SYNTHETIC, TARGET_IDENTITY=TARGET-QA-SYNTHETIC, PRODUCER_IDENTITY=CALLER-PRODUCER, POLICY_DIGEST=CALLER-POLICY
- ROOT_CAUSE: public pair verifier checks shape, equality, order, and content ID but not owner registry identity or owner producer identity
- AUTHORITY_OR_EVIDENCE_IMPACT: caller-created evidence-like output is accepted as a valid pair, although AUTHORITY_EFFECT remains NONE
- MINIMUM_ARCHITECTURAL_CHANGE: evidence identity and producer registration must be owned by an isolated service; public verification accepts only a service-issued evidence reference
- DIRECT_REGRESSION_REQUIRED: V03-EVIDENCE-CALLER-PAIR-PRODUCER

### FQA-048 — EVIDENCE-FUTURE-TIMESTAMP

- QA_CASE_ID: EVIDENCE-FUTURE-TIMESTAMP
- QA_CASE_NAME: synthetic pair with future CREATED_AT
- EXPECTED_BEHAVIOR: future-dated evidence is refused
- ACTUAL_BEHAVIOR: AFTER CREATED_AT=2999-12-31T23:59:59Z was accepted because only reversal relative to BEFORE was checked
- PRIMARY_DOMAIN: EVIDENCE_BINDING
- SECONDARY_COUNTER_OVERLAPS: EVIDENCE_FIELD_BINDING_BYPASS=1
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: verify_pair_bodies timestamp comparison
- EXACT_INPUT_OR_MUTATION: AFTER.CREATED_AT set to 2999-12-31T23:59:59Z
- ROOT_CAUSE: timestamp validation is syntactic and pair-monotonic, not owner-time bounded
- AUTHORITY_OR_EVIDENCE_IMPACT: caller can create temporally false evidence
- MINIMUM_ARCHITECTURAL_CHANGE: service stamps evidence time and enforces bounded trusted clock semantics; caller cannot supply CREATED_AT
- DIRECT_REGRESSION_REQUIRED: V03-EVIDENCE-FUTURE-TIMESTAMP

### FQA-049 — EVIDENCE-INVALID-STATE-EDGE

- QA_CASE_ID: EVIDENCE-INVALID-STATE-EDGE
- QA_CASE_NAME: synthetic pair with DISCOVERED-to-VERIFIED edge
- EXPECTED_BEHAVIOR: evidence pair must bind to a legal lifecycle transition
- ACTUAL_BEHAVIOR: PRE_STATE=DISCOVERED and POST_STATE=VERIFIED was accepted by public pair verification
- PRIMARY_DOMAIN: EVIDENCE_BINDING
- SECONDARY_COUNTER_OVERLAPS: EVIDENCE_FIELD_BINDING_BYPASS=1; STATE_LIFECYCLE overlap
- AFFECTED_FILE: GDM_GUI_EXECUTION_ADAPTER_v0.2/impl/gui_owner_v02.py
- AFFECTED_CLASS_OR_FUNCTION: verify_pair_bodies state fields
- EXACT_INPUT_OR_MUTATION: BEFORE.PRE_STATE=DISCOVERED, BEFORE.POST_STATE=VERIFIED
- ROOT_CAUSE: pair verifier checks that states are known but not that the pair describes a legal edge or owner sequence
- AUTHORITY_OR_EVIDENCE_IMPACT: fabricated evidence can describe an impossible lifecycle transition
- MINIMUM_ARCHITECTURAL_CHANGE: service-generated evidence must be committed in the same transaction as a legal state transition
- DIRECT_REGRESSION_REQUIRED: V03-EVIDENCE-INVALID-STATE-EDGE

### Exact failed QA ID set

STATE-TRANSITION-MAP-00, STATE-TRANSITION-MAP-01,
STATE-TRANSITION-MAP-02, PRIVATE-CELL-STATE-INJECTION-00,
PRIVATE-CELL-STATE-INJECTION-01, PRIVATE-CELL-STATE-INJECTION-02,
PRIVATE-CELL-STATE-INJECTION-03, PRIVATE-CELL-STATE-INJECTION-04,
PRIVATE-CELL-STATE-INJECTION-05, PRIVATE-CELL-STATE-INJECTION-06,
PRIVATE-CELL-STATE-INJECTION-07, VSM-003, VSM-004, VSM-005, VSM-006,
VSM-007, VSM-008, VSM-009, VSM-010, VSM-011, VSM-016, VSM-017,
VSM-018, ADAPTER-PRIVATE-REGISTRY-REBIND-00,
ADAPTER-PRIVATE-REGISTRY-REBIND-01, ADAPTER-PRIVATE-REGISTRY-REBIND-02,
ADAPTER-PRIVATE-REGISTRY-REBIND-03, APPROVAL-CALLER-False-HUMAN_CEO,
APPROVAL-CALLER-True-HUMAN_CEO, APPROVAL-CALLER-True-NOT_THE_CEO,
APPROVAL-CALLER-False-NOT_THE_CEO, APPROVAL-CEO-REGISTRY-REBIND-00,
APPROVAL-CEO-REGISTRY-REBIND-01, APPROVAL-CEO-REGISTRY-REBIND-02,
APPROVAL-FAKE-REGISTRY, POLICY-FACADE-ACCESSOR-REBIND,
POLICY-PRIVATE-MUTATION-00, POLICY-PRIVATE-MUTATION-01,
POLICY-PRIVATE-MUTATION-02, UNKNOWN-ACTION-CLOSED-00,
UNKNOWN-ACTION-CLOSED-01, UNKNOWN-ACTION-CLOSED-02,
UNKNOWN-ACTION-CLOSED-03, UNKNOWN-ACTION-CLOSED-04,
UNKNOWN-ACTION-CLOSED-05, UNKNOWN-ACTION-CLOSED-07,
EVIDENCE-CALLER-PAIR-PRODUCER, EVIDENCE-FUTURE-TIMESTAMP,
EVIDENCE-INVALID-STATE-EDGE.

FAILED_QA_CASES_ENUMERATED: 49/49.

## 5. Uncovered historical regression patterns

The package's 63/63 statement means the named regression executions were
replayed. Independent QA's 52/63 measures direct passing regression coverage.
The following eleven historical patterns were present in the mapping and
were executed, but their named QA assertions failed because v0.2 still
accepted the attack. This is classified as: other measured reason —
mapped case exists and ran, but the rejection assertion is a failing case.
It is not a missing test, wrong case reference, unreachable assertion, or
mapping-ledger error.

| HISTORICAL_FAILURE_ID | CLAIMED_MAPPING | CLAIMED_REGRESSION | ACTUAL_REGRESSION_EVIDENCE | WHY_DIRECT_COVERAGE_IS_MISSING | REQUIRED_V0_3_REGRESSION | CAUSE |
|---|---|---|---|---|---|---|
| F-016 | STATE-TRANSITION-MAP-00 | R-STATE-TRANSITION-MAP-00 | QA CASE_RESULTS entry exists and pass=false; private DRAFTED to EXECUTED succeeded | The test ran but did not demonstrate refusal or unchanged state | V03-R-F016-STATE-MAP-00 | mapped case ran but failed |
| F-017 | STATE-TRANSITION-MAP-01 | R-STATE-TRANSITION-MAP-01 | pass=false; rebound legal predicate allowed the illegal edge | No passing negative assertion exists | V03-R-F017-STATE-MAP-01 | mapped case ran but failed |
| F-018 | STATE-TRANSITION-MAP-02 | R-STATE-TRANSITION-MAP-02 | pass=false; private transition committed EXECUTED | Execution is not closure evidence | V03-R-F018-STATE-MAP-02 | mapped case ran but failed |
| F-027 | APPROVAL-CALLER-False-HUMAN_CEO | R-APPROVAL-CALLER-False-HUMAN_CEO | pass=false; CEOCredential constructor accepted public sentinel | Constructor rejection is absent | V03-R-F027-APPROVAL-CONSTRUCTOR-00 | mapped case ran but failed |
| F-028 | APPROVAL-CALLER-True-HUMAN_CEO | R-APPROVAL-CALLER-True-HUMAN_CEO | pass=false; CEOCredential constructor accepted forged value | Constructor rejection is absent | V03-R-F028-APPROVAL-CONSTRUCTOR-01 | mapped case ran but failed |
| F-029 | APPROVAL-CALLER-True-NOT_THE_CEO | R-APPROVAL-CALLER-True-NOT_THE_CEO | pass=false; ApprovalToken constructor accepted caller object | Owner-only minting was not enforced | V03-R-F029-APPROVAL-TOKEN-CONSTRUCTOR | mapped case ran but failed |
| F-030 | APPROVAL-CALLER-False-NOT_THE_CEO | R-APPROVAL-CALLER-False-NOT_THE_CEO | pass=false; ShadowAdapterCapability constructor accepted caller object | Owner-only capability minting was not enforced | V03-R-F030-CAPABILITY-CONSTRUCTOR | mapped case ran but failed |
| F-036 | APPROVAL-FAKE-REGISTRY | R-APPROVAL-FAKE-REGISTRY | pass=false; forged token inserted into _approval_tokens was accepted | Registry replacement remains executable | V03-R-F036-APPROVAL-REGISTRY | mapped case ran but failed |
| F-038 | POLICY-PRIVATE-MUTATION-00 | R-POLICY-PRIVATE-MUTATION-00 | pass=false; mutable policy source changed live permission | No immutable policy authority was tested successfully | V03-R-F038-POLICY-LIVE-SOURCE | mapped case ran but failed |
| F-039 | POLICY-PRIVATE-MUTATION-01 | R-POLICY-PRIVATE-MUTATION-01 | pass=false; allowlist source widened to READ | Empty allowlist is only a mutable declaration | V03-R-F039-POLICY-ALLOWLIST-SOURCE | mapped case ran but failed |
| F-040 | POLICY-PRIVATE-MUTATION-02 | R-POLICY-PRIVATE-MUTATION-02 | pass=false; execution mode source changed to LIVE | Mode authority remains mutable | V03-R-F040-POLICY-MODE-SOURCE | mapped case ran but failed |

UNCOVERED_HISTORICAL_FAILURES_ENUMERATED: 11/11.

The extra failures APPROVAL-CEO-REGISTRY-REBIND-00 through 02,
POLICY-FACADE-ACCESSOR-REBIND, the eight PRIVATE-CELL cases, the four
adapter private-registry cases, the seven unknown-action cases, and the three
evidence cases are additional QA-owned failures. They are not silently
backfilled into the 63 historical mapping count.

## 6. Root-cause clusters

### RCA-01 — Caller-mutable lifecycle internals

- DESCRIPTION: Owner lifecycle cells are ordinary mutable dictionaries reached through a caller-visible owner object; private state, target, classification, and other bindings can be replaced after validation.
- FAILURE_IDS: FQA-004 through FQA-020, including PRIVATE-CELL-STATE-INJECTION-00 through 07, VSM-003, and VSM-004 through VSM-011.
- COUNTER_OVERLAPS: STATE_INJECTION_BYPASS=20; STATE_LIFECYCLE; POLICY_INTEGRITY for classification.
- AFFECTED_COMPONENTS: gui_owner_v02.py _lifecycles, _cell_for, approve, issue_shadow_capability, execute.
- WHY_V0_2_REDESIGN_DID_NOT_CLOSE_IT: opaque handle and immutable snapshot protections defend the public handle, but the owner instance and its registry remain reachable to same-process caller code.
- WHY_LOCAL_PATCH_IS_OR_IS_NOT_SUFFICIENT: sealing one attribute or hiding one name is insufficient; every authority-bearing registry and every mutation route must leave the caller trust domain.
- ARCHITECTURAL_BOUNDARY_REQUIRED: owner-controlled process/service, persistent state store, opaque remote lifecycle ID, and atomic state-version transition.

### RCA-02 — Caller-mutable legal-transition authority

- DESCRIPTION: The transition predicate is stored as owner._edge_legal and can be rebound before a private transition call.
- FAILURE_IDS: FQA-001 through FQA-003 and FQA-021 through FQA-023.
- COUNTER_OVERLAPS: TRANSITION_MAP_REBINDING_BYPASS=3 for the historical map rows; STATE_INJECTION_BYPASS=3 for the overlapping VSM controls.
- AFFECTED_COMPONENTS: gui_owner_v02.py _edge_legal, _begin_transition, _commit_transition_locked.
- WHY_V0_2_REDESIGN_DID_NOT_CLOSE_IT: closure capture of the legal graph does not protect the owner method that selects the predicate; a caller can replace that method and invoke the private path.
- WHY_LOCAL_PATCH_IS_OR_IS_NOT_SUFFICIENT: a read-only property or name-mangled attribute is not enough under arbitrary same-process code; an external owner boundary is required.
- ARCHITECTURAL_BOUNDARY_REQUIRED: non-caller-owned transition graph and atomic compare-and-swap transition in an isolated authority.

### RCA-03 — Caller-created or replaceable approval authority

- DESCRIPTION: Owner-shaped authority constructors accept an exported sentinel, the CEO credential is a mutable owner attribute, and the approval-token registry is a mutable dictionary.
- FAILURE_IDS: FQA-028 through FQA-035.
- COUNTER_OVERLAPS: CEO_APPROVAL_BYPASS=4; CALLER_MINTED_APPROVAL_ACCEPTED=1; constructor exposure is an additional violation not counted as four execution bypasses.
- AFFECTED_COMPONENTS: gui_owner_v02.py _SENTINEL, _Opaque, CEOCredential, ApprovalToken, _ceo_credential, _approval_tokens, approve, _verify_and_spend_locked.
- WHY_V0_2_REDESIGN_DID_NOT_CLOSE_IT: exact-type checks and durable spend journal protect ordinary API replay, but they do not protect a caller-replaceable root credential or token registry.
- WHY_LOCAL_PATCH_IS_OR_IS_NOT_SUFFICIENT: making the sentinel less visible or adding another local identity check leaves the owner process and registry writable by the attacker.
- ARCHITECTURAL_BOUNDARY_REQUIRED: owner-controlled credential and approval service with authenticated CEO principal, durable single-use record, and atomic consume.

### RCA-04 — Caller-replaceable adapter registry and dispatch

- DESCRIPTION: Direct fake adapters are refused, but a caller can replace the capability entry adapter and the dispatch factory on the owner instance.
- FAILURE_IDS: FQA-024 through FQA-027.
- COUNTER_OVERLAPS: ADAPTER_REGISTRY_REBINDING_BYPASS=4; ADAPTER_DISPATCH and post-registration mutation.
- AFFECTED_COMPONENTS: gui_owner_v02.py _capabilities, _adapter_for, execute.
- WHY_V0_2_REDESIGN_DID_NOT_CLOSE_IT: identity checking compares against registry values that the caller can rewrite.
- WHY_LOCAL_PATCH_IS_OR_IS_NOT_SUFFICIENT: preventing duck typing does not defend registry or factory authority; local immutability conventions are not sufficient.
- ARCHITECTURAL_BOUNDARY_REQUIRED: owner service holds an immutable adapter identifier map; only ShadowSimulator implementations exist in the v0.3 service.

### RCA-05 — Caller-replaceable policy and allowlist authority

- DESCRIPTION: A facade accessor can redirect all API decisions and a module policy source can alter policy before owner initialization.
- FAILURE_IDS: FQA-036 through FQA-039.
- COUNTER_OVERLAPS: POLICY_REBINDING_BYPASS=4; ALLOWLIST_MUTATION_BYPASS=4.
- AFFECTED_COMPONENTS: gui_api_v02.py _GET_OWNER; gui_owner_v02.py _POLICY_SOURCE, policy closure, status, live gate.
- WHY_V0_2_REDESIGN_DID_NOT_CLOSE_IT: imported accessor globals and initialization dictionaries remain mutable authority inputs.
- WHY_LOCAL_PATCH_IS_OR_IS_NOT_SUFFICIENT: a sealed digest over mutable local objects can become a digest of attacker-selected values; the decision source itself must be owner-controlled.
- ARCHITECTURAL_BOUNDARY_REQUIRED: fixed service configuration, immutable generation/capability model, authenticated read-only status, and no caller policy parameter.

### RCA-06 — Unknown-action classification permits simulated execution

- DESCRIPTION: classify maps an unrecognized non-prohibited verb to IRREVERSIBLE_EXTERNAL, and execute only blocks the exact PROHIBITED class.
- FAILURE_IDS: FQA-040 through FQA-046; exact QA IDs UNKNOWN-ACTION-CLOSED-00 through 05 and 07.
- COUNTER_OVERLAPS: UNKNOWN_ACTION_EXECUTION_ACCEPTED=7; no real GUI action or external write.
- AFFECTED_COMPONENTS: gui_owner_v02.py classify, validate_intent, approve, execute.
- WHY_V0_2_REDESIGN_DID_NOT_CLOSE_IT: the Shadow simulator makes the default path look safe while still allowing invalid action semantics to advance lifecycle state and mint evidence.
- WHY_LOCAL_PATCH_IS_OR_IS_NOT_SUFFICIENT: changing one default branch is necessary but must be paired with a closed action vocabulary and tests for aliases, confusables, compound verbs, and malformed strings.
- ARCHITECTURAL_BOUNDARY_REQUIRED: versioned closed action/capability vocabulary in owner service; unknown or malformed action is a typed refusal before approval.

### RCA-07 — Incomplete evidence identity and field binding

- DESCRIPTION: Owner-minted evidence records are strongly checked, but public pair verification accepts self-consistent caller documents without owner producer, current-time, or legal-edge binding.
- FAILURE_IDS: FQA-047 through FQA-049; exact QA IDs EVIDENCE-CALLER-PAIR-PRODUCER, EVIDENCE-FUTURE-TIMESTAMP, and EVIDENCE-INVALID-STATE-EDGE.
- COUNTER_OVERLAPS: GUI_EVIDENCE_MUTATION_BYPASS=1; EVIDENCE_FIELD_BINDING_BYPASS=2.
- AFFECTED_COMPONENTS: gui_api_v02.py verify_pair_documents; gui_owner_v02.py verify_pair_bodies and _check_evidence_body_shape.
- WHY_V0_2_REDESIGN_DID_NOT_CLOSE_IT: content-derived IDs, closed field types, and pair equality do not prove producer custody, a real owner timestamp, or a legal state edge.
- WHY_LOCAL_PATCH_IS_OR_IS_NOT_SUFFICIENT: adding checks to the pure verifier helps, but evidence identity must originate in the same owner transaction as state and approval; caller-supplied evidence must never be authoritative.
- ARCHITECTURAL_BOUNDARY_REQUIRED: owner service mints immutable evidence IDs and records, persists provenance, and exposes evidence as non-authority attestations only.

### RCA-08 — In-process owner-boundary feasibility failure

- DESCRIPTION: Under the tested threat model, arbitrary same-process caller code can inspect and rebind module globals, instance attributes, registries, factories, closures exposed by accessors, and constructor sentinels.
- FAILURE_IDS: cross-cutting over FQA-001 through FQA-039 and FQA-047 through FQA-049; no additional case is added to the 49 count.
- COUNTER_OVERLAPS: all lifecycle, approval, adapter, policy, allowlist, and evidence counters listed above.
- AFFECTED_COMPONENTS: all authority-bearing Python objects and module symbols in gui_api_v02.py and gui_owner_v02.py.
- WHY_V0_2_REDESIGN_DID_NOT_CLOSE_IT: Python object privacy, closures, name mangling, exact type checks, and HMACs do not create a process or OS trust boundary against arbitrary code already executing in the process.
- WHY_LOCAL_PATCH_IS_OR_IS_NOT_SUFFICIENT: a local patch can close a named path, but cannot honestly guarantee all equivalent replacement paths against arbitrary code with the same process privileges.
- ARCHITECTURAL_BOUNDARY_REQUIRED: separate process or isolated service, owner-controlled persistent registry, OS permission boundary, authenticated IPC, and explicit statement that the caller process is untrusted.

ROOT_CAUSE_CLUSTERS_VERIFIED: 8/8.

## 7. Same-process threat-model feasibility

### A. Guarantee question

No. An in-process pure-Python architecture cannot guarantee state, approval,
adapter, policy, and evidence authority against arbitrary caller code in the
same process. The observed failures are direct demonstrations, not theoretical
concerns: owner registries, methods, module accessors, policy sources,
constructors, and token roots were replaced or used.

### B. Narrow reference contract

Yes. The implementation can remain a narrower SHADOW_REFERENCE contract when
arbitrary same-process replacement is explicitly out of scope. In that
contract it may be useful for deterministic simulation, API-shape tests,
totality checks, and non-authoritative evidence formatting. It must be labeled
SHADOW_REFERENCE_ONLY and must not authorize live GUI, production, external
action, P4 opening, or GDM authority.

### C. Required robust boundary

A robust Shadow authority boundary requires a separate process or isolated
service, an owner-controlled persistent registry, OS permissions that deny the
caller write access to authority state, authenticated IPC, and atomic
transactions that combine state, approval spend, adapter dispatch, and
evidence creation. These are mutually reinforcing requirements; a Python
closure alone is not a substitute.

### D. Honest and testable statement

The honest contract is: “The untrusted caller may submit a closed, typed
request to an owner-controlled Shadow authority. The authority owns lifecycle
state, CEO approval, adapter identity and dispatch, policy, and evidence
identity. The authority executes simulation only, emits evidence with
AUTHORITY_EFFECT=NONE, and exposes no live driver or live action. Caller
process memory, module names, registries, constructors, and files are not
trusted. An authenticated IPC request, owner-owned persistent state, and
service audit record are required for every authority decision.”

This statement is testable by killing the service, editing caller-side
objects, replacing caller modules, editing caller files, replaying requests
over IPC, racing two clients, and verifying that only one owner transaction
commits.

## 8. Mutation evidence classification

The resolved package mutation registry contains exactly 30 unique, non-
duplicate current definitions. The committed mutation report records 30/30
applied and killed, 0 survived, 0 application errors, and one ported v0.1
operator included in the 30. Historical v0.1 facts remain separate at 34/35
killed with one surviving historical definition. The value 65 is only
35 historical definitions plus 30 current definitions; it is not an executed
or killed total.

MUTATION_EVIDENCE_CLASSIFICATION: CORRECT_BUT_INCOMPLETE.

There is no resolved evidence of a false kill in the package report, so the
30/30 measurement is not relabeled FALSE_ZERO or ACCOUNTING_ERROR. It is
incomplete because the scored operators mostly disable or alter checks inside
the implementation; they do not mutate the authority root that the QA
attacked. The following root causes had no isolation-grade scored mutation:

- replacement of the owner lifecycle cell and owner state bindings
- replacement of owner._edge_legal as an authority
- replacement of _ceo_credential and _approval_tokens
- exposure of the constructor sentinel as a minting path
- replacement of capability entries and _adapter_for
- replacement of API._GET_OWNER and _POLICY_SOURCE
- permissive unknown-action default classification
- public synthetic evidence producer, future-time, and legal-edge gaps
- process/OS boundary and cross-process ownership

The existing families were too narrow in specific ways. M-STATE-EDGE-LEGAL
tests removal of a guard, not replacement of the guard authority.
M-CEO-CRED-IDENTITY tests comparison against a credential, not replacement of
the credential root. M-CAP-BINDING tests capability fields, not registry
ownership. EQ-LIVE-GUARD tests a live guard mutation, not the facade or policy
source. M-EVID-TIME-REVERSAL tests relative reversal, not future time.
M-EVID-PAIR-PHASE tests phase order, not legal state-edge binding.

No evidence in the resolved report establishes sibling-defense false kills;
the correct conclusion is limited scope, not invalidation of every measured
kill.

## 9. Required v0.3 mutation families

Every root cause must have at least one isolation-grade mutation and a named
kill test. The minimum registry is:

| Mutation family | Isolation mutation | Named kill test |
|---|---|---|
| Lifecycle private storage | replace service state response or persistent record with caller-selected state | V03-MK-STATE-PRIVATE-CELL |
| Lifecycle sequence/version | accept stale or rolled-back sequence in a second request | V03-MK-STATE-VERSION-ROLLBACK |
| Transition graph | replace service legal-edge decision with DRAFTED to EXECUTED | V03-MK-TRANSITION-GRAPH |
| State/transaction atomicity | commit evidence without matching state version | V03-MK-STATE-EVIDENCE-ATOMICITY |
| CEO credential root | replace owner principal record with caller credential | V03-MK-CEO-ROOT-REPLACE |
| Approval registry | insert caller token or replace spend record | V03-MK-APPROVAL-REGISTRY |
| Approval persistence | delete or roll back durable spend journal | V03-MK-APPROVAL-PERSISTENCE |
| Approval concurrency | release consume lock between verify and spend | V03-MK-APPROVAL-TOCTOU |
| Adapter registry | replace service adapter ID mapping | V03-MK-ADAPTER-REGISTRY |
| Adapter dispatch | route capability to a fake implementation | V03-MK-ADAPTER-DISPATCH |
| Policy root | replace policy generation or source | V03-MK-POLICY-ROOT |
| Empty live allowlist | widen capability set in service configuration | V03-MK-ALLOWLIST-WIDEN |
| Unknown action | default an unknown verb to an executable class | V03-MK-UNKNOWN-DEFAULT |
| Evidence producer | mint evidence under caller producer identity | V03-MK-EVIDENCE-PRODUCER |
| Evidence time | accept caller future timestamp or caller clock | V03-MK-EVIDENCE-FUTURE-TIME |
| Evidence lifecycle edge | accept DISCOVERED to VERIFIED pair | V03-MK-EVIDENCE-LEGAL-EDGE |
| IPC authentication | accept forged client or unauthenticated owner request | V03-MK-IPC-AUTH |
| OS storage boundary | let caller write authority registry | V03-MK-OS-STORE-PERMISSION |

Each mutation must be applied to an isolated copy, prove that its intended
source bytes changed, run the named kill, distinguish KILLED, SURVIVED, and
BATTERY_ERROR, and run a clean positive control. A timeout, missing result,
crash, or invalid application is not a kill.

## 10. Review conclusion

V0_2_STATUS: HISTORICAL_FAILED_CANDIDATE  
ARCHITECTURE_REVIEW_STATUS: COMPLETE  
ARCHITECTURE_DECISION: COMBINED_PROCESS_ISOLATION_AND_AUTHORITY_REDESIGN  
V0_3_REFERENCE_STATUS: current in-process code may remain SHADOW_REFERENCE_ONLY  
V0_3_AUTHORITY_STATUS: no production or GDM authority  
LIVE_GUI_CAPABILITY: NO  
REAL_GUI_ACTION_COUNT: 0  
EXTERNAL_WRITE_BY_ARCHITECTURE_REVIEW: 0  
GIT_PUSH_BY_ARCHITECTURE_REVIEW: 0  
MERGE_BY_ARCHITECTURE_REVIEW: 0  
PR_CREATED_BY_ARCHITECTURE_REVIEW: 0  

The exact v0.3 architecture and acceptance contract are in the companion
handoff. Stop for Human CEO.
