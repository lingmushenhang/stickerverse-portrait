# GDM Consumption Boundary v0.10 - Builder Test Results

HANDOFF: `CODEX_GDM_CONSUMPTION_BOUNDARY_V10_ARCHITECTURE_HANDOFF.md`
HANDOFF_SHA256: `32e018449457014476025e1ad5ac22b773184f4a9404c1ad40c8bb2411e0df27`

STATUS: `BUILDER_EVIDENCE_ONLY` - `INDEPENDENT_QA_REQUIRED`

## Full runner output

```
==============================================================================
GDM CONSUMPTION BOUNDARY v0.10 - BUILDER TEST RUN
==============================================================================

SECTION 1 - PRESERVED SUITE (v0.9 replayed from a temp copy;
            the v0.9 package is never written to or imported)
------------------------------------------------------------------------------
  PRESERVED_SUITE (FULL_SUITE)     : 108/108
  FRESH_FAILED_CASES_RESOLVED      : 11/11
  V05_REGRESSION_TESTS             : 21/21
  V06_FAILURE_REGRESSION           : 16/16
  V07_FAILURE_REGRESSION           : 5/5
  V07_BUILDER_FRESH_ADVERSARIAL    : 27/27
  V08_FAILURE_REGRESSION           : 3/3
  V08_BUILDER_FRESH_ADVERSARIAL    : 21/21
  V09_FAILURE_REGRESSION           : 7/7
  V09_BUILDER_FRESH_ADVERSARIAL    : 26/26
  PRESERVED_RESULT                 : PASS

SECTION 2 - V0.10 FAILURE REGRESSION (Codex handoff section 5)
------------------------------------------------------------------------------
  V10-KC-01      PASS status=VERIFIED acceptable=False findings=['KEY_CUSTODY_NOT_RATIFIED']
  V10-KC-02      PASS removed_blocker_via=NONE
  V10-KC-03      PASS failures=NONE
  V10-KC-04      PASS invariant=True next_op=True []
  V10-POL-01     PASS effective=300 global_widened=False far_future_accepted=False leaks=NONE
  V10-POL-02     PASS single=True typed=True absent=True no_process_clock=True
  V10-POL-03     PASS correct=True alias=True junk=True method_replaced=False rule_replaced=False
  V10-POL-04     PASS failed=True unchanged=True policy_stable=True next_ok=True []
  V10-EPOCH-01   PASS no_advance=True failures=NONE
  V10-EPOCH-02   PASS second=False findings=['DECISION_ALREADY_CONSUMED'] no_advance=True
  V10-EPOCH-03   PASS append=True [] struct=True events=1
  V10-EPOCH-04   PASS failures=NONE
  V10-SNAP-01    PASS digest_stable=True attempts=[('public_attr', 'blocked'), ('new_attr', 'blocked'), ('projection',
  V10-SNAP-02    PASS accepted_non_authoritative=NONE
  V10-SNAP-03    PASS handle_stable=True fresh=REJECT ['EVENT_DIGEST_MISMATCH:0']
  V10-SNAP-04    PASS resolve_detected=True lifecycle_detected=True
  V10-WIT-01     PASS accepted_mutations=NONE caller_map_rejected=True forged_rejected=True
  V10-WIT-02     PASS failures=NONE state_stable=True next_valid=VERIFIED
  V10-WIT-03     PASS struct=True prod_auth=NO mode=FIXTURE_LOCAL_ONLY acceptable=False
  V10-WIT-04     PASS rollback_rejected=True fork_rejected=True fork_findings=['EVENT_DIGEST_MISMATCH:1']
  V10-TXN-01     PASS failed=True unchanged=True not_spent=True no_orphan=True ['DECISION_REPLAY_CROSS_EPOCH']
  V10-TXN-02     PASS failures=NONE
  V10-TXN-03     PASS prepare=True fork_rejected=True reservation_not_head=True head_stable=True | triggered=True reso
  V10-TXN-04     PASS failures=NONE
  V10-TXN-05     PASS injected=1 failed=True unchanged=True active_stable=True retry=True ['WITNESS_PROVIDER_FAILED']
  V10-TXN-06     PASS readback=True memory_stable=True no_ghost=True durable_clean=True | triggered=True resolution=RO
  V10-TXN-07     PASS failures=NONE
  V10-TXN-08     PASS resolutions=ALL_COMPLETE:[('STAGE_WRITE:events.json', 'old'), ('STAGE_SEAL', 'old'), ('PREPARE',
  V10_FAILURE_REGRESSION           : 28/28

SECTION 3 - V0.10 BUILDER RED TEAM (isolation cases)
------------------------------------------------------------------------------
  V10-RT-01      PASS status=REJECT handle=False findings=['VERIFIER_INPUT_INVALID']
  V10-RT-02      PASS open=['POLICY_FREEZE_TAMPERED'] verify=REJECT acceptable=False
  V10-RT-03      PASS open=['POLICY_FREEZE_TAMPERED'] acceptable=False
  V10-RT-04      PASS resolve=['SNAPSHOT_NOT_AUTHORITATIVE'] lifecycle=REJECT
  V10-RT-05      PASS status=REJECT findings=['EVENT_DIGEST_MISMATCH:0']
  V10-RT-06      PASS status=REJECT findings=['EVENT_CHAIN_BROKEN:1']
  V10-RT-07      PASS auth=False findings=['ANCHOR_SIGNATURE_INVALID']
  V10-RT-08      PASS failures=NONE
  V10-RT-09      PASS failures=NONE restored_after=True
  V10-RT-10      PASS outcome=ROLLED_BACK active=1 ghost_absent=True []
  V10-RT-11      PASS outcome=ROLLED_FORWARD active=2 verified=True
  V10-RT-12      PASS accepted=False unchanged=True ['DECISION_CAPABILITY_INVALID:ATTESTATION_SIGNATURE_INVALID']
  V10-RT-13      PASS treated_as_spent=True append=False ['DECISION_ALREADY_CONSUMED']
  V10-RT-14      PASS first=True second=False ['WITNESS_UNAVAILABLE']
  V10-RT-15      PASS failures=NONE positive_control=True
  V10-RT-16      PASS leftovers=NONE
  V10-RT-17      PASS violations=NONE reports=5
  V10-RT-18      PASS open=['POLICY_FREEZE_TAMPERED'] verify=REJECT append=['POLICY_FREEZE_TAMPERED']
  V10-RT-19      PASS failures=NONE restored=True
  V10_BUILDER_RED_TEAM             : 19/19

SECTION 4 - PRESERVED BOUNDARIES (handoff section 5.6)
------------------------------------------------------------------------------
  TRANSPORT_TO_AUTHORITY_BYPASS      : 0
  LIVE_GDM_AUTHORITY_BINDING         : BLOCKED
  ROOT_AUTHORITY_PROVENANCE_GAP      : YES
  P4                                 : FROZEN
  WITNESS_PRODUCTION_AUTHORITY       : NO
  KEY_CUSTODY_MODEL                  : NOT_RATIFIED
  ACCEPTANCE_REACHABLE               : NO
  SAME_EPOCH_REPLAY_BLOCKED          : YES
  PERSISTED_BYTE_MUTATION_DETECTED   : YES
  UNHANDLED_INPUT_CRASH              : 0

SECTION 5 - PRIOR PACKAGE IMMUTABILITY (v0.1 .. v0.9)
------------------------------------------------------------------------------
  v0.1   : 13/13 OK, 0 FAILED
  v0.2   : 14/14 OK, 0 FAILED
  v0.3   : 16/16 OK, 0 FAILED
  v0.4   : 13/13 OK, 0 FAILED
  v0.5   : 21/21 OK, 0 FAILED
  v0.6   : 30/30 OK, 0 FAILED
  v0.7   : 36/36 OK, 0 FAILED
  v0.8   : 38/38 OK, 0 FAILED
  v0.9   : 43/43 OK, 0 FAILED
  PRIOR_PACKAGES_UNMODIFIED        : YES

==============================================================================
SUMMARY
==============================================================================

PRESERVED_SUITE (v0.9 replay)    : PASS
  PRESERVED_SUITE (FULL_SUITE)   : 108/108
  FRESH_FAILED_CASES_RESOLVED    : 11/11
  V05_REGRESSION_TESTS           : 21/21
  V06_FAILURE_REGRESSION         : 16/16
  V07_FAILURE_REGRESSION         : 5/5
  V07_BUILDER_FRESH_ADVERSARIAL  : 27/27
  V08_FAILURE_REGRESSION         : 3/3
  V08_BUILDER_FRESH_ADVERSARIAL  : 21/21
  V09_FAILURE_REGRESSION         : 7/7
  V09_BUILDER_FRESH_ADVERSARIAL  : 26/26
V10_FAILURE_REGRESSION           : 28/28
V10_BUILDER_RED_TEAM             : 19/19
UNHANDLED_INPUT_CRASH            : 0
PRESERVED_BOUNDARIES             : HELD
PRIOR_PACKAGES_UNMODIFIED        : YES

BUILDER_RESULT: PASS

This is BUILDER EVIDENCE ONLY. A green Builder suite is not
Independent QA, not authority promotion, not provenance closure,
and not authorization to merge, push, open P4, or bind live GDM
authority. Acceptance remains BLOCKED while key custody is
NOT_RATIFIED, and the witness provider is FIXTURE_LOCAL_ONLY.
INDEPENDENT_QA_REQUIRED
```

