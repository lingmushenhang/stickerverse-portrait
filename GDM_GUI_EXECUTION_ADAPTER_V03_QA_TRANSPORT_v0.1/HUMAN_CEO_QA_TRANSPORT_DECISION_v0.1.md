# Human CEO QA Transport Decision — GUI Execution Adapter v0.3 Shadow

MISSION_ID: CLOUD-CODE-GDM-GUI-EXECUTION-ADAPTER-V03-SHADOW-QA-TRANSPORT-01
TRANSPORT_DECISION_CREATED_AT: 2026-08-28T08:30:42Z
AUTHORITY: HUMAN_CEO_AUTHORIZED
VALIDITY_INTERVAL: SINGLE_USE

## 1. Decision

Push the branch `gdm/gui-execution-adapter-v03-shadow` to
`https://github.com/lingmushenhang/stickerverse-portrait` **once**, so that
independent QA can obtain the v0.3 Shadow candidate. This decision is recorded
BEFORE the push attempt.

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
| AUTHORIZED_CANDIDATE_COMMIT | 39f62cbd7b1a2aef984ce33ffb40a6c687245a2e |
| AUTHORIZED_CANDIDATE_PARENT | db32ace6035583093f412929586c79b072ea874d |
| ORIGINAL_V03_COMMIT | db32ace6035583093f412929586c79b072ea874d |
| ORIGINAL_V03_COMMIT_PARENT | 3648a31e223662433747163818527130ed98912c |
| TARGET_PACKAGE | GDM_GUI_EXECUTION_ADAPTER_v0.3 |
| REMOTE_REPOSITORY | https://github.com/lingmushenhang/stickerverse-portrait |
| REMOTE_BRANCH | gdm/gui-execution-adapter-v03-shadow |
| ORIGINAL_V03_COMMIT_TIMESTAMP | 2026-08-27T19:19:16Z |
| CORRECTION_COMMIT_TIMESTAMP | 2026-08-28T01:08:54Z |

    ORIGINAL_V03_COMMIT_STATUS = PRECORRECTION_HISTORY_ONLY
    AUTHORIZED_QA_CANDIDATE    = CORRECTION_COMMIT
    HISTORY_REWRITE            = NO

The original v0.3 commit is preserved as branch history only. It is **not** the
QA candidate: its mutation evidence overstated results in two ways that the
correction commit fixes. QA must evaluate the correction commit.

## 3. Why a correction commit exists

The first v0.3 mutation evidence reported a flat `18/18 killed`. Two rows did
not meet the bar and were replaced:

- `V03-MK-APPROVAL-REGISTRY` scored a kill on an uncontained `AttributeError`.
  A crash is a BATTERY_ERROR, never a kill. Replaced with an operator that
  completes normally and demonstrably accepts an unregistered approval
  reference.
- `V03-MK-TRANSITION-GRAPH` diverged only in refusal wording; direct
  measurement showed **no** authority effect on either side (a sibling guard
  refused it anyway). Replaced with a mutation of the legal-edge table itself.

## 4. Final mutation accounting (measured from the candidate commit)

    MUTATION_REGISTRY_DEFINITION_COUNT      = 18
    SCORED_MUTATION_COUNT                   = 18
    RAW_TEST_DIVERGENCE_COUNT               = 18
    MUTATIONS_KILLED                        = 18
      QUALIFIED_SECURITY_KILL_COUNT         = 15
      CONTRACT_ONLY_KILL_COUNT              = 3
    REDUNDANT_DEFENSE_MUTANT_UNSCORED_COUNT = 0
    INVALID_MUTATION_REPLACED_COUNT         = 2
    REPLACEMENT_MUTATIONS_ADDED             = 2
    BATTERY_ERROR_COUNT                     = 0
    MUTATIONS_SURVIVED                      = 0
    MUTATION_ROOT_CAUSE_COVERAGE            = 100%
    SECURITY_SEMANTIC_FALSE_KILL_COUNT      = 0
    CRASH_COUNTED_AS_KILL                   = 0
    TIMEOUT_COUNTED_AS_KILL                 = 0
    SUITE_ABORT_COUNTED_AS_KILL             = 0
    MISSING_OUTPUT_COUNTED_AS_KILL          = 0

    STATE_PRIVATE_CELL_DISPOSITION   = QUALIFIED_SECURITY_KILL
    APPROVAL_REGISTRY_DISPOSITION    = INVALID_MUTATION_REPLACED_TO_QUALIFIED_SECURITY_KILL

