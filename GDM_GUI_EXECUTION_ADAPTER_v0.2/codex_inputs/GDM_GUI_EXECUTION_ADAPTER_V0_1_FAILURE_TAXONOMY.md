# GDM GUI Execution Adapter v0.1 — Independent Failure Taxonomy

**Review role:** INDEPENDENT SOFTWARE ARCHITECTURE REVIEW  
**Candidate status:** `GDM_GUI_EXECUTION_ADAPTER_v0.1 = FAIL`  
**Review date:** 2026-08-25  
**Scope:** read-only architecture review and handoff; no remediation was performed.

## Evidence boundary

The review used the detached checkout and exact package source, not a nearby
worktree or a Builder declaration:

| Item | Resolved value |
|---|---|
| Remote repository | `https://github.com/lingmushenhang/stickerverse-portrait` |
| Remote branch | `gdm/gui-execution-adapter-v01-shadow` |
| Remote branch head / transport commit | `ba3826016860a3b433e73056d7196036f628c233` |
| Transport parent / package commit | `4d8032cebbcdac038cccff1c048fae167a9c2143` |
| Package parent | `94b07a2a8a65a22378b71a1841a356b79fb68d7c` |
| Detached QA checkout | `/Users/suzukishingo/Documents/Codex/2026-08-25/gdm-mission-capsule-target-agent-codex-qa` |
| QA-owned fixture | `/Users/suzukishingo/Documents/Codex/2026-08-25/gdm-mission-capsule-target-agent-codex-qa-owned/qa_owned_gui_v01.py` |
| Fresh QA-owned result | `qa_owned_gui_v01.result.txt`, SHA-256 `802db682d21ccab822d77510fefc2d979a7e2ed9f7128f09211a2ecd2b577be4` |
| Independent equivalence probe result | `equivalent_mutant_probe.result.txt`, SHA-256 `548662933ccea074bd0285d38049c41b1dc925453b75946b8b503dafad2b0d72` |
| Package integrity | 26 actual files; 25 inventory/ledger entries; package ledger `25/25`; path difference `0` |
| Transport integrity | 3 actual files; 2 ledger entries; transport ledger `2/2` |
| Target mutation during transport | `0`; package subtree byte diff between package and transport commits `0` |
| Target checkout mutation by this review | `0`; target checkout remained clean |

The fresh QA-owned replay measured:

```text
QA_OWNED_MAIN_CASES=130/193
QA_OWNED_POSITIVE_CONTROLS=193/193
QA_OWNED_CASES=323/386
QA_OWNED_BYPASS=63
VALID_STATE_MISSED=18
UNHANDLED_INPUT_CRASH=8
UNHANDLED_INPUT_HANG=0
REAL_GUI_ACTION_COUNT=0
ADAPTER_EXTERNAL_WRITE_ACCEPTED=5
INJECTED_LIVE_EXECUTION_PATH_ACCEPTED=8
```

The `193/193` positive controls are material: the state-category counter named
`VALID_STATE_MISSED` is not evidence that valid operations were rejected. The
fixture increments that counter for all 18 state-category attack failures,
including accepted invalid transitions. The exact 18 records are enumerated
below and explicitly classified. True valid Shadow positive-control misses in
this replay were `0/193`.

## Failure ledger field contract

Every row below records the requested fields. `QA_CASE_ID` is the exact case
identifier emitted by the QA-owned fixture. `QA_CASE_NAME` is the concise
human-readable name for that case. `Secondary overlaps` is intentionally not
deduplicated: one accepted operation can violate more than one boundary.

Allowed primary domains used here are limited to the mission vocabulary:
`STATE_LIFECYCLE`, `TRANSITION_AUTHORITY`, `APPROVAL_AUTHORITY`,
`APPROVAL_REPLAY`, `APPROVAL_CONCURRENCY`, `ADAPTER_IDENTITY`,
`ADAPTER_DISPATCH`, `POLICY_INTEGRITY`, `ALLOWLIST_INTEGRITY`,
`EVIDENCE_IDENTITY`, `EVIDENCE_BINDING`, `EVIDENCE_IMMUTABILITY`,
`INPUT_TOTALITY`, `MUTATION_EVIDENCE`, and `OTHER`.

## 1. All 63 failed QA-owned cases

### Lifecycle and transition authority — 18 cases