## Mutation testing

A green suite proves nothing unless breaking each defence turns a case
red. Every mutation removes ONE defence; each must be killed. See
`GDM_V10_MUTATION_EVIDENCE.md` for the first-pass result (9 survivors)
and how the red-team isolation cases closed them.

```
BASELINE: 47/47 passing

custody_blocker_removed            KILLED by V10-EPOCH-03,V10-KC-01,V10-KC-02,V10-KC-04
verifier_exact_type_relaxed        KILLED by V10-RT-01
policy_digest_unbound              KILLED by V10-RT-18
policy_content_uncompared          KILLED by V10-RT-03
snapshot_registry_open             KILLED by V10-RT-04
snapshot_commitment_unchecked      KILLED by V10-SNAP-04
snapshot_not_frozen                KILLED by V10-SNAP-01
witness_head_unbound               KILLED by V10-WIT-01
witness_scope_unbound              KILLED by V10-WIT-01
witness_prev_head_unbound          KILLED by V10-WIT-01
witness_signature_unchecked        KILLED by V10-WIT-01
witness_reservation_is_head        KILLED by V10-WIT-02
decision_epoch_unbound             KILLED by V10-EPOCH-04,V10-TXN-01
decision_spend_ignored             KILLED by V10-EPOCH-01,V10-EPOCH-02,V10-RT-13
append_failure_not_rolled_back     KILLED by V10-POL-04,V10-RT-16,V10-TXN-02,V10-TXN-03
memory_published_early             KILLED by V10-RT-06,V10-TXN-02,V10-TXN-03,V10-TXN-04
event_digest_unchecked             KILLED by V10-RT-05
chain_unchecked                    KILLED by V10-RT-06
anchor_signature_unchecked         KILLED by V10-RT-07
witness_commit_before_readback     KILLED by V10-RT-16,V10-TXN-04,V10-TXN-06,V10-TXN-07
parser_outer_guard_removed         KILLED by V10-RT-19
policy_digest_self_declared        KILLED by V10-RT-18
recovery_always_rolls_forward      KILLED by V10-RT-10

MUTATIONS_APPLIED   : 23
EQUIVALENT_MUTANTS  : 1 (documented, not counted as kills)
MUTATIONS_KILLED    : 23
MUTATIONS_SURVIVED  : 0
FALSE_ZERO_RISK: NO
```
