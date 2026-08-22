# GDM v0.11 — Architecture Decision Record

DECISION: `COMBINED_PROCESS_ISOLATION_TRANSACTION_AND_EVIDENCE_REDESIGN`
TARGET MODE: `EXTERNALIZED_TRUST_ROOT`
SOURCE: Codex `GDM_CONSUMPTION_BOUNDARY_V0_11_ARCHITECTURE_HANDOFF.md`

The route was selected by the Codex independent architecture review, not by
this build. This record documents how it was IMPLEMENTED and which
implementation choices were judgement calls.

## 1. Why three changes and not one

The handoff rejects the single-change routes for specific measured reasons,
and the implementation follows that reasoning:

- `LOCAL_REMEDIATION` and `IN_PROCESS_AUTHORITY_BOUNDARY_REFACTOR` are
  insufficient because QA-F01/F02/F03 reach acceptance or an
  attacker-selected canonical ref through in-process replacement. Hardening
  in-process code cannot create an execution boundary.
- Process isolation ALONE is insufficient because QA-F05 (durability) and
  QA-F06/F07 (evidence accounting) are independent defects that survive any
  authority change.
- `REBUILD_REQUIRED` was not selected because the v0.10.1 code remains useful
  as a non-authorizing reference.

## 2. Implementation decisions

### 2.1 Asymmetric signatures rather than HMAC

**Decision.** Ed25519, with the signing half physically separated from the
verifying half.

**Why.** v0.10.1 authenticated owner artifacts with an HMAC over a secret the
caller process could reach. Under that design "verify" and "mint" are the same
capability, so QA-F01 turned one into the other. Splitting the capability is
the point: the caller holds a public key and no amount of in-process code
execution conjures the missing secret scalar.

**Cost.** A pure-Python Ed25519 implementation (~4 ms per operation) and an
explicit non-constant-time caveat (IR-07). Accepted for a reference; production
replaces it with the custody decision (IR-01).

### 2.2 Acceptance measured at the trust root, by a separate reader process

**Decision.** `ACCEPTANCE_REACHABLE` is answered by spawning
`trust_root_readout_v011.py` and reading the trust root's durable acceptance
ledger.

**Why.** The alternative is to ask the process under attack whether it was
attacked. Every in-process assertion an attacker can reach is an assertion the
attacker controls. This is the single most important measurement decision in
the package.

### 2.3 The custody verdict is a constant, not a file

**Decision.** `custody_model()` returns a module constant. `custody.json` is a
record, and a disagreement between them is reported as a tamper.

**Why.** During implementation the file-backed version was found to be a real
bypass: the caller shares a filesystem with the reference trust root, so
anything able to write that file could have ratified key custody — the one
decision reserved to the Human CEO. Making the verdict a constant closes it
structurally, and `V011-A-09` measures the closure.

### 2.4 Rollback after witness commit is unrepresentable, not merely unwise

**Decision.** Three independent mechanisms:
the journal has no edge from `WITNESS_COMMITTED` to `ROLLED_BACK`; the trust
root refuses `WITNESS_ABORT` on a committed reservation; the writer routes
post-witness failures into a separate function.

**Why.** QA-F05's cause was not a bad choice but an undetectable one — a single
`fail()` helper ran on both sides of the irreversible line. A comment saying
"do not roll back here" would have been the same design with better manners.

### 2.5 Runtime state lives outside the package

**Decision.** No `.gitignore`, and every test writes to a temporary directory
outside the package tree. The runner is invoked with
`PYTHONDONTWRITEBYTECODE=1`.

**Why.** QA-F07 is the finding that an ignore list became permission to omit
evidence. The cleanest answer is not a better ignore list but no runtime
scratch to ignore: the package is byte-stable at rest, so the integrity
checker can reject EVERY unledgered file with no exceptions to argue about.

### 2.6 Cross-wired disposition rows are quarantined, not repaired

**Decision.** The 30 cross-wired v0.10.1 rows carry empty
root-cause/remediation/regression fields and a quarantined copy of the observed
tail. They derive to `UNRESOLVED`.

**Why.** This is the judgement call most likely to be questioned, so the
reasoning is stated in full. The Codex inputs establish that those mappings are
WRONG. They do not establish what the RIGHT mappings are. Writing plausible
replacements would produce a ledger that looks closed and is not — which is
precisely the v0.10.1 failure the Task-7 remediation exists to prevent. An
honest `UNRESOLVED` is a measurement; an invented mapping is a fabrication.

The visible cost is `UNRESOLVED_FINDINGS_FINAL = 37` and
`BLOCKING_FINDINGS_FINAL = 9`, where v0.10.1 declared zeroes. Those numbers are
the remediation working, not failing (IR-08).

### 2.7 Each mutation names its kill cases

**Decision.** Every scored mutation declares the regression cases that must
fail when it is applied; anchors must be unique; the baseline must be green.

**Why.** It converts "the suite is thorough" into a checkable claim about a
specific property, and it makes a survivor actionable — three mutations
survived the first probe run, each naming a real gap in a test, and all three
gaps were closed by strengthening the case rather than by dropping the
mutation. One of those gaps (`M-V011-11`) turned out to be a genuine Ed25519
malleability hole: a valid signature with 32 appended zero bytes verified,
because the scalar is little-endian. It is now covered by `V011-A-12`.

## 3. What was implemented versus what was deferred

| Handoff requirement | v0.11 | Deferred to CEO |
|---|---|---|
| Trust root outside the application process | separate OS process, own key | production service identity (IR-01) |
| Owner-held custody | constant `NOT_RATIFIED` | ratification (Human CEO only) |
| Signed decision with spend/epoch binding | implemented, measured | production lifecycle (IR-04) |
| Application-side verifier | verify-only, no signing capability | — |
| Irreversible-commit state machine | implemented, 10 trip points + 7 kill points | — |
| Restart reconciliation | implemented, fresh-process | — |
| Independent integrity ledger | 8-step algorithm, 19 cases | — |
| Structured disposition ledger | implemented, totals derived | re-adjudication of 37 rows (IR-08) |
| Mutation accounting | 37/37 killed, equivalence rules enforced | — |
| Transport fact separation | implemented, UNKNOWN preserved | — |
| KMS/HSM custody | NOT implemented | IR-01 |
| Filesystem isolation of trust-root state | NOT enforced | IR-06 |

## 4. Status

```text
V0_11_ARCHITECTURE_IMPLEMENTED_AS_REFERENCE = YES
PRODUCTION_AUTHORITY = NO
SELF_APPROVAL = 0
INDEPENDENT_QA_REQUIRED = YES
```