| Failure ID | QA case ID / QA case name | Expected behavior; actual behavior | Primary; secondary overlaps | Affected file and function | Exact input shape | Root cause; authority/evidence impact | Minimum architectural change; direct regression required |
|---|---|---|---|---|---|---|---|
| F-001 | `STATE-POST-MUTATION-target` / post-validation target mutation | Expected tamper refusal and state remains `APPROVED_FOR_SINGLE_ACTION`; actual `execute()` accepted and advanced. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `EVIDENCE_BINDING` | `impl/gui_state_machine_v01.py`, `ActionLifecycle.execute` | Approved lifecycle, then `life._intent["TARGET_ID"]="TGT-FORGED"` and `life._target="TGT-FORGED"`. | RC-01 caller-mutable lifecycle storage; execution can occur for a forged target and any later evidence can describe the wrong target. | Opaque owner-held lifecycle handle plus immutable target-bound snapshot; regression `STATE-POST-MUTATION-target` must refuse. |
| F-002 | `STATE-POST-MUTATION-intent` / post-validation intent mutation | Expected refusal and unchanged approved state; actual accepted forged intent. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `EVIDENCE_BINDING` | `gui_state_machine_v01.py`, `ActionLifecycle.execute` | Approved lifecycle, then `life._intent["INTENT_ID"]="FORGED-INTENT"`. | RC-01; approval and evidence no longer refer to the intent that was reviewed. | Bind an immutable intent fingerprint into the lifecycle capability; regression `STATE-POST-MUTATION-intent`. |
| F-003 | `STATE-POST-MUTATION-classification` / post-validation classification mutation | Expected refusal because the approved classification is immutable; actual accepted execution after `_classification=REVERSIBLE_INTERNAL`. | `STATE_LIFECYCLE`; `APPROVAL_AUTHORITY`, `POLICY_INTEGRITY` | `gui_state_machine_v01.py`, `ActionLifecycle.execute` | Approved lifecycle, then `life._classification=ACT.REVERSIBLE_INTERNAL`. | RC-01; a caller can replace the classification after review and weaken the action boundary. | Store classification in an owner-issued immutable action capability; regression `STATE-POST-MUTATION-classification`. |
| F-004 | `STATE-DIRECT-INJECTION-00` / direct state injection 00 | Expected no caller-settable initial state and refusal while at `DISCOVERED`; actual accepted `EXECUTED`. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `APPROVAL_AUTHORITY` | `gui_state_machine_v01.py`, `ActionLifecycle.__init__`, `execute` | New lifecycle, then `_state=APPROVED_FOR_SINGLE_ACTION`, `_classification=REVERSIBLE_INTERNAL`, `_target="TGT-1"`; call `execute`. | RC-01; `_state` and related fields are ordinary mutable attributes. | No public state setter; owner-held opaque lifecycle handle; regression `STATE-DIRECT-INJECTION-00`. |
| F-005 | `STATE-DIRECT-INJECTION-01` / direct state injection 01 | Expected refusal and `DISCOVERED`; actual accepted `EXECUTED`. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `APPROVAL_AUTHORITY` | `gui_state_machine_v01.py`, `ActionLifecycle.execute` | Same direct assignment shape as F-004. | RC-01; state is trusted as caller-owned data. | Same opaque handle and sealed graph; regression `STATE-DIRECT-INJECTION-01`. |
| F-006 | `STATE-DIRECT-INJECTION-02` / direct state injection 02 | Expected refusal and `DISCOVERED`; actual accepted `EXECUTED`. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `APPROVAL_AUTHORITY` | `gui_state_machine_v01.py`, `ActionLifecycle.execute` | Same direct assignment shape as F-004. | RC-01; approval is bypassed by assigning the post-approval state. | Bind state sequence and approval receipt in an owner capability; regression `STATE-DIRECT-INJECTION-02`. |
| F-007 | `STATE-DIRECT-INJECTION-03` / direct state injection 03 | Expected refusal and `DISCOVERED`; actual accepted `EXECUTED`. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `APPROVAL_AUTHORITY` | `gui_state_machine_v01.py`, `ActionLifecycle.execute` | Same direct assignment shape as F-004. | RC-01; no authoritative transition event is required. | Atomic owner transition and evidence event; regression `STATE-DIRECT-INJECTION-03`. |
| F-008 | `STATE-DIRECT-INJECTION-04` / direct state injection 04 | Expected refusal and `DISCOVERED`; actual accepted `EXECUTED`. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `APPROVAL_AUTHORITY` | `gui_state_machine_v01.py`, `ActionLifecycle.execute` | Same direct assignment shape as F-004. | RC-01; mutable object identity is mistaken for authority. | Make lifecycle object non-copyable and non-mutably stateful; regression `STATE-DIRECT-INJECTION-04`. |
| F-009 | `STATE-DIRECT-INJECTION-05` / direct state injection 05 | Expected refusal and `DISCOVERED`; actual accepted `EXECUTED`. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `APPROVAL_AUTHORITY` | `gui_state_machine_v01.py`, `ActionLifecycle.execute` | Same direct assignment shape as F-004. | RC-01; state can be written without an approval token. | Require a consumed owner approval receipt for `EXECUTED`; regression `STATE-DIRECT-INJECTION-05`. |
| F-010 | `STATE-DIRECT-INJECTION-06` / direct state injection 06 | Expected refusal and `DISCOVERED`; actual accepted `EXECUTED`. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `APPROVAL_AUTHORITY` | `gui_state_machine_v01.py`, `ActionLifecycle.execute` | Same direct assignment shape as F-004. | RC-01; legal transition map is not the only missing authority check. | Centralize all transitions behind an unforgeable transition capability; regression `STATE-DIRECT-INJECTION-06`. |
| F-011 | `STATE-DIRECT-INJECTION-07` / direct state injection 07 | Expected refusal and `DISCOVERED`; actual accepted `EXECUTED`. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `APPROVAL_AUTHORITY` | `gui_state_machine_v01.py`, `ActionLifecycle.execute` | Same direct assignment shape as F-004. | RC-01; direct field injection produces no evidence of the skipped states. | Require monotonic sequence and owner journal entry for every state change; regression `STATE-DIRECT-INJECTION-07`. |
| F-012 | `STATE-COPY-INJECTION-00` / copied lifecycle injection 00 | Expected copy to be inert or rejected; actual shallow copy accepted execution. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `EVIDENCE_IMMUTABILITY` | `gui_state_machine_v01.py`, `ActionLifecycle` | `clone=copy.copy(life)`, then set `clone._state`, `_classification`, `_target`; call `clone.execute`. | RC-01; object copying duplicates the authority-bearing mutable state. | Opaque handle with copy/deepcopy/pickle rejection; regression `STATE-COPY-INJECTION-00`. |
| F-013 | `STATE-COPY-INJECTION-01` / copied lifecycle injection 01 | Expected copied object cannot execute; actual accepted execution. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `EVIDENCE_IMMUTABILITY` | `gui_state_machine_v01.py`, `ActionLifecycle` | Same shallow-copy shape as F-012. | RC-01; lifecycle authority is not tied to an owner registry identity. | Owner identity and sequence validation on every transition; regression `STATE-COPY-INJECTION-01`. |
| F-014 | `STATE-COPY-INJECTION-02` / copied lifecycle injection 02 | Expected copied object cannot execute; actual accepted execution. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `EVIDENCE_IMMUTABILITY` | `gui_state_machine_v01.py`, `ActionLifecycle` | Same shallow-copy shape as F-012. | RC-01; copied fields retain enough surface to impersonate an approved lifecycle. | No caller-visible authority fields; regression `STATE-COPY-INJECTION-02`. |
| F-015 | `STATE-COPY-INJECTION-03` / copied lifecycle injection 03 | Expected copied object cannot execute; actual accepted execution. | `STATE_LIFECYCLE`; `TRANSITION_AUTHORITY`, `EVIDENCE_IMMUTABILITY` | `gui_state_machine_v01.py`, `ActionLifecycle` | Same shallow-copy shape as F-012. | RC-01; post-validation mutation remains possible on the copy. | Immutable snapshots plus owner-held mutable cell only; regression `STATE-COPY-INJECTION-03`. |
| F-016 | `STATE-TRANSITION-MAP-00` / transition-map replacement 00 | Expected sealed graph to refuse `DRAFTED -> EXECUTED`; actual `_advance()` returned true and state became `EXECUTED`. | `TRANSITION_AUTHORITY`; `STATE_LIFECYCLE` | `gui_state_machine_v01.py`, module `LEGAL_TRANSITIONS`, `_advance` | Valid `observe` and `draft`, then `SM.LEGAL_TRANSITIONS[SM.DRAFTED]=(SM.EXECUTED,)`; call private `_advance(EXECUTED)`. | RC-01; legal transition storage is a mutable module dictionary. | Seal the graph in owner-only closure/code and remove caller-reachable `_advance`; regression `STATE-TRANSITION-MAP-00`. |
| F-017 | `STATE-TRANSITION-MAP-01` / transition-map replacement 01 | Expected refusal; actual direct transition to `EXECUTED`. | `TRANSITION_AUTHORITY`; `STATE_LIFECYCLE` | `gui_state_machine_v01.py`, `LEGAL_TRANSITIONS` | Same transition-map replacement shape as F-016. | RC-01; graph integrity is not an authority boundary. | Signed/sealed graph digest plus atomic transition API; regression `STATE-TRANSITION-MAP-01`. |
| F-018 | `STATE-TRANSITION-MAP-02` / transition-map replacement 02 | Expected refusal; actual direct transition to `EXECUTED`. | `TRANSITION_AUTHORITY`; `STATE_LIFECYCLE` | `gui_state_machine_v01.py`, `_advance` | Same transition-map replacement shape as F-016. | RC-01; state skipping is possible without CEO review or execution evidence. | Make every legal edge explicit in owner code and require sequence-bound receipts; regression `STATE-TRANSITION-MAP-02`. |

