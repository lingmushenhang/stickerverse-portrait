# GDM v0.10.1 — Authority Boundary Correction Report

Scope: the correction required by Gate 2 of
`CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-V10_1-AUDIT-REMEDIATION-01`.

`UNRATIFIED_ACCEPTANCE_BYPASS = 0`
`MODULE_REBINDING_ACCEPTANCE_BYPASS = 0`
`CALLER_CONTEXT_ACCEPTANCE_BYPASS = 0`

---

## 1. The defect, stated exactly

v0.10 asserted `ACCEPTANCE_REACHABLE = NO`. That assertion was false.

`policy_v10.open_policy` compared the signed policy body against the **module
attribute** `owner_capability_v10.CANONICAL_POLICY`, and derived the custody
verdict from the resulting snapshot's own body. `MappingProxyType` blocks
*item assignment* but not *name rebinding*, so:

```python
hostile = OC.thaw(OC.CANONICAL_POLICY)
hostile["KEY_CUSTODY_MODEL"] = "RATIFIED"
OC.CANONICAL_POLICY        = OC.deep_freeze(hostile)
OC.CANONICAL_POLICY_DIGEST = OC._h("GDM-V10-POLICY", OC._canonical(hostile))
```

followed by building a fresh ledger produced:

```
structurally_verified = True
acceptable            = True
findings              = []
```

The custody gate was real. It was reading caller-controllable state.

This is the same class of defect Codex identified in v0.9 (`V10-KC-001`:
"a caller can make the container look ratified"). v0.10 moved the data behind
a proxy without moving the *reference* out of caller reach, so the family
survived one more round.

## 2. The correction

### 2.1 Sealed capsule — the reference moves out of reach

`owner_capability_v101._seal()` builds the authority primitives inside a
factory. The canonical policy, its digest, and the custody verdict become
**closure cells**. Functions defined inside the factory compile those
references to `LOAD_DEREF`, not `LOAD_GLOBAL`, so they never consult a module
attribute — rebinding a module name cannot change what the authority path
reads.

The custody verdict is derived **once**, inside the capsule:

```python
_CUSTODY_RATIFIED = (_policy_source.get("KEY_CUSTODY_MODEL") == "RATIFIED")
```

This is not a displayed flag and not a hardcoded `False` in the report
builder. It is the value the acceptance gate consults, computed from sealed
content that no caller can reach.

### 2.2 Rebinding is DETECTED, not merely ineffective

Ineffective-but-silent would still be wrong: a reader could not tell a
tampered process from a clean one. `boundary_intact()` compares the
module-visible names to the sealed objects **by identity**, and does the same
for every accessor function. Any divergence yields `POLICY_FREEZE_TAMPERED`
and no policy opens at all. Fail closed.

Identity, not equality — an equal-but-substituted object is still tampering.

### 2.3 Consumers capture the interface at import

`policy_v101`, `witness_v101` and `evidence_core_v101` each hold
`_SEALED = OC.sealed_interface()`, captured at import. It carries the sealed
closure functions directly, so a later rebinding of any
`owner_capability_v101` module name cannot redirect them.

### 2.4 Defence in depth on the gate itself

`PolicySnapshot.custody_blockers()` blocks if **any** of three independent
conditions holds: the sealed boundary is not intact, the sealed verdict is
unratified, or the snapshot body itself does not say `RATIFIED`. The audit
probes that substituted `OC._SEALED` and `POL._SEALED` wholesale are caught by
the third condition — measured, not assumed (`V101-B04`).

### 2.5 Owner-minted capabilities (finding F16)

The bypass above was not the only way in. `VerificationCapability` and
`_SealedAttestation` were **directly constructible**, so a caller could supply
a capability answering `True` to every check and defeat every HMAC comparison
with no owner key, reaching `structurally_verified=True`,
`authenticated=True`, and an issued snapshot handle over fabricated content.

v0.10.1 keeps identity registries inside the capsule. Only
`OwnerAuthority.verification_capability()` and `OwnerAuthority._attest()`
register instances, and every verification entry point requires membership.
A caller-constructed instance — even one of exactly the right type — is
refused with `VERIFIER_INPUT_INVALID` / `ATTESTATION_NOT_OWNER_ISSUED`.

## 3. Measured result across the bypass family

Every family the Human CEO enumerated, measured on a fresh ledger:

| Attack | Result |
|---|---|
| module-name rebinding of `CANONICAL_POLICY` + digest | `acceptable=False`, `POLICY_FREEZE_TAMPERED` |
| accessor **function** replacement (`sealed_custody_ratified`) | `acceptable=False`, `POLICY_FREEZE_TAMPERED` |
| alternate **import alias** rebinding | `acceptable=False`, `POLICY_FREEZE_TAMPERED` |
| private symbol replacement (`OC._SEALED`) | `acceptable=False`, `KEY_CUSTODY_NOT_RATIFIED` |
| consumer handle substitution (`POL._SEALED`) | `acceptable=False`, `KEY_CUSTODY_NOT_RATIFIED` |
| caller-owned substituted policy (owner-signed) | `acceptable=False`, `POLICY_FREEZE_TAMPERED` |
| caller-owned custody object | `acceptable=False`, `VERIFIER_INPUT_INVALID` |
| fake capability + fake attestation | `structurally_verified=False`, no handle |
| invalid verifier input (None/scalar/string/list/missing-method/raising/hostile-subclass) | typed rejection, no state change, no crash |
| post-validation mutation, copies, deepcopies, JSON/pickle round-trips, stale handles | no authoritative value changes |

`UNRATIFIED_ACCEPTANCE_BYPASS = 0` across all of it.

The valid control is preserved — this is not a blanket denial:

```
structurally_verified = True
acceptable            = False
findings              = ['KEY_CUSTODY_NOT_RATIFIED']
```

and `V101-B20` asserts `VALID_STATE_MISSED = 0`: legitimate appends, a second
epoch with a fresh decision, and lifecycle reconciliation all still succeed.

## 4. The limit, stated because v0.10 overclaimed

Pure Python cannot stop code already executing in-process from replacing a
function **object** or rewriting a code object. What this capsule guarantees:

1. **Data** rebinding of the canonical policy or digest is **ineffective** —
   the authority path reads closure cells.
2. Rebinding of the sealed names or accessor functions is **detected** and
   fails closed.
3. Caller-supplied capabilities, attestations, policies, custody objects,
   witnesses and snapshot handles are **non-authoritative** unless owner-minted.

What it does **not** claim: immunity to an attacker who can rewrite the
compiled code of the capsule itself. That residual is precisely why key
custody must be ratified by an authority **outside this process**, and it is
why `KEY_CUSTODY_MODEL` remains `NOT_RATIFIED` and `acceptable` remains
unreachable.

The v0.10 package claimed more than it delivered. This report states the
boundary and the residual together so that cannot recur.
