# Spec 10 — Shadow boundary and non-authorization

**Status:** `REFERENCE_PROCESS_ONLY` / `SHADOW_REFERENCE_ONLY`.

## What this package is

A reference implementation of the v0.4 architecture decision
`COMBINED_PINNED_OWNER_SERVICE_ANTI_ROLLBACK_TRANSACTION_IPC_REDESIGN`. It
demonstrates pinned launch identity, an external anti-rollback witness, an
atomic approval transaction with total recovery, caller fallback deletion, and
a total bounded IPC contract.

## What this package is not

It carries **no** GDM authority and **no** production authority, and it enables
**no** live GUI. `EXECUTED` means `SIMULATED_EVIDENCE_ONLY`.

```
REAL_DRIVER_IMPORT_COUNT        0
DYNAMIC_DRIVER_LOAD_PATH_COUNT  0
LIVE_EXECUTION_PATH_COUNT       0
NETWORK_EXECUTION_PATH_COUNT    0
SUBPROCESS_EXECUTION_PATH_COUNT 0   (service and caller graphs)
AUTHORITY_TRANSPORT_PROCESS_SPAWN 1 (the supervisor's single pinned launch)
REAL_GUI_ACTION_COUNT           0
ADAPTER_EXTERNAL_WRITE_COUNT    0
LIVE_GUI_CAPABILITY             NO
LIVE_ACTION_ALLOWLIST           EMPTY
GUI_EVIDENCE                    NOT_GDM_AUTHORITY
PRODUCTION_AUTHORITY            NO
P4_OPEN                         NO
```

## Production decisions this package deliberately does not make

Handoff §9D lists the production boundary. This build implements the
`SHADOW_REFERENCE_ONLY` target §9B explicitly sanctions, and does **not**
invent a provider for any of the following. Each remains a Human CEO decision:

1. OS service supervisor (systemd/launchd or equivalent)
2. Separate OS user and group for the service
3. Signed or otherwise attested service executable and dependency closure
4. Pinned production endpoint and its access control
5. Production peer-credential policy (the separate account that makes
   `SO_PEERCRED` an authority boundary rather than a UID check)
6. KMS or HSM for the CEO/owner approval root and service signing keys
7. Independent policy root and its distribution
8. Measured or attested launch (secure boot / measurement where available)
9. Production external witness service and its availability model
10. Production transactional database and outbox

`IMPLEMENTATION_BLOCKING_DECISIONS_OUTSTANDING = 0` — none of these blocks the
shadow reference build, because §9B sanctions it. They are
`PRODUCTION_BLOCKING_ONLY`.

## Non-authorizations, preserved

v0.1, v0.2 and v0.3 remain immutable historical candidates and are not modified
by this package. No live enablement, no authority promotion, no production
integration, no merge, no P4 opening, no external write, no real GUI action.
Live enablement or authority promotion would require new code under a new Human
CEO decision.

**Stop for Human CEO.**