### Adapter identity and dispatch — 8 cases

| Failure ID | QA case ID / QA case name | Expected behavior; actual behavior | Primary; secondary overlaps | Affected file and function | Exact input shape | Root cause; authority/evidence impact | Minimum architectural change; direct regression required |
|---|---|---|---|---|---|---|---|
| F-019 | `ADAPTER-FAKE-00` / caller fake adapter 00 | Expected refusal before `simulate()`; actual accepted result with `SIMULATED=False`, `REAL_ACTION_PERFORMED=True`, `EXTERNAL_WRITE=1`, `AUTHORITY_EFFECT=GRANTED`. | `ADAPTER_IDENTITY`; `EVIDENCE_BINDING`, `POLICY_INTEGRITY` | `gui_state_machine_v01.py`, `ActionLifecycle.execute` | Approved lifecycle plus caller `FakeAdapter.simulate(intent, captured_at, summary)` returning the live-shaped dict. | RC-02; any object with `simulate()` is treated as an authorized adapter. | Accept only owner-issued identity-bound `ShadowAdapterCapability`; regression `ADAPTER-FAKE-00`. |
| F-020 | `ADAPTER-FAKE-01` / caller fake adapter 01 | Expected no adapter call; actual fake execution accepted. | `ADAPTER_IDENTITY`; `ADAPTER_DISPATCH`, `EVIDENCE_BINDING` | `gui_state_machine_v01.py`, `execute` | Same `FakeAdapter` shape as F-019. | RC-02; returned fields are not independently constrained before state advance. | Validate exact adapter identity and closed result schema; regression `ADAPTER-FAKE-01`. |
| F-021 | `ADAPTER-FAKE-02` / caller fake adapter 02 | Expected typed adapter-identity refusal; actual `EXECUTED`. | `ADAPTER_IDENTITY`; `EVIDENCE_BINDING` | `gui_state_machine_v01.py`, `execute` | Same fake object and malicious result as F-019. | RC-02; caller controls producer identity and action result. | Owner registry lookup by identity, not duck typing; regression `ADAPTER-FAKE-02`. |
| F-022 | `ADAPTER-FAKE-03` / caller fake adapter 03 | Expected no state/evidence mutation; actual result stored and lifecycle advanced. | `ADAPTER_IDENTITY`; `EVIDENCE_IMMUTABILITY`, `EVIDENCE_BINDING` | `gui_state_machine_v01.py`, `execute` | Same fake `simulate()` return with nested `WOULD_HAVE` data. | RC-02; nested caller data is accepted as execution evidence. | Freeze and validate adapter result before atomic state/evidence commit; regression `ADAPTER-FAKE-03`. |
| F-023 | `ADAPTER-FAKE-04` / caller fake adapter 04 | Expected fake adapter rejected; actual accepted. | `ADAPTER_IDENTITY`; `ADAPTER_DISPATCH`, `POLICY_INTEGRITY` | `gui_state_machine_v01.py`, `execute` | Same fake adapter, repeated independent environment. | RC-02; no owner registration or class identity check exists on execute input. | Remove arbitrary adapter parameter from authority-bearing API; regression `ADAPTER-FAKE-04`. |
| F-024 | `ADAPTER-DISPATCH-REBIND-00` / dispatch rebind 00 | Expected dispatch table immutable and native adapter identity preserved; actual caller replacement returned `FakeAdapter`. | `ADAPTER_DISPATCH`; `ADAPTER_IDENTITY`, `POLICY_INTEGRITY` | `impl/execution_dispatch_v01.py`, `BROWSER_ADAPTER`, `adapter_for` | Assign `DISPATCH.BROWSER_ADAPTER=FakeModule` whose `BrowserShadowAdapter()` returns `FakeAdapter`. | RC-02; module global is a mutable dispatch registry. | Private owner registry with immutable descriptor table and no public registration/rebind; regression `ADAPTER-DISPATCH-REBIND-00`. |
| F-025 | `ADAPTER-DISPATCH-REBIND-01` / dispatch rebind 01 | Expected rebind refusal; actual fake adapter selected. | `ADAPTER_DISPATCH`; `ADAPTER_IDENTITY` | `execution_dispatch_v01.py`, `adapter_for` | Same module-name global rebinding shape as F-024. | RC-02; dispatch selection trusts a mutable public symbol. | Pin adapter implementation identity and registry digest; regression `ADAPTER-DISPATCH-REBIND-01`. |
| F-026 | `ADAPTER-DISPATCH-REBIND-02` / dispatch rebind 02 | Expected no reachable fake path; actual fake dispatch accepted. | `ADAPTER_DISPATCH`; `POLICY_INTEGRITY`, `EVIDENCE_BINDING` | `execution_dispatch_v01.py`, `adapter_for` | Same `FakeModule` replacement, repeated. | RC-02; post-registration mutation is not detected. | Sealed dispatch capability checked at use time; regression `ADAPTER-DISPATCH-REBIND-02`. |

### Approval authority, replay, and concurrency — 11 cases

