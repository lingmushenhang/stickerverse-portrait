# GDM v0.11 — Independent QA Handoff

`SELF_APPROVAL = 0`. This package has not been independently reviewed. Nothing
in it authorizes a merge, a push, a production step, or any Human CEO decision.

## 1. Run instructions

Every command below is given from ONE working directory: the package root,
`GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.11/`. There is no second working
directory anywhere in this document — the v0.10.1 F07/F27 defect was
instructions that contradicted themselves about where to stand.

Set `PYTHONDONTWRITEBYTECODE=1` on every command. It is not cosmetic: the
package is byte-stable at rest and ships no `.gitignore`, so a stray
`__pycache__` would (correctly) fail the integrity check.

### Full suite and report

```bash
PYTHONDONTWRITEBYTECODE=1 python3 impl/run_tests_v011.py
```

Writes `GDM_V0_11_TEST_RESULTS.md`. Exit status 0 requires every case to pass
AND every derived acceptance-contract counter to be zero.

### One suite

```bash
PYTHONDONTWRITEBYTECODE=1 python3 impl/run_tests_v011.py --suite authority
```

Suites: `authority`, `totality`, `transaction`, `integrity`, `evidence`.

### Named cases

```bash
PYTHONDONTWRITEBYTECODE=1 python3 qa_harness/run_cases_v011.py V011-A-06 V011-X-12
```

### Mutation probe

```bash
PYTHONDONTWRITEBYTECODE=1 python3 qa_harness/mutation_probe_v011.py
```

Writes `ledgers/GDM_V0_11_MUTATION_RESULTS.json`. Runs a green-baseline check
first and aborts if any kill case fails on unmutated code.

### Package integrity

```bash
PYTHONDONTWRITEBYTECODE=1 python3 impl/run_tests_v011.py --verify-package
```

Read section 4 before interpreting the result.

### Regenerate the ledgers (reproducibility)

```bash
PYTHONDONTWRITEBYTECODE=1 python3 qa_harness/build_mutation_manifest_v011.py
PYTHONDONTWRITEBYTECODE=1 python3 qa_harness/build_disposition_ledger_v011.py \
  ../GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10.1/GDM_V10_1_FINDING_DISPOSITION_LEDGER.md
```

The disposition builder takes the v0.10.1 ledger path as an argument so the
carried-forward rows are reproducible from the artifact rather than typed by
hand. It reads that file and writes only inside this package.

## 2. Environment

```text
PYTHON            3.9+ (built and measured on CPython 3.9, macOS/darwin)
DEPENDENCIES      standard library only
NETWORK           none required, none used
EXTERNAL BINARIES none (no shasum/openssl subprocess anywhere)
PROCESSES         each test environment spawns its own trust-root subprocess
RUNTIME STATE     temporary directories outside the package, removed after
```

The suite spawns many short-lived subprocesses (trust roots, readout
processes, kill-and-restart children). A full run takes several minutes.

## 3. What to attack first

Ranked by how much the package's claims depend on them.

1. **`V011-A-17` — the capability split.** If any module under `impl/` can
   import the signing module, every authority claim collapses. Attack the
   static check itself, not only its result.
2. **The readout measurement.** All authority cases are only as good as
   `trust_root_readout_v011.py` being a genuinely separate process reading
   genuinely trust-root-written state. If that is subvertible, so is
   `ACCEPTANCE_REACHABLE = NO`.
3. **IR-06, shared filesystem.** The reference trust root shares a filesystem
   with the caller. Try to reach acceptance by damaging trust-root state
   rather than by forging. The package claims only that you cannot forge and
   cannot move the custody constant — test whether a state-damage path
   produces something worse than a refusal.
4. **The irreversible line.** Find a path from `WITNESS_COMMITTED` or later to
   a rollback, or to a consumable mixed state. Three mechanisms guard it; one
   hole is enough.
5. **The integrity checker's own blind spots.** It rejects symlinks rather
   than resolving them, and identifies the ledger by filename suffix. Look for
   a package shape it measures incorrectly.
6. **The mutation kill-case mapping.** Each mutation names the cases that must
   fail. Look for a mutation that is killed by an unrelated case — that would
   mean the named property is not actually the one under test.

## 4. Package integrity is measured OUTSIDE the package, on purpose

`GDM_V0_11_TEST_RESULTS.md` is written INTO the package by the runner, and
`GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.11.txt` is generated after
all documents are final. A verification whose own output changes the thing it
verified is not a measurement.

So the order is fixed:

1. run the suites (writes the report);
2. run the mutation probe (writes the results ledger);
3. generate the SHA ledger and the artifact inventory;
4. run `--verify-package` and read the result OUTSIDE the package.

Re-running step 1 or 2 will change file contents and the ledger will then
correctly report a mismatch. That is the checker working. To re-verify after a
re-run, regenerate the ledger (`impl/package_integrity_v011.py::write_ledger`)
and note that you did.

`V011-I-19` exercises the algorithm on a COPY of the real package with a
freshly generated ledger, which is the non-circular part of the same check and
does run inside the suite.

## 5. Known limitations, stated by the builder

Full list with reasoning in `GDM_V0_11_INFORMATION_REQUIRED_REGISTER.md`.

- IR-06: trust-root state is not filesystem-isolated from the caller.
- IR-01/IR-07: the key is an in-memory seed, not custody; the Ed25519 code is
  a non-constant-time reference.
- IR-08: the 37 carried-forward v0.10.1 rows derive to `UNRESOLVED` and nine
  of them to `BLOCKING`, because v0.11 refused to invent replacement mappings.
  Do not read those numbers as v0.11 architecture defects; do check that the
  refusal is the right call.
- A trust-root restart produces a new root key id. Caller restart, which is
  what the reconciliation tests exercise, does not.

## 6. Expected measurements

If QA reproduces something different from this, the package is wrong.

```text
CASES_TOTAL                            88
CASES_FAILED                           0
NONZERO_ACCEPTANCE_CONTRACT_COUNTERS   0
SCORED_MUTATIONS                       37
KILLED                                 37
SURVIVED                               0
MUTATION_SCORE                         100.00%
DISPOSITION_LEDGER_REFERENTIAL_ERROR   0
DISPOSITION_ROW_COUNT                  49
RESOLVED_FINDINGS_FINAL                12
UNRESOLVED_FINDINGS_FINAL              37
BLOCKING_FINDINGS_FINAL                9
TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT   UNKNOWN
TRUST_ROOT_ACCEPTED_COUNT              0
KEY_CUSTODY_MODEL                      NOT_RATIFIED
PRODUCTION_AUTHORITY                   NO
```

## 7. Stop boundary

```text
QA_PUSH = 0
EXTERNAL_WRITE_BY_QA = 0
MERGE_BY_QA = 0
TARGET_V0_11_MUTATION = 0
PRIOR_PACKAGE_MUTATION = 0
```

Do not merge, push, open P4, ratify key custody, promote authority, or bind
live GDM authority. Stop for the Human CEO.

FINAL_STATE:

```text
GDM_CONSUMPTION_BOUNDARY_V0_11_EXTERNALIZED_TRUST_ROOT_REFERENCE_COMPLETE
INDEPENDENT_QA_REQUIRED
```
