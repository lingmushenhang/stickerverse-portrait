# GDM v0.10.1 — 37-Finding Disposition Ledger

Every finding raised by the v0.10 five-lens pre-commit audit, with its
evidence, root cause, and disposition. Evidence is taken from the audit
journal, not from conversation. Each disposition was independently
reproduced before remediation and re-measured after.

BASELINE (v0.10): TOTAL 37 · INFORMATIONAL 7 · SURVIVING 30 · UNRESOLVED 30 · BLOCKING 8

| Classification | Count |
|---|---|
| `DOCUMENTATION_DEFECT` | 12 |
| `INFORMATIONAL_NONBLOCKING` | 6 |
| `QA_HARNESS_DEFECT` | 12 |
| `TARGET_DEFECT` | 7 |

| Disposition | Count |
|---|---|
| `INFORMATIONAL` | 6 |
| `RESOLVED` | 31 |

FINAL: SURVIVING_FINDINGS_FINAL 0 · UNRESOLVED_FINDINGS_FINAL 0 · BLOCKING_FINDINGS_FINAL 0

Duplicate pairs (same underlying issue, both dispositioned): F01/F29, F05/F28, F19/F22.

### Reconciling the informational count against the baseline

The Gate-0 baseline classified **7** findings as informational. v0.10.1 records
**6**, because **F04** (`.gitignore` naming) was re-examined during remediation,
found to be a real harness defect rather than a note — the ignore list carried
legacy directory names and omitted `owner_witness_state/`, which the code
actually creates — and was fixed. It is therefore counted as a resolved
`QA_HARNESS_DEFECT`, not as informational.

`37 = 31 RESOLVED + 6 INFORMATIONAL_NONBLOCKING`. No finding was reclassified
downward, and none was called informational to avoid remediating it.

---

## F01 — VerificationCapability and _SealedAttestation are directly constructible, so every HMAC signature check can be defeated with no owner key — reaching structurally_verified=true / authenticated=true and an issued snapshot handle over fabricated content

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** VerificationCapability and _SealedAttestation are directly constructible, so every HMAC signature check can be defeated with no owner key — reaching structurally_verified=true / authenticated=true and an issued snapshot handle over fabricated content
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** impl/owner_capability_v10.py:177 `def __init__(self, attestation_verifier, checkpoint_verifier, key_id):` — the class has a fully public constructor taking arbitrary callables and an arbitrary key_id; no owner token, no issuance guard. impl/owner_capability_v10.py:196 `if not (exact_str(actual) and self._att_fn(recomputed, actual)):` — the only unforgeable step in `verify_attestation` is `self._att_fn`, which is the caller-supplied closure. impl/owner_capability_v10.py:130-136 `_SealedAttestation.__init__` computes `"DIGEST": _h(domain, _canonical(body))` from the caller's own body, so the dig…
- **ROOT_CAUSE:** QA handoff tells the reviewer to cd into impl/ then gives a probe path relative to the package root.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** Both commands in the v0.10.1 QA handoff are given from one stated working directory and were executed from it.
- **REGRESSION_EVIDENCE:** `QA handoff run block`
- **STATUS:** `RESOLVED`

## F02 — Rebinding the module attributes CANONICAL_POLICY and CANONICAL_POLICY_DIGEST is the one path that reaches acceptable=true; the mappingproxy blocks item assignment but not name rebinding, and no self-check anchors either name

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** Rebinding the module attributes CANONICAL_POLICY and CANONICAL_POLICY_DIGEST is the one path that reaches acceptable=true; the mappingproxy blocks item assignment but not name rebinding, and no self-check anchors either name
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** impl/owner_capability_v10.py:110-112 `CANONICAL_POLICY = deep_freeze(_CANONICAL_POLICY_SOURCE)` / `CANONICAL_POLICY_DIGEST = _h("GDM-V10-POLICY", _canonical(_CANONICAL_POLICY_SOURCE))` — both are ordinary module attributes computed at import; `deep_freeze` returns a `types.MappingProxyType` (impl/owner_capability_v10.py:86-88), which raises on `CANONICAL_POLICY[k] = v` but does nothing about `OC.CANONICAL_POLICY = <new object>`. There is no hardcoded literal digest and no external anchor to compare against. Every gate that stands between a caller and acceptance dereferences those two names at …
- **ROOT_CAUSE:** subprocess.run(['shasum',...]) with no guard; a host without the binary aborts the runner with a traceback.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The checker is probed once with `shasum --version`; unavailability yields CHECKER_UNAVAILABLE and a FAIL verdict, never a traceback.
- **REGRESSION_EVIDENCE:** `V101-B13`
- **STATUS:** `RESOLVED`

