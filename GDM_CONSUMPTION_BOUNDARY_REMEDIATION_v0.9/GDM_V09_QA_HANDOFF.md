# GDM_V09_QA_HANDOFF

HANDOFF_STATUS: READY_FOR_CODEX_INDEPENDENT_QA
ROLE: BUILDER — no QA judgment, no self-approval.
ARCHITECTURE: TARGETED_EVIDENCE_TRUST_CORE_REDESIGN

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN
TRANSPORT: NOT AUTHORIZED — this package has not been transported.

## 1. Read this first

**The Human CEO has recorded five of the six open decisions** — see
`GDM_V09_HUMAN_CEO_POLICY_FREEZE.md`: witness FIXTURE_LOCAL_ONLY (production
authority withheld), clock EXPLICIT_REQUIRED, skew 300, validity SINGLE_USE
(replacing the proposed half-open interval), canonical ref
`refs/heads/<branch>`.

**Key custody is recorded NOT_RATIFIED / FAIL_CLOSED.** Every result in this
package therefore reports `acceptable=false` with the single finding
`KEY_CUSTODY_NOT_RATIFIED`. That is the recorded policy working. QA
acceptance requires the CEO to ratify a custody model; nothing else is
outstanding.

## 2. Reproduce

```
cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9/impl
python3 run_tests_v09.py              # everything, all versions
python3 run_preserved_suite_v09.py    # the 108-case suite alone

cd ../qa_harness
python3 run_fresh_qa_against_v09.py       # Codex 317-case, unmodified
python3 run_prior_qa_against_v09.py       # prior 27 + additional 25
python3 run_v04_fixture_against_v09.py    # Codex ORIGINAL 141-case
```

## 3. QA-owned attack surface (handoff 7 and 9.8)

Every V09-AC row has a runnable fixture in `impl/v09_adversarial_cases.py`
driving only the public surface. QA should replace the Builder fixtures with
its own — in particular:

1. **Try to make `verify_and_load` accept ANY artifact change without the
   signing key.** The trust root is the external witness plus the signed
   checkpoint. If QA can forge acceptance holding only the verification
   material and write access, that is a v0.9 failure (`V09-AC-L07`).
2. **Try coherent multi-file rollback and same-length forks** against a
   witness QA controls.
3. **Try to get any caller-owned event data into an authoritative decision.**
4. **Attack the combined cases**, not single-file substitutes: rollback +
   malformed anchor, fork + stale reference, skew boundary + causal
   inversion.

## 4. Known evidence boundaries for QA to probe

1. `OwnerWitnessRegistry` is an IN-PROCESS stand-in for the canonical
   WORM/monotonic service (CEO decision 2). Its monotonicity is enforced in
   code; a real provider must enforce it durably.
2. The fixture signing key is not custody (CEO decision 3). The verifier
   interface is non-signing; confirm that is the right shape.
3. The clock is now EXPLICIT_REQUIRED with a frozen skew of 300; there is no
   process-time fallback. Confirm the fixed fixture clock is acceptable for
   QA replay.
4. Validity is SINGLE_USE: one decision authorises one attempt and is spent.
   Retry always needs a new decision, even with RETRY_ENTITLED. Probe both.
5. The canonical ref is frozen to `refs/heads/<branch>`; probe aliases.
6. `FUTURE_TIMESTAMP:AT` is defence in depth and cannot be reached in
   isolation — documented, not counted as independently reachable.
7. **V09-BUILDER-01**: one Builder test defect was found by mutation-testing
   the suite (a case passing for the wrong reason) and fixed. QA should
   mutation-test the rest.

## 5. Stop boundary

```
PUSH = NO   MERGE = NO   EXTERNAL_WRITE = NO   P4 = FROZEN
AUTHORITY_PROMOTION = NO   PROVENANCE_CLOSURE = NO   SELF_APPROVAL = NO
TRANSPORT = NOT YET AUTHORIZED
```

FINAL_STATE: GDM_CONSUMPTION_BOUNDARY_V09_COMPLETE
INDEPENDENT_QA_REQUIRED
STOP_FOR_HUMAN_CEO
