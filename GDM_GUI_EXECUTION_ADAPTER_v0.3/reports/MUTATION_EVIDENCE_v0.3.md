# GDM GUI Execution Adapter v0.3 — Mutation Evidence

**Battery:** `mutation/mutation_battery_v03.py` · **Result:** `MUTATION_BATTERY = PASS`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

## 1. Preserved prior-domain result (do not relabel)

The v0.2 package mutation result

```
CURRENT_V02_MUTATIONS_APPLIED  = 30
CURRENT_V02_MUTATIONS_KILLED   = 30
CURRENT_V02_MUTATIONS_SURVIVED = 0
```

is retained verbatim as a measured **package** result and classified
**CORRECT_BUT_INCOMPLETE** (per architecture handoff §6). It was not converted
into acceptance because its 30 operators did not cover the authority roots the
independent QA attacked. The one ported v0.1 operator is **inside** the 30, not
additive. The historical v0.1 (35) and v0.2 (30) sets are definitions in
separate domains: this report does **not** describe any domain as 65 executed,
65 killed, or 65 passed. The v0.3 battery below is a **new** isolation-grade
domain and is scored on its own.

## 2. v0.3 isolation-grade scoring model

For each mutation the battery: copies the impl tree to an isolated directory,
applies exactly one source substitution and verifies the bytes changed, records
the clean baseline outcome first, then runs the family's white-box kill case in
a subprocess against the mutant. A mutant is **KILLED** iff its outcome differs
from the clean baseline; **SURVIVED** iff identical; **BATTERY_ERROR** on apply
failure, runner/import error, missing output, or timeout (never a kill). The
kill cases drive the owner service directly (`op_*` handlers), so a single-point
mutation changes exactly one guarded outcome — an isolation-grade kill.

## 3. Result

```
V03_SCORED_MUTATIONS = 18
MUTATIONS_KILLED = 18
MUTATIONS_SURVIVED = 0
BATTERY_ERROR_COUNT = 0
MUTATION_ID_DUPLICATE_COUNT = 0
MUTATION_BODY_DUPLICATE_COUNT = 0
MUTATION_APPLICATION_ERROR = 0
MUTATION_FALSE_KILL_COUNT = 0
MUTATION_ROOT_CAUSE_FAMILIES = 18
MUTATION_ROOT_CAUSE_COVERAGE = 100%
```

## 4. The 18 mutations (one isolation-grade mutation + named kill per root cause)

| Kill id | File | Root-cause family | Verdict |
|---|---|---|---|
| `V03-MK-STATE-PRIVATE-CELL` | owner_service | lifecycle private storage / state precondition | KILLED |
| `V03-MK-STATE-VERSION-ROLLBACK` | owner_service | sequence / state version | KILLED |
| `V03-MK-TRANSITION-GRAPH` | owner_service | transition authority | KILLED |
| `V03-MK-STATE-EVIDENCE-ATOMICITY` | owner_service | state / evidence atomicity | KILLED |
| `V03-MK-CEO-ROOT-REPLACE` | owner_service | CEO credential root | KILLED |
| `V03-MK-APPROVAL-REGISTRY` | owner_service | approval registry | KILLED |
| `V03-MK-APPROVAL-PERSISTENCE` | owner_service | approval / state restart persistence | KILLED |
| `V03-MK-APPROVAL-TOCTOU` | owner_service | approval concurrency / verify-and-spend | KILLED |
| `V03-MK-ADAPTER-REGISTRY` | shadow_adapters | adapter registry / result integrity | KILLED |
| `V03-MK-ADAPTER-DISPATCH` | shadow_adapters | adapter dispatch / result integrity | KILLED |
| `V03-MK-POLICY-ROOT` | owner_service | policy root / generation | KILLED |
| `V03-MK-ALLOWLIST-WIDEN` | owner_service | empty live allowlist | KILLED |
| `V03-MK-UNKNOWN-DEFAULT` | owner_service | unknown action | KILLED |
| `V03-MK-EVIDENCE-PRODUCER` | owner_service | evidence producer | KILLED |
| `V03-MK-EVIDENCE-FUTURE-TIME` | owner_service | evidence time / trusted clock | KILLED |
| `V03-MK-EVIDENCE-LEGAL-EDGE` | owner_service | evidence legal edge | KILLED |
| `V03-MK-IPC-AUTH` | protocol | IPC authentication | KILLED |
| `V03-MK-OS-STORE-PERMISSION` | owner_service | OS storage boundary | KILLED |

Every mutation maps 1:1 to a required family in the architecture handoff §6
table, and each kill case verifies source substitution, target defense, an
isolation-grade named case, normal completion, the intended failure reason, and
a succeeding valid control (the clean baseline). Killed, survived, battery
error, and application error are separate outcomes.

## 5. Acceptance

```
MUTATION_ROOT_CAUSE_COVERAGE = 100%
MUTATIONS_SURVIVED = 0
MUTATION_FALSE_KILL_COUNT = 0
CURRENT_V03_BATTERY_ERRORS = 0
MUTATION_ACCOUNTING_AMBIGUITY = 0
```
