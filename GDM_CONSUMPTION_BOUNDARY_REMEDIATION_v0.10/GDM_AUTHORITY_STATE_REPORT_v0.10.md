# GDM Authority State Report — v0.10

| Field | State | Changed by v0.10 |
|---|---|---|
| `LIVE_GDM_AUTHORITY_BINDING` | `BLOCKED` | no |
| `ROOT_AUTHORITY_PROVENANCE_GAP` | `YES` | no |
| `P4` | `FROZEN` | no |
| `KEY_CUSTODY_MODEL` | `NOT_RATIFIED` | no |
| `KEY_CUSTODY_DISPOSITION` | `FAIL_CLOSED` | no |
| `WITNESS_MODE` | `FIXTURE_LOCAL_ONLY` | no |
| `WITNESS_PRODUCTION_AUTHORITY` | `NO` | no |
| `TRANSPORT_TO_AUTHORITY_BYPASS` | `0` | measured |
| `AUTHORITY_EFFECT` (all reports) | `NONE` | measured |
| `ACCEPTANCE_REACHABLE` | `NO` | by construction |
| `CANONICAL_MEMORY_PROMOTION` | none | no |
| `PROVENANCE_CLOSURE` | none | no |

## What v0.10 changed

Only the evidence/transport trust core, inside a new namespace. v0.10
changes how authority is REPRESENTED (owner-signed capabilities rather than
caller-supplied objects). It does not grant, promote, or widen any authority.

## What v0.10 explicitly did not do

No push. No merge. No transport. No external write. No authority promotion.
No provenance closure. No production integration. No canonical memory
promotion. No P4 opening. No key-custody ratification.

## Acceptance

A structurally perfect artifact returns `structurally_verified=true` and
`acceptable=false` with the single finding `KEY_CUSTODY_NOT_RATIFIED`.
This is the intended and required result while the Human CEO withholds
custody ratification. No constructor argument, mutable global, caller
boolean, or Builder test result can remove it.

`INDEPENDENT_QA_REQUIRED` · `STOP_FOR_HUMAN_CEO`
