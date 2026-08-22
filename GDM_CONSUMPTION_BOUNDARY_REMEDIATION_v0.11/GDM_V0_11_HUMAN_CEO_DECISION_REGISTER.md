# GDM v0.11 — Human CEO Decision Register

Every decision this package could not make, why it could not make it, and what
it did instead. Nothing here is a recommendation to ratify anything.

`SELF_APPROVAL = 0`. No package PASS, no mutation score, no transport record,
and no test result in this build authorizes any decision below.

## A. Decisions the Codex handoff reserves to the Human CEO

### A1 — Trust-root service and key naming

```text
CLASSIFICATION       BLOCKING_PRODUCTION_ONLY
STATUS               OPEN
```

The handoff requires REAL GDM AUTHORITY to be owned by a separately protected
decision service with owner-held custody, "preferably a KMS/HSM or equivalent".
Which service, which key, which naming and rotation policy — none of that is
derivable from any Codex input, and guessing it would be inventing a custody
decision.

**What v0.11 did instead.** It implemented the BOUNDARY, not the identity: a
separate OS process (`trust_root/trust_root_daemon_v011.py`) generates an
Ed25519 seed from OS entropy, keeps it in process memory, never writes it to
disk, and never emits it. The caller receives a 32-byte public key and a pipe.
The key is a reference stand-in for owner custody and is labelled as one
everywhere it appears.

### A2 — Production witness provider

```text
CLASSIFICATION       BLOCKING_PRODUCTION_ONLY
STATUS               OPEN
```

**What v0.11 did instead.** The witness head is an owner-signed record held and
signed by the trust-root process, durable in trust-root state, and re-read from
there during post-commit verification and restart reconciliation. The caller can
verify a head and cannot mint, move, or un-commit one. The provider IDENTITY is
left to the CEO.

### A3 — Owner transaction authority

```text
CLASSIFICATION       BLOCKING_PRODUCTION_ONLY
STATUS               OPEN
```

**What v0.11 did instead.** Decisions are issued, scope-bound, epoch-bound, and
single-use-spent by the trust root; the caller verifies the binding and cannot
issue or re-spend. Who holds that authority in production is unset.

### A4 — Epoch lifecycle and decision-spend record

```text
CLASSIFICATION       BLOCKING_PRODUCTION_ONLY
STATUS               OPEN
```

**What v0.11 did instead.** A reference epoch counter and a durable per-decision
spend record live in trust-root state. Cross-epoch replay is refused twice — at
issue and at spend — and `cross-epoch decision replay = 0` is measured by
`V011-A-13`. The production lifecycle policy (when epochs advance, how long a
spend record is retained, what supersedes what) is unset and is NOT_RATIFIED.

### A5 — Acceptance of any residual shadow/reference model

```text
CLASSIFICATION       NONBLOCKING_REFERENCE_IMPLEMENTATION
STATUS               OPEN — this is the decision this package is handed up for
```

Building the reference did not require this decision. Relying on it does.
v0.11 asserts `PRODUCTION_AUTHORITY = NO` and
`LOCAL_PROCESS_ROLE = REFERENCE_PROCESS_ONLY` and stops.

## B. Gate values preserved unchanged

v0.11 contains no code path that changes any of these.

```text
LIVE_GDM_AUTHORITY_BINDING = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4 = FROZEN
KEY_CUSTODY_MODEL = NOT_RATIFIED
```

`KEY_CUSTODY_MODEL` deserves a specific note, because it is the one an
attacker would most want to move. In `trust_root_state_v011.custody_model()`
the verdict is a MODULE CONSTANT, not a value read from
`custody.json`. The file is a record of the standing decision, not its source.
Rewriting that file to `RATIFIED` therefore changes nothing except that the
tamper is reported as an additional blocker — asserted by `V011-A-09`, which
requires the verdict to stay `REFUSED` with both
`KEY_CUSTODY_NOT_RATIFIED` and `CUSTODY_RECORD_TAMPERED` present.

## C. Decisions v0.11 explicitly did NOT make

```text
NO_PUSH                       no git push, merge, remote, or network access
NO_EXTERNAL_WRITE             nothing outside the isolated worktree was written
NO_COMMIT                     no git commit was created
NO_PRODUCTION_INTEGRATION     no live GUI, no production wiring
NO_AUTHORITY_PROMOTION        PRODUCTION_AUTHORITY stays NO
NO_KEY_CUSTODY_RATIFICATION   KEY_CUSTODY_MODEL stays NOT_RATIFIED
NO_P4_OPENING                 P4 stays FROZEN
NO_SELF_APPROVAL              INDEPENDENT_QA_REQUIRED
NO_PRIOR_PACKAGE_MUTATION     v0.1 through v0.10.1 are untouched
```

## D. Open items that need a decision before any production step

Listed in `GDM_V0_11_INFORMATION_REQUIRED_REGISTER.md` with the reasoning for
each. The register is deliberately not a to-do list for this package: every
item on it is something a Human CEO must settle, not something a builder can
resolve by working harder.
