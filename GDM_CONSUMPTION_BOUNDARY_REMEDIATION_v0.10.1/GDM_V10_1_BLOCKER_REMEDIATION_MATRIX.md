# GDM v0.10.1 — 8-Blocker Remediation Matrix

`BLOCKING_FINDINGS_MAPPED: 8/8` · `BLOCKING_FINDINGS_REMEDIATED: 8/8`
`BLOCKING_FINDINGS_FINAL: 0`

Every blocker was reproduced against a fresh v0.10.1 baseline **before** any
correction, so each row has a measured before-state, not an asserted one.

| # | Finding | Reproduced before fix (measured) | Structural correction | After fix (measured) | Regression | Mutation |
|---|---|---|---|---|---|---|
| 1 | **F17** acceptance reachable by module-name rebinding | `acceptable=True`, `findings=[]` on a fresh ledger | sealed capsule: policy, digest and custody verdict in closure cells (LOAD_DEREF); module names watched by identity | `acceptable=False`, `POLICY_FREEZE_TAMPERED` | `V101-B01..B05`, `B18` | `MUT-SEAL-01A/01B/02/03/04/05` |
| 2 | **F16** capability + attestation directly constructible | `structurally_verified=True`, `authenticated=True`, handle issued over fabricated content, no owner key | owner-minted identity registries; every verification entry point requires membership | `structurally_verified=False`, `authenticated=False`, no handle, `VERIFIER_INPUT_INVALID` | `V101-B06`, `B07` | `MUT-CAP-01/02/03` |
| 3 | **F23** stolen token forged a snapshot handle | constructed handle, subclass, and revived dead handle all resolved with `findings=[]` | registry entry holds the HANDLE OBJECT; `resolve()` compares by identity; exact type check | all three → `SNAPSHOT_NOT_AUTHORITATIVE`; genuine handle unaffected | `V101-B08`, `B09` | `MUT-SNAP-01/02` |
| 4 | **F24** "never raises" was false | `reconcile(h,5)` → `AttributeError`; `bundle_digest('x')` → `TypeError` | `summary` type-checked + outer guard; `version_dir` returns `None` for non-int, callers handle it | 0 escapes across 6 summary shapes, 6 version shapes, 4 handle shapes | `V101-B10` | `MUT-TOTAL-01/02` |
| 5 | **F08** canonical-ref rule was dead code | 0 callers in the core; `CANONICAL_REF_MISMATCH` never produced | ref derived from decision scope on write, bound into the envelope, re-applied on read | ref bound and enforced; declared/target/read mismatches all rejected | `V101-B11` | `MUT-REF-01/02` |
| 6 | **F10** no post-commit comparison | only re-open ran *before* the witness commit decided the transaction | post-commit phase re-reads active version, bundle digest and witness head before publishing memory | corrupting the witness head after commit → `COMMIT_POST_WITNESS_MISMATCH`, memory unchanged | `V101-B12` | `MUT-TXN-01/02` |
| 7 | **F31** immutability guard silent false-green | empty `shasum` output → `"0/0 OK, 0 FAILED"` satisfied the caller's substring test; ADDED files undetectable | explicit boolean verdicts, checker probed, zero-verified-lines is a failure, ledger vs directory path sets compared, v0.10 now covered | added file → `1 ADDED` FAIL; tamper → `NO_VERIFIED_LINES` FAIL; missing → `PACKAGE_MISSING` FAIL | `V101-B13` | `MUT-IMM-01/02/03` |
| 8 | **F19 / F22** duplicate mutation counted as distinct | 23 executions, 22 distinct bodies, 1 duplicate | unique stable IDs; preflight refuses duplicate IDs or duplicate `(file, find, replace)` bodies; execution and distinct counts reported separately | 37 executions, 37 unique IDs, 37 distinct bodies, 0 duplicates | `V101-B14` | preflight gate |

## What "remediated" means here

Each blocker required a measured before-state, a structural change (not a
displayed counter and not a broad exception swallow), a measured after-state,
at least one direct regression case, and at least one mutation proving the new
defence is load-bearing — deleting it must turn a case red.

`F18` (reconcile reporting `VERIFIED` with no acceptance field) was classified
`TARGET_DEFECT` and remediated alongside the blockers, though it was not on the
blocking list: it is the same class of consumer-facing ambiguity.
