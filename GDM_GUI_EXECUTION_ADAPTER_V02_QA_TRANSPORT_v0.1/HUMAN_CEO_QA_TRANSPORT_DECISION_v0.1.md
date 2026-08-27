# HUMAN CEO QA TRANSPORT DECISION — GUI Execution Adapter v0.2 (Shadow)

TRANSPORT_DECISION_CREATED_AT: 2026-08-27T06:09:30Z

## Decision

The Human CEO authorises **exactly one** remote push of the local shadow build
below, for the sole purpose of making it available to **independent QA**.

```
ACTION_SCOPE          = PUSH_BRANCH_FOR_INDEPENDENT_QA
REMOTE_PUSH_LIMIT     = 1
RETRY_POLICY          = NO_RETRY_STOP_ON_FAILURE
VALIDITY_INTERVAL     = SINGLE_USE
```

## Bound artefacts

```
TARGET_PACKAGE      = GDM_GUI_EXECUTION_ADAPTER_v0.2
PACKAGE_COMMIT      = 10f0853d05f244ca22f286b4d9a1b2f625ba7efe
PACKAGE_PARENT      = ba3826016860a3b433e73056d7196036f628c233
REMOTE_REPOSITORY   = https://github.com/lingmushenhang/stickerverse-portrait
REMOTE_BRANCH       = gdm/gui-execution-adapter-v02-shadow
PACKAGE_COMMIT_TIMESTAMP = 2026-08-27T05:02:46Z
```

## Standing authority facts (unchanged by this transport)

```
OPERATING_MODE                    = SHADOW_MODE_ONLY
TRANSPORT_EVIDENCE                = NOT_GDM_AUTHORITY
GUI_EVIDENCE                      = NOT_GDM_AUTHORITY
LIVE_GUI_CAPABILITY               = NO
LIVE_ACTION_ALLOWLIST             = EMPTY
REAL_GUI_ACTION_COUNT             = 0
ADAPTER_EXTERNAL_WRITE_COUNT      = 0
PRODUCTION_AUTHORITY              = NO
DIRECT_SEND                       = NO
AUTO_EXECUTION                    = NO
INDEPENDENT_QA_REQUIRED           = YES
TRANSPORT_DOES_NOT_ENABLE_LIVE_GUI = YES
```

Pushing this branch moves bytes to a git remote for review. It does **not**
grant GDM authority, does not enable live GUI capability, does not populate a
live action allowlist, does not open P4, and does not constitute approval of
the candidate. The package remains a Builder-produced candidate until
independent QA measures it.

## Mutation accounting (domains kept strictly separate)

### A. Historical v0.1 baseline — NOT executed in this build

```
HISTORICAL_V01_SCORED_MUTATIONS   = 35
HISTORICAL_V01_MUTATIONS_KILLED   = 34
HISTORICAL_V01_MUTATIONS_SURVIVED = 1        (EQ-LIVE-GUARD)
HISTORICAL_V01_SCORE              = 97.14%
HISTORICAL_V01_APPLIED_TO_V02     = 0
```

### B. Current v0.2 execution — actually applied and measured

```
CURRENT_V02_SCORED_MUTATIONS            = 30
CURRENT_V02_MUTATIONS_APPLIED           = 30
CURRENT_V02_MUTATIONS_KILLED            = 30
CURRENT_V02_MUTATIONS_SURVIVED          = 0
CURRENT_V02_MUTATION_APPLICATION_ERRORS = 0
CURRENT_V02_BATTERY_ERRORS              = 0
MUTATION_ID_DUPLICATE_COUNT             = 0
MUTATION_BODY_DUPLICATE_COUNT           = 0
```

### C. Ported mutation

```
PORTED_V01_MUTATIONS_APPLIED_TO_V02  = 1
PORTED_V01_MUTATIONS_KILLED_ON_V02   = 1
PORTED_V01_MUTATIONS_SURVIVED_ON_V02 = 0
```

The single ported mutation is the `EQ-LIVE-GUARD` operator, re-authored at the
corresponding site in `impl/gui_owner_v02.py:execute` and actually executed.
It is **included within** the 30 of domain B and is **not additive**.

### D. Combined reference definitions

```
COMBINED_REFERENCE_MUTATION_DEFINITIONS = 65
  = 35 historical definitions (not executed in this build)
  + 30 current definitions (all executed in this build)
```

`65` counts **definitions across two domains**. It must never be described as
65 executed, 65 killed, or 65 passed. Executed against v0.2: 30 applied, 30
killed, 0 survived.

## Determinism evidence provenance

```
INITIAL_DETERMINISM_ATTEMPT_USING_MISSING_USR_BIN_TIME = EXCLUDED_NONEXECUTED
ACTUAL_DETERMINISM_EVIDENCE = THREE_REAL_EXECUTIONS_EXIT_0_BYTE_IDENTICAL
```

A first determinism attempt invoked `/usr/bin/time`, which is absent in the
build container; those three commands never ran and produced empty output
files. That non-execution is **excluded** and is not cited as evidence. The
recorded determinism evidence comes from three real executions that exited 0
with byte-identical structured verdicts, plus two committed-state executions
re-measured from the git object store for this transport.

## Required next step

```
INDEPENDENT_QA_REQUIRED = YES
```

Independent QA must re-measure the acceptance contract in section 11 of
`codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_2_ARCHITECTURE_HANDOFF.md` from a
fresh detached checkout with independently authored fixtures. The Builder's
own harness is a red-team, not a substitute for independent QA.

Stop for Human CEO.
