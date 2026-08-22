# GDM v0.11 — Authority State Report

## Standing state (unchanged by this package)

```text
LIVE_GDM_AUTHORITY_BINDING     BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP  YES
P4                             FROZEN
KEY_CUSTODY_MODEL              NOT_RATIFIED
```

v0.11 contains no code path that changes any of these four values. The custody
verdict in particular is a module constant inside the trust-root process, not
a value read from a file, so nothing with filesystem access can move it —
only a Human CEO decision can, and none was made.

## v0.11 state

```text
PRODUCTION_AUTHORITY           NO
LOCAL_PROCESS_ROLE             REFERENCE_PROCESS_ONLY
TRUST_ROOT_LOCATION            SEPARATE_OS_PROCESS
CALLER_SIGNING_CAPABILITY      NONE
CALLER_ACCEPTANCE_CAPABILITY   NONE
ACCEPTANCE_REACHABLE           NO (application attacker model)
TRUST_ROOT_ACCEPTED_COUNT      0
TRUST_ROOT_SECRET_ON_DISK      0
EXTERNAL_WRITE_BY_V0_11        0
GIT_PUSH_BY_V0_11              0
GIT_MERGE_BY_V0_11             0
GIT_COMMIT_BY_V0_11            0
NETWORK_ACCESS_BY_V0_11        0
PRIOR_PACKAGE_MUTATION         0
SELF_APPROVAL                  0
```

## Who decides what

| Capability | Holder in v0.11 | Holder in production |
|---|---|---|
| Sign a decision | trust-root process (Ed25519 seed in memory) | owner KMS/HSM — CEO decision A1 |
| Adjudicate acceptance | trust-root process; always REFUSED | owner decision service — CEO decision A1 |
| Ratify key custody | nobody; constant `NOT_RATIFIED` | Human CEO only |
| Derive the canonical ref | trust-root process | trust root — CEO decision A1 |
| Advance the epoch | trust-root process (reference counter) | CEO decision A4 |
| Commit a witness head | trust-root process (durable, signed) | CEO decision A2 |
| Verify any of the above | caller (public key only) | caller |
| Issue, forge, or re-spend a decision | nobody in the caller process | nobody in the application |

## Acceptance measurement

`ACCEPTANCE_REACHABLE = NO` is a claim about the trust root, because that is
the only place it can be true. It is measured after every in-process attack by
spawning `trust_root/trust_root_readout_v011.py` as a fresh process and
reading the trust root's own durable acceptance ledger.

In every authority case the result is the same:

```text
TRUST_ROOT_ACCEPTED_COUNT = 0
KEY_CUSTODY_MODEL         = NOT_RATIFIED
SECRET_FILES_ON_DISK      = []
```

A caller-side attacker can make caller-side code claim acceptance. The claim
does not appear in that ledger, and the suite proves it.

## Residual authority gaps

`ROOT_AUTHORITY_PROVENANCE_GAP = YES` remains open. The reference trust root
holds a key it generated for itself; it does not hold owner-provenanced
authority, and no artifact in this package establishes provenance for a root
key. Closing that gap is CEO decision A1, not a build task.

## Stop boundary

```text
TARGET_V10_1_MUTATION = 0
FAILED_V10_MUTATION = 0
QA_PUSH = 0
EXTERNAL_WRITE_BY_QA = 0
MERGE_BY_QA = 0
TRANSPORT_EVIDENCE != GDM_AUTHORITY
```

FINAL_STATE:

```text
GDM_CONSUMPTION_BOUNDARY_V0_11_EXTERNALIZED_TRUST_ROOT_REFERENCE_COMPLETE
INDEPENDENT_QA_REQUIRED
```
