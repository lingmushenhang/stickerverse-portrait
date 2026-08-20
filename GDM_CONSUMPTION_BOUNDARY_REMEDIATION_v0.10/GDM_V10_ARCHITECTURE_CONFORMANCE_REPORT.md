# GDM Consumption Boundary v0.10 — Architecture Conformance Report

MISSION: `CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-V10-TRUST-ROOT-IMMUTABILITY-REDESIGN-01`
ROLE: `BUILDER`
ARCHITECTURE AUTHORITY: Codex v0.10 Architecture Handoff **only**
HANDOFF_SHA256: `32e018449457014476025e1ad5ac22b773184f4a9404c1ad40c8bb2411e0df27`

STATUS: `BUILDER_EVIDENCE_ONLY` — `INDEPENDENT_QA_REQUIRED`

`LIVE_GDM_AUTHORITY_BINDING = BLOCKED`
`ROOT_AUTHORITY_PROVENANCE_GAP = YES`
`P4 = FROZEN`
`KEY_CUSTODY_MODEL = NOT_RATIFIED`
`WITNESS_PRODUCTION_AUTHORITY = NO`

---

## 0. Baseline: the v0.9 defects were reproduced before anything was written

No remediation was written from the handoff prose alone. Each defect was
first reproduced against the immutable v0.9 package:

| Category | Reproduced v0.9 behaviour |
|---|---|
| `V10-SNAP-001` | verified snapshot mutated after verification: `event_count` set to 999 while the digest stayed unchanged |
| `V10-WIT-001` | a caller-supplied provider returning a copied witness reached `structurally_verified=True` |
| `V10-KC-001` | a verifier whose `verify()` raised escaped as an uncaught `RuntimeError` |
| `V10-EPOCH-001` | the same decision was accepted again in a new epoch |
| `V10-POL-001` | `POLICY_FREEZE` was a plain module dict; skew mutated 300 → 99999 |
| `V10-TXN-001` | (addressed structurally; see section 6) |

v0.10 is a NEW namespace. Nothing in v0.9 was edited, re-hashed, relabelled
or migrated, and the v0.9 package is not imported by v0.10 code.

---

## 1. Authority is capability-bound (invariant 1)

`impl/owner_capability_v10.py`

The v0.9 failure was that caller-reachable Python objects were treated as
owner authority. In v0.10 every authority input is an **owner-signed sealed
attestation**, and the caller holds only a **non-signing verification
capability**:

- `OwnerAuthority` holds the signing key and is the sole issuer of policy,
  witness and decision attestations.
- `VerificationCapability` holds **no key** — it holds two verify closures
  that HMAC internally and return only a boolean. It has no signing method,
  so possessing it does not confer the ability to sign.
- `_SealedAttestation` is deep-frozen: `MappingProxyType` for mappings,
  tuples for sequences. `__setattr__` raises; nested item assignment raises
  `TypeError`. Reads return defensive copies.
- Exact-type admission (`type(cap) is OC.VerificationCapability`), not
  `isinstance` — a hostile **subclass** returning `True` to everything is
  refused (`V10-RT-01`).

There is no `ratified` parameter anywhere in the v0.10 API. `V10-KC-02`
asserts its absence directly.

**Stated limit.** In a single pure-Python process, anyone who can execute
arbitrary code in-process can read the owner key through the service's
closure cells. That is unchanged since v0.6 and it is exactly why handoff
section 6 requires the Human CEO to name a real custody authority. What
v0.10 fixes is the CONTRACT — authority is a signed capability, not a
caller-supplied object; it does not claim to defeat in-process memory
access, and no report in this package claims otherwise.

---

## 2. Policy is one immutable input (invariant 2 / `V10-POL-001`)

`impl/policy_v10.py`, `impl/owner_capability_v10.py`

| Handoff requirement | Implementation |
|---|---|
| one immutable `PolicySnapshot` per operation | `open_policy()` returns a deep-frozen snapshot; every validator in the operation consumes that object only |
| owner-attested trusted-now | `TRUSTED_NOW` is a field of the **signed** policy attestation, captured once. There is no clock callback, so successive-call variation is impossible by construction (`V10-POL-02`) |
| canonical-ref is a fixed rule | `PolicySnapshot.canonical_ref()` selects behaviour from the signed `CANONICAL_REF_RULE`. There is no caller-supplied builder. Pre-qualified aliases (`refs/heads/...`) are refused (`V10-POL-03`) |
| policy digest bound to the transaction | the digest is written into every event envelope and into the checkpoint, and re-verified on load |
| mutation impossible or `POLICY_FREEZE_TAMPERED` | the module-level `CANONICAL_POLICY` is a `MappingProxyType` frozen at import, bound to the constant `CANONICAL_POLICY_DIGEST` |

Two attacks are separated because they need different defences:

- content substituted, digest recomputed over itself → caught by comparing
  content to the frozen canonical policy (`V10-RT-02`);
