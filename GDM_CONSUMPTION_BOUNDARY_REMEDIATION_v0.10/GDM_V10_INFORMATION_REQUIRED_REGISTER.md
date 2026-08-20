# GDM v0.10 — Information Required Register

Handoff section 6 lists four decisions this package does **not** make. Each
is recorded here with the exact consequence of it remaining open, so no
reader can mistake Builder modelling for an owner decision.

## 1. Key custody model — `NOT_RATIFIED`

Required: ratify or continue withholding the key-custody model.
Current: withheld; disposition `FAIL_CLOSED`.
Consequence while open: `acceptable=true` is unreachable. Every verification
of a structurally valid artifact returns `structurally_verified=true`,
`acceptable=false`, `findings=['KEY_CUSTODY_NOT_RATIFIED']`.
Builder position: this is correct and must not be "fixed".

## 2. Production witness provider — `NOT NAMED`

Required: name and authorize the production witness provider, including its
durable monotonic and attestation guarantees.
Current: `FIXTURE_LOCAL_ONLY`; `WITNESS_PRODUCTION_AUTHORITY = NO`.
Consequence while open: the v0.10 witness service models the required
contract for QA only. It is a single-process, file-backed fixture. It must
not be presented as production authority in any downstream document.

## 3. Owner transaction authority — `NOT APPROVED`

Required: approve an authority that can make durable bundle publication and
witness advancement one commit protocol, or explicitly accept a documented
recovery protocol with the same invariants.
Current: v0.10 implements the second form — a documented protocol in which
the **witness commit is the single atomic decision point**, with roll-forward
when the witness decided the commit and roll-back when it did not.
Consequence while open: the protocol is Builder-modelled and QA-testable but
not owner-approved. It is described in the conformance report section 6 for
explicit acceptance or rejection.

## 4. Epoch lifecycle and decision-spend record — `NOT APPROVED`

Required: approve the epoch lifecycle and owner-issued decision-spend record
that makes cross-epoch reuse impossible.
Current: v0.10 implements a durable owner-held spend record keyed by
`(DECISION_ID, DECISION_NONCE)`, independent of any epoch's event file, with
fail-closed behaviour on corruption.
Consequence while open: the retention, rotation and custody of that spend
record are undefined at owner level. A spend record that can be deleted by
an unauthorized party would re-open cross-epoch replay; v0.10 cannot decide
who may hold or prune it.

---

None of these four decisions is made by this package, and none may be
inferred from a green Builder suite.

`STOP_FOR_HUMAN_CEO`
