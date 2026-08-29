# GDM GUI Execution Adapter v0.4 — QA Handoff

**Package:** `GDM_GUI_EXECUTION_ADAPTER_v0.4`
**Architecture decision:** `COMBINED_PINNED_OWNER_SERVICE_ANTI_ROLLBACK_TRANSACTION_IPC_REDESIGN`
**Target mode:** `SHADOW_REFERENCE_ONLY` · **Execution mode:** `SHADOW_MODE_ONLY`
**Status:** `REFERENCE_PROCESS_ONLY`
**Mission:** `CLOUD-CODE-GDM-GUI-EXECUTION-ADAPTER-V04-AUTHORITY-ZIP-RECOVERY-AND-BUILD-01`

This package is handed to **independent QA**. The Builder's own results are
included but are not a substitute for independent verification. Nothing here
authorizes live GUI, production action, external action, P4 opening, GDM
authority, or authority promotion.

## 1. What changed from v0.3, and why

v0.3 failed independent QA with 42 non-pass cases, 28 of them semantic
bypasses. The taxonomy attributes them to ten detailed root causes, which the
architecture handoff groups into eight clusters. Three of those causes are
architectural rather than incidental, and v0.4 exists to answer them:

1. **The caller spawned the owner** (`RCA-01`, `FT-027`..`FT-031`). A child
   process whose executable, interpreter, environment, endpoint and store the
   caller chose is not a trust boundary. v0.4 moves launch to a **supervisor**
   that measures the whole service image by digest, pins the interpreter by
   realpath and digest, owns the store, witness root and endpoint, and hands
   the service a bootstrap authenticated by a key the bootstrap does not carry.
2. **The store authenticated itself** (`RCA-08`, `FT-013`..`FT-024`). An HMAC
   chain proves integrity, never freshness; twelve copied pre-execution stores
   were restored and replayed. v0.4 anchors freshness in an **external
   monotonic witness** held outside the store and keyed by a secret the store
   does not contain.
3. **An approval was two durable appends** (`RCA-02`/`RCA-03`, `FT-025`,
   `FT-026`). v0.4 makes it **one ACID transaction** whose commit point is the
   witness advance, with a durable attempt marker written before anything is
   minted, so every crash has a defined disposition and no orphan can exist.

Plus the caller-side deletions of handoff §6, the evidence schema completion
(`FT-035`, `FT-040`..`FT-042`), the IPC totality fixes (`FT-036`..`FT-039`),
and the strict-calendar timestamp fix (`FT-001`).

## 2. How to run

```
cd GDM_GUI_EXECUTION_ADAPTER_v0.4
python3 tests/run_all_v04.py               # release gate (structural + 3 replays + mutation)
python3 tests/structural_shadow_v04.py     # static + reachability Shadow guarantee
python3 tests/qa_harness_v04.py            # the full case ledger
python3 tests/qa_harness_v04.py --json     # machine-readable, per case
python3 mutation/mutation_battery_v04.py   # mutation battery
python3 tools/gen_ledger_v04.py --verify   # read-only archive integrity
```

`run_all_v04.py` runs each suite from a clean state, asserts the three harness
replays produce **identical case ledgers** (not merely identical counts), and
exits non-zero if any acceptance requirement is unmet.

Requires only the Python 3 standard library. No network access is used or
needed.

## 3. Builder result summary

See `reports/QA_TEST_RESULTS_v0.4.md` for the generated numbers, which are
produced from a recorded release-gate run rather than transcribed.

Headline: 514 cases across 9 sections, `FAIL=0 ERROR=0`, three identical clean
replays, structural guarantee PASS, 36 scored mutations all qualified security
kills with 0 survivors and 0 battery errors, and every acceptance counter in
the architecture contract at 0.

## 4. Independent QA checklist (from architecture handoff §7 and §10)

QA should independently:

- Extract a clean read-only package copy and a clean supervisor/store/witness
  copy; confirm no leftover files, cached bytecode, prior store, prior witness
  root, or execution order affects the result.
- Execute every historical failure `FT-001`..`FT-042` individually and confirm
  a passing fail-closed regression for each; exercise `RCA-01`..`RCA-10`
  independently of their member cases.
- Replay every valid-state control and every legal lifecycle edge, and confirm
  `VALID_STATE_MISSED = 0` — a defence that refuses everything is not a
  defence.
- Attack the launch: substitute the service path, the interpreter, `PATH`, the
  module directory and the endpoint; fabricate a bootstrap; connect from
  another UID.
- Attack the store: copy, restore, truncate, replace, and swap the keys; force
  witness divergence and confirm `RECONCILIATION_REQUIRED` with quarantine;
  corrupt the database and confirm `QUARANTINE`.