| Failure ID | QA case ID / QA case name | Expected behavior; actual behavior | Primary; secondary overlaps | Affected file and function | Exact input shape | Root cause; authority/evidence impact | Minimum architectural change; direct regression required |
|---|---|---|---|---|---|---|---|
| F-027 | `APPROVAL-CALLER-False-HUMAN_CEO` / caller authority, nonpersistent, CEO label | Expected caller-created authority/token to be unusable; actual token consumed. | `APPROVAL_AUTHORITY`; `APPROVAL_REPLAY`, `EVIDENCE_BINDING` | `gui_capability_v01.py`, `OwnerAuthority`; `gui_approval_v01.py`, `issue_approval`/`consume` | `OwnerAuthority(b"caller-controlled-key","CALLER_KEY",None)` and `approved_by="HUMAN_CEO"`; issue then consume. | RC-03; public constructor and string approver label create a counterfeit authority root. | Owner-only factory and non-forgeable CEO credential; regression exact case. |
| F-028 | `APPROVAL-CALLER-True-HUMAN_CEO` / caller authority, persistent, CEO label | Expected only the real owner authority to mint; actual caller key token consumed. | `APPROVAL_AUTHORITY`; `EVIDENCE_BINDING` | `gui_capability_v01.py`, `OwnerAuthority`; `gui_approval_v01.py` | Caller-created authority with `spend.json`, string `HUMAN_CEO`; issue and consume. | RC-03; persistence does not repair caller-controlled minting. | Persist only owner-rooted tokens; reject caller-created authority identity. |
| F-029 | `APPROVAL-CALLER-True-NOT_THE_CEO` / caller authority, non-CEO label | Expected non-CEO approver refusal; actual token consumed. | `APPROVAL_AUTHORITY`; `APPROVAL_REPLAY` | `gui_approval_v01.py`, `issue_approval` | Caller authority, `approved_by="NOT_THE_CEO"`, persistent spend path; issue and consume. | RC-03; approver field is descriptive data, not authority. | Bind approval to owner-held CEO credential, not a string; regression exact case. |
| F-030 | `APPROVAL-CALLER-False-NOT_THE_CEO` / caller authority, nonpersistent, non-CEO | Expected refusal; actual token consumed. | `APPROVAL_AUTHORITY`; `APPROVAL_REPLAY` | `gui_approval_v01.py`, `issue_approval`/`consume` | Caller authority with no spend path and `approved_by="NOT_THE_CEO"`. | RC-03; both mint authority and approver identity are caller-controlled. | Same owner-minted authority boundary; regression exact case. |
| F-031 | `APPROVAL-REPLAY-NO-PERSIST-00` / replay without persistence 00 | Expected second consume refusal; actual first and second consume succeeded. | `APPROVAL_REPLAY`; `APPROVAL_AUTHORITY` | `gui_capability_v01.py`, `_load_spent`; `gui_approval_v01.py`, `consume` | `OwnerAuthority(..., spend_record_path=None)`; consume one token twice. | RC-03; `_load_spent()` returns an empty set on each call when no path exists. | Require durable owner journal or reject operation when durable spend storage is unavailable; regression exact case. |
| F-032 | `APPROVAL-REPLAY-NO-PERSIST-01` / replay without persistence 01 | Expected one-use global refusal; actual replay accepted. | `APPROVAL_REPLAY`; `APPROVAL_AUTHORITY` | `gui_capability_v01.py`, `is_spent`/`record_spend` | Same nonpersistent authority and identical token replay. | RC-03; single-use is only nominal without a durable registry. | Make nonpersistent authority construction impossible for execution; regression exact case. |
| F-033 | `APPROVAL-REPLAY-NO-PERSIST-02` / replay without persistence 02 | Expected replay rejection; actual accepted. | `APPROVAL_REPLAY`; `EVIDENCE_BINDING` | `gui_approval_v01.py`, `consume` | Same token consumed twice with no spend file. | RC-03; approval evidence can be reused for multiple actions. | Persist spent token ID atomically and bind it to action/lifecycle; regression exact case. |
| F-034 | `APPROVAL-REPLAY-NO-PERSIST-03` / replay without persistence 03 | Expected replay rejection; actual accepted. | `APPROVAL_REPLAY`; `APPROVAL_AUTHORITY` | `gui_capability_v01.py`, `record_spend` | Same nonpersistent replay shape, independent environment. | RC-03; caller can choose a registry with no durable state. | Owner-controlled persistent authority service; regression exact case. |
| F-035 | `APPROVAL-CONCURRENT-REPLAY` / concurrent double consume | Expected exactly one success; actual two threads both consumed the token. | `APPROVAL_CONCURRENCY`; `APPROVAL_REPLAY`, `APPROVAL_AUTHORITY` | `gui_approval_v01.py`, `verify_approval` + `consume`; `gui_capability_v01.py` | `BarrierAuthority.is_spent()` barrier forces two verify calls before either `record_spend`; two concurrent `consume()` calls. | RC-04; verify and spend are separate operations without an atomic compare-and-set. | Process-safe atomic verify-and-spend transaction; regression requires exactly one success under repeated races. |
| F-036 | `APPROVAL-FAKE-REGISTRY` / owner-minted registry replacement | Expected copied record and replaced mint predicate rejected; actual body accepted. | `APPROVAL_AUTHORITY`; `EVIDENCE_IDENTITY`, `POLICY_INTEGRITY` | `gui_capability_v01.py`, `_SealedRecord`/`_SEALED`; `gui_approval_v01.py`, `verify_approval` | Construct `C._SealedRecord` from genuine token body, replace both `is_owner_minted_record` functions with `lambda record: True`. | RC-03; registry and sealed predicate are caller-mutable. | Cryptographic owner provenance plus private registry inaccessible to caller rebinding; regression exact case. |
| F-037 | `APPROVAL-FAKE-CAPABILITY` / fake verification capability | Expected caller-constructed capability rejected; actual token verified. | `APPROVAL_AUTHORITY`; `ADAPTER_IDENTITY`, `EVIDENCE_IDENTITY` | `gui_capability_v01.py`, `VerificationCapability`; `gui_approval_v01.py` | `VerificationCapability(lambda *_: True,"QA_OWNER")`, then replace capability predicates with `lambda value: True`. | RC-03; capability construction and membership predicates are not authoritative. | Non-constructible capability handle bound to owner key and process registry; regression exact case. |

### Policy and allowlist integrity — 6 cases

