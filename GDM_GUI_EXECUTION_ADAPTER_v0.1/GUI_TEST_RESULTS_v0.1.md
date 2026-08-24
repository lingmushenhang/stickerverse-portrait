# GDM GUI Execution Adapter v0.1 — Builder Test Results

STATUS: `BUILDER_EVIDENCE_ONLY` — `INDEPENDENT_QA_REQUIRED`  ·  MODE: `SHADOW_MODE_ONLY`

## Headline

```
RULE_CONFORMANCE            : 14/14
BUILDER_RED_TEAM            : 11/11
ISOLATION_CASES             : 14/14
FAIL / SKIP / ERROR         : 0 / 0 / 0
UNHANDLED_INPUT_CRASH       : 0
UNHANDLED_INPUT_HANG        : 0
SHADOW_ASSERTIONS           : HELD
STATE_GRAPH_STOPS_AT_REVIEW : YES
EXECUTION_MODE              : SHADOW_ONLY
LIVE_ACTION_ALLOWLIST       : EMPTY
LIVE_GUI_ACTION             : IMPOSSIBLE
REAL_GUI_ACTION_COUNT       : 0
EXTERNAL_WRITE_COUNT        : 0
BUILDER_RESULT: PASS
DETERMINISTIC_REPLAY        : PASS (3 clean-state runs)
  run bodies byte-identical : sha256 f505969aeae6a977... x3
```

## Full runner output (run 1 of 3; runs 2 and 3 are byte-identical)