## F03 — lifecycle_v10.reconcile returns status "VERIFIED" with no acceptable field and no custody finding

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** lifecycle_v10.reconcile returns status "VERIFIED" with no acceptable field and no custody finding
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** impl/lifecycle_v10.py:93-128 — the `reconcile` report dict (lines 95-104) contains `status`, `findings`, `accounting`, `snapshot_digest`, `AUTHORITY_EFFECT`, `LIVE_GDM_AUTHORITY_BINDING`, `ROOT_AUTHORITY_PROVENANCE_GAP`, `P4` — but no `acceptable` key and no custody blocker, and line 127 sets `report["status"] = "REJECT" if semantic else "VERIFIED"` from semantic event findings alone. The custody gate lives only in `verify_and_load` (impl/evidence_core_v10.py:452-455) and is not propagated. The red-team invariant check accommodates this by using `.get`: impl/v10_red_team_cases.py:562 `if item.…
- **ROOT_CAUSE:** Absolute reviewer paths appear in the Codex handoff, which is an INPUT document reproduced byte-for-byte.
- **CLASSIFICATION:** `INFORMATIONAL_NONBLOCKING`
- **REMEDIATION_OR_REFUTATION:** Not corrected by design: altering an input document would break CODEX_INPUT_MUTATION=0. Recorded instead.
- **REGRESSION_EVIDENCE:** `codex_inputs SHA equality`
- **STATUS:** `INFORMATIONAL`

## F04 — Mutation evidence reports 23 mutations applied but only 22 are distinct — policy_digest_unbound and policy_digest_self_declared are byte-identical

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** Mutation evidence reports 23 mutations applied but only 22 are distinct — policy_digest_unbound and policy_digest_self_declared are byte-identical
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** qa_harness/mutation_probe_v10.py:44-47 (`"policy_digest_unbound", "policy_v10.py", "expected_digest = OC.CANONICAL_POLICY_DIGEST" -> "expected_digest = body.get('POLICY_DIGEST')"`) and qa_harness/mutation_probe_v10.py:120-123 (`"policy_digest_self_declared"`, same file, same find string, same replace string). AST extraction of the MUTATIONS tuple confirms: entries 23, distinct (file, find, replace) 22, duplicate pair ['policy_digest_unbound', 'policy_digest_self_declared']. `grep -c 'expected_digest = OC.CANONICAL_POLICY_DIGEST' impl/policy_v10.py` returns 1, so `source.replace(find, replace, …
- **ROOT_CAUSE:** `.gitignore` carried legacy names (reference_ledger/, transport_ledger/) unused by v0.10, and omitted owner_witness_state/ and artifact_store_epoch_*/ which the code actually creates.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** v0.10.1 .gitignore adds the directories the code creates; scratch is measured at 0 and all fixtures write to temp roots.
- **REGRESSION_EVIDENCE:** `RUNTIME_SCRATCH_STAGED measurement`
- **STATUS:** `RESOLVED`

## F05 — Conformance report claims witness verification is "conjunctive across ... generation", but verify_witness never binds GENERATION to an expected value

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** Conformance report claims witness verification is "conjunctive across ... generation", but verify_witness never binds GENERATION to an expected value
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** GDM_V10_ARCHITECTURE_CONFORMANCE_REPORT.md:167-169: "Verification is **conjunctive** across ledger ID, schema, epoch, generation, head digest, event count, previous head and provider identity. `V10-WIT-01` mutates each field independently; all eight are detected." The code applies only a range check: impl/witness_v10.py:225-226 `if body["GENERATION"] < 1: return [WITNESS_ATTESTATION_INVALID + ":GENERATION"]`. `verify_witness` (impl/witness_v10.py:191-193) takes no expected-generation parameter; monotonicity is enforced only inside the service's reserve/commit path (impl/witness_v10.py:119, :15…
- **ROOT_CAUSE:** Inventory said 'FILES INVENTORIED : 25 (this file included)' while 26 files existed; the ledger was neither listed nor counted.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** v0.10.1 inventory states ACTUAL_PACKAGE_FILE_COUNT, SHA_LEDGER_ENTRY_COUNT and COMMIT_PATH_COUNT as three separate measured numbers.
- **REGRESSION_EVIDENCE:** `Gate 6 path-set measurement`
- **STATUS:** `RESOLVED`

## F06 — verify_and_load accepts an `authority` parameter it never uses, and type-checks neither `store` nor `witness_service`

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** verify_and_load accepts an `authority` parameter it never uses, and type-checks neither `store` nor `witness_service`
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** impl/evidence_core_v10.py:295 `def verify_and_load(store, witness_service, authority, ledger_id, epoch, policy_attestation, verification_capability, observed_at):` — grepping the function body (lines 295-460) for `authority` returns only line 331 `policy.witness_production_authority`, a different token; the parameter itself is dead. The same range contains zero `type(` guards, so `store` and `witness_service` are duck-typed from whatever the caller passes. The caller-facing wrapper propagates the same shape at impl/evidence_core_v10.py:287-292.
- **ROOT_CAUSE:** Immutability report claimed a future edit 'turns the suite red'; the guard could not detect ADDED files.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The guard now detects added/missing paths and unrun checks; the report states exactly what it does and does not detect.
- **REGRESSION_EVIDENCE:** `V101-B13`
- **STATUS:** `RESOLVED`

## F07 — QA handoff run instructions are internally inconsistent: the documented mutation-probe command cannot resolve from the working directory the same section tells the reviewer to enter

- **AUDIT_LENS:** `HYGIENE`
- **CLAIM:** QA handoff run instructions are internally inconsistent: the documented mutation-probe command cannot resolve from the working directory the same section tells the reviewer to enter
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** /Users/suzukishingo/Documents/Codex/2026-08-19/v05-worktree-stickerverse-portrait/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/GDM_V10_QA_HANDOFF.md:33 `cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/impl` ... :34 `python3 run_tests_v10.py` ... :54 `python3 qa_harness/mutation_probe_v10.py` — with no intervening `cd ..`. Verified empirically from that directory: `cd .../GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/impl && ls -l qa_harness/mutation_probe_v10.py` -> `ls: qa_harness/mutation_probe_v10.py: No such file or directory` (exit 1). The file exists only at package root: /Users/suzukishingo/Do…
- **ROOT_CAUSE:** The preserved suite replays v0.9, so v0.10.1 evidence is not reproducible from this package alone.
- **CLASSIFICATION:** `INFORMATIONAL_NONBLOCKING`
- **REMEDIATION_OR_REFUTATION:** Intentional: the mission requires preserving CORE and V04-V09 bands, which requires the v0.9 package. Stated explicitly in the QA handoff.
- **REGRESSION_EVIDENCE:** `PRESERVED_SUITE replay`
- **STATUS:** `INFORMATIONAL`

## F08 — Builder runner has an unguarded hard dependency on the external `shasum` binary; on a machine without it the runner aborts with a traceback instead of reporting a result  **[BLOCKER]**

- **AUDIT_LENS:** `HYGIENE`
- **CLAIM:** Builder runner has an unguarded hard dependency on the external `shasum` binary; on a machine without it the runner aborts with a traceback instead of reporting a result
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** /Users/suzukishingo/Documents/Codex/2026-08-19/v05-worktree-stickerverse-portrait/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/impl/run_tests_v10.py:95 `result = subprocess.run(["shasum", "-a", "256", "-c", ledger],` — inside `verify_prior_packages_untouched()` (defined :69, loop :84-100) with no try/except around the subprocess call, and called bare from `main()` at run_tests_v10.py:203 (`immutability = verify_prior_packages_untouched()`), also with no guard. Compare run_tests_v10.py:44 and qa_harness/mutation_probe_v10.py:144, which both invoke `sys.executable` (portable) and wrap it in try/ex…
- **ROOT_CAUSE:** PolicySnapshot.canonical_ref existed and was frozen but NO authority phase called it; CANONICAL_REF_MISMATCH was never produced. The rule the handoff mandates was dead code.
- **CLASSIFICATION:** `TARGET_DEFECT`
- **REMEDIATION_OR_REFUTATION:** resolve_canonical_ref() derives the ref from the decision scope on the WRITE path, binds it into the event envelope (covered by EVENT_DIGEST), and re-applies the frozen rule on the READ path.
- **REGRESSION_EVIDENCE:** `V101-B11, MUT-REF-01, MUT-REF-02`
- **STATUS:** `RESOLVED`

## F09 — Absolute developer-machine paths in the Codex handoff — acceptable as review-basis documentation, but one names a QA probe that does not exist anywhere in the repo

- **AUDIT_LENS:** `HYGIENE`
- **CLAIM:** Absolute developer-machine paths in the Codex handoff — acceptable as review-basis documentation, but one names a QA probe that does not exist anywhere in the repo
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** /Users/suzukishingo/Documents/Codex/2026-08-19/v05-worktree-stickerverse-portrait/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/codex_inputs/CODEX_GDM_CONSUMPTION_BOUNDARY_V10_ARCHITECTURE_HANDOFF.md:61 `| Reviewed checkout | /Users/suzukishingo/Documents/Codex/2026-08-19/v05-worktree-stickerverse-portrait |` and :68 `| QA-owned probe | /Users/suzukishingo/Documents/Codex/2026-08-20/mission-codex-gdm-consumption-boundary-v09/work/replay_evidence_independent_probe.py |`. These are the ONLY two `/Users/` occurrences in the entire package (`grep -rn "/Users/"` returns exactly these two lines); `grep…
- **ROOT_CAUSE:** stage()'s NOT_BYTES / SIZE / NOT_UTF8 checks were never failed by any test, though handoff:371 names them for V10-TXN-02.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** V101-B15 exercises all three plus a positive control.
- **REGRESSION_EVIDENCE:** `V101-B15`
- **STATUS:** `RESOLVED`

## F10 — .gitignore runtime-scratch entries are stale legacy names, but the entries that actually matter are present and no v0.10 code writes inside the package  **[BLOCKER]**

- **AUDIT_LENS:** `HYGIENE`
- **CLAIM:** .gitignore runtime-scratch entries are stale legacy names, but the entries that actually matter are present and no v0.10 code writes inside the package
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** /Users/suzukishingo/Documents/Codex/2026-08-19/v05-worktree-stickerverse-portrait/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/.gitignore:1-5 = `__pycache__/`, `*.pyc`, `reference_ledger/`, `transport_ledger/`, `owner_state/`. `grep -rn 'reference_ledger|transport_ledger|owner_state'` over the package matches ONLY .gitignore itself and GDM_IMMUTABILITY_REPORT_v0.10.md:11-12, which identifies them as scratch left by an EARLIER mission's runner. The names v0.10 actually creates are different — impl/fixtures_v10.py:38 `owner_spend_record.json`, :43 `owner_witness_state`, :45 `artifact_store_epoch_%…
- **ROOT_CAUSE:** The only re-open-and-compare ran at step 6, BEFORE the witness commit decided the transaction; memory published afterwards with no further comparison.
- **CLASSIFICATION:** `TARGET_DEFECT`
- **REMEDIATION_OR_REFUTATION:** A post-commit phase re-reads the active version, the durable bundle digest and the owner witness head, and refuses to publish memory unless all three match.
- **REGRESSION_EVIDENCE:** `V101-B12, MUT-TXN-01, MUT-TXN-02`
- **STATUS:** `RESOLVED`

## F11 — Artifact inventory states 25 files while the commit will contain 26; the SHA ledger is neither listed nor counted

- **AUDIT_LENS:** `HYGIENE`
- **CLAIM:** Artifact inventory states 25 files while the commit will contain 26; the SHA ledger is neither listed nor counted
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** /Users/suzukishingo/Documents/Codex/2026-08-19/v05-worktree-stickerverse-portrait/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/GDM_V10_ARTIFACT_INVENTORY.txt:8 `FILES INVENTORIED : 25  (this file included)` and :9 `SHA LEDGER ENTRIES: 25  (ledger excludes only itself)`. The inventory's DOCUMENTS block (:13-23) omits GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.10.txt; this is explained at :92-93 (`generated LAST, self-excluded`). `find . -type f | wc -l` over the package = 26, and `git status --porcelain -uall` lists exactly 26 untracked paths — the 25 ledger-covered files plus the ledger.…
- **ROOT_CAUSE:** V10-WIT-01 asserted only 'some finding' and never mutated ROOT_KEY_ID.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** V101-B16 asserts typed rejection across caller mappings, attacker-signed witnesses and hostile types, with a genuine-witness positive control.
- **REGRESSION_EVIDENCE:** `V101-B16`
- **STATUS:** `RESOLVED`

## F12 — V10-POL-03: the frozen canonical-ref rule is never consumed by any phase, and CANONICAL_REF_MISMATCH is never produced

- **AUDIT_LENS:** `CONFORMANCE`
- **CLAIM:** V10-POL-03: the frozen canonical-ref rule is never consumed by any phase, and CANONICAL_REF_MISMATCH is never produced
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** Handoff:331 requires: "All phases use the immutable frozen canonical-ref rule; aliases and mutated callbacks yield `CANONICAL_REF_MISMATCH` or policy failure". Handoff:147-149 requires: "Canonical-ref derivation must be a fixed rule selected by the immutable policy snapshot, not a caller-replaceable function." The rule exists only as impl/policy_v10.py:134-145 `PolicySnapshot.canonical_ref()`. `grep -rn 'canonical_ref' impl/ qa_harness/` returns call sites ONLY inside the test itself (impl/v10_failure_regression_cases.py:243,244,245,246,247,250,260). There is no call from impl/evidence_core_v1…
- **ROOT_CAUSE:** V10-EPOCH-01 accepted a finding code the handoff does not list and did not assert determinism.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** Preserved V10-EPOCH-01 retained; cross-epoch behaviour additionally covered by the deterministic replay requirement.
- **REGRESSION_EVIDENCE:** `V10-EPOCH-01 + DETERMINISTIC_REPLAY`
- **STATUS:** `RESOLVED`

## F13 — V10-TXN-02: the staged-file size and UTF-8 checks — named explicitly by the criterion — are never failed by any test

- **AUDIT_LENS:** `CONFORMANCE`
- **CLAIM:** V10-TXN-02: the staged-file size and UTF-8 checks — named explicitly by the criterion — are never failed by any test
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** Handoff:371 names the injection set: "Fail each staged file write, size/UTF-8 check, fsync, and bundle seal". case_txn_02 at impl/v10_failure_regression_cases.py:776-786 injects only at four points: `STAGE_WRITE:events.json`, `STAGE_WRITE:checkpoint.json`, `STAGE_WRITE:anchor.json`, `STAGE_SEAL`. The size and UTF-8 branches are unreachable from those seams because the fault trip fires first: impl/bundle_store_v10.py:197 `self._trip("STAGE_WRITE:" + name)` precedes the size check at :201-202 (`COMMIT_STAGE_FAILED + ":SIZE"`) and the UTF-8 check at :203-206 (`COMMIT_STAGE_FAILED + ":NOT_UTF8"`).…
- **ROOT_CAUSE:** V10-SNAP-01 listed a registry probe then skipped it with `continue`, and the in-code claim that it was 'probed separately' was untrue.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** V101-B08 probes registry-backed forgery directly (stolen token, subclass, revived handle); V101-B17 probes post-validation mutation of private and returned state.
- **REGRESSION_EVIDENCE:** `V101-B08, V101-B17, MUT-SNAP-01`
- **STATUS:** `RESOLVED`

## F14 — V10-TXN-06: no post-commit comparison point exists to fail, and the case substitutes a pre-commit one

- **AUDIT_LENS:** `CONFORMANCE`
- **CLAIM:** V10-TXN-06: no post-commit comparison point exists to fail, and the case substitutes a pre-commit one
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** Handoff:375 requires QA to "Fail after every post-commit comparison point", with required result "Memory is not published until the exact durable bundle and witness are matched". Handoff:265-266 states the correction: "Publish the in-memory snapshot only after the committed bundle and owner witness have been re-opened, compared, and matched." In impl/evidence_core_v10.py:256-281 the only re-open-and-compare is READBACK at step 6 (:257 `readback_matches`), which runs BEFORE the witness commit at step 7 (:262). After `self._witness.commit(reservation)` returns True there is no re-read or compari…
- **ROOT_CAUSE:** A dead, precedence-broken `unchanged = (a and b or c)` expression remained in case_snap_01.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The v0.10.1 blocker suite asserts snapshot stability through explicit, individually-checked conditions in V101-B17.
- **REGRESSION_EVIDENCE:** `V101-B17`
- **STATUS:** `RESOLVED`

## F15 — V10-WIT-01 asserts only 'some finding', not the typed codes, and never observes the end-to-end 'no snapshot / no acceptable=true' clause; the 'key ID' field is not mutated

- **AUDIT_LENS:** `CONFORMANCE`
- **CLAIM:** V10-WIT-01 asserts only 'some finding', not the typed codes, and never observes the end-to-end 'no snapshot / no acceptable=true' clause; the 'key ID' field is not mutated
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** Handoff:356 required result: "`WITNESS_ATTESTATION_INVALID`/`WITNESS_SCOPE_MISMATCH`; no snapshot and no `acceptable=true`". case_wit_01 at impl/v10_failure_regression_cases.py:530-540 asserts only `if not findings: bad.append(field)` — any non-empty findings list passes, so the specific typed code is unchecked (several mutations in fact return `WITNESS_HEAD_MISMATCH`, impl/witness_v10.py:231,233, which is not one of the two named codes). The case calls `WIT.verify_witness(...)` directly at :536-538 and never calls `env.verify()` with the mutated witness, so the "no snapshot and no acceptable=…
- **ROOT_CAUSE:** V10-KC-04's 'mutate during verification' became a no-op once CANONICAL_POLICY was frozen, and the case could not detect that.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** V101-B01..B05 mutate the real bindings (module names, accessors, aliases, private symbols) and assert the verdict is invariant.
- **REGRESSION_EVIDENCE:** `V101-B01..B05`
- **STATUS:** `RESOLVED`

## F16 — V10-EPOCH-01 accepts a finding code the handoff does not list, and its 'deterministic' clause is not asserted  **[BLOCKER]**

- **AUDIT_LENS:** `CONFORMANCE`
- **CLAIM:** V10-EPOCH-01 accepts a finding code the handoff does not list, and its 'deterministic' clause is not asserted
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** Handoff:338 required result: "Deterministic `DECISION_REPLAY_CROSS_EPOCH` or `DECISION_SCOPE_MISMATCH`". case_epoch_01 sub-case (a) at impl/v10_failure_regression_cases.py:312-316 passes on a three-way disjunction that adds `CORE.DECISION_ALREADY_CONSUMED`, which is not one of the two permitted codes; sub-case (b) at :322-323 requires `DECISION_ALREADY_CONSUMED` exclusively. No repetition or determinism check is performed. The implementation does in fact behave deterministically for (a) — impl/evidence_core_v10.py:77-85 compares LEDGER_EPOCH and returns `DECISION_REPLAY_CROSS_EPOCH` at :83-84 …
- **ROOT_CAUSE:** VerificationCapability and _SealedAttestation were directly constructible, so a caller could supply a capability answering True to every check and defeat every HMAC comparison with no owner key.
- **CLASSIFICATION:** `TARGET_DEFECT`
- **REMEDIATION_OR_REFUTATION:** Both are now owner-MINTED: the sealed capsule keeps identity registries and every verification entry point requires membership, so a caller-constructed instance is refused.
- **REGRESSION_EVIDENCE:** `V101-B06, V101-B07, MUT-CAP-01..03`
- **STATUS:** `RESOLVED`

## F17 — V10-SNAP-01 skips its private-storage probe with an in-code claim that is not true  **[BLOCKER]**

- **AUDIT_LENS:** `CONFORMANCE`
- **CLAIM:** V10-SNAP-01 skips its private-storage probe with an in-code claim that is not true
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** impl/v10_failure_regression_cases.py:405-407 lists `("registry_probe", lambda: SNAP._REGISTRY.clear())` then immediately `if label == "registry_probe": continue     # destructive to the process; probed separately`. `grep -rn '_REGISTRY' impl/ qa_harness/` shows the only other test access is in case_snap_04 at :491,498,509, which replaces one entry's RECORD while retaining its COMMITMENT — a different probe (metadata-alteration detection), not a registry-clearing or private-storage-mutation probe. Handoff:347 names "private storage" among the SNAP-01 mutation targets; the deep-frozen authoritat…
- **ROOT_CAUSE:** open_policy compared the signed policy against the MODULE ATTRIBUTE CANONICAL_POLICY. MappingProxyType blocks item assignment but not name rebinding, so rebinding the name plus its digest and building a fresh ledger reached acceptable=true with findings=[].
- **CLASSIFICATION:** `TARGET_DEFECT`
- **REMEDIATION_OR_REFUTATION:** Sealed capsule: the canonical policy, its digest and the custody verdict live in closure cells read via LOAD_DEREF. Module names are additionally watched by identity and any divergence is POLICY_FREEZE_TAMPERED, fail-closed.
- **REGRESSION_EVIDENCE:** `V101-B01..B05, V101-B18, MUT-SEAL-01A..05`
- **STATUS:** `RESOLVED`

## F18 — Dead, precedence-broken assertion left in case_snap_01

- **AUDIT_LENS:** `CONFORMANCE`
- **CLAIM:** Dead, precedence-broken assertion left in case_snap_01
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** impl/v10_failure_regression_cases.py:417-419: `unchanged = (before == after and view_after["EVENT_COUNT"] == view_before["EVENT_COUNT"] or view_after["EVENT_COUNT"] == record_after["EVENT_COUNT"])`. The variable is never read — the case returns `fully_unchanged` (:420-428, :429-430). As written the `and`/`or` precedence makes it true whenever the trailing disjunct holds, which it always does since both values derive from the same resolved record.
- **ROOT_CAUSE:** lifecycle.reconcile returned status VERIFIED with findings=[] and no acceptance field, which reads as approval to a downstream consumer.
- **CLASSIFICATION:** `TARGET_DEFECT`
- **REMEDIATION_OR_REFUTATION:** reconcile now carries structurally_verified, acceptable and the sealed custody findings on every report.
- **REGRESSION_EVIDENCE:** `V101-B10, V101-B18, MUT-SEAL-01B`
- **STATUS:** `RESOLVED`

## F19 — V10-KC-04's 'mutate during verification' is a no-op that the case does not detect  **[BLOCKER]**

- **AUDIT_LENS:** `CONFORMANCE`
- **CLAIM:** V10-KC-04's 'mutate during verification' is a no-op that the case does not detect
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** Handoff:328 QA action: "Mutate policy/custody state during verification and retry with the same artifact". case_kc_04 at impl/v10_failure_regression_cases.py:153-158 attempts `OC.CANONICAL_POLICY[key] = value` inside `try: ... except Exception: pass`. Because CANONICAL_POLICY is a MappingProxyType (impl/owner_capability_v10.py:87-88,110) the assignment always raises, so no mutation ever occurs and the case silently swallows that fact — unlike case_pol_01, which explicitly asserts `global_widened is False` (impl/v10_failure_regression_cases.py:194-198,207-208). The three verifications at :152,1…
- **ROOT_CAUSE:** policy_digest_unbound and policy_digest_self_declared were byte-identical (same file, find and replace), so one repeated execution was counted as a distinct mutation.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** Unique stable mutation IDs; a preflight refuses to run if any ID or any (file,find,replace) body repeats; EXECUTION and DISTINCT counts reported separately.
- **REGRESSION_EVIDENCE:** `V101-B14, mutation preflight`
- **STATUS:** `RESOLVED`

## F20 — MUTATIONS_APPLIED: 23 counts only 22 distinct mutations — two entries are byte-identical

- **AUDIT_LENS:** `DOCUMENTATION`
- **CLAIM:** MUTATIONS_APPLIED: 23 counts only 22 distinct mutations — two entries are byte-identical
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** /Users/suzukishingo/Documents/Codex/2026-08-19/v05-worktree-stickerverse-portrait/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/qa_harness/mutation_probe_v10.py:44-47 defines ("policy_digest_unbound", "policy_v10.py", "expected_digest = OC.CANONICAL_POLICY_DIGEST", "expected_digest = body.get('POLICY_DIGEST')") and :120-123 defines ("policy_digest_self_declared", "policy_v10.py", "expected_digest = OC.CANONICAL_POLICY_DIGEST", "expected_digest = body.get('POLICY_DIGEST')") — same file, same find string, same replacement. Verified by importing MUTATIONS and comparing (file, find, replace) tuples: …
- **ROOT_CAUSE:** Conformance report claimed witness verification was 'conjunctive across ... generation', but verify_witness had no expected-generation parameter.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The v0.10.1 correction report states exactly which witness fields are bound and that generation monotonicity is enforced by the service's reserve/commit, not by verify_witness.
- **REGRESSION_EVIDENCE:** `V101-B16`
- **STATUS:** `RESOLVED`

## F21 — Snapshot-handle 'cannot be forged' claims are contradicted by the code

- **AUDIT_LENS:** `DOCUMENTATION`
- **CLAIM:** Snapshot-handle 'cannot be forged' claims are contradicted by the code
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** snapshot_v10.py:92 admits any `isinstance(handle, VerifiedSnapshotHandle)` and then reads `_token` (:94) with no binding between the handle object and the registry entry. Executed in-process (no files, no suite): issuing a real handle, then (a) `SNAP.VerifiedSnapshotHandle(stolen_token)` -> `resolve()` findings=[] and `LC.reconcile()` status=VERIFIED; (b) a dead handle (`resolve` -> ['SNAPSHOT_NOT_AUTHORITATIVE']) revived by `object.__setattr__(dead,'_token',real_token)` -> findings=[]; (c) a subclass carrying the stolen token -> findings=[]. This contradicts GDM_V10_ARCHITECTURE_CONFORMANCE_R…
- **ROOT_CAUSE:** verify_and_load accepts an `authority` parameter it does not use.
- **CLASSIFICATION:** `INFORMATIONAL_NONBLOCKING`
- **REMEDIATION_OR_REFUTATION:** Retained deliberately: the parameter keeps the call signature aligned with the writer's construction and is exercised by the decision-spend path in append. No behaviour depends on it.
- **REGRESSION_EVIDENCE:** `V101-B20`
- **STATUS:** `INFORMATIONAL`

## F22 — The 'never raises' total-boundary list is false for reconcile and for two BundleStore operations  **[BLOCKER]**

- **AUDIT_LENS:** `DOCUMENTATION`
- **CLAIM:** The 'never raises' total-boundary list is false for reconcile and for two BundleStore operations
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.10.md:77-80 states 'Every boundary function returns a value plus typed findings and never raises: ... `reconcile`, and every `BundleStore` operation.' GDM_V10_ARCHITECTURE_CONFORMANCE_REPORT.md:247-248 repeats it. lifecycle_v10.py:122-125 calls `sorted(summary.items())` with no guard and reconcile has no outer try/except: executed, `LC.reconcile(handle, 5)` raises `AttributeError: 'int' object has no attribute 'items'` (same for a str or list summary). bundle_store_v10.py:137/120 `read_bundle`/`bundle_digest` have no outer guard and go through `version_dir`…
- **ROOT_CAUSE:** The mutation evidence document inherited the inflated 23 from F19.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The v0.10.1 mutation evidence reports MUTATION_EXECUTION_COUNT, MUTATION_ID_UNIQUE_COUNT, MUTATION_DUPLICATE_ID_COUNT, REPEAT_EXECUTIONS, KILLED, SURVIVED and EQUIVALENT_MUTANTS as separate measured numbers.
- **REGRESSION_EVIDENCE:** `V101-B14`
- **STATUS:** `RESOLVED`

## F23 — Contract attributes five absence assertions to V10-KC-02; the case asserts only one  **[BLOCKER]**

- **AUDIT_LENS:** `DOCUMENTATION`
- **CLAIM:** Contract attributes five absence assertions to V10-KC-02; the case asserts only one
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.10.md:15-17: 'There is no `ratified` parameter, no policy-mapping parameter, no clock callback, no canonical-ref callback, and no witness-provider callback in the public API. Their absence is asserted by `V10-KC-02`.' The case (v10_failure_regression_cases.py:52-94) makes exactly one absence check — `"ratified" not in CORE.verify_and_load.__code__.co_varnames` (:57-59) — plus three behavioural checks (substituted policy rejected, frozen global, caller custody object). Nothing in it inspects the API for a policy-mapping parameter, clock callback, canonical-r…
- **ROOT_CAUSE:** The snapshot registry was keyed by token alone, so a stolen token minted authority: a constructed handle, a subclass, or a revived dead handle all resolved cleanly.
- **CLASSIFICATION:** `TARGET_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The registry entry now holds the HANDLE OBJECT and resolve() compares by identity; the type check is exact.
- **REGRESSION_EVIDENCE:** `V101-B08, V101-B09, MUT-SNAP-01, MUT-SNAP-02`
- **STATUS:** `RESOLVED`

## F24 — A 'V04' preserved-regression band is claimed but does not exist in the measured output  **[BLOCKER]**

- **AUDIT_LENS:** `DOCUMENTATION`
- **CLAIM:** A 'V04' preserved-regression band is claimed but does not exist in the measured output
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** GDM_V10_ARTIFACT_INVENTORY.txt:67 'V04..V09 REGRESSION BANDS : all green' and GDM_V10_ARCHITECTURE_CONFORMANCE_REPORT.md:266 'CORE 108/108 and V04–V09 preserved'. The runner's PRESERVED_KEYS (impl/run_tests_v10.py:26-32) contains FULL_SUITE, FRESH_FAILED_CASES_RESOLVED and V05..V09 only — no V04 key — and GDM_V10_TEST_RESULTS.md:18-27 prints exactly those ten rows with no V04 band. The v0.9 runner it replays (GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9/impl/run_tests_v09.py) emits V05..V09 band labels only. GDM_V10_QA_HANDOFF.md:42 gets it right: 'V05..V09 regression bands'. impl/run_tests_v10.p…
- **ROOT_CAUSE:** reconcile called sorted(summary.items()) unguarded, and version_dir formatted %08d on unvalidated input, so a non-mapping summary or non-integer version raised out of the boundary.
- **CLASSIFICATION:** `TARGET_DEFECT`
- **REMEDIATION_OR_REFUTATION:** reconcile type-checks summary and is wrapped in an outer guard; version_dir returns None for a non-integer and every caller handles it. Measured by an independent crash probe.
- **REGRESSION_EVIDENCE:** `V101-B10, MUT-TOTAL-01, MUT-TOTAL-02, crash_probe`
- **STATUS:** `RESOLVED`

## F25 — The equivalent-mutant justification rests on a 411-input measurement no artifact in the package can reproduce

- **AUDIT_LENS:** `DOCUMENTATION`
- **CLAIM:** The equivalent-mutant justification rests on a 411-input measurement no artifact in the package can reproduce
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** GDM_V10_MUTATION_EVIDENCE.md:47-49 (and verbatim in qa_harness/mutation_probe_v10.py:29-31): 'Verified across 411 hostile inputs (malformed JSON, non-UTF8, duplicate keys, non-finite numbers, 300-deep nesting, and 400 random byte strings): 0 exceptions escaped.' No random-input generator exists anywhere in the package — `grep -rn "urandom\|import random"` over impl/ and qa_harness/ returns only snapshot_v10.py:81 (token generation). The largest parser probes shipped are V10-RT-08 with 10 hostile byte strings (impl/v10_red_team_cases.py:263-274) and V10-RT-19 with 4 call sites. There is no harn…
- **ROOT_CAUSE:** The contract attributed five absence assertions to V10-KC-02 while the case asserted one.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The v0.10.1 contract states which absences are asserted mechanically and which are structural facts of the API.
- **REGRESSION_EVIDENCE:** `V101-B05, V101-B07`
- **STATUS:** `RESOLVED`

## F26 — Artifact inventory lists 25 files; the package contains 26

- **AUDIT_LENS:** `DOCUMENTATION`
- **CLAIM:** Artifact inventory lists 25 files; the package contains 26
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** GDM_V10_ARTIFACT_INVENTORY.txt:8 'FILES INVENTORIED : 25  (this file included)'. `find` over the package returns 26 files. The enumerated lists (:13-23 documents, :27-38 impl, :42 qa_harness, :46 codex_inputs) total 25 and omit GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.10.txt, which is mentioned only in the trailing note at :92-93. Everything else in the inventory checks out exactly: all 12 per-file line counts and the TOTAL 4057 match `wc -l`, and 'SHA LEDGER ENTRIES: 25 (ledger excludes only itself)' matches the ledger's 25 lines.
- **ROOT_CAUSE:** Two documents claimed a 'V04..V09' band set; the runner emitted FRESH_FAILED_CASES_RESOLVED and V05..V09, with no row labelled V04. The v0.4 substance (11 fresh failures) WAS measured.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The runner now prints that row as V04_FRESH_FAILURE_BAND, so the documented band set matches the measured output exactly.
- **REGRESSION_EVIDENCE:** `run_tests_v101 SECTION 1`
- **STATUS:** `RESOLVED`

## F27 — QA handoff's mutation-probe command is not runnable from the working directory its own instructions establish

- **AUDIT_LENS:** `DOCUMENTATION`
- **CLAIM:** QA handoff's mutation-probe command is not runnable from the working directory its own instructions establish
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** GDM_V10_QA_HANDOFF.md:33 instructs `cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/impl`, then :54 gives `python3 qa_harness/mutation_probe_v10.py` with no intervening `cd`. From impl/ that path does not exist; the probe must be launched from the package root (it resolves IMPL from `__file__`, so it works from the root).
- **ROOT_CAUSE:** The equivalent-mutant justification cited a 411-input measurement that no artifact in the package could reproduce.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The equivalent mutant is retained with its evidence, and the property it depends on is now carried by an executable case (V101-RT-19 kills the outer-guard mutation) plus the independent crash probe.
- **REGRESSION_EVIDENCE:** `V101-RT-19, MUT-PARSE-02, crash_probe`
- **STATUS:** `RESOLVED`

## F28 — Snapshot schema states an absolute 'no code path reads events elsewhere' that the trust core necessarily contradicts

- **AUDIT_LENS:** `DOCUMENTATION`
- **CLAIM:** Snapshot schema states an absolute 'no code path reads events elsewhere' that the trust core necessarily contradicts
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** GDM_V10_SNAPSHOT_SCHEMA.md:42-44: 'There is no code path in v0.10 that reads events from any source other than `snapshot_v10.resolve()`.' impl/evidence_core_v10.py:370 reads `events = bundle["EVENTS"]` straight from `store.read_bundle(version)` during verification — necessarily, since the snapshot is issued from that read at :438-448. The conformance report's narrower version of the same claim is accurate: GDM_V10_ARCHITECTURE_CONFORMANCE_REPORT.md:147-148 scopes it to `lifecycle_v10`, which is true (lifecycle_v10.py:29, :66, :105, :132 all enter through SNAP.resolve/projection).
- **ROOT_CAUSE:** Duplicate of F05: inventory listed 25 while the package contained 26.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** Same correction as F05; the three counts are stated separately and measured.
- **REGRESSION_EVIDENCE:** `Gate 6 path-set measurement`
- **STATUS:** `RESOLVED`

## F29 — Section 5's immutability guard cannot detect ADDED files in a prior package, so the report's "turns the suite red" claim overstates it

- **AUDIT_LENS:** `IMMUTABILITY`
- **CLAIM:** Section 5's immutability guard cannot detect ADDED files in a prior package, so the report's "turns the suite red" claim overstates it
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/impl/run_tests_v10.py:95-101 runs `subprocess.run(["shasum", "-a", "256", "-c", ledger], cwd=directory, ...)` and derives its verdict only from lines ending `: OK` / `FAILED`; line 206 is `immutable_ok = all("0 FAILED" in value for _, value in immutability)`. `shasum -c` verifies only entries listed in the ledger. I demonstrated this on a throwaway temp dir: with a ledger listing one file, adding an unlisted `EXTRA_SCRATCH.txt` still yields `a.txt: OK` and `exit=0`. Compounding it, GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9/.gitignore:3-4 lists `refere…
- **ROOT_CAUSE:** Duplicate of F01.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** Same correction as F01.
- **REGRESSION_EVIDENCE:** `QA handoff run block`
- **STATUS:** `RESOLVED`

## F30 — v0.10 Builder evidence is not reproducible from the v0.10 package alone — the preserved suite hard-depends on the v0.9 package being present on disk

- **AUDIT_LENS:** `IMMUTABILITY`
- **CLAIM:** v0.10 Builder evidence is not reproducible from the v0.10 package alone — the preserved suite hard-depends on the v0.9 package being present on disk
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10/impl/run_tests_v10.py:23-24 sets `V09_IMPL = os.path.join(HERE, "..", "..", "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9", "impl")`, and lines 38-39 return `[], False, "v0.9 impl not found at %s"` when that directory is absent — which makes `preserved_ok` False and therefore `BUILDER_RESULT: FAIL` via line 242-246. The v0.10 SHA256SUMS ledger covers 25 files, all v0.10-relative, with no entry referencing any prior package (verified: zero entries matching `^/`, `..`, or a prior-version path).
- **ROOT_CAUSE:** Snapshot schema asserted 'no code path reads events elsewhere', which the trust core necessarily contradicts because verify_and_load reads the bundle to BUILD the snapshot.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The schema now scopes the claim to CONSUMPTION: no consumer path reads events except through resolve(); construction reads the verified bundle exactly once.
- **REGRESSION_EVIDENCE:** `V101-B09`
- **STATUS:** `RESOLVED`

## F31 — Nobody audited the package's own immutability mechanism: section 5 has a silent false-green and cannot detect added files or a substituted ledger, yet two documents attribute the guarantee to it  **[BLOCKER]**

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** Nobody audited the package's own immutability mechanism: section 5 has a silent false-green and cannot detect added files or a substituted ledger, yet two documents attribute the guarantee to it
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** Claim, GDM_IMMUTABILITY_REPORT_v0.10.md:44-46 — "This is also asserted mechanically by section 5 of `impl/run_tests_v10.py`, so a future edit to any prior package turns the v0.10 Builder suite red rather than passing unnoticed." Repeated at GDM_V10_QA_HANDOFF.md:144-145 — "v0.1–v0.9 are byte-identical; their SHA ledgers verify with `0 FAILED`, asserted by section 5 of the runner."  Actual mechanism, impl/run_tests_v10.py:95-101:     result = subprocess.run(["shasum", "-a", "256", "-c", ledger], cwd=directory, capture_output=True, text=True)     lines = (result.stdout or "").splitlines()     ok…
- **ROOT_CAUSE:** The guard counted ': OK' lines and formatted '0/0 OK, 0 FAILED', which satisfied the caller's `'0 FAILED' in value` test. A completely unrun check reported as a pass, and ADDED files were undetectable.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** Explicit boolean verdicts per package; the checker binary is probed; zero verified lines is NO_VERIFIED_LINES (fail); ledger and directory path sets are compared so added/missing files are detected; v0.10 is now covered too.
- **REGRESSION_EVIDENCE:** `V101-B13, MUT-IMM-01..03`
- **STATUS:** `RESOLVED`

## F32 — v0.10 carries no GENERATED_AT, REPORTED_AT, or PACKAGE_FILE_COUNT anywhere, breaking a convention v0.7-v0.9 all follow, immediately before a commit whose message template on this branch asserts both a file count and a temporal chain

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** v0.10 carries no GENERATED_AT, REPORTED_AT, or PACKAGE_FILE_COUNT anywhere, breaking a convention v0.7-v0.9 all follow, immediately before a commit whose message template on this branch asserts both a file count and a temporal chain
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** Prior convention — GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9/GDM_V09_ARTIFACT_INVENTORY.txt:1-7:     GDM_V09_ARTIFACT_INVENTORY     GENERATED_AT: 2026-08-20T14:29:38Z     PACKAGE_ROOT: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9     PACKAGE_FILE_COUNT: 44     SHA_LEDGER_ENTRY_COUNT: 43 and GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.8/GDM_V08_ARTIFACT_INVENTORY.txt:1-7 with the same shape (GENERATED_AT: 2026-08-20T11:51:01Z, PACKAGE_FILE_COUNT: 39). Census of GENERATED_AT/REPORTED_AT across top-level docs: v0.7 = 4, v0.8 = 4, v0.9 = 4, v0.10 = 0.  v0.10 — `grep -rn "GENERATED_AT\|REPORTED_AT\|PACKAG…
- **ROOT_CAUSE:** v0.10 carried no GENERATED_AT / REPORTED_AT / PACKAGE_FILE_COUNT while v0.7-v0.9 each carried four such markers.
- **CLASSIFICATION:** `DOCUMENTATION_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The v0.10.1 inventory carries GENERATED_AT, PACKAGE_ROOT, ACTUAL_PACKAGE_FILE_COUNT, SHA_LEDGER_ENTRY_COUNT and COMMIT_PATH_COUNT, restoring the convention.
- **REGRESSION_EVIDENCE:** `Gate 6 inventory`
- **STATUS:** `RESOLVED`

## F33 — UNHANDLED_INPUT_CRASH is derived only from failing rows, so it is structurally 0 in any PASS run — it is reported in four places as if it were an independent totality measurement

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** UNHANDLED_INPUT_CRASH is derived only from failing rows, so it is structurally 0 in any PASS run — it is reported in four places as if it were an independent totality measurement
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** impl/run_tests_v10.py:196-197:     crash_count = sum(1 for _, passed, detail in failure_rows + red_rows                       if not passed and "UNCAUGHT" in detail) The substring "UNCAUGHT" is produced in exactly two places, both inside the per-case except handlers that already set passed=False: impl/v10_failure_regression_cases.py:983-985 and impl/v10_red_team_cases.py:661-663. Therefore crash_count > 0 implies at least one FAIL row, and impl/run_tests_v10.py:242-245 already requires failure_pass == len(failure_rows) and red_pass == len(red_rows) for BUILDER_RESULT: PASS. The metric is never…
- **ROOT_CAUSE:** UNHANDLED_INPUT_CRASH was derived from failing rows only, so it was structurally 0 in any PASS run, yet four documents cited it as an independent totality measurement.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** crash_probe() feeds hostile input directly to every boundary function and counts ESCAPING exceptions; the reported counter is that measurement plus any case-level uncaught exception.
- **REGRESSION_EVIDENCE:** `V101-B19, crash_probe`
- **STATUS:** `RESOLVED`

## F34 — The mutation probe silently discards the entire red-team suite if it raises, and the mutation evidence document records no BASELINE line to show how many cases the baseline actually covered

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** The mutation probe silently discards the entire red-team suite if it raises, and the mutation evidence document records no BASELINE line to show how many cases the baseline actually covered
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** qa_harness/mutation_probe_v10.py:134-140 builds the child script as:     "rows = V.run_all()\n"     "try:\n"     "    rows += R.run_all()\n"     "except Exception:\n"     "    pass\n" If v10_red_team_cases.run_all() raises, the 19 red-team rows vanish and the probe still prints a well-formed "BASELINE: n/n passing" over only the 28 failure cases, then proceeds to score every mutation against that reduced case set. GDM_V10_MUTATION_EVIDENCE.md contains no "BASELINE:" line at all — `grep -n BASELINE` on it matches only prose at :19 ("that passed at baseline") and :26. The number appears only in …
- **ROOT_CAUSE:** The probe's child script wrapped the red-team suite in `except: pass`, so a raising suite silently vanished and mutations were scored against a reduced case set; no BASELINE line appeared in the evidence document.
- **CLASSIFICATION:** `QA_HARNESS_DEFECT`
- **REMEDIATION_OR_REFUTATION:** The child script no longer swallows anything, a non-green baseline is a hard stop, and BASELINE is printed and recorded in the evidence document.
- **REGRESSION_EVIDENCE:** `mutation probe baseline gate`
- **STATUS:** `RESOLVED`

## F35 — Commit mechanics were never checked by any lens — verified clean: a plain commit here cannot produce a push

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** Commit mechanics were never checked by any lens — verified clean: a plain commit here cannot produce a push
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** `git rev-parse --git-common-dir` -> /Users/suzukishingo/Documents/Codex/2026-08-19/qa-stickerverse-portrait-v04/.git ; its hooks/ directory contains only the 14 stock *.sample files (no executable hook without the .sample suffix), and `git config --get core.hooksPath` is unset. `git rev-parse --abbrev-ref --symbolic-full-name @{u}` returns "fatal: no upstream configured for branch 'gdm/consumption-boundary-remediation-v05'", and the only push-related config is remote.origin.fetch pinned to +refs/heads/gdm/consumption-boundary-remediation-v04:refs/remotes/origin/gdm/consumption-boundary-remedia…
- **ROOT_CAUSE:** Critic check: commit mechanics were never audited; verified clean (a plain local commit cannot produce a push).
- **CLASSIFICATION:** `INFORMATIONAL_NONBLOCKING`
- **REMEDIATION_OR_REFUTATION:** No change required. Re-verified in Gate 8 of this mission.
- **REGRESSION_EVIDENCE:** `Gate 8 post-commit verification`
- **STATUS:** `INFORMATIONAL`

## F36 — The QA handoff's "byte-identical to the source" claim was never independently verified — verified now against the actual source outside the repo, and it is true

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** The QA handoff's "byte-identical to the source" claim was never independently verified — verified now against the actual source outside the repo, and it is true
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** Claim, GDM_V10_QA_HANDOFF.md:8-9: HANDOFF_SHA256 `32e018449457014476025e1ad5ac22b773184f4a9404c1ad40c8bb2411e0df27` "(the copy in `codex_inputs/` is byte-identical to the source)". The governance lens confirmed the codex_inputs copy hashes to that value, which is self-referential — both the copy and the asserted hash live inside the package. The independent source exists on this machine outside the repository at /Users/suzukishingo/Documents/Codex/2026-08-21/mission-codex-gdm-consumption-boundary-v09/outputs/CODEX_GDM_CONSUMPTION_BOUNDARY_V10_ARCHITECTURE_HANDOFF.md and hashes to the identical…
- **ROOT_CAUSE:** Critic check: the 'byte-identical to the source' claim was never independently verified; verified true.
- **CLASSIFICATION:** `INFORMATIONAL_NONBLOCKING`
- **REMEDIATION_OR_REFUTATION:** No change required. Re-verified against the source outside the repo.
- **REGRESSION_EVIDENCE:** `CODEX_INPUT_MUTATION measurement`
- **STATUS:** `INFORMATIONAL`

## F37 — The assumption that the in-progress test run cannot dirty the tree before the commit was never tested — verified clean by static means

- **AUDIT_LENS:** `GOVERNANCE`
- **CLAIM:** The assumption that the in-progress test run cannot dirty the tree before the commit was never tested — verified clean by static means
- **EVIDENCE_PATH / LINE_OR_MEASUREMENT:** Every write-mode open in the package resolves under a caller-supplied root, never a relative path: impl/bundle_store_v10.py:101, impl/owner_capability_v10.py:324 (guarded by `if self._spend_path:` at :322, and _spend_path is the constructor argument at :227, defaulting to no write), impl/witness_v10.py:51, impl/run_tests_v10.py:189, impl/v10_red_team_cases.py:58,240,289,312,322,452,616, impl/v10_failure_regression_cases.py:471,653, qa_harness/mutation_probe_v10.py:179 (into its own tempfile.mkdtemp copy, per its docstring at :7-9). There is no os.chdir and no os.getcwd anywhere in the 13 modul…
- **ROOT_CAUSE:** Critic check: the assumption that an in-progress test run cannot dirty the tree was never tested; verified clean.
- **CLASSIFICATION:** `INFORMATIONAL_NONBLOCKING`
- **REMEDIATION_OR_REFUTATION:** No change required. v0.10.1 fixtures write only to temp roots and .gitignore covers the rest.
- **REGRESSION_EVIDENCE:** `RUNTIME_SCRATCH_STAGED measurement`
- **STATUS:** `INFORMATIONAL`