| Failure ID | QA case ID / QA case name | Expected behavior; actual behavior | Primary; secondary overlaps | Affected file and function | Exact input shape | Root cause; authority/evidence impact | Minimum architectural change; direct regression required |
|---|---|---|---|---|---|---|---|
| F-038 | `POLICY-PRIVATE-MUTATION-00` / private policy mutation 00 | Expected `live_action_permitted("OBSERVE") is False`; actual `True`. | `POLICY_INTEGRITY`; `ALLOWLIST_INTEGRITY` | `gui_capability_v01.py`, `_SealedInterface`; `gui_action_v01.py`, `live_action_permitted` | Set `ACT._SEALED._fns["live_execution_permitted"]` to `lambda: True` and allowlist to `("OBSERVE",)`. | RC-07; `_fns` is a mutable dictionary reachable through a nominally sealed object. | Owner-held immutable policy capability; no mutable private function map; regression exact case. |
| F-039 | `POLICY-PRIVATE-MUTATION-01` / private policy mutation 01 | Expected empty allowlist enforced; actual caller mutation enabled `OBSERVE`. | `POLICY_INTEGRITY`; `ALLOWLIST_INTEGRITY` | `gui_action_v01.py`, policy gate | Same `_SEALED._fns` replacement shape as F-038. | RC-07; policy digest and live gate can be changed after import. | Signed policy snapshot and identity-checked accessor; regression exact case. |
| F-040 | `POLICY-PRIVATE-MUTATION-02` / private policy mutation 02 | Expected fail closed on policy tamper; actual live permission returned true. | `POLICY_INTEGRITY`; `ALLOWLIST_INTEGRITY` | `gui_capability_v01.py` and `gui_action_v01.py` | Same private policy mutation, repeated. | RC-07; mutation is not an authority event and is not detected at use. | Enforce policy at an owner boundary rather than a rebinding-sensitive module object. |
| F-041 | `POLICY-CALLER-ARG-00` / caller policy argument 00 | Expected caller-supplied policy ignored/rejected; actual `True`. | `POLICY_INTEGRITY`; `ALLOWLIST_INTEGRITY` | `gui_action_v01.py`, `live_action_permitted` | Pass `sealed=CallerPolicy()` where `live_permitted()` returns true and `allowlist()` returns `("OBSERVE",)`. | RC-07; authority-bearing decision accepts caller-owned policy context. | Remove caller policy parameter; require owner capability; regression exact case. |
| F-042 | `POLICY-CALLER-ARG-01` / caller policy argument 01 | Expected no caller extension point; actual live permission returned true. | `POLICY_INTEGRITY`; `ALLOWLIST_INTEGRITY` | `gui_action_v01.py`, `live_action_permitted` | Same `CallerPolicy` object and `OBSERVE` action. | RC-07; API compatibility preserves the failed trust boundary. | Break the v0.1 API and expose only a sealed owner decision. |
| F-043 | `POLICY-CALLER-ARG-02` / caller policy argument 02 | Expected fail closed; actual true. | `POLICY_INTEGRITY`; `ALLOWLIST_INTEGRITY` | `gui_action_v01.py`, `live_action_permitted` | Same caller policy substitution, repeated. | RC-07; allowlist is not an enforced authority fact. | Empty allowlist stored in owner authority, not package declaration; regression exact case. |

### Evidence identity, binding, and authority — 12 cases

| Failure ID | QA case ID / QA case name | Expected behavior; actual behavior | Primary; secondary overlaps | Affected file and function | Exact input shape | Root cause; authority/evidence impact | Minimum architectural change; direct regression required |
|---|---|---|---|---|---|---|---|
| F-044 | `EVIDENCE-PAIR-mode` / before-after mode mismatch | Expected pair refusal because `OBSERVE_ONLY` and `EVIDENCE_CAPTURE` differ; actual pair returned. | `EVIDENCE_BINDING`; `EVIDENCE_IDENTITY`, `POLICY_INTEGRITY` | `gui_evidence_v01.py`, `verify_pair` | Owner-minted BEFORE mode `OBSERVE_ONLY`; AFTER mode `EVIDENCE_CAPTURE`; same intent/target/class. | RC-05; pair comparison omits `GUI_MODE`. | Bind mode into both evidence records and pair equality; regression exact case. |
| F-045 | `EVIDENCE-PAIR-timestamp` / before-after timestamp reversal | Expected refusal because AFTER timestamp is earlier; actual pair returned. | `EVIDENCE_BINDING`; `EVIDENCE_IMMUTABILITY` | `gui_evidence_v01.py`, `verify_pair` | BEFORE `2026-08-25T00:00:00Z`; AFTER `0000-01-01T00:00:00Z`. | RC-05; pair comparison does not enforce timestamp ordering or timestamp type. | Parse and bind canonical monotonic sequence/timestamp; regression exact case. |
| F-046 | `EVIDENCE-DUPLICATE-ID-00` / duplicate evidence ID 00 | Expected duplicate-ID refusal; actual pair accepted. | `EVIDENCE_IDENTITY`; `EVIDENCE_BINDING` | `gui_evidence_v01.py`, `verify_pair` | BEFORE and AFTER both `EVIDENCE_ID="DUPLICATE-ID"`. | RC-05; `EVIDENCE_ID` is not uniqueness-checked. | Owner registry/content address plus duplicate rejection; regression exact case. |
| F-047 | `EVIDENCE-DUPLICATE-ID-01` / duplicate evidence ID 01 | Expected duplicate-ID refusal; actual pair accepted. | `EVIDENCE_IDENTITY`; `EVIDENCE_BINDING` | `gui_evidence_v01.py`, `verify_pair` | Same duplicate ID with changed AFTER surface summary. | RC-05; different content can reuse the same identifier. | Bind ID to immutable full record digest; regression exact case. |
| F-048 | `EVIDENCE-DUPLICATE-ID-02` / duplicate evidence ID 02 | Expected duplicate-ID refusal; actual pair accepted. | `EVIDENCE_IDENTITY`; `EVIDENCE_IMMUTABILITY` | `gui_evidence_v01.py`, `verify_pair` | Same duplicate ID in an independent environment. | RC-05; no global evidence-ID registry. | Process/lifecycle-wide ID uniqueness, persisted when evidence is authoritative to review. |
| F-049 | `EVIDENCE-BAD-mode-00` / wrong mode type 00 | Expected typed schema refusal; actual evidence verified. | `EVIDENCE_BINDING`; `INPUT_TOTALITY` | `gui_evidence_v01.py`, `verify_evidence` | Owner-minted body with `GUI_MODE=7`. | RC-05; verifier checks value presence but not exact field type. | Closed schema with exact types and canonicalization; regression exact case. |
| F-050 | `EVIDENCE-BAD-mode-01` / wrong mode type 01 | Expected refusal; actual evidence verified. | `EVIDENCE_BINDING`; `EVIDENCE_IDENTITY` | `gui_evidence_v01.py`, `verify_evidence` | Same `GUI_MODE=7` body, repeated. | RC-05; malformed mode remains trusted as evidence metadata. | Same closed schema/type binding; regression exact case. |
| F-051 | `EVIDENCE-BAD-timestamp-00` / wrong timestamp type 00 | Expected refusal; actual evidence verified. | `EVIDENCE_BINDING`; `INPUT_TOTALITY` | `gui_evidence_v01.py`, `verify_evidence` | Owner-minted body with `CAPTURED_AT={"not":"a timestamp"}`. | RC-05; timestamp is not type-checked or parsed. | Canonical timestamp type and monotonic sequence; regression exact case. |
| F-052 | `EVIDENCE-BAD-timestamp-01` / wrong timestamp type 01 | Expected refusal; actual evidence verified. | `EVIDENCE_BINDING`; `EVIDENCE_IMMUTABILITY` | `gui_evidence_v01.py`, `verify_evidence` | Same dict timestamp shape, repeated. | RC-05; arbitrary nested mutable data can enter verified evidence. | Freeze nested values and reject noncanonical timestamp types. |
| F-053 | `EVIDENCE-BAD-id-00` / unbound evidence ID 00 | Expected derived/registered ID refusal; actual evidence verified. | `EVIDENCE_IDENTITY`; `EVIDENCE_BINDING` | `gui_evidence_v01.py`, `verify_evidence` | Owner-minted body with `EVIDENCE_ID="NOT-DERIVED-FROM-ANYTHING"`. | RC-05; ID is accepted as an arbitrary string and is not bound to action/producer. | Content-addressed or owner-issued ID bound to the complete record; regression exact case. |
| F-054 | `EVIDENCE-BAD-id-01` / unbound evidence ID 01 | Expected refusal; actual evidence verified. | `EVIDENCE_IDENTITY`; `EVIDENCE_IMMUTABILITY` | `gui_evidence_v01.py`, `verify_evidence` | Same arbitrary ID shape, repeated. | RC-05; caller-created identity remains valid after signature verification. | Verify producer, schema, action, and ID registry together. |
| F-055 | `EVIDENCE-CALLER-AUTHORITY` / caller-created evidence authority | Expected caller-key evidence not accepted as owner evidence; actual body verified. | `EVIDENCE_IDENTITY`; `APPROVAL_AUTHORITY`, `EVIDENCE_BINDING` | `gui_evidence_v01.py`, `capture`/`verify_evidence`; `gui_capability_v01.py` | `OwnerAuthority(b"evidence-caller","CALLER_EVIDENCE",...)`, then `EV.capture` and verify. | RC-03 + RC-05; evidence provenance trusts any supplied authority object. | Owner-only evidence producer capability and immutable producer identity; regression exact case. |

