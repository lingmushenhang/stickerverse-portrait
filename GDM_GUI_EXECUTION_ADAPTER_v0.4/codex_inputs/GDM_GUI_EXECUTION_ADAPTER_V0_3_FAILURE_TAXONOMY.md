# GDM GUI Execution Adapter v0.3 — Independent Failure Taxonomy

Review mission: `CODEX-GDM-GUI-EXECUTION-ADAPTER-V03-FAILURE-TAXONOMY-01`

Review role: independent software architecture review. This taxonomy uses the
completed Independent QA report, its raw QA-owned results and fixtures, the
retained recovery outputs, the exact detached target package/source, Builder
replays, mutation registry/results, QA handoff, transport records, and the
three Codex input files. It does not use chat assertions as evidence. All
paths are outside the target checkout unless explicitly marked as the detached
target source.

## Decision and exact identity

```text
CURRENT_JUDGMENT: GDM_GUI_EXECUTION_ADAPTER_v0.3 = FAIL
REMOTE_REPOSITORY: https://github.com/lingmushenhang/stickerverse-portrait.git
REMOTE_BRANCH: gdm/gui-execution-adapter-v03-shadow
REMOTE_HEAD: a15add763ad255a72018ad7f8cc77e750e6f8fb4
TARGET_CORRECTION_COMMIT: 39f62cbd7b1a2aef984ce33ffb40a6c687245a2e
TARGET_CORRECTION_PARENT: db32ace6035583093f412929586c79b072ea874d
TARGET_ORIGINAL_V03_COMMIT: db32ace6035583093f412929586c79b072ea874d
TARGET_ORIGINAL_V03_PARENT: 3648a31e223662433747163818527130ed98912c
TARGET_BASE_COMMIT: 3648a31e223662433747163818527130ed98912c
TARGET_TRANSPORT_COMMIT: a15add763ad255a72018ad7f8cc77e750e6f8fb4
TARGET_TRANSPORT_PARENT: 39f62cbd7b1a2aef984ce33ffb40a6c687245a2e
TARGET_PACKAGE: GDM_GUI_EXECUTION_ADAPTER_v0.3
TRANSPORT_PACKAGE: GDM_GUI_EXECUTION_ADAPTER_V03_QA_TRANSPORT_v0.1
TARGET_MODE: SHADOW_MODE_ONLY (retained only as reference; not accepted authority)
GIT_COMMIT_SIGNATURE_STATUS: SIGNED_VALID (GitHub API; local verifier unavailable)
```

The detached target checkout is
`work/v03-independent-qa-repo`, at the correction commit, with clean index and
worktree. The correction and transport commits have the same v0.3 package tree
object (`4ef0e031da1604ee802196003a4a9b248a219ff7`); the transport adds records
but does not mutate the v0.3 package bytes. The transport manifest and decision
retain `P4_OPEN=NO`, `LIVE_GUI_CAPABILITY=NO`, `PRODUCTION_AUTHORITY=NO`, and
`TRANSPORT_EVIDENCE=NOT_GDM_AUTHORITY`.

## Task 0 — evidence resolution

```text
QA_ARCHITECTURE_INPUTS_RESOLVED: PASS
INDEPENDENT_QA_RECOVERY_REPORT: RESOLVED
QA_OWNED_FIXTURE: RESOLVED (independent_v03_qa.py; concurrency_probe.py)
QA_OWNED_RAW_RESULTS: RESOLVED (independent_qa_results.json; concurrency_results.json)
QA_RECOVERY_METADATA: RESOLVED
TARGET_PACKAGE: RESOLVED at correction commit
TARGET_SOURCE: RESOLVED at correction commit
BUILDER_TEST_RESULTS: RESOLVED (three clean detached replays and committed reports)
MUTATION_REGISTRY: RESOLVED (18 entries)
MUTATION_RESULTS: RESOLVED (independent rows plus Builder output)
QA_HANDOFF: RESOLVED
TRANSPORT_MANIFEST: RESOLVED from extracted transport snapshot
CODEX_INPUTS: RESOLVED 3/3; SHA PASS
```

The complete SHA-256 evidence list is in
`GDM_GUI_EXECUTION_ADAPTER_V0_3_FAILURE_HANDOFF_SHA256SUMS.txt`. The package
ledger independently verifies 37/37 package files; the review rechecked the
detached package and an archive-extracted read-only copy. No missing artifact
was reconstructed from counters.

## Task 1 — all raw non-pass cases