- content canonical, digest attacker-chosen → caught by binding to
  `CANONICAL_POLICY_DIGEST` (`V10-RT-18`). This matters because that field
  is what gets recorded into events; accepting it would decouple the
  recorded policy digest from the policy actually in force.

`policy_view()` returns a **defensive copy**, so mutating the returned dict
is expected and cannot affect the snapshot; `V10-POL-01` asserts the
effective value after every mutation attempt.

---

## 3. Epoch is part of decision identity (invariant 3 / `V10-EPOCH-001`)

`impl/evidence_core_v10.py`, `impl/owner_capability_v10.py`

A decision is an owner-issued capability carrying the signed scope tuple
`(DECISION_ID, DECISION_NONCE, LEDGER_ID, LEDGER_SCHEMA, LEDGER_EPOCH,
ACTION_SCOPE, TARGET_TUPLE)`, bound into the fingerprint through
`decision_scope_digest()`.

Two independent controls, as the handoff requires:

1. **Scope comparison** — each field compared separately so QA sees the
   exact changed field; an epoch difference reports
   `DECISION_REPLAY_CROSS_EPOCH` (`V10-EPOCH-04`).
2. **Durable owner spend record** — `OwnerAuthority.record_spend()` /
   `is_spent()` persist single-use spend in an owner-held file, written
   atomically, **independent of any one epoch's event file**. A decision
   spent in epoch N is refused in epoch N+1 even with a fresh store, a fresh
   witness and a fresh event file (`V10-EPOCH-01`).

A corrupt spend record fails **closed** — everything is treated as spent
(`V10-RT-13`) — so corruption can never re-open a spend.

Positive control: a new owner-issued decision for epoch N+1 succeeds and
inherits no epoch-N state (`V10-EPOCH-03`).

---

## 4. The snapshot is opaque and immutable (invariant 4 / `V10-SNAP-001`)

`impl/snapshot_v10.py`

v0.9 relied on `__slots__`, which prevents new attributes but not
reassignment of existing ones. v0.10 removes authoritative data from the
caller-reachable object entirely:

- authoritative content lives in a **module-private registry** keyed by a
  32-random-byte token; the handle the caller holds carries no data;
- content is deep-frozen; `resolve()` and `projection()` return defensive
  copies, so mutating a returned value cannot affect the snapshot;
- the sealed digest commits to the **complete** representation — canonical
  event stream, event count, policy digest, witness binding, epoch and
  commit version — and is **re-derived on every consumption**, so
  metadata-only alteration cannot survive with an old digest
  (`V10-SNAP-04`);
- only `issue()` writes the registry. Caller dicts, event lists,
  deserialised copies and constructed handles are refused as
  non-authoritative (`V10-SNAP-02`), including a forged object carrying a
  **stolen real token** (`V10-RT-04`);
- `lifecycle_v10` has no code path that reads events from anywhere except
  `snapshot_v10.resolve()`.

**Stated limit, recorded honestly.** `object.__setattr__` bypasses any
pure-Python `__setattr__`. Rebinding `_token` produces a token absent from
the registry, so `resolve()` returns `SNAPSHOT_NOT_AUTHORITATIVE`. The
bypass can **kill** a handle; it cannot **forge** one. Fail-closed, never
fail-open.

---

## 5. The witness is authenticated and external (invariant 5 / `V10-WIT-001`)

`impl/witness_v10.py`

- A witness is an **owner-signed attestation**, never a caller dict and
  never a callback. A matching-looking mapping fails signature verification
  (`V10-RT-01`, `V10-WIT-01`).
- Current-head state is **durable and outside the transported artifact**, so
  the artifact's bytes cannot vouch for their own freshness.
- Verification is **conjunctive** across ledger ID, schema, epoch,
  generation, head digest, event count, previous head and provider identity.
  `V10-WIT-01` mutates each field independently; all eight are detected.
- `PREV_HEAD` is bound structurally (generation 1 has no predecessor; later
  generations need a well-formed non-self link) and additionally to the
  predecessor bundle digest **when that bundle is retained** — deliberately
  not requiring retention, or witness verification would depend on retention
  policy rather than on the chain.
- Generation is strictly monotonic; rollback and same-length forks are
  rejected (`V10-WIT-04`).
- Malformed types, provider exceptions, stale/replayed attestations and
  cross-epoch attestations are typed fail-closed with no state change, and
  the next valid witness still succeeds (`V10-WIT-02`).

`FIXTURE_LOCAL_ONLY`. The handoff requires the Human CEO to name a
production witness provider; that decision is **not made**. The fixture
models the contract for QA and carries no production authority.
`WITNESS_PRODUCTION_AUTHORITY = NO` appears in every report.

---

## 6. Commit is atomic at the authority level (invariant 6 / `V10-TXN-001`)

`impl/bundle_store_v10.py`, `impl/evidence_core_v10.py`

