# GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.8

CONTRACT_VERSION: v0.8
STATUS: DRAFT_CANONICAL_CANDIDATE — INDEPENDENT_QA_REQUIRED
BASE: v0.7 (carried forward except where stated)
ARCHITECTURE: COMBINED_EVENT_IDENTITY_AND_LEDGER_REDESIGN
ARCHITECTURE_AUTHORITY: Codex v0.8 Architecture Handoff
SOURCE_OBLIGATION: CODEX_GDM_CONSUMPTION_BOUNDARY_V08_ARCHITECTURE_HANDOFF.md
  (sha256 9673d3cc9b606ecbadf1198ebcce352a62932419bdc208f6661eb06b7ec49d65)
PREPARED_AT: 2026-08-20T11:48:23Z
PREPARED_BY: CLAUDE_CODE_BUILDER (Mac local session)

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN
TRANSPORT_EVIDENCE != GDM_AUTHORITY

---

## 1. What v0.8 changes

Codex found the two v0.7 failures interdependent (an authenticated ledger can
preserve wrong binding; complete binding on a forgeable ledger is worthless),
so v0.8 rebuilds the transport/evidence trust core under a NEW ledger
namespace. The engine's consumption-boundary authority, P4, and the direct
authority-separation boundary are carried forward unchanged.

### C-01 Authenticated ledger (V08-LEDGER-001, handoff 5)
The trust root is an owner-signed (HMAC under a pinned root key), anchored,
append-only CHECKPOINT over (LEDGER_ID, EPOCH, seq interval,
LAST_EVENT_DIGEST, count, schema, key id) with predecessor linkage — NOT the
JSONL bytes. A full-artifact rewrite cannot forge the signature; deletion or
truncation leaves the anchored interval unsatisfiable → fail-closed. See
GDM_V08_LEDGER_SCHEMA.md (frozen).

### C-02 Complete decision binding (V08-BIND-001, handoff 6.2, 7.2)
A complete binding envelope is mandatory on EVERY event; a missing member is
MISSING_DECISION_BINDING (never skipped). Result fields must equal the bound
target. The event digest binds LEDGER_ID/epoch, so copied events are not
portable. See GDM_V08_EVENT_SCHEMA.md (frozen).

### C-03 Replay prevention (V08-REPLAY-001, handoff 8)
Single-field and omitted-field replays are refused at append or measured at
verify; DECISION_ID reuse with a changed snapshot is DECISION_SNAPSHOT_ALTERED;
cross-ledger/epoch copies fail on identity + checkpoint. DECISION_REPLAY_ACCEPTED = 0.

### C-04 Carried invariants
Timestamp semantic profile (handoff 9), audit commitment store immutability
(handoff 10), transport≠authority (handoff 4), and every v0.5/v0.6/v0.7
closed suite are preserved and re-measured, not weakened.

## 2. Fresh Builder-discovered defect (recorded, not hidden)

V08-BUILDER-01: a first cut computed the event digest over only the fields the
Codex 5.2 formula names literally, leaving ACTOR_ID/ACTOR_ROLE/AT/RECORDED_AT
uncommitted, so rewriting ACTOR_ROLE produced an identical head digest and
verify() accepted the modified ledger — the exact V08-LEDGER-001 failure.
Fixed by committing the complete envelope. Regression V08AC-01. A second
internal gap (TARGET_TUPLE tamperable independently of the fingerprinted
fields) was caught by v08_bind_001 before ship and closed with a derived-tuple
equality check.

## 3. Stated limits

The authenticated root defeats artifact rewrite, anchor forgery, deletion and
cross-ledger copy for an attacker who does not hold ROOT_KEY. It does not
defend against reading this process's memory, editing this source, or holding
the key — the key-custody decision is an explicit Human-CEO unknown
(handoff 13). Stated, not implied away.

## 4. Non-authority statement

REFERENCE_CONTRACT_IMPLEMENTATION only. A green suite, package SHA,
authenticated ledger, or remote branch is evidence to inspect, not authority
to consume. Nothing here authorizes merge, push, authority promotion,
provenance closure, P4 opening, production integration, canonical memory
promotion, or external contact.

FINAL_STATE: GDM_CONSUMPTION_BOUNDARY_V08_COMPLETE
INDEPENDENT_QA_REQUIRED
STOP_FOR_HUMAN_CEO