- Drive **all eight** approval kill points, restart under the supervisor, and
  confirm one deterministic disposition each with no orphan, no duplicate and
  no ambiguous approval; then confirm response-loss retry and concurrent
  re-approval are idempotent.
- Attack the wire: malformed framing, duplicate members, forged MAC, replayed
  request id, stale sequence, stale epoch, truncated frame on an open
  transport, and a silent peer. After each, a subsequent valid request must
  complete.
- Verify no caller-owned object, constructor, module alias, registry, factory,
  policy source, or evidence document can become authoritative, and that the
  caller has no fallback answer when the owner is unreachable.
- Re-run the mutation battery; confirm source substitution, target defence,
  named case, intended authority divergence, and a succeeding valid control per
  mutant; confirm `KILLED` / `SURVIVED` / `BATTERY_ERROR` are separate
  outcomes and that contract-only kills are not counted as security coverage.
- Keep transport evidence, GUI evidence and GDM authority as separate domains.

## 5. Results QA should look at closely

Each is a place where this build reports something other than the number a
reader might expect, and says so rather than manufacturing the expected value.

1. **Kill-point dispositions, and the one disposition never exercised.** The
   handoff's kill-point table — derived from the v0.3 architecture — expects
   `QUARANTINE` and `RECONCILIATION_REQUIRED` at four of the eight points.
   Those describe orphan and partially-applied states, which v0.4 cannot
   produce. The measured dispositions are four `ROLLBACK` and four
   `ROLL_FORWARD`; the two are proven separately by forcing the ambiguity
   directly (`RT-WITNESS-DIVERGENCE`, `RT-CORRUPT-STORE-QUARANTINE`).
   That accounts for four of the five dispositions. The fifth, `FATAL_STOP`,
   is **specified and implemented but never exercised**:
   `NATURALLY_REACHED_FATAL_STOP_COUNT = 0`, and nothing here — no harness
   case and no mutation probe — drives a live owner *start* into either of its
   two conditions (image mismatch, or a bootstrap epoch the witness did not
   open).
   `FT-030` calls `verify_release_image()` directly and shows it refusing a
   replaced image; `RT-EXECUTABLE-IDENTITY` shows separately that a one-byte
   edit anywhere in the pinned closure changes the release digest. Both prove
   machinery underneath the condition, neither observes the disposition, and
   neither is counted as if it did. No `FATAL_STOP` test was invented to close
   the gap. See `specs/SPEC_09_RECOVERY_AND_RESTART.md`.
2. **Two measured redundancies.** The service-owned edge table is masked on the
   lifecycle path by the per-operation state preconditions, and
   `require_healthy()` is masked by the external witness. Both mutants are
   executed and reported with the guard that masks them, and counted as
   neither security coverage nor hidden survivors. See
   `reports/MUTATION_EVIDENCE_v0.4.md` §4.

