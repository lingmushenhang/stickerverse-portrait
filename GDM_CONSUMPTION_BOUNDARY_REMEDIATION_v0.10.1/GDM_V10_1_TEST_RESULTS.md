# GDM Consumption Boundary v0.10.1 — Builder Test Results

STATUS: `BUILDER_EVIDENCE_ONLY` — `INDEPENDENT_QA_REQUIRED`

BASE FAILED CANDIDATE: `f8acc0da7cb59b28cbf691e622f4a9e776f8946d` (v0.10, preserved)
HANDOFF_SHA256: `32e018449457014476025e1ad5ac22b773184f4a9404c1ad40c8bb2411e0df27`

## Headline

```
PRESERVED_SUITE (v0.9 replay)    : PASS
V10_FAILURE_REGRESSION           : 28/28
V10_BUILDER_RED_TEAM             : 19/19
V101_BLOCKER_REGRESSION          : 28/28
UNHANDLED_INPUT_CRASH            : 0
FAIL / SKIP / ERROR              : 0 / 0 / 0
PRESERVED_BOUNDARIES             : HELD
PRIOR_PACKAGES_UNMODIFIED        : YES
BUILDER_RESULT: PASS
DETERMINISTIC_REPLAY             : PASS (3 clean-state runs, identical verdicts)
```

## Preserved bands (v0.9 suite replayed from a temporary copy)

```
PRESERVED_SUITE (v0.9 replay)    : PASS
  PRESERVED_SUITE (FULL_SUITE)   : 108/108
  V04_FRESH_FAILURE_BAND         : 11/11
  V05_REGRESSION_TESTS           : 21/21
  V06_FAILURE_REGRESSION         : 16/16
  V07_FAILURE_REGRESSION         : 5/5
  V07_BUILDER_FRESH_ADVERSARIAL  : 27/27
  V08_FAILURE_REGRESSION         : 3/3
  V08_BUILDER_FRESH_ADVERSARIAL  : 21/21
  V09_FAILURE_REGRESSION         : 7/7
  V09_BUILDER_FRESH_ADVERSARIAL  : 26/26
V10_FAILURE_REGRESSION           : 28/28
```

## Full runner output

```
==============================================================================
GDM CONSUMPTION BOUNDARY v0.10 - BUILDER TEST RUN
==============================================================================

SECTION 1 - PRESERVED SUITE (v0.9 replayed from a temp copy;
            the v0.9 package is never written to or imported)
------------------------------------------------------------------------------
  PRESERVED_SUITE (FULL_SUITE)     : 108/108
  V04_FRESH_FAILURE_BAND           : 11/11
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

SECTION 3B - V0.10.1 BLOCKER REGRESSION (audit closure)
------------------------------------------------------------------------------
  V101-B01       PASS module-name rebinding -> acceptable=False findings=['POLICY_FREEZE_TAMPERED']
  V101-B02       PASS accessor replacement -> acceptable=False findings=['POLICY_FREEZE_TAMPERED']
  V101-B03       PASS import alias rebinding -> acceptable=False findings=['POLICY_FREEZE_TAMPERED']
  V101-B04       PASS results=[('OC._SEALED', True, ['KEY_CUSTODY_NOT_RATIFIED']), ('POL._SEALED', True, ['KEY_CUSTODY
  V101-B05       PASS checks=[('ratified_policy', True, ['POLICY_FREEZE_TAMPERED']), ('open_disposition', True, ['POLI
  V101-B06       PASS struct=False auth=False handle=False minted=False findings=['VERIFIER_INPUT_INVALID']
  V101-B07       PASS failures=NONE
  V101-B08       PASS forged_accepted=NONE genuine_still_works=True
  V101-B09       PASS accepted=NONE stale_stable=True fresh_rejected=True
  V101-B10       PASS escapes=NONE valid_still_reports=VERIFIED/['KEY_CUSTODY_NOT_RATIFIED']
  V101-B11       PASS bound=refs/heads/gdm/consumption-boundary-remediation-v10 declared_rejected=True target_rejected
  V101-B12       PASS bundle_recheck=True witness_recheck=True active_recheck=True detected=True findings=['COMMIT_POS
  V101-B13       PASS clean=True added=1 OK, 0 FAILED, 1 ADDED, 0 MISSING tampered=NO_VERIFIED_LINES missing=PACKAGE_M
  V101-B14       PASS executions=35 unique_ids=35 duplicate_ids=0 duplicate_bodies=0 equivalents=4
  V101-B15       PASS failures=NONE
  V101-B16       PASS failures=NONE genuine_ok=True
  V101-B17       PASS digest_stable=True counts_stable=True reconcile=VERIFIED reverify=False
  V101-B18       PASS violations=NONE reports=5
  V101-B19       PASS independent_counter=True harness_catches=True
  V101-B20       PASS appends=True/True/True struct=True,True lifecycle=VERIFIED 
  V101-B21       PASS accepted=NONE genuine_path=['FILE_MISSING']
  V101-B22       PASS body_ratified=True snapshot_blockers=['KEY_CUSTODY_NOT_RATIFIED'] standalone=['KEY_CUSTODY_NOT_R
  V101-B23       PASS rebound_open=['POLICY_FREEZE_TAMPERED'] intact=False restored_open=True
  V101-B24       PASS clone_digest_matches=True genuine=True clone=False reason=ATTESTATION_NOT_OWNER_ISSUED
  V101-B25       PASS attacker_attestation_registered=True capability_minted=False rejected=['WITNESS_ATTESTATION_INVA
  V101-B26       PASS verdict=False value=NO_VERIFIED_LINES
  V101-B27       PASS deceptive=False mixed=False clean=True empty=False
  V101-B28       PASS registered=True canonical_content=True canonical_digest=True intact=True right_type=True minted=
  V101_BLOCKER_REGRESSION          : 28/28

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
  UNHANDLED_INPUT_CRASH              : 0  (boundary probes run: 493, case-level uncaught: 0)

SECTION 5 - PRIOR PACKAGE IMMUTABILITY (v0.1 .. v0.10)
------------------------------------------------------------------------------
  v0.1   : 13/13 OK, 0 FAILED, 0 ADDED                  PASS
  v0.2   : 14/14 OK, 0 FAILED, 0 ADDED                  PASS
  v0.3   : 16/16 OK, 0 FAILED, 0 ADDED                  PASS
  v0.4   : 13/13 OK, 0 FAILED, 0 ADDED                  PASS
  v0.5   : 21/21 OK, 0 FAILED, 0 ADDED                  PASS
  v0.6   : 30/30 OK, 0 FAILED, 0 ADDED                  PASS
  v0.7   : 36/36 OK, 0 FAILED, 0 ADDED                  PASS
  v0.8   : 38/38 OK, 0 FAILED, 0 ADDED                  PASS
  v0.9   : 43/43 OK, 0 FAILED, 0 ADDED                  PASS
  v0.10  : 25/25 OK, 0 FAILED, 0 ADDED                  PASS
  PRIOR_PACKAGES_UNMODIFIED        : YES

==============================================================================
SUMMARY
==============================================================================

PRESERVED_SUITE (v0.9 replay)    : PASS
  PRESERVED_SUITE (FULL_SUITE)   : 108/108
  V04_FRESH_FAILURE_BAND         : 11/11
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
V101_BLOCKER_REGRESSION          : 28/28
UNHANDLED_INPUT_CRASH            : 0
FAIL / SKIP / ERROR              : 0 / 0 / 0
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