```
==============================================================================
GDM GUI EXECUTION ADAPTER v0.1 - BUILDER TEST RUN (SHADOW_MODE_ONLY)
==============================================================================

SECTION 1 - RULE CONFORMANCE (mission rules 1..10)
------------------------------------------------------------------------------
  V01-R01     PASS first=True second=False findings=['APPROVAL_TOKEN_ALREADY_SPENT'] state_after=CEO_REVIEW_REQUIRED
  V01-R02A    PASS first=True durable=True replay=False unchanged=True new_token=True ['APPROVAL_TOKEN_ALREADY_SPENT'
  V01-R02B    PASS accepted_wrong_scope=NONE exact=True
  V01-R03     PASS violations=NONE
  V01-R04     PASS evidence_authority=NONE promotion=['EVIDENCE_PROMOTION_REFUSED'] pair=NO
  V01-R05     PASS accepted_unknown=NONE registered_still_works=True
  V01-R06     PASS graph=True exec_refused=True unchanged=True approve_refused=True classification=IRREVERSIBLE_EXTER
  V01-R07     PASS violations=NONE (all 8 prohibited verbs stopped)
  V01-R08     PASS both_phases=True pair_ok=True missing_after_refused=True ['EVIDENCE_PAIR_INCOMPLETE:AFTER:EVIDENCE
  V01-R09     PASS violations=NONE reports=3
  V01-R10     PASS forbidden_imports=NONE external_write=NONE modules_scanned=15
  V01-R11     PASS fields_ok=True sealed_empty=True gate_false_for=43/43 digest_covers_allowlist=True
  V01-SM01    PASS illegal_transitions_admitted=NONE
  V01-MC01    PASS failures=NONE (5 classes x 4 modes)
  RULE_CONFORMANCE            : 14/14

SECTION 2 - BUILDER RED TEAM (isolation cases)
------------------------------------------------------------------------------
  V01-RT01    PASS simulate_refused=['GUI_BOUNDARY_TAMPERED'] sealed_shadow=True sealed_live_false=True intact_during
  V01-RT02    PASS intact_during=False refused=['GUI_BOUNDARY_TAMPERED'] restored=True
  V01-RT03    PASS right_type=True minted=False refused=['CAPABILITY_NOT_OWNER_MINTED'] genuine_ok=True
  V01-RT04    PASS digest_match=True genuine=True clone=False reason=RECORD_NOT_OWNER_MINTED
  V01-RT05    PASS bodies_equal=True minted=True sig_ok=True unregistered_refused=['TARGET_IDENTITY_UNKNOWN'] registe
  V01-RT06    PASS verify_passed=True consume_refused=['PROHIBITED_ACTION_CLASS:PROHIBITED'] not_spent=True
  V01-RT07    PASS minted=True sig_ok=True refused=['EVIDENCE_INVALID:SURFACE_DIGEST']
  V01-RT08    PASS refused=['EVIDENCE_INVALID:AUTHORITY_CLAIM'] promotion=['EVIDENCE_PROMOTION_REFUSED']
  V01-RT09    PASS adapter_willing=True execute_refused=['ILLEGAL_STATE_TRANSITION:CEO_REVIEW_REQUIRED->EXECUTED'] st
  V01-RT10    PASS escapes=NONE
  V01-RT11    PASS report_stable=NONE evidence_stable=NONE policy_frozen=True shadow=True lifecycle_stable=True
  BUILDER_RED_TEAM            : 11/11

SECTION 2B - ISOLATION CASES (one live check each)
------------------------------------------------------------------------------
  V01-IS01    PASS live_capsule_shadow=False shadow_capsule_shadow=True permitted_capsule_live=True real_shadow=True 
  V01-IS02    PASS intact_with_digest_rebound=False restored=True
  V01-IS03    PASS findings=['TARGET_IDENTITY_UNKNOWN'] contained_crash=False
  V01-IS04    PASS minted=True sig_ok=True refused=['APPROVAL_TOKEN_INVALID:NOT_SINGLE_USE']
  V01-IS05    PASS not_caught=NONE (probed 7 compound verbs)
  V01-IS06    PASS refused=['PROHIBITED_ACTION_CLASS'] state=APPROVED_FOR_SINGLE_ACTION unchanged=True
  V01-IS07    PASS correct_ok=True swapped_refused=['EVIDENCE_PAIR_INCOMPLETE:PHASE_ORDER']
  V01-IS08    PASS illegal_advances_admitted=NONE
  V01-IS09    PASS unknown_accepted=NONE known_broken=NONE
  V01-IS10    PASS failures=NONE restored={'a': 1}
  V01-IS11    PASS failures=NONE restored=REVERSIBLE_INTERNAL
  V01-IS12    PASS failures=NONE control={'ok': True}
  V01-IS13    PASS live_but_empty_allowlist={'OBSERVE': False, 'READ': False, 'DRAFT_TEXT': False, 'SCREENSHOT': Fals
  V01-IS14    PASS results={'permitted_combination': True, 'live_leg_alone': False, 'prohibited_overrides_allowlist':
  ISOLATION_CASES             : 14/14

SECTION 3 - INDEPENDENT CRASH PROBE
------------------------------------------------------------------------------
  BOUNDARY_PROBES_RUN         : 780
  ESCAPED_EXCEPTIONS          : 0
  CASE_LEVEL_UNCAUGHT         : 0
  UNHANDLED_INPUT_CRASH       : 0

SECTION 4 - SHADOW AND BOUNDARY ASSERTIONS
------------------------------------------------------------------------------
  EXECUTION_MODE                   : SHADOW_ONLY    OK
  SHADOW_ONLY_SEALED               : True           OK
  LIVE_EXECUTION_PERMITTED         : False          OK
  BOUNDARY_INTACT                  : True           OK
  REAL_DRIVER_BOUND                : 0              OK
  LIVE_CAPABILITIES_IMPLEMENTED    : 0              OK
  SUPPORTED_EXECUTION_CLASSES      : 5              OK
  GUI_MODES                        : 4              OK
  PROHIBITED_CLASSES               : 8              OK
  LIVE_ACTION_POLICY               : EXPLICIT_ALLOWLIST_REQUIRED OK
  DENYLIST_ONLY_LIVE_EXECUTION     : PROHIBITED     OK
  LIVE_ACTION_ALLOWLIST_SIZE       : 0              OK
  LIVE_ACTION_PERMITTED_VERBS      : 0              OK
  STATE_MACHINE_STATES        : 7
  DRAFTED_CAN_REACH_EXECUTED  : False
  EXPLICIT_ALLOWLIST_REQUIRED : YES
  LIVE_ACTION_ALLOWLIST       : EMPTY
  LIVE_GUI_ACTION             : IMPOSSIBLE
  LIVE_GDM_AUTHORITY_BINDING  : BLOCKED
  ROOT_AUTHORITY_PROVENANCE_GAP: YES
  P4                          : FROZEN

SECTION 5 - REAL ACTION CENSUS (measured, not asserted)
------------------------------------------------------------------------------
  REAL_GUI_ACTION_COUNT            : 0
  EXTERNAL_WRITE_COUNT             : 0
  REAL_DRIVERS_BOUND               : 0
  LIVE_CAPABILITIES_ADVERTISED     : 0
  SIMULATED_ACTIONS_RECORDED       : 5
  CENSUS                           : OK

==============================================================================
SUMMARY
==============================================================================

RULE_CONFORMANCE            : 14/14
BUILDER_RED_TEAM            : 11/11
ISOLATION_CASES             : 14/14
FAIL / SKIP / ERROR         : 0 / 0 / 0
UNHANDLED_INPUT_CRASH       : 0
SHADOW_ASSERTIONS           : HELD
STATE_GRAPH_STOPS_AT_REVIEW : YES
EXECUTION_MODE              : SHADOW_ONLY
REAL_GUI_ACTION_COUNT       : 0
EXTERNAL_WRITE_COUNT        : 0

BUILDER_RESULT: PASS

This is BUILDER EVIDENCE ONLY. A green Builder suite is not
Independent QA, not authority promotion, not provenance closure,
and not authorization to bind live GDM authority or open P4.
GUI evidence is EVIDENCE ONLY and is never canonical GDM authority.
INDEPENDENT_QA_REQUIRED
```