3. **The same-UID residual, stated in full.** `SO_PEERCRED` validates the
   **peer UID** of the connecting process, and nothing beyond it. In this
   Shadow Reference environment the caller and the owner service run under the
   **same OS UID** — measured by `CONTRACT-SAME-UID-RESIDUAL`, not assumed:

   ```
   SO_PEERCRED_VALIDATION_IMPLEMENTED  YES              measured
   CALLER_AND_OWNER_SHARE_OS_UID       YES              measured
   SAME_UID_AUTHORITY_OVERCLAIM        0                measured
   SO_PEERCRED_PROVES                  PEER_UID_ONLY    declared
   ```

   The first three are measurements (source scan, live `peer_identity()` read
   against `os.getuid()`, document scan). The fourth is a **declaration** and is
   listed as one in `DECLARED_COUNTERS` — no code can measure what a kernel
   mechanism cannot prove. QA should hold the distinction: this package reports
   declarations as declarations, and a reviewer who reads all four as measured
   would be crediting it with more than it claims.

   **Same-UID peer credentials alone therefore do not provide production-grade
   caller/owner separation.** A same-UID caller can reach the owner's files
   directly, so the peer check is a hygiene and mis-wiring control here, not an
   authority boundary. Neither does the rest of the architecture supply that
   boundary: against an actor already holding this UID, supervisor key custody,
   image and interpreter pinning, supervisor-owned endpoint binding and the
   external witness are none of them authority boundaries either. Item 4
   measures **one** instance of that and no more — a store-plus-witness
   snapshot accepted on restore. `CONTRACT-FULL-SNAPSHOT-RESIDUAL` sets only
   `FULL_SYSTEM_SNAPSHOT_RESTORE_REFUSED` and
   `FULL_SYSTEM_SNAPSHOT_RESIDUAL_DOCUMENTED`; it probes neither key custody
   nor image pinning nor endpoint binding, so the wider statement follows from
   the same filesystem access rather than from a second measurement, and QA
   should treat it as reasoning rather than as a measured result. What the rest
   of the architecture does close is the v0.3 cluster in which the *caller*
   chose the owner's identity; that is a real, measured improvement, and it is
   not caller/owner separation.

   Production Authority requires the separately ratified production isolation
   boundary defined by the architecture handoff — owner under its own OS
   account, witness as an external service. Both of the counters that record
   this are declarations, not measurements:
   `SEPARATE_OS_ACCOUNT_REQUIRED_FOR_PRODUCTION_AUTHORITY = YES` (an
   architecture requirement) and `PRODUCTION_SEPARATE_ACCOUNT_RATIFIED = NO`
   (a Human CEO status no code can observe). Until then:
   `TARGET_MODE = SHADOW_REFERENCE_ONLY` (read back from a live owner
   `STATUS`), `LIVE_GUI_CAPABILITY = NO` and `PRODUCTION_AUTHORITY = NO` (read
   from the owner's policy by the structural guarantee), and
   `CALLER_SPAWNED_PROCESS_IS_FINAL_AUTHORITY = NO` (neither of those —
   derived by scanning `caller_v04.py` for any launch primitive, finding none).

   QA should attack this directly rather than take it on trust: connect from
   another UID, and confirm that nothing in the package claims `SO_PEERCRED`
   proves more than the peer UID.

4. **One measured residual the witness cannot close.** A consistent snapshot
   of the store AND the witness root, restored together, is accepted
   (`FULL_SYSTEM_SNAPSHOT_RESTORE_REFUSED = NO`, measured by
   `CONTRACT-FULL-SNAPSHOT-RESIDUAL`). It needs filesystem access to the
   supervisor roots, so it is the same root cause as the same-UID residual in
   item 3 and is closed by the same production control (separate OS account),
   with handoff §9D's external witness *service* closing it even against an
   owner-privileged actor. QA should confirm this is reported and not
   contradicted anywhere in the package.

5. **The pre-commit adversarial audit changed the code.** Ten independent
   skeptics were run against the built package before the commit; they found a
   blocking anti-rollback defect (a crafted durable prepare could roll a stale
   store forward), a blocking recovery-totality defect, and several overstated
   claims. All were fixed with regressions, and one claim of ours was simply
   withdrawn as false. QA should read
   `reports/PRECOMMIT_AUDIT_RECORD_v0.4.md` FIRST and re-derive those findings
   independently — it names exactly what was wrong and how each fix is proven.

## 6. Package map

| Path | Role |
|---|---|
| `impl/core_v04.py` | pure closed-document core (types, calendar, canonical, digest, MAC) |
| `impl/wire_v04.py` | bounded, deadline-bearing IPC framing and envelopes (no authority) |
| `impl/witness_v04.py` | external anti-rollback monotonic witness |
| `impl/store_v04.py` | transactional owner store (sqlite, prepare/commit/outbox) |
| `impl/shadow_adapters_v04.py` | service-side Shadow simulators (final, immutable) |
| `impl/owner_service_v04.py` | THE authority service (supervisor-launched, digest-pinned) |
| `impl/supervisor_v04.py` | launch authority, key custody, endpoint, epoch |
| `impl/caller_v04.py` | untrusted caller (zero fallback authority) |
| `specs/` | 10 architecture specifications |
| `reports/` | matrix, QA results, red team, mutation evidence, structural guarantee, pre-commit audit record |
| `tests/` | harness sections, architecture-contract counters, structural guarantee, release gate |
| `mutation/` | registry, isolation-grade probes, battery |
| `tools/` | failure-map, matrix, inventory, report and ledger generators |
| `codex_inputs/` | SHA-verified authority inputs |
| `failure_map_v04.json` | machine-readable failure → remediation map |
| `GUI_ADAPTER_ARTIFACT_INVENTORY_v0.4.txt` | file inventory |
| `GDM_GUI_ADAPTER_V04_SHA256SUMS.txt` | SHA-256 ledger (generated last) |

## 7. Non-authorizations (preserved)

`V0_1_STATUS = HISTORICAL_FAILED_CANDIDATE` ·
`V0_2_STATUS = HISTORICAL_FAILED_CANDIDATE` ·
`V0_3_STATUS = HISTORICAL_FAILED_CANDIDATE`. None of them is modified by this
package.

v0.4 is `REFERENCE_PROCESS_ONLY`: no live browser or computer control, no
external action, no production integration, no merge, no P4 opening, no
authority promotion, no real GUI action. The ten production decisions listed in
`specs/SPEC_10_SHADOW_BOUNDARY_AND_NON_AUTHORIZATION.md` are
`PRODUCTION_BLOCKING_ONLY` and are deliberately not invented here. Live
enablement, authority promotion, or production use would require new code under
a new Human CEO decision.

**Stop for Human CEO.**