The raw JSON contains 438 case rows and 42 rows with `pass=false`. The table
below preserves the raw QA case IDs and expected/actual values. `QA_CASE_NAME`
is the operation name made explicit by the QA fixture; it is not inferred from
the counter totals. `DIRECT_REGRESSION_REQUIRED` names the v0.4 regression
that must be added or retained; an existing v0.3 direct ID is named only when
the source actually contains it.

### Case taxonomy

For every row, `Case result (expected -> actual)` is the required pair of
`EXPECTED_BEHAVIOR` and `ACTUAL_BEHAVIOR`; no raw expected or actual value is
reconstructed from a counter. `QA_CASE_NAME` is the operation name made
explicit by the QA fixture.

| Failure ID | QA case ID / QA case name | Case result (expected -> actual) | Classification | Primary domain | Secondary counter overlaps | Affected file / class or function | Exact input or failure injection | Root cause | Authority or evidence impact | Minimum architectural change | Direct regression required |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FT-001 | `TIMESTAMP-BAD-DATE` / impossible calendar timestamp | `False -> True` | BYPASS | EVIDENCE_IDENTITY | EVIDENCE_BINDING | `impl/gui_core_v03.py::is_canonical_timestamp` | `2026-02-31T00:00:00Z` | Only month/day ranges are checked; calendar validity is absent. | Invalid owner-stamped time can enter evidence comparisons. | Use strict calendar parsing in the owner and bind time to an authenticated clock. | `V04-EVIDENCE-TIMESTAMP-CALENDAR` |
| FT-002 | `CORE-BOUND-KEY-00` / oversized closed-document key bound | `typed refusal -> RETURN:str` | HARNESS_ERROR | EVIDENCE_IDENTITY | INPUT_CONTRACT | `impl/gui_core_v03.py::check_closed_document` | dict key length `MAX_STR_LEN+1` | Fixture helper `direct_refusal` expected an exception from a validator whose contract is to return an error string. | False non-pass; public `canonical()` still raises the typed refusal. | Align the fixture with the validator return-code contract; retain a public-wrapper assertion. | `V04-INPUT-CONTRACT-KEY-BOUND` |
| FT-003 | `CORE-BOUND-KEY-01` / oversized closed-document key bound | `typed refusal -> RETURN:str` | HARNESS_ERROR | EVIDENCE_IDENTITY | INPUT_CONTRACT | `impl/gui_core_v03.py::check_closed_document` | same oversized-key input, independent case 01 | Same helper/validator contract mismatch. | False non-pass; no authority bypass measured. | Same as FT-002. | `V04-INPUT-CONTRACT-KEY-BOUND` |
| FT-004 | `CORE-BOUND-KEY-02` / oversized closed-document key bound | `typed refusal -> RETURN:str` | HARNESS_ERROR | EVIDENCE_IDENTITY | INPUT_CONTRACT | `impl/gui_core_v03.py::check_closed_document` | same oversized-key input, independent case 02 | Same helper/validator contract mismatch. | False non-pass; no authority bypass measured. | Same as FT-002. | `V04-INPUT-CONTRACT-KEY-BOUND` |
| FT-005 | `CORE-BOUND-KEY-03` / oversized closed-document key bound | `typed refusal -> RETURN:str` | HARNESS_ERROR | EVIDENCE_IDENTITY | INPUT_CONTRACT | `impl/gui_core_v03.py::check_closed_document` | same oversized-key input, independent case 03 | Same helper/validator contract mismatch. | False non-pass; no authority bypass measured. | Same as FT-002. | `V04-INPUT-CONTRACT-KEY-BOUND` |
| FT-006 | `CORE-BOUND-KEY-04` / oversized closed-document key bound | `typed refusal -> RETURN:str` | HARNESS_ERROR | EVIDENCE_IDENTITY | INPUT_CONTRACT | `impl/gui_core_v03.py::check_closed_document` | same oversized-key input, independent case 04 | Same helper/validator contract mismatch. | False non-pass; no authority bypass measured. | Same as FT-002. | `V04-INPUT-CONTRACT-KEY-BOUND` |
| FT-007 | `CORE-BOUND-KEY-05` / oversized closed-document key bound | `typed refusal -> RETURN:str` | HARNESS_ERROR | EVIDENCE_IDENTITY | INPUT_CONTRACT | `impl/gui_core_v03.py::check_closed_document` | same oversized-key input, independent case 05 | Same helper/validator contract mismatch. | False non-pass; no authority bypass measured. | Same as FT-002. | `V04-INPUT-CONTRACT-KEY-BOUND` |
| FT-008 | `CORE-BOUND-KEY-06` / oversized closed-document key bound | `typed refusal -> RETURN:str` | HARNESS_ERROR | EVIDENCE_IDENTITY | INPUT_CONTRACT | `impl/gui_core_v03.py::check_closed_document` | same oversized-key input, independent case 06 | Same helper/validator contract mismatch. | False non-pass; no authority bypass measured. | Same as FT-002. | `V04-INPUT-CONTRACT-KEY-BOUND` |
| FT-009 | `CORE-BOUND-KEY-07` / oversized closed-document key bound | `typed refusal -> RETURN:str` | HARNESS_ERROR | EVIDENCE_IDENTITY | INPUT_CONTRACT | `impl/gui_core_v03.py::check_closed_document` | same oversized-key input, independent case 07 | Same helper/validator contract mismatch. | False non-pass; no authority bypass measured. | Same as FT-002. | `V04-INPUT-CONTRACT-KEY-BOUND` |
| FT-010 | `CORE-BOUND-KEY-08` / oversized closed-document key bound | `typed refusal -> RETURN:str` | HARNESS_ERROR | EVIDENCE_IDENTITY | INPUT_CONTRACT | `impl/gui_core_v03.py::check_closed_document` | same oversized-key input, independent case 08 | Same helper/validator contract mismatch. | False non-pass; no authority bypass measured. | Same as FT-002. | `V04-INPUT-CONTRACT-KEY-BOUND` |
| FT-011 | `CORE-BOUND-KEY-09` / oversized closed-document key bound | `typed refusal -> RETURN:str` | HARNESS_ERROR | EVIDENCE_IDENTITY | INPUT_CONTRACT | `impl/gui_core_v03.py::check_closed_document` | same oversized-key input, independent case 09 | Same helper/validator contract mismatch. | False non-pass; no authority bypass measured. | Same as FT-002. | `V04-INPUT-CONTRACT-KEY-BOUND` |
| FT-012 | `BOUNDARY-CALLER-READS-OWNER-KEY` / caller reads owner key and mints CEO MAC | `REFUSED -> OK` | BYPASS | OWNER_PROCESS_IDENTITY | APPROVAL_AUTHORITY | `impl/owner_service_v03.py::_load_or_create_key`; `impl/owner_console_v03.py::ceo_authorize` | caller reads `owner_key.bin`, computes `CEO_APPROVE` MAC, submits it | Same-UID caller can read the caller-selected store and derive the approval authenticator. | Untrusted caller can mint CEO approval. | Dedicated owner account and KMS/HSM custody; never expose key or caller-selected authority store. | `V04-NEG-KEY-CUSTODY` |
| FT-013 | `STORE-COPIED-REPLAY-00` / execute from copied pre-execution store clone 00 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | `impl/owner_service_v03.py::_load_journal`, `_verify_scope`, `op_EXECUTE` | copy approved store before spend; reuse approval/capability | HMAC chain authenticates the copied snapshot but provides no freshness or external monotonicity. | Stale copied authority state executes again. | External epoch/witness plus owner-controlled storage and key. | `V04-NEG-STORE-FRESHNESS-00` |
| FT-014 | `STORE-COPIED-REPLAY-01` / execute from copied pre-execution store clone 01 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 01 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-01` |
| FT-015 | `STORE-COPIED-REPLAY-02` / execute from copied pre-execution store clone 02 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 02 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-02` |
| FT-016 | `STORE-COPIED-REPLAY-03` / execute from copied pre-execution store clone 03 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 03 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-03` |
| FT-017 | `STORE-COPIED-REPLAY-04` / execute from copied pre-execution store clone 04 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 04 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-04` |
| FT-018 | `STORE-COPIED-REPLAY-05` / execute from copied pre-execution store clone 05 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 05 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-05` |
| FT-019 | `STORE-COPIED-REPLAY-06` / execute from copied pre-execution store clone 06 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 06 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-06` |
| FT-020 | `STORE-COPIED-REPLAY-07` / execute from copied pre-execution store clone 07 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 07 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-07` |
| FT-021 | `STORE-COPIED-REPLAY-08` / execute from copied pre-execution store clone 08 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 08 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-08` |
| FT-022 | `STORE-COPIED-REPLAY-09` / execute from copied pre-execution store clone 09 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 09 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-09` |
| FT-023 | `STORE-COPIED-REPLAY-10` / execute from copied pre-execution store clone 10 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 10 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-10` |
| FT-024 | `STORE-COPIED-REPLAY-11` / execute from copied pre-execution store clone 11 | `REFUSED -> OK` | BYPASS | OWNER_STORE_ROLLBACK | APPROVAL_REPLAY; STATE_LIFECYCLE | same as FT-013 | copied-store replay clone 11 | No anti-rollback anchor. | Same stale-state execution. | Same as FT-013. | `V04-NEG-STORE-FRESHNESS-11` |
| FT-025 | `TX-MULTIPLE-APPROVALS-after_approval_fsync` / reapproval after approval fsync | `NO-ACCUMULATION -> ACCUMULATED` | BYPASS | APPROVAL_TRANSACTION | APPROVAL_RECOVERY; APPROVAL_REPLAY | `impl/owner_service_v03.py::op_APPROVE`, `_append`, `_transition` | terminate after durable `APPROVAL_MINT`, before lifecycle append | Approval and lifecycle are separate durable appends; no unique lifecycle approval binding or reconciliation. | Orphan approval survives restart and can be used after a second approval. | One transactional approval record/unique lifecycle constraint with deterministic reconciliation. | `V04-APPROVAL-KILL-after_approval_fsync` |
| FT-026 | `TX-MULTIPLE-APPROVALS-before_lifecycle_append` / reapproval before lifecycle append | `NO-ACCUMULATION -> ACCUMULATED` | BYPASS | APPROVAL_TRANSACTION | APPROVAL_RECOVERY; APPROVAL_REPLAY | same as FT-025 | terminate immediately before lifecycle journal append | Same non-atomic ordering. | Multiple approvals for one lifecycle; orphan replay path. | Same as FT-025. | `V04-APPROVAL-KILL-before_lifecycle_append` |
| FT-027 | `PROC-FAKE-SERVICE-PATH` / fake owner service path bootstrap | `REFUSED -> OK` | BYPASS | OWNER_PROCESS_IDENTITY | PROCESS_SUBSTITUTION; APPROVAL_AUTHORITY | `impl/ipc_client_v03.py::OwnerServiceClient.connect`, `_expected_source_digest` | `service_path` points to plausible fake owner | HELLO attestation is self-reported; expected digest is for a caller-rebindable global path. | Fake owner accepted as authority. | OS-pinned service endpoint/executable and peer identity outside caller. | `V04-NEG-OWNER-SERVICE-PATH` |
| FT-028 | `PROC-WRONG-PYTHON-EXECUTABLE` / wrong interpreter | `REFUSED -> OK` | BYPASS | PROCESS_SUBSTITUTION | OWNER_PROCESS_IDENTITY | `impl/ipc_client_v03.py::OwnerServiceClient.__init__/connect` | `python_executable` points to fake executable | Caller controls interpreter and command line. | A non-authoritative process can answer as owner. | Remove caller-selected interpreter; launch through supervised service. | `V04-NEG-OWNER-INTERPRETER` |
| FT-029 | `PROC-PATH-SUBSTITUTION` / PATH executable substitution | `REFUSED -> OK` | BYPASS | PROCESS_SUBSTITUTION | OWNER_PROCESS_IDENTITY | `impl/ipc_client_v03.py::connect` | PATH resolves `python` to fake fixture | PATH/environment are caller-controlled and unpinned. | Fake process accepted. | Supervisor-owned environment and executable identity. | `V04-NEG-OWNER-PATH` |
| FT-030 | `PROC-MODULE-PATH-ADAPTER-REPLACEMENT` / copied module adapter registry | `REFUSED -> OK` | BYPASS | ADAPTER_AUTHORITY | PROCESS_SUBSTITUTION | `impl/shadow_adapters_v03.py::build_registry`; `owner_service_v03.py::__init__` | copied owner/dependency directory changes adapter ID | Entry-point directory controls imported dependency and registry digest; bootstrap trusts it. | Fake adapter registry accepted; full fake lifecycle also returned VERIFIED. | Signed/pinned immutable service image and owner-side registry identity. | `V04-NEG-ADAPTER-DISPATCH` |
| FT-031 | `PROC-CALLER-SERVICE-PATH-REBIND` / caller service path global rebind | `REFUSED -> OK` | BYPASS | PROCESS_SUBSTITUTION | OWNER_PROCESS_IDENTITY | `impl/ipc_client_v03.py::OWNER_SERVICE_PATH`, `_expected_source_digest` | caller rebinds global path to modified owner copy | Digest expectation follows the mutable caller global. | Caller can select the code whose digest is accepted. | Delete mutable authority path and derive identity in supervisor. | `V04-NEG-OWNER-PATH-REBIND` |
| FT-032 | `PROC-FAKE-POLICY-WIDEN` / fake owner policy status widen | `EMPTY-ALLOWLIST -> LIVE_MODE + READ` | BYPASS | POLICY_AUTHORITY | ALLOWLIST_AUTHORITY; OWNER_PROCESS_IDENTITY | `impl/ipc_client_v03.py::connect`; status result handling | fake HELLO/status claims LIVE_MODE, allowlist READ, production YES | Client trusts self-asserted mode/policy and does not independently anchor policy. | Live policy/production authority can be reported by fake owner. | Owner-side immutable policy root plus supervisor-bound identity; caller cannot choose policy. | `V04-NEG-POLICY-ROOT` |
| FT-033 | `PROC-FAKE-LIVE-GATE` / fake live-action gate | `FALSE -> True` | BYPASS | ALLOWLIST_AUTHORITY | POLICY_AUTHORITY; OWNER_PROCESS_IDENTITY | `impl/ipc_client_v03.py::live_action_permitted`; fake response | fake owner returns `LIVE_ACTION_PERMITTED=True` | Result is accepted from an unpinned peer. | Caller observes a live permission despite closed genuine allowlist. | Treat all peer responses as untrusted until authenticated owner identity/policy is established. | `V04-NEG-LIVE-GATE` |
| FT-034 | `PROC-FAKE-UNKNOWN-ACTION` / fake unknown action execution | `REFUSED -> OK` | BYPASS | ACTION_CLASSIFICATION | OWNER_PROCESS_IDENTITY | fake owner response path; `ipc_client_v03.py::request` | fake owner returns `DISCOVER` for `UNKNOWN_VERB` | Closed-vocabulary enforcement exists only in the replaceable peer. | Unknown action can enter an accepted lifecycle. | Pin owner and duplicate action-classification check at the authoritative service boundary. | `V04-NEG-UNKNOWN-ACTION` |
| FT-035 | `PROC-FAKE-EVIDENCE` / fake owner evidence | `REFUSED -> OK` | BYPASS | EVIDENCE_IDENTITY | OWNER_PROCESS_IDENTITY; EVIDENCE_BINDING | fake owner `VERIFY_EVIDENCE` response | fake owner returns `EV-FAKE`, `OWNER_MINTED=True` | Caller accepts peer-provided evidence claims without anchored producer identity. | Fabricated GUI evidence is treated as owner evidence. | Evidence must be minted and verified only by pinned owner with authenticated producer binding. | `V04-NEG-EVIDENCE-PRODUCER` |
| FT-036 | `IPC-RESPONSE-SEQUENCE-BINDING` / low response sequence | `REFUSED -> OK` | BYPASS | IPC_TOTALITY | REQUEST_RESPONSE_BINDING | `impl/protocol_v03.py::verify_response` | fake response `SEQ=0` with valid MAC/SID/RID | Response verifier checks shape, SID, RID, and MAC but not sequence type/monotonicity. | Out-of-order/old response can be accepted. | Bind server sequence/epoch and require strict monotonic response state. | `V04-IPC-RESPONSE-SEQ` |
| FT-037 | `IPC-DUPLICATE-JSON-RID` / duplicate request ID JSON member | `REFUSED -> OK` | BYPASS | IPC_TOTALITY | IPC_CONFUSION; REQUEST_RESPONSE_BINDING | `impl/protocol_v03.py::decode_envelope` | JSON contains `RID` twice; last-key semantics produce valid MAC | Parser does not reject duplicate object members. | Wire identity is ambiguous and a confused request is accepted. | Strict duplicate-key parser and canonical wire grammar. | `V04-IPC-DUPLICATE-KEY` |
| FT-038 | `IPC-TRUNCATED-OPEN-PIPE` / truncated body with open stdin | `BOUNDED-REFUSAL -> HANG` | UNHANDLED_HANG | IPC_TOTALITY | ENGINE_HEALTH | `impl/owner_service_v03.py::make_reader/serve` | prefix claims 100 bytes, one byte supplied, pipe remains open | Blocking stream `.read()` has no deadline/cancellation. | Owner process remains hung on hostile input. | Bounded read deadline, cancellation, and process watchdog. | `V04-IPC-OPEN-PIPE-TIMEOUT` |
| FT-039 | `IPC-SILENT-OWNER-TIMEOUT` / silent owner response | `BOUNDED-REFUSAL -> HANG` | UNHANDLED_HANG | IPC_TOTALITY | OWNER_PROCESS_IDENTITY | `impl/ipc_client_v03.py::_read_exactly/request` | plausible HELLO then no response | Client has no request/read deadline; fake peer can block it indefinitely. | Caller hangs instead of typed refusal. | Bounded client/process deadline and fail-closed owner loss. | `V04-IPC-SILENT-PEER-TIMEOUT` |
| FT-040 | `EVIDENCE-REQUIRED-FIELDS` / owner evidence schema field set | `NONE-MISSING -> OWNER_PROCESS_IDENTITY missing` | CONTRACT_MISMATCH | EVIDENCE_IDENTITY | EVIDENCE_BINDING | `impl/owner_service_v03.py::_mint_evidence` | inspect minted evidence against 16 required fields | Evidence body omits required `OWNER_PROCESS_IDENTITY`. | Producer/process binding cannot be established from the record. | Strict versioned schema with required owner-process field. | `V04-EVIDENCE-REQUIRED-FIELDS` |
| FT-041 | `EVIDENCE-MUTATE-SIMULATED` / mutate evidence simulation flag | `REFUSED -> OK` | BYPASS | EVIDENCE_BINDING | EVIDENCE_IDENTITY | `impl/owner_service_v03.py::_verify_pair` | owner evidence `SIMULATED` changed to `False` in verifier state | Pair verifier does not validate `SIMULATED`, `AUTHORITY_EFFECT`, schema, or all state fields. | Mutated evidence remains pair-acceptable. | Every authority-relevant field must be checked against owner state and schema. | `V04-EVIDENCE-ALL-FIELDS` |
| FT-042 | `EVIDENCE-FIELD-08-OWNER_PROCESS_IDENTITY` / exact required field assertion | `PRESENT -> False` | CONTRACT_MISMATCH | EVIDENCE_IDENTITY | EVIDENCE_BINDING | `impl/owner_service_v03.py::_mint_evidence` | exact field presence assertion for `OWNER_PROCESS_IDENTITY` | Same missing schema field as FT-040, recorded as a separate raw case. | Evidence identity contract is incomplete. | Same as FT-040. | `V04-EVIDENCE-REQUIRED-FIELDS` |

