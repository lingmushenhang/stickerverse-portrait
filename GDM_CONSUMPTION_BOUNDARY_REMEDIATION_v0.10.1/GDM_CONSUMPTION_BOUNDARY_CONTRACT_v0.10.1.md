# GDM Consumption Boundary Contract — v0.10.1

Corrected contract for the evidence/transport trust core. New namespace
(`*_v101`). v0.10 remains immutable historical evidence of a failed candidate;
nothing in it is edited, re-hashed, or migrated.

## Authority inputs

| Input | Type | Minted by | Caller-constructible? |
|---|---|---|---|
| policy attestation | `_SealedAttestation` (`POLICY_DOMAIN`) | `OwnerAuthority` | no — identity registry |
| decision capability | `_SealedAttestation` (`DECISION_DOMAIN`) | `OwnerAuthority` | no — identity registry |
| witness attestation | `_SealedAttestation` (`WITNESS_DOMAIN`) | `OwnerWitnessService` | no — identity registry |
| verification capability | `VerificationCapability` | `OwnerAuthority` only | no — identity registry |
| verified snapshot | `VerifiedSnapshotHandle` | `snapshot_v101.issue()` only | no — object-identity binding |

There is no `ratified` parameter, no policy-mapping parameter, no clock
callback, no canonical-ref callback, and no witness-provider callback.

**Assertion scope, stated precisely** (v0.10 overclaimed this — finding F25):
the absence of a `ratified` parameter is asserted mechanically by inspecting
the call signature. The other four absences are structural facts of the API
surface — there is no such parameter to pass — and are demonstrated by
`V101-B05` and `V101-B07` failing to influence the verdict through any
caller-supplied object.

## The acceptance gate

```
acceptable  ==  structurally_verified
            AND sealed boundary intact
            AND sealed custody verdict == RATIFIED
            AND snapshot body custody   == RATIFIED
```

The sealed verdict is a **closure cell** inside `owner_capability_v101._seal()`.
It is not a module attribute, not a report field, and not caller-reachable.
Under the standing Human CEO record it is `False`, so `acceptable` is
unreachable — structurally, not by a hardcoded flag.

## Frozen policy content

```
POLICY_VERSION               GDM_V10_POLICY/1
WITNESS_MODE                 FIXTURE_LOCAL_ONLY
WITNESS_PRODUCTION_AUTHORITY NO
KEY_CUSTODY_MODEL            NOT_RATIFIED
KEY_CUSTODY_DISPOSITION      FAIL_CLOSED
CLOCK_POLICY                 EXPLICIT_REQUIRED
MAX_FUTURE_SKEW_SECONDS      300
VALIDITY_INTERVAL            SINGLE_USE
CANONICAL_REF_RULE           REFS_HEADS_BRANCH
```

Sealed in a closure cell and bound to a sealed digest. The module-visible
`CANONICAL_POLICY` / `CANONICAL_POLICY_DIGEST` names exist for reporting only
and are watched by identity; divergence is `POLICY_FREEZE_TAMPERED`.

## Canonical ref — now a live check (was dead code in v0.10)

`CANONICAL_REF_RULE = REFS_HEADS_BRANCH` is applied by
`evidence_core_v101.resolve_canonical_ref()` on the **write** path: the ref is
derived from the decision's own scope tuple, any caller-declared `REMOTE_REF`
must equal it, and the derived value is bound into the event envelope so
`EVENT_DIGEST` covers it. The same frozen rule is re-applied on the **read**
path. Mismatch is `CANONICAL_REF_MISMATCH`.

## Event envelope (exact key set)

```
EVENT_ID  EVENT_TYPE  ACTOR_ID  ACTOR_ROLE  AT  RECORDED_AT  REQUEST_ID
LEDGER_ID  LEDGER_SCHEMA  LEDGER_EPOCH  DECISION_SCOPE_DIGEST
POLICY_DIGEST  CANONICAL_REF  PAYLOAD  PREV_EVENT_DIGEST  EVENT_DIGEST
```

`EVENT_DIGEST` commits to the complete envelope minus itself.

## Commit protocol

```
VALIDATE -> STAGE -> PREPARE -> RESERVE -> DURABLE COMMIT -> READBACK
         -> WITNESS COMMIT [decision point] -> PROMOTE
         -> POST-COMMIT COMPARE (active version, bundle digest, witness head)
         -> PUBLISH
```

The post-commit compare is new in v0.10.1 (finding F10): memory is not
published until the durable bundle **and** the owner witness have been
re-opened and matched *after* the commit decision.

## Totality

Every boundary function returns a value plus typed findings and never raises:
`parse_bytes`, `read_object`, `read_records`, `open_policy`,
`sealed_custody_blockers`, `verify_decision`, `verify_witness`, `resolve`,
`projection`, `verify_and_load`, `append_event`, `reconcile`, `accounting`,
`validate_events`, and every `BundleStore` operation including
`version_dir`, `bundle_digest`, `read_bundle`, `stage`, `prepare`, `promote`,
`readback_matches`, `durable_commit` and `discard_version`.

This is measured, not asserted: `crash_probe()` feeds hostile input to every
one of them and counts escaping exceptions. v0.10 derived this counter from
failing rows, so it was structurally 0 in any passing run (finding F33).

## The invariant that outranks all Builder output

`structurally_verified` ≠ `acceptable`. While `KEY_CUSTODY_MODEL` is
`NOT_RATIFIED`, `acceptable` is `False` on every path, `AUTHORITY_EFFECT` is
`NONE` on every report, and no report may show an empty finding list while
acceptance is withheld (`V101-B18`).
