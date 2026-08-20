# GDM_V06_QA_HANDOFF

HANDOFF_STATUS: READY_FOR_CODEX_INDEPENDENT_QA
PREPARED_AT: 2026-08-20T09:55:07Z
PREPARED_BY: CLAUDE_CODE_BUILDER (Mac local session)
ROLE: BUILDER — this document makes no QA judgment and no self-approval.
ARCHITECTURE: COMBINED_ENGINE_AND_TRANSPORT_REDESIGN

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN
TRANSPORT: NOT AUTHORIZED — this package has not been transported.

---

## 1. How to reproduce, from nothing

```
cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.6/impl
python3 run_tests_v06.py          # 108 + 11 + 21 + 16 + 42 + transport + counters
python3 run_preserved_suite_v06.py # the 108-case preservation suite alone
python3 transport_history_v06.py   # the v0.5 transport incident, replayed

cd ../qa_harness
python3 run_fresh_qa_against_v06.py   # Codex 317-case fresh suite
python3 run_prior_qa_against_v06.py   # prior 27 + additional 25
python3 run_v04_fixture_against_v06.py # Codex ORIGINAL v0.4 141-case fixture
```

Python 3 standard library only. No network, no installed packages, no
environment variables, no ordering dependence.

The three harness scripts locate the Codex fixtures by absolute path at their
original locations and execute them unmodified. If QA relocates the fixtures,
only the path constants at the top of each harness need to change.

## 2. Package ledger

`GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.6.txt` covers every file
in this package with exact relative paths, with exactly one exclusion: the
ledger cannot hash itself. `GDM_V06_ARTIFACT_INVENTORY.txt` records the file
count and the self-exclusion explicitly. Verify with:

```
cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.6
shasum -a 256 -c GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.6.txt
```

The three Codex authoritative inputs are carried unmodified in
`codex_inputs/`, and the Codex-supplied 2/2 ledger verifies OK against them
in place.

## 3. What the Builder claims, and what it does not

**Claims (reproducible measurements):**

- All 16 fresh v0.5 QA failures close, each with its own dedicated regression.
- The Codex 317-case fresh suite runs 317/317 with 0 bypass, executed
  unmodified.
- CORE_SUITE 108/108, V04_FRESH 11/11, V05_REGRESSION 21/21 all preserved.
- PRIOR_QA 27/27 and ADDITIONAL_PRIOR_QA 25/25 — **re-executed**, not reported
  UNKNOWN as in v0.5.
- The Codex ORIGINAL v0.4 141-case fixture: 141/141, 0 bypass.
- 42 fresh Builder adversarial cases pass, including regressions for one
  Builder-discovered defect.
- The transport model reproduces the required historical aggregate
  (attempts 2, success 1, failed 1, branch 1, write 1) with no contradiction,
  while still measuring the missing reauthorization.
- Zero mutation of v0.1–v0.5, the transport packages, Codex inputs, GDM
  canonical data and production. Zero pushes, zero external writes.

**Does NOT claim:**

- Any final adequacy judgment, PASS declaration, authority promotion,
  provenance closure, or P4 opening.
- That a reconciled transport ledger authorizes anything.
- Immunity to attacks below the Python object model (see section 4, item 5).

## 4. Known evidence boundaries for QA to probe

1. **The integrity surface is the load-bearing new mechanism.** Sealing makes
   a rebinding inert; the surface makes it *detected*. QA should probe the
   exclusion list: `_SCOPE_SNAPSHOT`, `_P4_SNAPSHOT` and `decide` are
   deliberately unwatched. Confirm those exclusions are the right ones and
   that nothing else authority-bearing is missing from the watch list.
2. **The superseding sink contract.** An untrusted but list-shaped sink now
   receives exactly one event and returns `NO_DECISION:AUDIT_SINK_UNTRUSTED`.
   QA should confirm this is the correct reading of acceptance criterion 11
   and that depositing a record into a caller-controlled list is acceptable.
3. **QA_RESULT_PATH hash binding is conditional** on the path resolving in the
   supplied store, because the closed 108-case fixture carries no QA-result
   bytes. Scope, traversal and transport checks are unconditional. QA should
   decide whether the conditional byte binding is sufficient or whether the
   field should be made unconditionally resolvable.
4. **`MANDATORY_AUDIT_SINK_BYPASS = 1`** in the Codex fresh harness is a tag
   artifact from STATE-014, analysed in the conformance report. QA should
   confirm that reading, or tell the Builder the tamper result should be
   `NO_DECISION` instead of `REJECT` — which would require changing the
   closed X32/X33 assertions, so the Builder did not do it unilaterally.
5. **Threat-model limit.** The sealed capsule does not defend against source
   editing or `function.__closure__[i].cell_contents` writes. QA should
   confirm that boundary is acceptable, since no pure-Python design can close
   it.
6. **V06-BUILDER-01** was found and fixed during this mission. QA should
   re-attack the same class: any other place where the boundary hands a
   caller a reference into its own live state.

## 5. Stop boundary

```
PUSH = NO      MERGE = NO      PUBLIC_DEPLOY = NO
EXTERNAL_WRITE = NO            GDM_CANONICAL_MUTATION = NO
PRODUCTION_MUTATION = NO       SELF_APPROVAL = NO
TRANSPORT = NOT YET AUTHORIZED
```

Human CEO review remains a separate gate after Independent QA. QA readiness
is not CEO approval and is not live GDM authority binding.

FINAL_STATE: GDM_CONSUMPTION_BOUNDARY_V0_6_COMBINED_REDESIGN_COMPLETE
INDEPENDENT_QA_REQUIRED
STOP_FOR_HUMAN_CEO
