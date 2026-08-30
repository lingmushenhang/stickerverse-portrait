# Human CEO QA Transport Decision — GUI Execution Adapter v0.4 Shadow Reference

MISSION_ID: CLOUD-CODE-GDM-GUI-EXECUTION-ADAPTER-V04-SHADOW-REFERENCE-QA-TRANSPORT-01
TRANSPORT_DECISION_CREATED_AT: 2026-08-30T02:43:37Z
AUTHORITY: HUMAN_CEO_AUTHORIZED
VALIDITY_INTERVAL: SINGLE_USE

## 1. Decision

Push the branch `gdm/gui-execution-adapter-v04-shadow` to
`https://github.com/lingmushenhang/stickerverse-portrait` **once**, so that
independent QA can obtain the v0.4 Shadow Reference candidate. This decision
is recorded BEFORE the push attempt.

    ACTION_SCOPE          = PUSH_BRANCH_FOR_INDEPENDENT_QA
    REMOTE_PUSH_LIMIT     = 1
    RETRY_POLICY          = NO_RETRY_STOP_ON_FAILURE
    VALIDITY_INTERVAL     = SINGLE_USE
    MERGE                 = NO
    PR_CREATE             = NO
    TAG                   = NO
    FORCE_PUSH            = NO

## 2. Exact candidate identity

| Field | Value |
|---|---|
| AUTHORIZED_QA_CANDIDATE_COMMIT | 2a9dfd9caf7299caecb17027ee7b99ef0df8e291 |
| AUTHORIZED_QA_CANDIDATE_PARENT | 8bc513e2759775abb14258c16686bc9aa598f909 |
| PREVIOUS_CORRECTION_COMMIT | 8bc513e2759775abb14258c16686bc9aa598f909 |
| PRECORRECTION_V04_COMMIT | b40b643f8a9a72a64a9bedac8e4a0cdc38df3cfc |
| V04_BASE_COMMIT | a15add763ad255a72018ad7f8cc77e750e6f8fb4 |
| TARGET_PACKAGE | GDM_GUI_EXECUTION_ADAPTER_v0.4 |
| REMOTE_REPOSITORY | https://github.com/lingmushenhang/stickerverse-portrait |
| REMOTE_BRANCH | gdm/gui-execution-adapter-v04-shadow |
| PRECORRECTION_V04_COMMIT_TIMESTAMP | 2026-08-29T01:38:26Z |
| PREVIOUS_CORRECTION_COMMIT_TIMESTAMP | 2026-08-29T04:26:46Z |
| FINAL_CORRECTION_COMMIT_TIMESTAMP | 2026-08-30T02:20:36Z |

    AUTHORIZED_QA_CANDIDATE = FINAL_CORRECTION_COMMIT
    EARLIER_V04_COMMITS     = PRESERVED_HISTORY_ONLY
    HISTORY_REWRITE         = NO
    TARGET_MODE             = SHADOW_REFERENCE_ONLY

The two earlier v0.4 commits travel only as preserved correction history.
Neither is the QA candidate. QA must evaluate
`2a9dfd9caf7299caecb17027ee7b99ef0df8e291`.

## 3. Why two correction commits exist

- `8bc513e` (pre-QA evidence correction): the original v0.4 commit's SPEC_09
  falsely claimed all five recovery dispositions were exercised
  (`FATAL_STOP` never was); the README and QA handoff did not state the
  same-UID `SO_PEERCRED` residual explicitly; the package had no
  `.gitignore`; a README coverage line claimed 24 architecture-contract
  measurements where 20 exist.
- `2a9dfd9` (documentation consistency, the candidate): the generated
  `QA_TEST_RESULTS_v0.4.md` omitted the `ARCHITECTURE_CONTRACT` section
  row, so its section table summed to 494 against a 514 headline. The
  generator now derives the table from the measured section ledger and fails
  closed on an undescribed section, an unmeasured section, or a sum/total
  mismatch (all three refusal paths demonstrated). A location-dependent
  cross-reference in `RED_TEAM_REPORT_v0.4.md` ("below" pointing at earlier
  text) was made location-independent.

## 4. Final verification accounting (measured from a clean export of the candidate)

    FULL_SUITE                    = PASS 514 / FAIL 0 / ERROR 0 / SKIP 0, EXIT_CODE 0
    CLEAN_STATE_EXECUTIONS        = 3 (identical case ledgers)
    DETERMINISTIC_REPLAY          = PASS
    DIRECT_REGRESSION             = 42/42
    REPORT_SECTION_SUM            = 514
    REPORT_HEADLINE_TOTAL         = 514
    GENERATOR_SECOND_RUN_FILE_DIFF = 0
    REGENERATED_REPORTS_MATCH_COMMITTED_BYTES = YES

    SCORED_MUTATION_COUNT         = 36
    QUALIFIED_SECURITY_KILL_COUNT = 36
    MUTATION_ID_DUPLICATE_COUNT   = 0
    MUTATION_BODY_DUPLICATE_COUNT = 0
    MUTATION_APPLICATION_ERROR    = 0
    MUTATIONS_SURVIVED            = 0
    BATTERY_ERROR_COUNT           = 0
    MUTATION_FALSE_KILL_COUNT     = 0
    QUALIFIED_SECURITY_MUTATION_COVERAGE = 27/27 declared families (100%)
    CONTRACT_ONLY_KILL_USED_AS_SECURITY_COVERAGE = 0
    CRASH/TIMEOUT/ABORT/MISSING_OUTPUT_COUNTED_AS_KILL = 0/0/0/0

