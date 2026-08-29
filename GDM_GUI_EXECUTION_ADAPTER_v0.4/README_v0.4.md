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

### Measured residual: `SO_PEERCRED` proves peer UID, and nothing more

`SO_PEERCRED` validates the **peer UID** of the connecting process. That is all
it validates, and this package does not claim otherwise.

In the current Shadow Reference environment the caller and the owner service
run under the **same OS UID**, measured rather than assumed:

```
SO_PEERCRED_VALIDATION_IMPLEMENTED  YES              measured
CALLER_AND_OWNER_SHARE_OS_UID       YES              measured
SAME_UID_AUTHORITY_OVERCLAIM        0                measured
SO_PEERCRED_PROVES                  PEER_UID_ONLY    declared
```

All four come from `CONTRACT-SAME-UID-RESIDUAL`. The first three are
measurements — a source scan, a live `peer_identity()` read compared against
`os.getuid()`, and a document scan. The fourth is a **declaration**, listed in
`DECLARED_COUNTERS`: no code can measure what a kernel mechanism *cannot*
prove, and this package reports declarations as declarations.

Therefore **same-UID peer credentials alone do not provide production-grade
caller/owner separation.** A same-UID caller can reach the owner's files
directly, so the peer check is a hygiene and mis-wiring control here, not an
authority boundary.

Nor does the rest of the architecture supply that boundary. Against an actor
who already holds this UID — and therefore filesystem access to the
supervisor's keys, store and witness root — supervisor key custody, image and
interpreter pinning, endpoint binding and the external witness are none of them
authority boundaries either. Exactly **one** instance of that is measured —
the snapshot residual below, via `CONTRACT-FULL-SNAPSHOT-RESIDUAL`. No case
probes key custody, image pinning or endpoint binding separately against a
same-UID actor, so the wider statement follows from the same filesystem access
rather than from a second measurement.

What the rest of the architecture *does* close is the v0.3 failure cluster in
which the **caller** chose the owner's identity: the caller cannot select the
service path, the interpreter, `PATH`, the module directory, the endpoint, the
keys or the store, and cannot roll the store back past the witness. That is a
real, measured improvement, and it is not caller/owner separation.

Production Authority requires the **separately ratified production isolation
boundary** defined by the architecture handoff: the owner service under its
own OS account, with the witness as an external service. That ratification has
not happened:

```
SEPARATE_OS_ACCOUNT_REQUIRED_FOR_PRODUCTION_AUTHORITY  YES   declared
PRODUCTION_SEPARATE_ACCOUNT_RATIFIED                   NO    declared
```

Both are declarations for the same reason: an architecture requirement and a
Human CEO ratification status are not things code can observe.

The same root cause produces one further measured residual: a consistent
snapshot of the store **and** the witness root, restored together by an actor
with filesystem access to the supervisor roots, is accepted
(`FULL_SYSTEM_SNAPSHOT_RESTORE_REFUSED = NO`). It is closed by the same
production control, and by handoff §9D's external witness *service* even
against an owner-privileged actor.

Until that boundary is ratified:

```
TARGET_MODE                                 SHADOW_REFERENCE_ONLY
CALLER_SPAWNED_PROCESS_IS_FINAL_AUTHORITY   NO
LIVE_GUI_CAPABILITY                         NO
PRODUCTION_AUTHORITY                        NO
```

None of these is asserted by this document, and they do not share one source.
`TARGET_MODE` is read back from a live owner `STATUS`. `LIVE_GUI_CAPABILITY`
and `PRODUCTION_AUTHORITY` are read from the owner's policy by the structural
guarantee. `CALLER_SPAWNED_PROCESS_IS_FINAL_AUTHORITY` is neither: it is
derived by scanning `caller_v04.py` for any launch primitive, and reads `NO`
because the caller contains none.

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
          8/8 kill points · 20 architecture-contract cases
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
