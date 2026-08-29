# Spec 06 — Lifecycle, transitions and the CEO principal

**Status:** `SHADOW_REFERENCE_ONLY`. `EXECUTED` means `SIMULATED_EVIDENCE_ONLY`.

```
DISCOVERED → OBSERVED → DRAFTED → CEO_REVIEW_REQUIRED
          → APPROVED_FOR_SINGLE_ACTION → EXECUTED → VERIFIED
```

Every edge requires the exact prior state **and** the exact expected version.
Versions are strictly monotonic and advance by exactly one per committed edge.
A stale, high, or mistyped expected version is `STATE_VERSION_MISMATCH`.

## Two independent gates, and which one is load-bearing

The per-operation state precondition and the service-owned `_LEGAL_EDGES` table
each enforce the sequence. Mutation testing measures that the **precondition**
is load-bearing on the lifecycle path and the **edge table** is masked there —
the v0.3 `V03-MK-TRANSITION-GRAPH` finding, re-measured and unchanged. The edge
table *is* load-bearing for evidence, where it validates the `PRE_STATE`/
`POST_STATE` a record claims. Both facts are reported; neither is dressed up.

## The CEO principal

`CEO_AUTH = HMAC(owner_key, {CEO_APPROVE, LIFECYCLE_ID, STATE_VERSION})`.

The owner key lives in the supervisor's key custody at 0600. It is not in the
store, not in the caller ticket, and not on any caller-reachable path; the
caller transports an opaque string produced outside its process. The
authenticator is bound to one lifecycle at one version, so it cannot be moved
to another lifecycle or replayed at another version.

In production this derivation moves behind a KMS/HSM (handoff §9D). This
reference keeps the **custody separation** without inventing a provider.

## Single use

An approval is bound to one lifecycle (`UNIQUE` in the schema), spendable once,
and scope-checked at execution against nine fields including the policy digest
and the owner process identity. A capability is separately issued, separately
spent, and scope-checked against seven fields including the adapter registry
digest.

## Classification

The verb vocabulary is closed **inside the service**. Unknown verbs are refused
at `DISCOVER`, before any lifecycle exists. Prohibited verbs (post, publish,
send, purchase, payment, contract, delete, account change — and any verb
*containing* such a token) are classified `PROHIBITED` and can never be
approved or executed.