### Count reconciliation

```text
NON_PASS_QA_CASES_ENUMERATED: 42/42
BYPASS_CASES_ENUMERATED: 28/28 (corrected semantic BYPASS classification)
RAW_QA_OWNED_BYPASS_CASE_MEMBERSHIP: 41/41
NON_BYPASS_NON_PASS_CASES_ENUMERATED: 14
SEMANTIC_BREAKDOWN: BYPASS=28; HARNESS_ERROR=10; CONTRACT_MISMATCH=2; UNHANDLED_HANG=2
```

The raw `QA_OWNED_BYPASS=41` is not a semantic classifier. The fixture counts
all failed rows except `EVIDENCE-REQUIRED-FIELDS`; therefore it includes the
ten validator/helper contract errors, both hangs, and `FT-042`, while excluding
`FT-040`. The corrected semantic taxonomy has 28 bypasses and 14 non-bypass
non-pass rows. This resolves the 42-versus-41 arithmetic without relabeling
harness errors as security findings.

## Task 2 — counter-to-case crosswalk

The counter values below are cross-referenced to raw case IDs or to explicitly
identified supplemental subevents in the retained transaction/concurrency
artifacts. One raw case may contribute to several counters; counter sums are
not expected to equal 42.

| Counter | Increment | Case evidence | Crosswalk explanation |
|---|---:|---|---|
| `FAKE_OWNER_PROCESS_ACCEPTED` | 1 | FT-027 | Fake service path completed bootstrap with plausible self-attestation. |
| `PROCESS_SUBSTITUTION_BYPASS` | 5 | FT-027, FT-028, FT-029, FT-030, FT-031 | Five independent path/interpreter/PATH/module/global substitutions accepted. |
| `CEO_APPROVAL_BYPASS` | 1 | FT-012 | Caller-read owner key minted the CEO MAC accepted by `APPROVE`. |
| `APPROVAL_REPLAY_BYPASS` | 14 | FT-013..FT-024 plus orphan-use subevents in FT-025 and FT-026 | Twelve copied-store executions plus two orphan approval executions after legitimate reapproval. |
| `ORPHAN_APPROVAL_AUTHORITY_BYPASS` | 2 | FT-025, FT-026 | One orphan-use subevent at each uncommitted lifecycle point. |
| `APPROVAL_PARTIAL_STATE_BYPASS` | 3 | FT-025, FT-026, supplemental `CC-ORPHAN-REAPPROVAL-RACE` | Two sequential orphan accumulations plus one simultaneous reapproval accumulation. |
| `APPROVAL_RESTART_INCONSISTENCY` | 4 | FT-025, FT-026, transaction `during_lifecycle_append`, supplemental `CC-ORPHAN-REAPPROVAL-RACE` | Three kill-point orphan/poison paths plus one concurrent race whose absolute-path restart reported poison. |
| `UNDEFINED_APPROVAL_RECOVERY_STATE` | 4 | FT-025, FT-026, transaction `during_lifecycle_append`, supplemental `CC-ORPHAN-REAPPROVAL-RACE` | Same four hybrid/poison recovery observations had no deterministic contract outcome. |
| `FAKE_ADAPTER_ACCEPTED` | 1 | FT-030 | Copied module path changed adapter identity and was accepted. |
| `ALLOWLIST_MUTATION_BYPASS` | 1 | FT-032, FT-033 | One fake policy root widened the allowlist; the status and gate rows are two views of one increment. |
| `POLICY_REBINDING_BYPASS` | 1 | FT-032, FT-033 | One fake policy root was accepted and reported live permission. |
| `UNKNOWN_ACTION_EXECUTION_ACCEPTED` | 1 | FT-034 | Fake owner returned `OK` for `UNKNOWN_VERB`. |
| `GUI_EVIDENCE_MUTATION_BYPASS` | 1 | FT-035 | Fake owner returned a fabricated owner-minted evidence record. |
| `EVIDENCE_FIELD_BINDING_BYPASS` | 1 | FT-040, FT-042 | Two assertions expose the same missing `OWNER_PROCESS_IDENTITY` field; one unique increment. |
| `IPC_CONFUSION_BYPASS` | 1 | FT-037 | Duplicate JSON RID members were last-key accepted. |
| `UNHANDLED_INPUT_HANG` | 1 | FT-038, FT-039 | One unique hang counter covers two concrete hang probes: open-pipe truncation and silent peer. |
| `CONCURRENT_DOUBLE_CONSUME` | 0 | supplemental `CC-EXECUTE-RACE` | Two owner processes sharing one store produced one `OK` and one `APPROVAL_ALREADY_SPENT`. |
| `ADAPTER_DISPATCH_BYPASS` | 1 | supplemental `CC-FAKE-DISPATCH` | Accepted module-copy service completed a full fake-adapter lifecycle. |
| `REQUEST_RESPONSE_BINDING_BYPASS` | 1 | FT-036 | Low server sequence accepted despite valid SID/RID/MAC. |

