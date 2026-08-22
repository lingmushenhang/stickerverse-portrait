# GDM v0.11 — Information Required Register

Every item here is something a Human CEO must settle. None of them is a task a
builder can close by working harder, and none was guessed.

## IR-01 — Trust-root service identity and key custody

```text
BLOCKS      production
STATUS      OPEN
```

Which KMS/HSM or owner decision service holds the root key, under what naming,
rotation, and revocation policy. v0.11 uses an `os.urandom` seed held in the
trust-root process's memory. It is a reference stand-in for custody, not
custody, and a trust-root restart produces a NEW root key id.

## IR-02 — Production witness provider

```text
BLOCKS      production
STATUS      OPEN
```

v0.11's witness head is signed and durably stored by the reference trust root.
The production provider, its durability guarantees, and its availability model
are unset.

## IR-03 — Owner transaction authority

```text
BLOCKS      production
STATUS      OPEN
```

Who holds the authority to issue and spend decisions in production, and under
what delegation.

## IR-04 — Epoch lifecycle and spend retention

```text
BLOCKS      production
STATUS      OPEN
```

When epochs advance, how long a spend record is retained, what supersedes a
quarantined generation, and who authorizes a supersession. v0.11 implements a
reference counter and a durable per-decision spend record, and refuses
cross-epoch use at both issue and spend.

## IR-05 — Acceptance of the residual reference model

```text
BLOCKS      reliance on this package, not its construction
STATUS      OPEN — this is the decision the package is handed up for
```

## IR-06 — Filesystem isolation of trust-root state

```text
BLOCKS      production
STATUS      OPEN
SEVERITY    this is the most important limitation in the register
```

The reference trust root runs as a separate PROCESS but shares a FILESYSTEM
with the caller. Caller-side code with write access to the state directory
could therefore damage or delete trust-root records.

What it still cannot do, and what the suite measures:

- forge a signature (the seed is in trust-root memory only, `V011-A-06`);
- move the custody verdict (module constant, `V011-A-09`);
- cause a trust-root `ACCEPTED` row to exist (`V011-A-02` … `V011-A-09`).

Production requires OS-level or host-level isolation of that state — a
separate uid, a separate container, or a separate machine. v0.11 does NOT
enforce it and does not claim to. This is recorded here rather than buried
because a reference that hides its weakest joint is worse than no reference.

## IR-07 — Ed25519 implementation hardening

```text
BLOCKS      production
STATUS      OPEN
```

`shared/ed25519_verify_v011.py` and `trust_root/ed25519_ref_v011.py` are RFC
8032 reference constructions. They are not constant time and carry no
side-channel resistance claim. Production should use a vetted library or an
HSM, which is subsumed by IR-01.

## IR-08 — Carried-forward v0.10.1 disposition mappings

```text
BLOCKS      closure of the 37-finding ledger
STATUS      OPEN
```

The Codex inputs establish that the v0.10.1 disposition tails for F01–F30 are
cross-wired. They do not establish the correct mappings. v0.11 carries those
rows with EMPTY root-cause, remediation, and regression fields, which derives
to `UNRESOLVED`, and quarantines the observed tail alongside the family it
actually describes.

Closing them requires a re-adjudication of the 37 v0.10.1 findings against
their own evidence. That is QA/architecture work with an owner, not something
this package could invent — and inventing it would reproduce exactly the
failure the taxonomy documents.

Consequence, stated plainly so it is not mistaken for a v0.11 regression:

```text
UNRESOLVED_FINDINGS_FINAL = 37   (all carried-forward v0.10.1 rows)
BLOCKING_FINDINGS_FINAL   = 9    (the nine v0.10.1 rows whose headings carry
                                  [BLOCKER], still unmapped)
RESOLVED_FINDINGS_FINAL   = 12   (the v0.11 rows, each bound to passing
                                  executable regression cases)
```

The nine are ledger-record states, not open defects in the v0.11 architecture.
The v0.11 row for the open baseline blocker (`V011-BLOCKER-F17`) derives to
RESOLVED on its own regression evidence. The distinction matters and is not
being blurred: v0.11 measured the ledger instead of declaring it closed, which
is the whole point of the Task-7 remediation.

## IR-09 — Local push attempt history

```text
BLOCKS      nothing in v0.11
STATUS      PERMANENTLY UNKNOWN unless a local attempt log is produced
```

```text
TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT = UNKNOWN
```

UNKNOWN is the measured result. It must not be read as zero, and
`transport_ledger_v011.coerce_unknown_to_zero()` is implemented as a refusal
so that reading is not available even to a careless caller.
