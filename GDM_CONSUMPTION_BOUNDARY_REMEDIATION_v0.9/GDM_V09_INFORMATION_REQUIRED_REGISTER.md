# GDM_V09_INFORMATION_REQUIRED_REGISTER

PREPARED_AT: 2026-08-20T13:22:10Z
STATUS: **SUPERSEDED IN PART BY GDM_V09_HUMAN_CEO_POLICY_FREEZE.md**
Five of the six decisions below are now RECORDED. One — key custody —
remains NOT_RATIFIED / FAIL_CLOSED by explicit CEO ruling and is the sole
remaining blocker for Independent QA acceptance.
SOURCE: Codex v0.9 handoff section 11 (sha 99f1df48...)

The handoff lists SEVEN decisions that the Human CEO or delegated
architecture owner must record. The mission that authorized this build
recorded decision 1. **Six remain unrecorded.** Handoff 11 states that until
they are recorded, missing policy is `INFORMATION_REQUIRED` and
verification is fail-closed, and that "readable files, valid signatures,
current process time, a caller argument, package recency, Builder PASS, or
transport completion may not substitute for an owner decision."

This package therefore does NOT invent them. Each is a mandatory injected
parameter with no default, and `acceptable=true` is unreachable until the
policy is ratified.

## Register

| # | Decision (handoff 11) | Status | How v0.9 handles it | Finding when absent |
|---|---|---|---|---|
| 1 | Authorize the targeted v0.9 trust-core redesign | **RECORDED** — this mission | implemented | — |
| 2 | Canonical external monotonic witness / WORM provider, availability, retention, recovery, rollback, fork adjudication | **UNRECORDED** | `witness_provider` injected; `OwnerWitnessRegistry` is an in-process STAND-IN, not the canonical service | `EXPECTED_HEAD_UNAVAILABLE` |
| 3 | Signing / key-custody model and the non-signing verification capability | **UNRECORDED** | verifier interface frozen (`verify` only, no `sign`); the fixture key is explicitly not custody | `INFORMATION_REQUIRED:VERIFICATION_MATERIAL` |
| 4 | Trusted clock provider and the exact numeric `MAX_FUTURE_SKEW_SECONDS` | **UNRECORDED** | both injected; the fixture reads process time, which handoff 6.6 forbids as an owner source; 60 is a placeholder | `CLOCK_POLICY_UNAVAILABLE:TRUSTED_NOW`, `CLOCK_POLICY_UNAVAILABLE:MAX_FUTURE_SKEW_SECONDS` |
| 5 | Ratify or replace the half-open decision-validity interval | **UNRECORDED** | `VALID_FROM <= AT < VALID_UNTIL` implemented as PROPOSED | covered by `POLICY_NOT_RATIFIED` |
| 6 | Canonical remote/ref representation for every lifecycle phase | **UNRECORDED** | `canonical_ref_builder` injected; `refs/heads/<branch>` is a proposal | `INFORMATION_REQUIRED:CANONICAL_REF_FORM` |
| 7 | v0.9 namespace and non-authoritative v0.8 historical-reference policy | **PARTIAL** — namespace named by the mission; the v0.8 reference policy is implemented as "never migrated, historical only" per handoff 5/8.4 | new namespace, legacy modules headed as superseded | — |

## What this means for QA

Running any Builder suite under the fixture context produces:

```
status                 = VERIFIED
authenticated          = true
structurally_verified  = true
acceptable             = false
findings               = ["POLICY_NOT_RATIFIED"]
```

The mechanism is complete and mutation-tested; the policy is not decided.
Independent QA acceptance requires the CEO to record decisions 2-6 and to
supply a ratified `OwnerVerificationContext`. Regression `V09X-POL` asserts
that an unratified policy can never yield acceptable evidence, and
`V09AC-P01` shows the same artifact accepted once a context is ratified — so
the gate is demonstrably the only thing standing between the two.

## Label crosswalk (handoff 10)

Codex requires the label `AUDIT_POST_ALLOW_MUTATION_BYPASS` and forbids
silently substituting the v0.8 Builder label
`AUDIT_POST_DECISION_MUTATION_BYPASS`. Both denote the same measured
property: **the owner-committed audit record is unchanged by any caller
mutation after the result is returned** (clear, item delete, event-dict
mutation, append, reorder, stale reference, copy, deepcopy, pickle). v0.9
freezes the requested label `AUDIT_POST_ALLOW_MUTATION_BYPASS` and publishes
this crosswalk; case `V08AC-10` exercises the definition and is re-run in
the v0.9 runner.