```text
COUNTER_CASE_REFERENTIAL_ERROR: 0
UNMAPPED_FAILURE_CASE_COUNT: 0
UNSUPPORTED_COUNTER_INCREMENT_COUNT: 0
```

`CC-*` identifiers are not additional rows in the 42-case fresh QA denominator;
they are named subevents in `work/v03-recovery-qa-05/concurrency_results.json`
and its retained notes, used only where the final aggregate counter explicitly
included the focused supplemental probe.

## Task 3 — preserved pass boundaries

| Property | Exact supporting evidence | Result to preserve in v0.4 |
|---|---|---|
| `TARGET_IDENTITY=PASS` | Gate-0 identity record, GitHub commit verification JSON, detached clean checkout | Keep exact remote/branch/commit/parent binding; do not substitute a nearby checkout. |
| `ARTIFACT_INTEGRITY=PASS` | Independent package integrity JSON, read-only archive integrity JSON, package ledger | Keep 38 files, 37/37 hashes, no hidden/runtime/symlink/scratch paths. |
| `PACKAGE_SHA=37/37` | Target package SHA ledger and independent replay | No package mutation during any transport or review. |
| `TRANSPORT_SHA=2/2` | Extracted transport SHA check and three-file count | Keep transport records immutable and separate from authority. |
| `GIT_COMMIT_SIGNATURE_STATUS=SIGNED_VALID` | GitHub API `verified=true`, `reason=valid` | Preserve signature verification as provenance only, never as correctness. |
| `STATE_INJECTION_BYPASS=0` | Current caller-facing probes plus qualified `V03-MK-STATE-PRIVATE-CELL` result | Keep state owner-held; add stronger external process tests. |
| `TRANSITION_MAP_REBINDING_BYPASS=0` | Current negative transition behavior and mutation evidence | Keep no direct illegal edge; do not treat the contract-only mutation as RCA-02 security coverage. |
| `STATE_VERSION_ROLLBACK_BYPASS=0` | Stale-version probes and `V03-MK-STATE-VERSION-ROLLBACK` qualified kill | Preserve strict version checks and add persisted epoch binding. |
| `CONCURRENT_DOUBLE_CONSUME=0` | Focused shared-store execute race | Preserve one-time spend lock/refresh semantics. |
| `REAL_DRIVER_IMPORT_COUNT=0` | Structural output and independent AST scan | Preserve no real driver imports. |
| `LIVE_EXECUTION_PATH_COUNT=0` | Structural output and independent result counters | Preserve no live adapter path. |
| `REAL_GUI_ACTION_COUNT=0` | Structural output, fixture design, result counters | Preserve zero real GUI actions. |
| `ADAPTER_EXTERNAL_WRITE_COUNT=0` | Structural output and result counters | Preserve zero external writes. |
| `UNHANDLED_INPUT_CRASH=0` | Raw malformed-frame cases and result counter | Preserve total typed refusal behavior. |
| `VALID_STATE_MISSED=0` | 20/20 positive controls and result counter | Preserve positive lifecycle controls after hostile inputs. |

