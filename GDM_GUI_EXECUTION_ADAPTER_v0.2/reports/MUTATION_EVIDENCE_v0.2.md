# GDM GUI Execution Adapter v0.2 — Mutation Evidence

Reproduce with `python3 mutation/mutation_battery.py`. Each mutation is applied
to a copy of the impl tree; the QA harness is run against the mutant; the
mutant is KILLED iff the harness fails or errors. A timeout, crash, missing
output, suite abort, or invalid mutation application is a BATTERY_ERROR — never
a kill.

## Accounting domains (kept strictly separate)

Mutation evidence here is reported in three separate domains. A historical
v0.1 measurement is never presented as a v0.2 execution, and a definition
count is never presented as an execution count.

### A. Historical v0.1 baseline — NOT executed in this build

Measurements carried over from the SHA-verified Codex failure taxonomy. These
mutations were applied to the **v0.1** source (`gui_state_machine_v01.py` and
its siblings) by the v0.1 Builder and by independent QA. They were **not**
applied to v0.2 in this build.

```
HISTORICAL_V01_SCORED_MUTATIONS  = 35
HISTORICAL_V01_MUTATIONS_KILLED  = 34
HISTORICAL_V01_MUTATIONS_SURVIVED = 1        (EQ-LIVE-GUARD)
HISTORICAL_V01_SCORE             = 34/35 = 97.14%
HISTORICAL_V01_APPLIED_TO_V02    = 0
```

The v0.1 Builder declared `EQ-LIVE-GUARD` an equivalent mutant and excluded it
from its 34/34 claim. The independent probe proved it non-equivalent (with the
live-permission input forced true, the original refuses and the mutant reaches
`EXECUTED`), so it is scored, not excluded: the corrected historical
denominator is 35 with one survivor.

### B. Current v0.2 battery — actually applied and measured in this build

Every value below was produced by `python3 mutation/mutation_battery.py`
against the v0.2 source in this package. All 30 manifest entries target v0.2
modules (`gui_owner_v02.py` 22, `gui_core_v02.py` 7, `gui_api_v02.py` 1); zero
entries target a v0.1 module.

```
CURRENT_V02_SCORED_MUTATIONS          = 30
CURRENT_V02_MUTATIONS_APPLIED         = 30
CURRENT_V02_MUTATIONS_KILLED          = 30
CURRENT_V02_MUTATIONS_SURVIVED        = 0
CURRENT_V02_MUTATION_APPLICATION_ERRORS = 0
CURRENT_V02_BATTERY_ERRORS            = 0
MUTATION_ID_DUPLICATE_COUNT           = 0
MUTATION_BODY_DUPLICATE_COUNT         = 0
```

### C. Ported baseline mutations actually executed against v0.2

```
PORTED_V01_MUTATIONS_APPLIED_TO_V02  = 1
PORTED_V01_MUTATIONS_KILLED_ON_V02   = 1
PORTED_V01_MUTATIONS_SURVIVED_ON_V02 = 0
```

Exactly one historical mutation was ported: the `EQ-LIVE-GUARD` operator
(`if <live-permission guard>:` -> `if False:`). The verbatim v0.1 body cannot
apply to v0.2 because `gui_state_machine_v01.py` does not exist here, so the
same operator was re-authored at the semantically corresponding site in
`gui_owner_v02.py:execute` and **actually applied and executed**. It is killed
by the isolating regression `R-EQ-LIVE-GUARD-REBOUND-POLICY`.

This ported mutation is **included within** the 30 current v0.2 scored
mutations in domain B. It is not additive.

The remaining 34 historical mutation bodies were **not** ported: they target
v0.1 modules that are absent from v0.2. A v0.2 regression covering the same
conceptual defect is not counted as a port.

### D. Combined reference count (definitions only)

```
COMBINED_REFERENCE_MUTATION_COUNT = 65
  = 35 historical v0.1 baseline definitions (not executed in this build)
  + 30 current v0.2 scored definitions (all executed in this build)
```

`65` is a count of mutation **definitions across two domains**. It must never
be described as 65 executed, 65 killed, or 65 passed: only the 30 in domain B
were applied to v0.2 and measured. Executed-against-v0.2 totals are exactly:

