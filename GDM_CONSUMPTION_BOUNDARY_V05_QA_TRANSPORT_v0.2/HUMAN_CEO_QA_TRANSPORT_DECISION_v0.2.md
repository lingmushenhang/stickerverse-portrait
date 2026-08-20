# HUMAN_CEO_QA_TRANSPORT_DECISION_v0.2

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-V05-QA-TRANSPORT-02
DECISION_RECORD_VERSION: v0.2
TRANSPORT_DECISION_CREATED_AT: 2026-08-20T06:21:41Z
DECIDED_BY: HUMAN_CEO
RECORDED_BY: CLAUDE_CODE_BUILDER (Mac local session)

## 1. Authorization

QA_TRANSPORT_AUTHORIZED = YES
AUTHORIZED_CORRECTION_COMMIT = 9120eb9278ec6a7d2e59e49dfb3834f11ad9cdec
AUTHORIZED_CORRECTION_COMMIT_PARENT = f4daa63105303ef852e3fdceb5db0a38ad57319e
AUTHORIZED_CORRECTION_COMMIT_TIMESTAMP = 2026-08-20T06:09:49Z (2026-08-20T15:09:49+09:00)

PURPOSE: transport the CORRECTED v0.5 remediation package to Codex
Independent QA.

## 2. Revocation of the prior authorization

The prior QA transport authorization for commit
`f4daa63105303ef852e3fdceb5db0a38ad57319e` is **REVOKED** and MUST NOT be
used. That commit carried four pre-transport integrity defects (incomplete
SHA ledger, a wrong v0.4 baseline for `UNTRUSTED_P4_CRITERIA_ACCEPTED`,
false "verbatim port" wording, and a false measured-zero claim for two
undefined transport counters). Those defects are corrected in
`9120eb9278ec6a7d2e59e49dfb3834f11ad9cdec`, which is the ONLY commit this
decision authorizes for transport.

## 3. Limits

```
REMOTE_PUSH_LIMIT           = 1
EXTERNAL_WRITE_EXPECTED     = 1
TRANSPORT_REPOSITORY_ONLY   = YES
GDM_AUTHORITY_PROMOTION     = NO
PROVENANCE_CLOSURE          = NO
P4                          = FROZEN
MERGE                       = NO
PUBLIC_DEPLOY               = NO
```

## 4. Repository role

REMOTE_REPOSITORY: https://github.com/lingmushenhang/stickerverse-portrait
REPOSITORY_ROLE: TRANSPORT_REPOSITORY_ONLY

This repository is **not** GDM canonical authority. Presence of a branch,
a commit, a package SHA ledger, or a completed transport in this
repository is evidence to inspect, never authority to consume. It does not
promote authority, does not close the root authority provenance gap, and
does not open P4.

## 5. Live authority state — unchanged by this transport

```
LIVE_GDM_AUTHORITY_BINDING    = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4                            = FROZEN
```

## 6. Prohibited under this decision

SECOND_PUSH = NO, MERGE = NO, P4_OPEN = NO, AUTHORITY_PROMOTION = NO,
PROVENANCE_CLOSURE = NO, PRODUCTION_INTEGRATION = NO,
CANONICAL_MEMORY_PROMOTION = NO.

If the single authorized push attempt fails authentication, the attempt is
recorded as REMOTE_PUSH_ATTEMPT_COUNT = 1, REMOTE_PUSH_COUNT = 0,
EXTERNAL_WRITE_COUNT = 0, and the transport stops without retry.

FINAL_STATE_ON_SUCCESS: GDM_CONSUMPTION_BOUNDARY_V0_5_QA_TRANSPORT_COMPLETE
CODEX_INDEPENDENT_QA_READY
STOP_FOR_HUMAN_CEO
