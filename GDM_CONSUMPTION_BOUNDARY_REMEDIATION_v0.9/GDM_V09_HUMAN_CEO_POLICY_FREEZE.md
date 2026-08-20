# GDM_V09_HUMAN_CEO_POLICY_FREEZE

RECORDED_AT: 2026-08-20T14:27:55Z
MISSION: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-V09-POLICY-FREEZE-LOCAL-COMMIT-01
RECORDED_BY: HUMAN_CEO
SCOPE: recorded inside the v0.9 package only. No earlier package is touched.
IMPLEMENTATION: `impl/policy_v09.py` (`POLICY_FREEZE`), enforced by
`impl/evidence_core_v09.py` and `impl/lifecycle_v09.py`.

This record closes five of the six open decisions from Codex v0.9 handoff
section 11. **One is deliberately left unratified and fail-closed**, and that
is the operative state of this package.

---

## 1. The decisions as recorded

| # | Handoff decision | CEO ruling | Effect in code |
|---|---|---|---|
| 2 | External monotonic witness / WORM provider | `WITNESS_PROVIDER = FIXTURE_LOCAL_ONLY`, `PRODUCTION_AUTHORITY = NO` | the local `OwnerWitnessRegistry` is the recorded provider; production authority explicitly withheld |
| 3 | Signing / key-custody model | `KEY_CUSTODY_MODEL = NOT_RATIFIED`, `FAIL_CLOSED` | **`KEY_CUSTODY_NOT_RATIFIED` on every report; `acceptable` is unreachable** |
| 4 | Trusted clock and skew | `CLOCK_POLICY = EXPLICIT_REQUIRED`, `MAX_FUTURE_SKEW_SECONDS = 300` | no process-time fallback anywhere; a caller-chosen skew other than 300 is `POLICY_FREEZE_VIOLATION` |
| 5 | Decision validity interval | `VALIDITY_INTERVAL = SINGLE_USE` (**replaces** the proposed half-open interval) | one decision authorises exactly one attempt and is then spent |
| 6 | Canonical remote ref | `REQUIRED = YES`, `FORMAT = refs/heads/<branch>` | frozen builder; aliases and malformed branches yield no ref |
| 7 | v0.9 namespace / v0.8 history policy | namespace named by mission; v0.8 historical only | unchanged from the build |

## 2. What SINGLE_USE means, precisely

The CEO replaced a time-window question with a consumption rule, so v0.9
implements consumption, not an interval:

- `ATTEMPT_LIMIT` must itself be exactly 1 — otherwise
  `SINGLE_USE_ATTEMPT_LIMIT_INVALID`.
- The second and every later `PUSH_ATTEMPT` under one decision is
  `DECISION_ALREADY_CONSUMED`, **regardless of retry policy or prior
  outcome**. `RETRY_ENTITLED` can no longer revive a spent decision.
- Each downstream phase is likewise bounded to one per decision: one
  preparation, one terminal outcome, one branch, one observation, one QA
  consumption.
- A retry therefore ALWAYS requires a new decision recorded before it.

This is strictly stronger than the retry rule it supersedes. Regression
`V09X-SINGLE` proves both halves: the same decision is refused under both
`NO_RETRY_STOP_ON_FAILURE` and `RETRY_ENTITLED`, and a new decision does
authorise the retry.

`VALID_FROM`/`VALID_UNTIL` remain in the schema as a retained sanity
envelope so an event cannot claim a time outside the decision it is bound
to. They are no longer the operative validity rule.

## 3. The consequence the CEO chose: acceptance stays blocked

Because decision 3 is recorded `NOT_RATIFIED` with disposition
`FAIL_CLOSED`, a structurally perfect artifact now reports:

```
status                 = VERIFIED
authenticated          = true
structurally_verified  = true
acceptable             = false
findings               = ["KEY_CUSTODY_NOT_RATIFIED"]
```

This is not a defect and not an incomplete build. It is the recorded policy
working: five decisions are adopted, the sixth is withheld, and the package
refuses to convert a sound mechanism into acceptable evidence while the
custody question is open.

The Builder suites assert exactly this via `accepted_modulo_custody()`,
which requires structural verification AND that `KEY_CUSTODY_NOT_RATIFIED`
is the **only** outstanding finding. That is a stricter assertion than the
pre-freeze `acceptable is True`, because no other finding may hide behind
it.

## 4. What remains open for a future CEO decision

Ratifying a key-custody model is the single remaining gate for v0.9
Independent QA acceptance. Until then:

- `WITNESS_PROVIDER = FIXTURE_LOCAL_ONLY` carries no production authority,
  so a production deployment still needs the canonical WORM/monotonic
  provider named.
- The non-signing verifier interface is frozen and custody-agnostic, so a
  ratified custody model can be substituted without changing the verifier
  contract or any test.

LIVE_GDM_AUTHORITY_BINDING = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4 = FROZEN
