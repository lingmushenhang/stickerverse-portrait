# GDM Authority State Report — v0.10.1

| Field | State | Changed by v0.10.1 |
|---|---|---|
| `LIVE_GDM_AUTHORITY_BINDING` | `BLOCKED` | no |
| `ROOT_AUTHORITY_PROVENANCE_GAP` | `YES` | no |
| `P4` | `FROZEN` | no |
| `KEY_CUSTODY_MODEL` | `NOT_RATIFIED` | no |
| `KEY_CUSTODY_DISPOSITION` | `FAIL_CLOSED` | no |
| `WITNESS_MODE` | `FIXTURE_LOCAL_ONLY` | no |
| `WITNESS_PRODUCTION_AUTHORITY` | `NO` | no |
| `ACCEPTANCE_REACHABLE` | `NO` | **now true as stated** |
| `UNRATIFIED_ACCEPTANCE_BYPASS` | `0` | corrected from a reproduced bypass |
| `MODULE_REBINDING_ACCEPTANCE_BYPASS` | `0` | corrected |
| `CALLER_CONTEXT_ACCEPTANCE_BYPASS` | `0` | corrected |
| `TRANSPORT_TO_AUTHORITY_BYPASS` | `0` | measured |
| `AUTHORITY_EFFECT` (all reports) | `NONE` | measured |

## The one claim that changed

v0.10 asserted `ACCEPTANCE_REACHABLE = NO`. That was **false**: module-name
rebinding reached `acceptable=true` with `findings=[]`. v0.10.1 makes the
assertion true and proves it against the whole bypass family rather than
asserting it. The claim is issued here only because it was directly measured.

## What v0.10.1 did not do

No push, merge, transport, external write, authority promotion, provenance
closure, production integration, canonical memory promotion, P4 opening, or
key-custody ratification. v0.1 through v0.10 are byte-identical.

`INDEPENDENT_QA_REQUIRED` · `STOP_FOR_HUMAN_CEO`
