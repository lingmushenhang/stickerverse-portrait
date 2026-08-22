# GDM Consumption Boundary Remediation v0.11

Reference implementation of the `EXTERNALIZED_TRUST_ROOT` architecture
specified by the Codex v0.11 architecture handoff, built after the v0.10.1
independent QA judgment of `FAIL`.

```text
PRODUCTION_AUTHORITY = NO
LOCAL_PROCESS_ROLE   = REFERENCE_PROCESS_ONLY
SELF_APPROVAL        = 0
FINAL_STATE          = ..._REFERENCE_COMPLETE / INDEPENDENT_QA_REQUIRED
```

## The one-paragraph version

v0.10.1 failed because the thing that decided was inside the process that
could be attacked. v0.11 moves the deciding out: a separate OS process holds
the signing key, the custody verdict, the canonical-ref rule, the epoch and
spend ledger, the witness heads, and the acceptance ledger. The application
gets a public key and a pipe. An attacker with arbitrary code execution in the
application can still make application code SAY it accepted — and the suite
proves that saying so changes nothing the trust root recorded.

Alongside that, two independent defects are fixed: the transaction now has one
irreversible line at the witness commit that cannot be crossed backwards, and
the evidence ledgers now carry relations that can be checked instead of prose
that cannot.

## Where to start reading

| Document | What it is for |
|---|---|
| `GDM_V0_11_GATE0_EXTRACTION.md` | Source resolution, SHA verification, extracted counts, CEO decision classification |
| `GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.11.md` | The contract, with the case ID behind every claim |
| `GDM_V0_11_ARCHITECTURE_DECISION_RECORD.md` | Implementation decisions and the judgement calls |
| `GDM_AUTHORITY_STATE_REPORT_v0.11.md` | Who decides what, and what stayed frozen |
| `GDM_V0_11_HUMAN_CEO_DECISION_REGISTER.md` | Every decision this package could not make |
| `GDM_V0_11_INFORMATION_REQUIRED_REGISTER.md` | Open items and stated limitations, including IR-06 |
| `GDM_V0_11_QA_HANDOFF.md` | How to run it, what to attack first |
| `GDM_V0_11_TEST_RESULTS.md` | Generated report, all counters derived |

## Layout

```text
codex_inputs/     SHA-verified copies of the three Codex originals
trust_root/       the external trust root: daemon, state, signing, readout
shared/           verify-only Ed25519 and the strict IPC codec
impl/             the caller side: client, writer, journal, store, parser,
                  integrity, and the three evidence validators
tests/            88 regression cases in five suites
qa_harness/       case runner, mutation probe, ledger builders
ledgers/          disposition, mutation, and transport records (JSON)
```

`impl/` never imports `trust_root/`. That is asserted statically by
`V011-A-17`, and the whole authority argument rests on it.

## Quick start

```bash
PYTHONDONTWRITEBYTECODE=1 python3 impl/run_tests_v011.py
```

Read `GDM_V0_11_QA_HANDOFF.md` before interpreting anything, especially
section 4 on why package integrity is measured outside the package.

## Boundary

This package is local only. It performed no push, no merge, no transport, no
external write, no network access, no commit, and no modification of any prior
package. It ratifies nothing.