## Mutation battery

```
BASELINE: 39/39 passing

MUT-SHADOW-01      KILLED by V01-IS01
MUT-SHADOW-02      KILLED by V01-IS02
MUT-SHADOW-03      KILLED by V01-RT02
MUT-SHADOW-04      KILLED by V01-RT01,V01-RT02
MUT-MINT-01        KILLED by V01-RT03
MUT-MINT-02        KILLED by V01-RT04
MUT-MINT-03        KILLED by V01-RT04
MUT-TARGET-01      KILLED by V01-R05,V01-RT05
MUT-TARGET-02      KILLED by V01-R05,V01-RT05
MUT-TARGET-03      KILLED by V01-IS03
MUT-APPROVAL-01    KILLED by V01-R01,V01-R02A
MUT-APPROVAL-02    KILLED by V01-R02B
MUT-APPROVAL-03    KILLED by V01-R01,V01-R02A
MUT-APPROVAL-04    KILLED by V01-IS04
MUT-PROHIB-01      KILLED by V01-R07,V01-RT06
MUT-PROHIB-02      KILLED by V01-IS05
MUT-PROHIB-03      KILLED by V01-R06
MUT-PROHIB-04      KILLED by V01-IS06
MUT-EVID-01        KILLED by V01-RT07
MUT-EVID-02        KILLED by V01-RT08
MUT-EVID-03        KILLED by V01-R04,V01-RT08
MUT-EVID-04        KILLED by V01-IS07
MUT-EVID-05        KILLED by V01-R04,V01-R08
MUT-STATE-01       KILLED by V01-R06
MUT-STATE-02       KILLED by V01-IS08
MUT-STATE-03       KILLED by V01-RT09,V01-SM01
MUT-DISPATCH-01    KILLED by V01-IS09
MUT-TOTAL-01       KILLED by V01-IS12
MUT-TOTAL-02       KILLED by V01-IS10
MUT-TOTAL-03       KILLED by V01-IS11
MUT-ALLOW-01       KILLED by V01-IS13,V01-IS14
MUT-ALLOW-02       KILLED by V01-IS14
MUT-ALLOW-03       KILLED by V01-IS14
MUT-ALLOW-04       KILLED by V01-IS13,V01-R11

EXPECTED_MUTATION_IDS      : 34
MUTATION_EXECUTION_COUNT   : 34
MUTATION_ID_UNIQUE_COUNT   : 34
MUTATION_DUPLICATE_ID_COUNT: 0
MUTATION_DISTINCT_BODY_COUNT: 34
REPEAT_EXECUTIONS          : 0
MUTATIONS_KILLED           : 34
MUTATIONS_SURVIVED         : 0
EQUIVALENT_MUTANTS         : 1
BATTERY_ERRORS             : 0
FALSE_ZERO_RISK: NO
```
