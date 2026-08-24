# Human CEO QA Transport Decision v0.1 — GDM GUI Execution Adapter v0.1 (Shadow)

MISSION_ID: CLOUD-CODE-GDM-GUI-EXECUTION-ADAPTER-V01-SHADOW-QA-TRANSPORT-01
AUTHORITY: HUMAN_CEO_AUTHORIZED
DECISION_CREATED_AT: 2026-08-24T13:26:02Z

## Decision

Exactly ONE push of the local branch `gdm/gui-execution-adapter-v01-shadow`
to the transport repository, so that Codex Independent QA can review the
GUI Execution Adapter v0.1 SHADOW candidate. Recorded BEFORE the attempt.

```text
PACKAGE_COMMIT            4d8032cebbcdac038cccff1c048fae167a9c2143
PACKAGE_PARENT            94b07a2a8a65a22378b71a1841a356b79fb68d7c
TARGET_PACKAGE            GDM_GUI_EXECUTION_ADAPTER_v0.1
REMOTE_REPOSITORY         https://github.com/lingmushenhang/stickerverse-portrait
REMOTE_BRANCH             gdm/gui-execution-adapter-v01-shadow
ACTION_SCOPE              PUSH_BRANCH_FOR_INDEPENDENT_QA
REMOTE_PUSH_LIMIT         1
RETRY_POLICY              NO_RETRY_STOP_ON_FAILURE
VALIDITY_INTERVAL         SINGLE_USE
```

Under SINGLE_USE the decision is spent after one attempt, success or failure.
A retry would require a new Human CEO decision.

## What this candidate is, and is not

```text
OPERATING_MODE            SHADOW_MODE_ONLY
LIVE_GUI_CAPABILITY       NO
REAL_GUI_ACTION_COUNT     0   (measured census, every run)
LIVE_ACTION_ALLOWLIST     EMPTY (sealed, policy-digest covered)
DIRECT_SEND               NO
AUTO_EXECUTION            NO
PRODUCTION_AUTHORITY      NO
MERGE_AUTHORIZED          NO
TRANSPORT_EVIDENCE        NOT_GDM_AUTHORITY
GUI_EVIDENCE              NOT_GDM_AUTHORITY
```

The adapter simulates GUI interaction and records evidence. It contains no
path to a real browser, desktop, or input device
(REAL_DRIVER_IMPORT_COUNT 0, LIVE_EXECUTION_PATH_COUNT 0), and its
live-action allowlist is sealed empty under an
EXPLICIT_ALLOWLIST_REQUIRED / DENYLIST_ONLY_LIVE_EXECUTION=PROHIBITED
policy. Its 39/39 suite result and 34/34 mutation score are Builder
evidence, not Independent QA and not authority.

## Prohibitions

FORCE_PUSH=0 SECOND_PUSH=0 TAG=0 PR_CREATE=0 MERGE=0
REAL_BROWSER_ACTION=0 REAL_COMPUTER_ACTION=0 EXTERNAL_ACTION_BY_ADAPTER=0
AUTHORITY_PROMOTION=0 PROVENANCE_CLOSURE=0 P4_OPEN=0
LIVE_GUI_ENABLEMENT=0 SELF_APPROVAL=0
