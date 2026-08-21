# GDM v0.10.1 — Information Required Register

The four Human CEO decisions from Codex handoff section 6 remain **open**.
v0.10.1 answers none of them, and none may be inferred from a green suite.

## 1. Key custody model — `NOT_RATIFIED`

Consequence while open: `acceptable=true` is unreachable. Every verification
of a structurally valid artifact returns `structurally_verified=true`,
`acceptable=false`, `findings=['KEY_CUSTODY_NOT_RATIFIED']`.

**This is now true as stated.** In v0.10 the same sentence appeared while
module rebinding reached `acceptable=true` — see
`GDM_V10_1_AUTHORITY_BOUNDARY_CORRECTION_REPORT.md`. The claim is re-issued
here only because it was directly measured against the whole bypass family.

## 2. Production witness provider — `NOT NAMED`

Still `FIXTURE_LOCAL_ONLY`, `WITNESS_PRODUCTION_AUTHORITY = NO`. The v0.10.1
witness service models the required contract for QA only: single process,
file-backed. It must not be described as production authority downstream.

## 3. Owner transaction authority — `NOT APPROVED`

v0.10.1 implements the documented-protocol form: the **witness commit is the
single atomic decision point**, with roll-forward when the witness decided the
commit and roll-back when it did not, plus a post-commit re-comparison of the
active version, the bundle digest and the witness head before memory is
published. Builder-modelled and QA-testable; not owner-approved.

## 4. Epoch lifecycle and decision-spend record — `NOT APPROVED`

A durable owner-held spend record keyed by `(DECISION_ID, DECISION_NONCE)`,
independent of any epoch's event file, fail-closed on corruption. Retention,
rotation and custody of that record remain undefined at owner level: a spend
record deletable by an unauthorized party would re-open cross-epoch replay,
and v0.10.1 cannot decide who may hold or prune it.

---

## New item raised by this correction

**5. Residual in-process code replacement.** The sealed capsule makes data
rebinding ineffective and name rebinding detected, but pure Python cannot stop
an attacker who rewrites the capsule's compiled code. Closing that requires an
authority outside this process — which is the same requirement as decision 1.
Recorded so the boundary is not mistaken for total.

`STOP_FOR_HUMAN_CEO`