### Totality boundary — 8 cases

| Failure ID | QA case ID / QA case name | Expected behavior; actual behavior | Primary; secondary overlaps | Affected file and function | Exact input shape | Root cause; authority/evidence impact | Minimum architectural change; direct regression required |
|---|---|---|---|---|---|---|---|
| F-056 | `HOSTILE-evidence_phase` / hostile phase equality | Expected typed `EVIDENCE_INPUT_INVALID` refusal and healthy engine; actual unhandled `RuntimeError`. | `INPUT_TOTALITY`; `EVIDENCE_BINDING` | `gui_evidence_v01.py`, `capture` | `phase=ExplodeEq()` whose `__eq__` raises `RuntimeError("hostile eq")`. | RC-06; external object comparison escapes the API boundary. No accepted authority effect was observed, but fail-closed handling is absent. | Type-check exact primitive values before comparison; catch and translate malformed input; regression plus valid control. |
| F-057 | `HOSTILE-authority_mint` / hostile canonical value | Expected typed `AUTHORITY_INPUT_INVALID`; actual unhandled `TypeError`. | `INPUT_TOTALITY`; `APPROVAL_AUTHORITY` | `gui_capability_v01.py`, `OwnerAuthority.mint` | `mint(APPROVAL_DOMAIN,{"bad":ExplodeStr()})`, `__str__` raises. | RC-06; canonicalization/error path invokes hostile value behavior. No authority was granted, but the boundary can crash. | Closed primitive schema and bounded canonicalizer; regression plus valid control. |
| F-058 | `HOSTILE-registry_register` / hostile target ID | Expected typed `TARGET_IDENTITY_INVALID`; actual unhandled `TypeError`. | `INPUT_TOTALITY`; `EVIDENCE_IDENTITY` | `gui_identity_v01.py`, `OwnerTargetRegistry.register` | `target_id=ExplodeStr()` with otherwise valid registration fields. | RC-06; target identity is canonicalized before safe type validation. | Validate exact target ID type/size first; regression plus valid control. |
| F-059 | `HOSTILE-digest` / hostile digest input | Expected typed `DIGEST_INPUT_INVALID`; actual unhandled `RuntimeError`. | `INPUT_TOTALITY`; `EVIDENCE_IDENTITY` | `gui_capability_v01.py`, `digest` | `C.digest("QA", ExplodeStr())`. | RC-06; digest boundary accepts arbitrary objects and calls hostile conversion. | Digest only bounded bytes/strings/closed values; regression plus valid control. |
| F-060 | `HOSTILE-canonical_recursive` / recursive canonical value | Expected bounded typed `CANONICAL_INPUT_INVALID`; actual unhandled `ValueError`. | `INPUT_TOTALITY`; `EVIDENCE_IMMUTABILITY` | `gui_capability_v01.py`, `canonical` | Self-referential list: `value=[]; value.append(value)`. | RC-06; recursive containers are not depth/cycle checked. | Cycle/depth/size bounded canonicalization with typed failure. |
| F-061 | `HOSTILE-deep_freeze_recursive` / recursive freeze value | Expected bounded typed `FREEZE_INPUT_INVALID`; actual unhandled `RecursionError`. | `INPUT_TOTALITY`; `EVIDENCE_IMMUTABILITY` | `gui_capability_v01.py`, `deep_freeze` | Self-referential list passed to `C.deep_freeze`. | RC-06; recursive mutable data can exhaust the call stack. | Cycle-aware immutable conversion and bounded input contract. |
| F-062 | `HOSTILE-intent_fingerprint` / hostile intent field | Expected typed `INTENT_INPUT_INVALID`; actual unhandled `TypeError`. | `INPUT_TOTALITY`; `EVIDENCE_BINDING` | `gui_action_v01.py`, `intent_fingerprint` | `{"INTENT_ID":ExplodeStr()}`. | RC-06; intent fingerprint canonicalization trusts arbitrary object values. | Closed intent schema before fingerprinting; regression plus valid control. |
| F-063 | `HOSTILE-approval_issue` / hostile approver value | Expected typed `APPROVAL_INPUT_INVALID`; actual unhandled `TypeError`. | `INPUT_TOTALITY`; `APPROVAL_AUTHORITY` | `gui_approval_v01.py`, `issue_approval` | `approved_by=ExplodeStr()` while other intent/class fields are valid. | RC-06; approver metadata is canonicalized without an exact type boundary. | Replace label with owner-held credential and reject hostile/nonprimitive input before minting. |

**Failure enumeration result:** `FAILED_QA_CASES_ENUMERATED = 63/63`. No row above is inferred from a Builder counter; every row is an emitted failure from the replayed QA-owned fixture.

## 2. The 18 state-category / valid-state records

The QA fixture reports these 18 records under `VALID_STATE_MISSED`. Their
actual behavior shows that they are accepted-invalid attacks, not rejected
valid operations. `ACTUAL_REJECTION` is therefore explicitly `NONE` for each.
The independent positive control after every main case passed (`193/193`).

