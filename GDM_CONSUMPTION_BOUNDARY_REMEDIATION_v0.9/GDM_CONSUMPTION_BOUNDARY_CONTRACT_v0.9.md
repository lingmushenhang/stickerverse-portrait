# GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.9

CONTRACT_VERSION: v0.9
STATUS: DRAFT_CANONICAL_CANDIDATE — INDEPENDENT_QA_REQUIRED
ARCHITECTURE: TARGETED_EVIDENCE_TRUST_CORE_REDESIGN
ARCHITECTURE_AUTHORITY: Codex v0.9 Architecture Handoff
SOURCE_OBLIGATION: CODEX_GDM_CONSUMPTION_BOUNDARY_V09_ARCHITECTURE_HANDOFF.md
  (sha256 99f1df48ac79579b5b1437da4f5e09641bd4a8dd5af80c5e65218e6fa6a8b97d)
PREPARED_AT: 2026-08-20T13:23:45Z
PREPARED_BY: CLAUDE_CODE_BUILDER (Mac local session)

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN
TRANSPORT_EVIDENCE != GDM_AUTHORITY

---

## 1. Scope

A targeted rebuild of the transport/evidence trust core in a NEW namespace.
Live GDM authority, P4 and the authority-separation boundary are unchanged.
v0.8 is frozen historical evidence of a failed candidate and is never
migrated (handoff 5, 8).

## 2. The six changes

- **C-01 External witness (6.1)** — freshness comes from an owner-controlled
  monotonic witness outside the artifact; head binding is mandatory and
  conjunctive. Closes V09-LEDGER-001.
- **C-02 One verified snapshot (6.2)** — `verify_and_load` returns a single
  immutable `VerifiedLedgerSnapshot` built from the exact verified bytes; no
  API accepts caller-owned events. Closes V09-SOURCE-001.
- **C-03 Total bounded parser (6.3)** — every untrusted file parsed under
  strict limits; nothing raises outward; unverifiable count is null, never 0.
  Closes half of V09-PARSE-001.
- **C-04 Complete commitment + closed schemas (6.4, 6.5)** — the digest
  covers every authoritative field including `REQUEST_ID`; per-event schemas
  are closed; every cross-event reference must resolve to one earlier
  unused same-binding event. Closes V09-BIND-001 and V09-REPLAY-001.
- **C-05 Trusted time (6.6)** — owner clock and skew, full equation set,
  fail-closed when absent. Closes V09-TIME-001.
- **C-06 Transactional writer (6.7)** — validate, stage, commit, reopen,
  compare, publish. No partial state on failure. Closes the rest of
  V09-PARSE-001.

## 3. The policy gate — read this before reading any green result

**UPDATED BY THE HUMAN CEO POLICY FREEZE** (see
`GDM_V09_HUMAN_CEO_POLICY_FREEZE.md`). Five decisions are now recorded:
witness = FIXTURE_LOCAL_ONLY (no production authority), clock = EXPLICIT_
REQUIRED, skew = 300, validity = SINGLE_USE (replacing the proposed
half-open interval), canonical ref = refs/heads/<branch>. Key custody is
recorded NOT_RATIFIED / FAIL_CLOSED and is now the SOLE remaining blocker.

Six of the seven Human CEO decisions in handoff 11 are UNRECORDED. This
contract does not invent them: each is a mandatory injected parameter with
no default, and its absence is a typed fail-closed finding. Under an
unratified policy `acceptable` is always false with `POLICY_NOT_RATIFIED`,
regardless of how sound the artifact is.

`structurally_verified` and `acceptable` are therefore separate fields. The
mechanism being complete is not the same as the owner having decided, and
v0.9 keeps that distinction visible in every report. See
`GDM_V09_INFORMATION_REQUIRED_REGISTER.md`.

## 4. Stated limits

The externally witnessed root defeats coherent rollback, fork, artifact
rewrite and cross-ledger copy for an attacker who does not hold the signing
key and cannot move the owner witness. It does not defend against an
attacker who holds the key, controls the witness service, edits this source,
or reads this process's memory. Key custody and the canonical witness
provider are exactly the unrecorded CEO decisions above.

## 5. Non-authority statement

REFERENCE_CONTRACT_IMPLEMENTATION only. A green suite, package SHA, verified
snapshot, witness or transport record is evidence to inspect, not authority
to consume. Nothing here authorizes merge, push, external write, authority
promotion, provenance closure, P4 opening, production integration or
canonical memory promotion.

FINAL_STATE: GDM_CONSUMPTION_BOUNDARY_V09_COMPLETE
INDEPENDENT_QA_REQUIRED
STOP_FOR_HUMAN_CEO