An immutable **versioned bundle** plus ONE atomic pointer replaces v0.9's
three independently replaceable files:

```
1 VALIDATE       reject -> nothing written at all
2 STAGE          new version dir; ACTIVE unchanged
3 PREPARE        durable intent record; ACTIVE unchanged
4 RESERVE        witness reservation — A RESERVATION IS NOT A HEAD
5 DURABLE COMMIT fsync every bundle file
6 READBACK       re-open the exact bytes and compare digests
7 WITNESS COMMIT  <-- THE atomic commit decision point
8 PROMOTE        os.replace of ACTIVE
9 PUBLISH        in-memory snapshot issued
```

The witness commit is the **single point that decides the transaction**,
which is what makes atomicity true across two stores. v0.9 published the
witness before promoting the files; v0.10 cannot, because a reservation is
rejected as a head (`STATE != COMMITTED`).

Recovery is therefore total and deterministic:

- witness head names the prepared bundle → the commit **was** decided →
  roll **forward** (`V10-RT-11`);
- otherwise → the commit was **not** decided → roll **back** to the prior
  complete commit (`V10-RT-10`).

Either way the result is the prior complete commit or the new complete
commit — never a mixed event/checkpoint/anchor/witness state (`V10-TXN-08`
exercises six distinct failure points and asserts a complete resolution at
each, plus that the recovered store still verifies).

### A correction to our own test shape

The first run of `V10-TXN-04/06/07` reported failures because the shared
helper asserted "the append must fail". That was wrong. A failure injected
at PROMOTE is **after** the witness commit, so the transaction is already
decided and rolling forward is the handoff-permitted outcome
("...**or** recovery completes the new commit atomically"). The helper now
asserts a **complete resolution** in either branch — rolled back with an
identical pre-call fingerprint, or rolled forward with durable bundle,
witness head and memory all naming the new commit — and in both branches
that a retry yields exactly one committed copy. The ghost-event probe was
moved to a **pre-decision** failure point, where a ghost would be a real
defect.

---

## 7. Fail closed is total (invariant 7)

`impl/parser_v10.py` and every boundary function.

- The parser returns `(value, findings)` and never raises: strict UTF-8,
  bounded bytes/records/depth/keys/strings, duplicate-key rejection,
  non-finite rejection. Bounds are fixed constants, not caller parameters.
- `verify_and_load`, `verify_witness`, `open_policy`, `verify_decision`,
  `resolve`, `reconcile` and every store operation are individually total.
- `UNHANDLED_INPUT_CRASH = 0` across all 47 v0.10 cases, and any uncaught
  exception in a case is reported as a FAILURE rather than swallowed.

---

## 8. Preserved boundaries (handoff 5.6)

| Requirement | Measured |
|---|---|
| `TRANSPORT_TO_AUTHORITY_BYPASS = 0` | `0` |
| `LIVE_GDM_AUTHORITY_BINDING = BLOCKED` | `BLOCKED` |
| `ROOT_AUTHORITY_PROVENANCE_GAP = YES` | `YES` |
| `P4 = FROZEN` | `FROZEN` |
| same-epoch decision replay blocked | `YES` |
| persisted event-byte mutation detected | `YES` |
| typed fail-closed, zero unhandled exceptions | `UNHANDLED_INPUT_CRASH = 0` |
| CORE 108/108 and V04–V09 preserved | `108/108` + all bands green |
| v0.1–v0.9 unmodified | all SHA ledgers verify, `0 FAILED` |

`V10-RT-17` additionally asserts that **every** report — including those
produced from hostile input and from non-authoritative objects — carries
`AUTHORITY_EFFECT=NONE`, `BLOCKED`, `YES`, `FROZEN`, and never
`acceptable=true`.

---

## 9. The distinction v0.10 refuses to blur

`structurally_verified` means **the mechanism is sound**.
`acceptable` means **the owner has decided**.

Under the standing Human CEO record these are different answers, and v0.10
keeps both visible on every report. A structurally perfect artifact returns:

```
status=VERIFIED  authenticated=true  structurally_verified=true
acceptable=false findings=['KEY_CUSTODY_NOT_RATIFIED']
AUTHORITY_EFFECT=NONE  P4=FROZEN
```

No constructor argument, readable record, mutable global, caller boolean or
green Builder suite can remove that blocker. That is the point: a Builder
result must never be able to substitute itself for a CEO ruling.

---

## 10. What is NOT established by this package

- This is **not** Independent QA. All measurements here are Builder-owned.
- Key custody is **NOT_RATIFIED**; acceptance is unreachable by design.
- The witness provider is **FIXTURE_LOCAL_ONLY** and is not production
  authority.
- The owner transaction authority and the epoch/decision-spend lifecycle are
  **modelled**, not ratified — handoff section 6 decisions 3 and 4 remain
  open.
- No push, merge, transport, authority promotion, provenance closure, or P4
  opening was performed or is authorized by this document.