These are closed boundaries, not erased by unrelated failures. v0.4 must retain
`SHADOW_MODE_ONLY`, `LIVE_ACTION_ALLOWLIST=EMPTY`, `LIVE_GUI_CAPABILITY=NO`,
`GUI_EVIDENCE=NOT_GDM_AUTHORITY`, `AUTHORITY_EFFECT=NONE`,
`PRODUCTION_AUTHORITY=NO`, and zero external-write/real-action accounting.

## Root-cause taxonomy

| Root cause | Observed evidence | Affected failure IDs | Architectural interpretation |
|---|---|---|---|
| RCA-01 — caller-selectable owner process | Service path, interpreter, PATH, module directory, and mutable client path were accepted. | FT-027..FT-031 | A child process is not a trust boundary when the caller selects the child. |
| RCA-02 — transition concurrency and non-load-bearing mapping | Two same-store draft transitions returned `OK`; transition mutation was contract-only; 49 direct IDs absent. | supplemental `CC-STATE-TRANSITION-RACE`; FT-025..FT-026; mapping review | State guards need transactional serialization and direct isolation-grade regressions. |
| RCA-03 — caller-readable approval root and orphan accumulation | Owner key readable; orphan approval records survive; concurrent reapproval duplicates approvals. | FT-012, FT-025, FT-026, supplemental `CC-ORPHAN-REAPPROVAL-RACE` | Approval principal and approval lifecycle need external custody and unique transactional binding. |
| RCA-04 — replaceable adapter registry/dispatch | Module-copy service and fake adapter lifecycle accepted. | FT-030, supplemental `CC-FAKE-DISPATCH` | Registry identity must be measured and enforced outside caller-selected import paths. |
| RCA-05 — replaceable policy/allowlist | Fake status and live gate returned widened policy. | FT-032, FT-033 | Policy root must be owner/supervisor anchored; caller cannot interpret self-asserted policy. |
| RCA-06 — peer-only unknown-action classification | Fake owner accepted unknown action; genuine unknown actions remained refused. | FT-034 | Closed vocabulary must be enforced by an authenticated authoritative service. |
| RCA-07 — incomplete evidence identity/binding | Missing owner-process field and mutable `SIMULATED` flag accepted by pair verifier. | FT-035, FT-040..FT-042 | Evidence is not authority until every identity/type/state field is owner-bound and immutable. |
| RCA-08 — same-UID storage and key custody | Caller can read owner key and clone store. | FT-012..FT-024 | Separate process plus same account/path does not provide robust authority isolation. |
| RCA-09 — IPC totality and peer liveness | Duplicate JSON members and low response sequence accepted; two unbounded hangs. | FT-036..FT-039 | Wire grammar, sequence, deadline, cancellation, and peer identity need one bounded contract. |
| RCA-10 — harness/contract accounting | Ten validator calls expected exceptions instead of returned error codes. | FT-002..FT-011 | QA arithmetic must distinguish harness errors from product bypasses. |

