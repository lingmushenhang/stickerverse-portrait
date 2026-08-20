# GDM_V09_EVIDENCE_VERIFICATION_MODEL (frozen)

REQUIRED_HANDOFF_OUTPUTS: 2, 4, 5, 6, 7 of 10 (handoff section 9)
IMPLEMENTS: handoff 6.1, 6.3, 6.5, 6.6, 6.7, 6.8
IMPLEMENTATION: `impl/evidence_core_v09.py`, `impl/lifecycle_v09.py`,
`impl/parser_v09.py`, `impl/policy_v09.py`

FROZEN.

---

## 1. External current-head witness (6.1) — closes V09-LEDGER-001

v0.8 trusted the last checkpoint in the anchor file that shipped INSIDE the
transported directory, and made the expected head an optional caller
argument. A coherent rollback of events + checkpoint + anchor to a genuine
earlier signed prefix was accepted.

v0.9 obtains the head from `owner_context.current_head_witness(ledger_id,
epoch)` — owner-controlled, monotonic, OUTSIDE the artifact. The frozen
envelope is `LEDGER_ID, LEDGER_SCHEMA, LEDGER_EPOCH, ROOT_KEY_ID,
CHECKPOINT_DIGEST, LAST_SEQ, EVENT_COUNT, LAST_EVENT_DIGEST,
WITNESS_GENERATION, PREVIOUS_CHECKPOINT_DIGEST`.

Head binding is MANDATORY and CONJUNCTIVE — checkpoint digest, last seq,
event count, head digest and predecessor digest must all match, so a
same-length fork fails on digest even when the length agrees. A missing
witness is `status=UNKNOWN`, `acceptable=false`, `event_count=null`,
`EXPECTED_HEAD_UNAVAILABLE`, no exception (`V09AC-L01`).

The local `ANCHOR.jsonl` remains as a DIAGNOSTIC transport artifact. It is
never the trust root, and it is still parsed by the bounded parser so a
malformed copy is a typed `ANCHOR_MALFORMED` finding rather than silence.

## 2. Non-signing verification material (6.1)

The verifier receives an object exposing only `verify(digest, signature)`.
The signing capability lives with `OwnerSigner` and is never handed out.
`V09AC-L07` gives the suite the verification material AND artifact write
access and requires that changed bytes cannot be made acceptable.

## 3. Total bounded parser (6.3) — closes V09-PARSE-001

Every untrusted file passes `parser_v09` BEFORE any cryptographic or
semantic step: strict UTF-8; bounded bytes/records/depth/scalar/keys; one
JSON OBJECT per record (scalar, list and null top levels rejected);
duplicate keys rejected; non-finite numbers rejected; frozen exact key sets
and exact types. Nothing raises outward — `V09AC-M01` runs 6 malformation
classes across 3 files (18 probes) and requires a typed finding every time.

## 4. Lifecycle binding graph (6.5) — closes V09-BIND-001

| Phase | Enforced equations |
|---|---|
| `DECISION_BOUND` | complete snapshot present; fingerprint recomputed; tuple derived; one ID -> one immutable snapshot |
| `LOCAL_TRANSPORT_PREPARATION` | `CHECKOUT_SHA == TARGET_COMMIT`; `CLEAN_STATE == CLEAN`. The closed schema has NO package/manifest keys, so target identity has exactly ONE canonical source and a contradictory copy is structurally impossible |
| `PUSH_ATTEMPT` | owner-issued `ATTEMPT_ID` + `ATTEMPT_NONCE` + `ATTEMPT_INDEX`; unique; `ENDED_AT >= AT`; exactly one terminal outcome |
| `PUSH_FAILURE` / `PUSH_SUCCESS` | resolve one prior attempt in the same ledger/epoch/decision/tuple; exactly one terminal outcome; success commit `== TARGET_COMMIT` |
| `PUSH_SUCCESS` | `REMOTE_REF ==` the canonical ref derived from bound remote/branch — no alias, no alternate form |
| `REMOTE_BRANCH_CREATION` | `SUCCESS_ID` resolves exactly one EARLIER, UNUSED success with identical binding; result SHA and ref equal the target |
| `REMOTE_OBSERVATION` | `BRANCH_EVENT_ID` resolves one earlier unused branch event with identical binding; observed SHA/ref equal the target; `READ_ONLY is True` |
| `QA_CONSUMPTION` | observation resolves through the prior same-binding chain; consumed commit/package/manifest equal the target; `AUTHORITY_BINDING_STATUS == BLOCKED` |

`resolve()` rejects nonexistent, future-sequence, wrong-type, cross-ledger,
cross-epoch, cross-decision, cross-target and already-consumed references —
each a hard typed finding, never a neutral omission.

The SAME validator runs at append and at persisted replay (handoff 6.4), so
writer-time validation is never mistaken for acceptance evidence.

## 5. Trusted time (6.6) — closes V09-TIME-001

Trusted now and skew come from the owner context only. Absence of either is
`CLOCK_POLICY_UNAVAILABLE` and fail-closed — process time is never
consulted. Enforced:

```
ISSUED_AT <= VALID_FROM < VALID_UNTIL
ISSUED_AT  <= TRUSTED_NOW + MAX_FUTURE_SKEW
VALID_FROM <= EVENT.AT < VALID_UNTIL        (half-open, PROPOSED)
EVENT.AT <= EVENT.RECORDED_AT
EVENT.RECORDED_AT <= TRUSTED_NOW + MAX_FUTURE_SKEW
prior causal AT <= later causal AT
prior causal RECORDED_AT <= later causal RECORDED_AT
```

`V09AC-T01` tests the exact boundary (now+skew passes) and one second beyond
(rejected). `V09AC-T04` isolates the window equation with a PAST timestamp so
no skew finding can mask it.

Honest note: `FUTURE_TIMESTAMP:AT` cannot be reached in isolation, because
`AT <= RECORDED_AT` forces any beyond-skew `AT` to carry a beyond-skew
`RECORDED_AT` too. It is retained as defence in depth and documented as such
rather than counted as an independently reachable finding.

## 6. Transactional writer (6.7) — closes the partial-append half of V09-PARSE-001

```
VALIDATE intent (nothing mutated)
  -> STAGE into a temp dir
    -> DURABLY COMMIT (publish witness, os.replace the files)
      -> REOPEN through verify_and_load
        -> COMPARE count, head digest, checkpoint digest, canonical bytes
          -> PUBLISH (the first and only mutation of in-memory state)
```

Any failure leaves the prior committed snapshot current and event IDs,
request IDs, sequence, count and head digest exactly as before —
`state_fingerprint()` exists so a test can assert it. `V09AC-R03` injects
rejected intents and semantic rejects and requires no advance plus a
successful next call with no process restart.

## 7. Authority separation (6.8)

`acceptable=true` means acceptable TRANSPORT EVIDENCE only. Every report
returns `AUTHORITY_EFFECT=NONE`, `LIVE_GDM_AUTHORITY_BINDING=BLOCKED`,
`ROOT_AUTHORITY_PROVENANCE_GAP=YES`, `P4=FROZEN`. No verified snapshot,
witness, signature, QA PASS, branch, package hash or transport record binds
live GDM authority, closes root provenance, or opens P4.