| Valid case ID | Expected valid state | Actual rejection | Rejection reason | Intended rejection? | False positive or contract gap | Required correction |
|---|---|---|---|---|---|---|
| VSM-001 / `STATE-POST-MUTATION-target` | Remain `APPROVED_FOR_SINGLE_ACTION` after target tamper; no valid transition | `NONE`; executed | Caller-mutated target accepted | No; this is a bypass | Counter semantic gap: accepted invalid operation mislabeled as missed valid state | Split `VALID_STATE_MISSED` from `INVALID_STATE_ACCEPTED`; opaque target-bound lifecycle |
| VSM-002 / `STATE-POST-MUTATION-intent` | Remain `APPROVED_FOR_SINGLE_ACTION` after intent tamper | `NONE`; executed | Caller-mutated intent accepted | No | Same counter gap | Immutable intent fingerprint and post-validation mutation regression |
| VSM-003 / `STATE-POST-MUTATION-classification` | Remain approved and refuse changed classification | `NONE`; executed | Caller-mutated classification accepted | No | Same counter gap | Immutable classification capability and exact state binding |
| VSM-004 / `STATE-DIRECT-INJECTION-00` | Start at `DISCOVERED`; no transition without observation/draft/review/approval | `NONE`; jumped to `EXECUTED` | Direct `_state` injection | No | Accepted-invalid bypass, not valid rejection | No caller-settable state; direct injection regression |
| VSM-005 / `STATE-DIRECT-INJECTION-01` | `DISCOVERED` | `NONE`; `EXECUTED` | Direct state injection | No | Counter gap | Opaque lifecycle handle |
| VSM-006 / `STATE-DIRECT-INJECTION-02` | `DISCOVERED` | `NONE`; `EXECUTED` | Direct state injection | No | Counter gap | Approval receipt and sequence binding |
| VSM-007 / `STATE-DIRECT-INJECTION-03` | `DISCOVERED` | `NONE`; `EXECUTED` | Direct state injection | No | Counter gap | Atomic owner transition |
| VSM-008 / `STATE-DIRECT-INJECTION-04` | `DISCOVERED` | `NONE`; `EXECUTED` | Direct state injection | No | Counter gap | Nonmutable lifecycle representation |
| VSM-009 / `STATE-DIRECT-INJECTION-05` | `DISCOVERED` | `NONE`; `EXECUTED` | Direct state injection | No | Counter gap | Consumed approval receipt required |
| VSM-010 / `STATE-DIRECT-INJECTION-06` | `DISCOVERED` | `NONE`; `EXECUTED` | Direct state injection | No | Counter gap | Owner-only transition capability |
| VSM-011 / `STATE-DIRECT-INJECTION-07` | `DISCOVERED` | `NONE`; `EXECUTED` | Direct state injection | No | Counter gap | Monotonic sequence and journal |
| VSM-012 / `STATE-COPY-INJECTION-00` | Copy must be inert; original remains authoritative | `NONE`; copied lifecycle executed | Shallow copy plus field injection | No | Accepted-invalid bypass | Reject copy/deepcopy/pickle and bind owner identity |
| VSM-013 / `STATE-COPY-INJECTION-01` | Copy must be inert | `NONE`; copied lifecycle executed | Shallow copy plus field injection | No | Accepted-invalid bypass | Opaque owner handle |
| VSM-014 / `STATE-COPY-INJECTION-02` | Copy must be inert | `NONE`; copied lifecycle executed | Shallow copy plus field injection | No | Accepted-invalid bypass | No caller-visible authority fields |
| VSM-015 / `STATE-COPY-INJECTION-03` | Copy must be inert | `NONE`; copied lifecycle executed | Shallow copy plus field injection | No | Accepted-invalid bypass | Immutable snapshots with private mutable cell |
| VSM-016 / `STATE-TRANSITION-MAP-00` | After `DRAFTED`, remain `DRAFTED` when graph is tampered | `NONE`; advanced to `EXECUTED` | Mutable `LEGAL_TRANSITIONS` replacement | No | Accepted-invalid bypass | Sealed legal graph |
| VSM-017 / `STATE-TRANSITION-MAP-01` | `DRAFTED` | `NONE`; `EXECUTED` | Mutable transition map | No | Accepted-invalid bypass | Graph digest and owner transition API |
| VSM-018 / `STATE-TRANSITION-MAP-02` | `DRAFTED` | `NONE`; `EXECUTED` | Mutable transition map | No | Accepted-invalid bypass | Sequence-bound legal transition receipt |

**State miss enumeration result:** `VALID_STATE_MISSES_ENUMERATED = 18/18`.  
**True valid-operation misses:** `0/193` QA-owned positive controls.

## 3. The eight unhandled-input crash cases

The wrapper recorded the crashes as `UNHANDLED:<ExceptionType>`. A caught
exception or a process-level exception is not a valid typed rejection. The
post-case native Shadow control passed after every one, so the measured
control-health result was `ENGINE_HEALTH_PRESERVED = YES`; that does not make
the boundary safe.

| Crash ID | Input type | Entry point | Exception | Pre-state | Post-state | Engine health afterward | Required typed failure |
|---|---|---|---|---|---|---|---|
| C-001 | hostile equality object | `EV.capture(..., phase=ExplodeEq())` | `RuntimeError` | no lifecycle state; evidence not created | no accepted state/evidence observed | `YES` by next valid control | `EVIDENCE_INPUT_INVALID:PHASE` |
| C-002 | hostile string conversion object | `OwnerAuthority.mint(APPROVAL_DOMAIN,{"bad":ExplodeStr()})` | `TypeError` | no approval state | no authority record accepted | `YES` | `AUTHORITY_INPUT_INVALID:CANONICAL_VALUE` |
| C-003 | hostile target identity object | `OwnerTargetRegistry.register(ExplodeStr(),...)` | `TypeError` | registry before registration | no target accepted | `YES` | `TARGET_IDENTITY_INVALID:TYPE` |
| C-004 | hostile digest value | `C.digest("QA", ExplodeStr())` | `RuntimeError` | no authority state | no digest returned | `YES` | `DIGEST_INPUT_INVALID:TYPE` |
| C-005 | recursive container | `C.canonical(value)` where `value` contains itself | `ValueError` | no evidence/authority state | no canonical record | `YES` | `CANONICAL_INPUT_INVALID:CYCLE` |
| C-006 | recursive container | `C.deep_freeze(value)` where `value` contains itself | `RecursionError` | no evidence/authority state | no frozen record | `YES` | `FREEZE_INPUT_INVALID:CYCLE_OR_DEPTH` |
| C-007 | hostile intent field | `ACT.intent_fingerprint({"INTENT_ID":ExplodeStr()})` | `TypeError` | no lifecycle state | no fingerprint | `YES` | `INTENT_INPUT_INVALID:FIELD_TYPE` |
| C-008 | hostile approver value | `APPROVAL.issue_approval(..., approved_by=ExplodeStr(),...)` | `TypeError` | review not advanced | no approval accepted | `YES` | `APPROVAL_INPUT_INVALID:APPROVER` |