**Not every mutation is a qualified security kill.** Three are CONTRACT_ONLY
kills (`V03-MK-TRANSITION-GRAPH`, `V03-MK-POLICY-ROOT`,
`V03-MK-ALLOWLIST-WIDEN`): they prove the guard is consulted, not that a
bypass was prevented. Contract-only kills are **not** counted as qualified
security kills anywhere in this package.

    RCA_02_CONTRACT_ONLY_COVERAGE_PRESENT                 = YES
    RCA_02_CONTRACT_ONLY_COVERAGE_INDEPENDENT_QA_REQUIRED = YES

RCA-02 (transition authority) is covered by a CONTRACT_ONLY kill. The per-op
state preconditions and the service-owned legal-edge table are mutually
redundant, so no single-point mutation of either yields a bypass. Independent
QA must decide whether that satisfies RCA-02 and must design multi-point or
differential tests if it does not.

## 5. OPEN RISK — op_APPROVE transaction window

    APPROVAL_MINT_ORDER      = FIRST_IN_MEMORY
    APPROVAL_JOURNAL_ORDER   = SECOND_DURABLE_APPEND
    TRANSITION_COMMIT_ORDER  = THIRD_SEPARATE_DURABLE_APPEND

    OP_APPROVE_TRANSACTION_WINDOW = PRESENT
    OP_APPROVE_QA_CLASSIFICATION  = OPEN_QA_ATTACK_SURFACE

`op_APPROVE` performs two independent fsync'd journal appends with no
enclosing lock or transaction, unlike `op_EXECUTE` which holds one exclusive
lock across all of its appends. Measured restart result:

    ORPHAN_APPROVAL_AFTER_RESTART                          = PRESENT
    ORPHAN_APPROVAL_DIRECTLY_USABLE_FOR_EXECUTE            = NO_IN_MEASURED_SCENARIO
    REAPPROVE_CAN_CREATE_MULTIPLE_APPROVALS_FOR_ONE_LIFECYCLE = YES

This window is **not** classified safe, and **not** classified a confirmed
bypass. It is an open attack surface pending Independent QA. It does not become
PASS because the clean execution path is legal.

Independent QA must attack, at minimum:

1. kill owner process after approval mint
2. kill after approval journal write
3. restart owner process
4. inspect lifecycle state
5. inspect approval registry
6. attempt orphan approval use
7. attempt replay
8. attempt concurrent re-approval
9. verify rollback / roll-forward / quarantine behavior
10. verify whether orphan accumulation affects authority

## 6. Preserved boundaries

    OPERATING_MODE             = SHADOW_MODE_ONLY
    REFERENCE_PROCESS_ONLY     = YES
    IN_PROCESS_FINAL_AUTHORITY = NO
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
integration, merge, P4 opening, or authority promotion. Transport evidence and
GUI evidence are separate domains from GDM authority, and neither becomes GDM
authority by being transported.

    TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT_BEFORE_THIS_MISSION = UNKNOWN

Git does not record failed push attempts; the absence of a remote v0.3 ref does
not prove no earlier attempt occurred. This value is UNKNOWN and is not
converted to zero.

## 7. Stop condition

Exactly one push attempt is authorized. On failure: record the attempt, do not
retry, stop for Human CEO.

Stop for Human CEO.