**Two measured-redundancy mutants are recorded separately and are NOT
qualified security kills:** `V04-MK-STORE-QUARANTINE` (masked by the
external witness; contract-only refusal-wording divergence) and
`V04-MK-TRANSITION-EDGE` (masked by per-operation state preconditions;
observation-identical). Both are reported with the guard that masks them.

## 5. Disclosures QA must weigh

1. **`FATAL_STOP` is specified and implemented but never exercised.**
   NATURALLY_REACHED: ROLLBACK 4, ROLL_FORWARD 4, QUARANTINE 0,
   RECONCILIATION_REQUIRED 0, FATAL_STOP 0. QUARANTINE and
   RECONCILIATION_REQUIRED are proven by the separate forced cases
   `RT-CORRUPT-STORE-QUARANTINE` and `RT-WITNESS-DIVERGENCE`. No test
   drives a live owner start into either FATAL_STOP condition, and no such
   test was invented. FIVE_DISPOSITIONS_ALL_EXERCISED_CLAIM = 0.
2. **Same-UID residual, PRESENT.** SO_PEERCRED_PROVES = PEER_UID_ONLY
   (declared, not measurable). Caller and owner share one OS UID here, so
   peer credentials alone do not provide production-grade caller/owner
   separation; production authority requires the separately ratified
   isolation boundary (separate OS account, external witness service).
   PRODUCTION_SEPARATE_ACCOUNT_RATIFIED = NO. SAME_UID_AUTHORITY_OVERCLAIM = 0.
3. **Full-system snapshot residual, PRESENT.** A consistent store+witness
   snapshot restored by an actor with filesystem access is accepted
   (FULL_SYSTEM_SNAPSHOT_RESTORE_REFUSED = NO). Same root cause as the
   same-UID residual; closed by the same production control.
4. **Original 75-target manifest scope is not re-verifiable here.**
   ORIGINAL_MANIFEST_ENTRY_COUNT = 75;
   ORIGINAL_MANIFEST_SCOPE_REVERIFICATION = NOT_AVAILABLE_FROM_PORTABLE_SET
   (all 75 recorded targets are Mac-local paths, 0/75 resolvable from the
   portable four-file set). The portable set authenticates transported bytes
   only.
5. **Immutability tool reports HEAD_MOVED.** The committed verifier pins the
   v0.4 build base `a15add7`; HEAD is two authorized correction commits
   past it with the exact chain of section 2.
   HEAD_MOVED_CLASSIFICATION = EXPECTED_AUTHORIZED_LINEAGE_ADVANCE.
   All ten substantive protected-path mutation counters measured 0.

## 6. Preserved boundaries

    TARGET_MODE                = SHADOW_REFERENCE_ONLY
    REFERENCE_PROCESS_ONLY     = YES
    CALLER_SPAWNED_PROCESS_IS_FINAL_AUTHORITY = NO
    TRANSPORT_EVIDENCE         = NOT_GDM_AUTHORITY
    GUI_EVIDENCE               = NOT_GDM_AUTHORITY
    LIVE_GUI_CAPABILITY        = NO
    LIVE_ACTION_ALLOWLIST      = EMPTY
    REAL_GUI_ACTION_COUNT      = 0
    ADAPTER_EXTERNAL_WRITE_COUNT = 0
    PRODUCTION_AUTHORITY       = NO
    DIRECT_SEND                = NO
    AUTO_EXECUTION             = NO
    INDEPENDENT_QA_REQUIRED    = YES
    TRANSPORT_DOES_NOT_ENABLE_LIVE_GUI = YES

This transport moves bytes to a remote branch for independent review. It does
not authorize live browser or computer control, external action, production
integration, merge, P4 opening, or authority promotion. Transport evidence
and GUI evidence are separate domains from GDM authority, and neither becomes
GDM authority by being transported.

    TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT_BEFORE_THIS_MISSION = UNKNOWN

Git does not record failed push attempts; the absence of a remote v0.4 ref
does not prove no earlier attempt occurred. This value is UNKNOWN and is not
converted to zero.

## 7. Stop condition

Exactly one push attempt is authorized. On failure: record the attempt, do
not retry, stop for Human CEO.

Stop for Human CEO.