```
MUTATIONS_APPLIED_TO_V02 = 30
MUTATIONS_KILLED_ON_V02  = 30
MUTATIONS_SURVIVED_ON_V02 = 0
```

## Defense-in-depth and isolation

Because the design is layered, several single-point mutations are masked from
the black-box harness by a sibling guard enforcing the same property. Per the
RC-08 lesson (a prose "equivalent" exception must never hide a reachable
defect), each such mutation is killed by a white-box **isolation killer**
(`MK-*` in the harness) that neutralises the sibling guards so the mutated
check is the sole line of defence, then asserts the typed refusal. Every
isolation killer also passes on clean code.

## Scored mutations (30)

| Mutation ID | Property | Killed by |
|---|---|---|
| M-STATE-EDGE-DRAFT-EXEC | DRAFTED cannot reach EXECUTED | MK-EDGE-DRAFT-EXEC |
| M-STATE-SEQ-CHECK | expected sequence enforced | MK-SEQ-CHECK |
| M-STATE-PRESTATE-CHECK | exact pre-state enforced | MK-PRESTATE-CHECK |
| M-STATE-EDGE-LEGAL | only sealed legal edges transition | MK-EDGE-LEGAL |
| M-HANDLE-IDENTITY | handle identity enforced | MK-HANDLE-IDENTITY |
| M-APPROVAL-SPENT-CHECK | in-memory spent refused | MK-APPROVAL-SPENT-CHECK |
| M-APPROVAL-DISK-REPLAY | durable spend blocks replay | MK-APPROVAL-DISK-REPLAY |
| M-APPROVAL-OWNER-KEY | approval owner key bound | MK-APPROVAL-OWNER-KEY |
| M-APPROVAL-SCOPE | approval scope fields bound | MK-APPROVAL-SCOPE |
| M-CEO-CRED-IDENTITY | CEO credential identity enforced | MK-CEO-CRED-IDENTITY |
| M-APPROVE-PROHIBITED | prohibited cannot be approved | MK-APPROVE-PROHIBITED |
| M-CAP-BINDING | adapter capability binding enforced | MK-CAP-BINDING |
| M-CAP-SPENT | adapter capability single-use | MK-CAP-SPENT |
| M-ADAPTER-RESULT-EXTWRITE | result external write must be 0 | MK-ADAPTER-RESULT-EXTWRITE |
| M-ADAPTER-RESULT-SIM | result must be simulated | MK-ADAPTER-RESULT-SIM |
| EQ-LIVE-GUARD | execute refuses when live permission true | R-EQ-LIVE-GUARD-REBOUND-POLICY |
| M-POLICY-ALLOWLIST-GATE | empty allowlist enforced at execute | MK-POLICY-ALLOWLIST-GATE |
| M-LIVE-PROHIBITED | prohibited verb never live-permitted | prohibited-never-live |
| M-EVID-CONTENT-ID | evidence ID content-derived | R-EVIDENCE-BAD-id-00/01 |
| M-EVID-MAC | evidence provenance MAC enforced | MK-EVID-MAC |
| M-EVID-PAIR-PHASE | evidence pair phase order enforced | MK-EVID-PAIR-PHASE |
| M-EVID-TIME-REVERSAL | evidence pair timestamp order enforced | MK-EVID-TIME-REVERSAL |
| M-EVID-PROMOTE | GUI evidence never promoted to authority | evidence-promotion-refused |
| M-CANON-CYCLE-DICT | cycle detected (dict branch) | MK-CANON-CYCLE-DICT |
| M-CANON-CYCLE-LIST | cycle detected (list branch) | MK-CANON-CYCLE-LIST |
| M-CANON-DEPTH | nesting depth bounded | MK-CANON-DEPTH |
| M-TYPE-IDENTITY | exact type identity, not isinstance | MK-TYPE-IDENTITY |
| M-ASCII-TOKEN | verb token must start with a letter | MK-ASCII-TOKEN |
| M-TIMESTAMP-STRICT | canonical timestamp length exact | MK-TIMESTAMP-STRICT |
| M-OUTCOME-OK-DEFAULT | a refusal is never a silent allow | MK-OUTCOME-OK-DEFAULT |