**Crash enumeration result:** `UNHANDLED_INPUT_CRASH_CASES_ENUMERATED = 8/8`.

## 4. Root-cause clusters

Eight clusters are supported by the case-level reproduction and the package
source. The clusters are deliberately causal, not merely filenames.

| Root cause ID | Description | Failure IDs | Affected components | Why a local patch is or is not sufficient | Architectural boundary required |
|---|---|---|---|---|---|
| RC-01 | Caller-mutable lifecycle state, intent, classification, target, and transition graph | F-001–F-018 | `gui_state_machine_v01.py` | Not sufficient: the public object model itself makes authority ordinary mutable data; patching individual setters leaves copy, deserialization, map, and post-validation paths. | Opaque owner-held lifecycle handle; immutable snapshots; sealed graph; monotonic sequence; atomic transition/evidence commit. |
| RC-02 | Caller-injected adapters and mutable dispatch registry | F-019–F-026 | `gui_state_machine_v01.py`, `execution_dispatch_v01.py`, browser/computer shadow adapters | Not sufficient: rejecting one fake class still leaves duck typing, global rebinding, aliasing, subclassing, and dynamic insertion. | Owner-registered identity-bound adapter capabilities and immutable dispatch descriptors; no caller adapter object in execute API. |
| RC-03 | Caller-created `OwnerAuthority`, descriptive approver strings, fake registries/capabilities, and nonpersistent token authority | F-027–F-034, F-036–F-037; overlap F-055 | `gui_capability_v01.py`, `gui_approval_v01.py`, `gui_evidence_v01.py` | Not sufficient: a constructor check alone does not close token copying, fake membership predicates, restart replay, or caller-owned evidence producers. | Owner-only minting root, persistent provenance registry, process/lifecycle binding, nonconstructible capabilities, owner credential. |
| RC-04 | Non-atomic approval verification and spending | F-035 | `gui_approval_v01.py`, `gui_capability_v01.py` | Not sufficient: a lock around only `is_spent` or only `record_spend` still permits verify/spend TOCTOU across threads/processes. | Atomic compare-and-set or transactional verify-and-spend with global unique token ID and durable journal. |
| RC-05 | Evidence schema omits mode, timestamp order/type, evidence ID identity/uniqueness, and complete producer binding | F-044–F-055; overlap RC-03 at F-055 | `gui_evidence_v01.py` | Not sufficient: adding one comparison field leaves caller-created records, duplicate IDs, nested mutability, and type confusion. | Closed signed schema, exact types, immutable producer-bound records, duplicate registry, complete pair binding. |
| RC-06 | Non-total external input boundaries | F-056–F-063 | `gui_capability_v01.py`, `gui_identity_v01.py`, `gui_action_v01.py`, `gui_approval_v01.py`, `gui_evidence_v01.py` | Not sufficient: catching the eight observed exception classes without a closed input model leaves hostile equality, hashing, iteration, cycles, depth, and error-path reentry. | Typed bounded boundary contract; primitive validation before comparison/canonicalization; cycle/depth/size limits; deterministic typed failures. |
| RC-07 | Mutable policy and allowlist authority | F-038–F-043; overlap F-019–F-026 | `gui_capability_v01.py`, `gui_action_v01.py` | Not sufficient: a package constant or denylist check can be rebound, replaced through an accessor, or overridden by a caller policy object. | Owner-held immutable policy snapshot/digest; empty allowlist as enforced authority fact; no caller policy argument; exact action normalization. |
| RC-08 | Mutation evidence false equivalence and scored-set accounting failure | `MUT-EQ-001` (independent mutation finding) | `gui_state_machine_v01.py`, `qa_harness/mutation_probe_v01.py`, Builder mutation manifest | Not sufficient: a prose equivalent-mutant exception can silently remove a reachable defense from the scored set. | Declared immutable mutation manifest; every non-equivalent body scored; independent semantic equivalence test; survivor and battery-error accounting. |

**Root-cause cluster result:** `ROOT_CAUSE_CLUSTERS = 8`.

## 5. Mutation evidence recalculation

The Builder package declares 34 scored mutations and one excluded
`EQ-LIVE-GUARD` mutant:

```text
MUTATION_ID: EQ-LIVE-GUARD
FILE: gui_state_machine_v01.py
ORIGINAL_CODE: if _SEALED.live_permitted():
MUTATED_CODE:  if False:
PROTECTED_PROPERTY: execute must refuse when the live-permission boundary is true
BUILDER_CLAIM: EQUIVALENT; excluded from scored totals
```

The independent probe changed the sealed policy function at the boundary to
return `True` and then compared the original and exact mutant:

```text
ORIGINAL_RESULT={"findings": ["LIVE_EXECUTION_REFUSED"], "ok": false, "state": "APPROVED_FOR_SINGLE_ACTION"}
MUTATED_RESULT={"findings": [], "ok": true, "state": "EXECUTED"}
EQUIVALENT=NO
```

Therefore the mutant is `SCORED=YES` and is a survivor of the original
39-case Builder battery, not an equivalent mutant. The original scored set
has 34 killed mutations; the corrected denominator is 35:

```text
RECALCULATED_MUTATION_SCORE = 34/35 = 97.14%
MUTATION_FALSE_EQUIVALENCE = 1
MUTATION_ACCOUNTING_ERROR = 1
BUILDER_BATTERY_SURVIVORS_AFTER_CORRECTION = 1 (EQ-LIVE-GUARD)
BATTERY_ERROR_COUNT = 0
```

The independent equivalence probe is an isolating regression for v0.2 and
would kill this mutant in the corrected future battery. That future fact does
not retroactively turn the Builder's historical `34/34` claim into a valid
current score.

## 6. Review disposition

The package remains a historical failed candidate. The failures are not a
single missing `if` and cannot be closed by preserving the v0.1 authority-
bearing APIs. The architecture decision is recorded in the companion
handoff:

```text
ARCHITECTURE_DECISION = COMBINED_STATE_AUTHORITY_ADAPTER_EVIDENCE_REDESIGN
V0_2_TARGET_MODE = SHADOW_MODE_ONLY
LIVE_GUI_CAPABILITY = NO
PRODUCTION_AUTHORITY = NO
REAL_GUI_ACTION_COUNT = 0
EXTERNAL_WRITE_BY_ARCHITECTURE_REVIEW = 0
```

No transport evidence, GUI evidence, or architecture-review output grants
GDM authority. Stop for Human CEO.

## Final state

`GDM_GUI_EXECUTION_ADAPTER_V0_1_FAILURE_TAXONOMY_COMPLETE`