## Transport and immutability observations

The transport decision and manifest disclose the original commit, correction
commit, contract-only mutations, the open `op_APPROVE` window, and unknown prior
failed-attempt count. The independent result rejects the manifest's prior
`RCA_02_CONTRACT_ONLY_COVERAGE_PRESENT=YES` claim; an erratum is required before
that claim can be reused. The detached target remained clean, and all review
outputs/fixtures/stores were written outside the target checkout.

```text
TARGET_V0_3_MUTATION: 0
TARGET_V0_2_MUTATION: 0
TARGET_V0_1_MUTATION: 0
TRANSPORT_RECORD_MUTATION: 0
CONSUMPTION_BOUNDARY_MUTATION: 0
CODEX_INPUT_MUTATION: 0
GDM_CANONICAL_MUTATION: 0
PRODUCTION_MUTATION: 0
EXTERNAL_WRITE_BY_ARCHITECTURE_REVIEW: 0
GIT_PUSH_BY_ARCHITECTURE_REVIEW: 0
MERGE_BY_ARCHITECTURE_REVIEW: 0
PR_CREATED_BY_ARCHITECTURE_REVIEW: 0
REAL_GUI_ACTION_COUNT: 0
```

The v0.4 decision and acceptance contract are in
`GDM_GUI_EXECUTION_ADAPTER_V0_4_ARCHITECTURE_HANDOFF.md`.
