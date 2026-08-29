# GDM GUI Execution Adapter v0.4

**Architecture decision:** `COMBINED_PINNED_OWNER_SERVICE_ANTI_ROLLBACK_TRANSACTION_IPC_REDESIGN`
**Target mode:** `SHADOW_REFERENCE_ONLY` · **Execution mode:** `SHADOW_MODE_ONLY`
**Status:** `REFERENCE_PROCESS_ONLY`
**Mission:** `CLOUD-CODE-GDM-GUI-EXECUTION-ADAPTER-V04-AUTHORITY-ZIP-RECOVERY-AND-BUILD-01`

A reference implementation of a GUI execution adapter whose authority lives in
a **supervisor-launched, digest-pinned owner service**, whose freshness is
anchored by an **external monotonic witness**, and whose approvals are a
**single atomic transaction with total recovery**. It simulates only. It
performs no real browser, computer, screen, keyboard, mouse, accessibility,
network, account, payment, deletion, or publication action. `EXECUTED` means
`SIMULATED_EVIDENCE_ONLY`.

## The v0.4 idea in one paragraph

v0.3 moved authority into a separate process, and independent QA proved that
was not enough on three counts. The **caller spawned that process**, so every
identity assertion it made had already been chosen by the attacker (FT-027–031).
The store **authenticated itself**, which proves integrity but never freshness,
so twelve copied pre-execution stores were restored and replayed (FT-013–024).
And an approval was **two independent durable appends**, so a kill between them
left a durable orphan (FT-025, FT-026). v0.4 answers each structurally: the
supervisor owns the launch and pins the whole image by digest; freshness comes
from a witness held outside the store and keyed by a secret the store does not
contain; and the approval is one ACID transaction whose commit point is the
witness advance, so recovery never has to ask the store whether it committed.

## Trust boundary

```
Owner supervisor (supervisor_v04)             ← launch authority, key custody
  measures the image · pins the interpreter · owns the store, witness root
  and endpoint · opens the witness epoch · mints the bootstrap + launch token
        |  fork/exec: bootstrap on fd 3, listening socket on fd 4, no PATH
        v
Owner authority service (owner_service_v04 + store/witness/shadow_adapters)
  lifecycle · legal edges · CEO principal · approval transaction · capability
  and spend · adapter registry · policy · evidence identity · recovery
        ^  authenticated, bounded, deadline-bearing AF_UNIX frames (SO_PEERCRED)
        |
Untrusted caller (caller_v04)   ← endpoint, session id, epoch, session key.
  opaque handles and immutable response documents. No fallback authority.
```

## Lifecycle

```
DISCOVERED → OBSERVED → DRAFTED → CEO_REVIEW_REQUIRED
          → APPROVED_FOR_SINGLE_ACTION → EXECUTED → VERIFIED
```

## Run

```
python3 tests/run_all_v04.py          # release gate: structural + 3 replays + mutation
python3 tests/structural_shadow_v04.py
python3 tests/qa_harness_v04.py
python3 mutation/mutation_battery_v04.py
python3 tools/gen_ledger_v04.py --verify   # read-only archive integrity
```

`run_all_v04.py` exits non-zero if any acceptance requirement is unmet.

## Results (Builder)

```
PASS=514 FAIL=0 ERROR=0  ·  STRUCTURAL_SHADOW_GUARANTEE=PASS
DETERMINISTIC_REPLAY=PASS (3 clean runs, identical case ledgers)
MUTATION: 36 scored, 36 qualified security kills, 0 contract-only,
          0 survived, 0 battery errors, 27/27 families covered
          + 2 mutants reported as MEASURED REDUNDANCY, counted as neither
Coverage: 42/42 taxonomy failures · 10/10 root causes · 8/8 handoff clusters
          345 fresh cases · 66 positive controls · 18 red-team probes
          8/8 kill points · 24 architecture-contract measurements
Every acceptance counter in the architecture contract is 0.
Shadow: REAL_GUI_ACTION_COUNT=0, ADAPTER_EXTERNAL_WRITE_COUNT=0,
        LIVE_GUI_CAPABILITY=NO, LIVE_ACTION_ALLOWLIST=EMPTY,
        GUI_EVIDENCE=NOT_GDM_AUTHORITY, PRODUCTION_AUTHORITY=NO
```

## Layout

- `impl/` — core, wire, witness, store, shadow adapters, owner service, supervisor, caller
- `specs/` — 10 architecture specifications
- `reports/` — matrix, QA results, red team, mutation evidence, structural guarantee,
  and `PRECOMMIT_AUDIT_RECORD_v0.4.md` (what the pre-commit adversarial audit found and changed)
- `tests/` — harness sections, architecture-contract counters, structural guarantee, release gate
- `mutation/` — 36 isolation-grade mutants + 2 measured redundancies, probes, battery
- `tools/` — failure-map, matrix, inventory, report and ledger generators
- `codex_inputs/` — SHA-verified authority inputs (taxonomy, handoff, ledgers)
- `failure_map_v04.json` — machine-readable failure → remediation map
- `GDM_GUI_ADAPTER_V04_SHA256SUMS.txt` — SHA-256 ledger (generated last)

## Boundaries

`REFERENCE_PROCESS_ONLY`. No live GUI enablement, no authority promotion, no
production authority, no external write, no P4 opening. v0.1, v0.2 and v0.3
remain immutable historical candidates and are not modified by this package.
The ten production decisions in `specs/SPEC_10_...` are
`PRODUCTION_BLOCKING_ONLY` and are deliberately not invented here.

**Stop for Human CEO.**
