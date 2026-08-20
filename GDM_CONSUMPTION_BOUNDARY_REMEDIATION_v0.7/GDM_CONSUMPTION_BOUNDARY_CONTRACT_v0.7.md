# GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.7

CONTRACT_VERSION: v0.7
STATUS: DRAFT_CANONICAL_CANDIDATE — INDEPENDENT_QA_REQUIRED
BASE: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.6 (carried forward except where stated)
ARCHITECTURE: COMBINED_TRUST_STATE_TRANSPORT_REDESIGN
ARCHITECTURE_AUTHORITY: CODEX V0.7 ARCHITECTURE HANDOFF
SOURCE_OBLIGATION: GDM_CONSUMPTION_BOUNDARY_V07_ARCHITECTURE_HANDOFF.md
  (sha256 154364f30cb2e6801ec9c370a4154739fb6627b1115f5a29082f92cef576de8d)
PREPARED_AT: 2026-08-20T10:57:42Z
PREPARED_BY: CLAUDE_CODE_BUILDER (Mac local session)

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN
TRANSPORT_EVIDENCE != GDM_AUTHORITY (required invariant, enforced)

---

## 1. What v0.7 changes

The Codex v0.6 QA report measured five failures crossing the
trust-state/transport boundary. v0.7 changes both sides at once, per the
mandated combined route. Reason codes, policies and behaviour outside these
six domains are carried forward from v0.6 unchanged.

### C-01 Immutable transport event ledger (V07-AC-01)
Events are hash-chained with verified sequence numbers; append is the only
write operation; reads are deep copies. Reordering, rewriting, deleting a
failure, or tampering persisted bytes breaks the chain or the file hashes
and is detected — in memory and on reload.

### C-02 Decision binding (V07-TR-001, V07-AC-02)
Decisions are immutable snapshots with a canonical fingerprint over
(decision_id, remote, branch, target_commit, target_parent, package_sha,
manifest_sha, action_scope, attempt_limit, retry_policy). Every downstream
phase carries the fingerprint and the target tuple; comparison is canonical
and type-strict; any single-field replay is measured
(TARGET_TUPLE_MISMATCH / DECISION_SNAPSHOT_ALTERED) and the chain never
validates. See GDM_V07_TRUST_STATE_DECISION_SCHEMA.md (frozen).

### C-03 Attempt accounting (V07-TR-002, V07-AC-03)
ATTEMPT_LIMIT is a strict bounded int (1..100). "UNLIMITED", bools, numeric
strings, floats, missing and mutable substitutes authorize ZERO attempts,
fail closed, and are measured (NONEXACT_ATTEMPT_LIMIT). Counts derive only
from events; a disagreeing summary is a measured failure, never repaired.

### C-04 Timestamp validation (V07-TR-003, V07-AC-04)
Time is a semantic type: exact profile string, strict UTC parse with
calendar and clock validation, canonical round-trip, lifecycle chronology
checks. 2026-99-99T99:99:99Z is rejected; an invalid time becomes the
explicit UNKNOWN (measured), never accepted, never guessed.

### C-05 Audit sink immutability (V07-TS-001, V07-AC-05)
Write authority moved inside the boundary: every authoritative decision is
committed to a sealed append-only AUDIT COMMITMENT STORE (RECORD_SEQ,
PREV_HASH, RECORD_HASH, REQUEST_FINGERPRINT, decision, reason) with a
readback acknowledgement; failure is NO_DECISION:AUDIT_PERSISTENCE_FAILED,
never ALLOW. The caller sink remains a courtesy copy for compatibility;
clearing it, mutating events, reordering, copies, deepcopies, pickle
round-trips and stale references leave the committed evidence byte-for-byte
unchanged. No reset/clear/delete operation exists. The published
`_decide_inner` name is now a guard (handoff 5.5): the sealed core is
reachable only through decide().

### C-06 Trust/state lifecycle protection (RC-05, handoff 5.1)
One owner-held joint protocol, trust_transport_protocol_v07.reconcile():
exact target binding, pre-existing authority, DURABLE evidence (an
unpersisted ledger is UNKNOWN history and is never "acceptable"), and
fail-closed reconciliation. Its authority surface is degenerate by
construction: AUTHORITY_EFFECT is the constant NONE and
LIVE_GDM_AUTHORITY_BINDING the constant BLOCKED for every input.

### C-07 Persisted ledger artifacts (V07-TR-004, V07-AC-06)
The package ships the durable ledgers under transport_ledger/: the v0.5
incident (defects preserved as measured findings — the unauthorized retry
and the absent attempt timestamps are NOT repaired) and the v0.6 transport
(complete chain). Both verify by fresh-process readback.

## 2. Invariants preserved (measured, not asserted)

CORE_SUITE 108/108; V04_FRESH 11/11; V05_REGRESSION 21/21;
V06_FAILURE_REGRESSION 16/16; v0.6 red team 42/42; PRIOR_QA 27/27;
ADDITIONAL_PRIOR_QA 25/25; Codex fresh 317/317 (bypass 0); Codex original
v0.4 fixture 141/141; UNHANDLED_INPUT_CRASH 0; VALID_CONSUMPTION_MISSED 0;
temporal provenance current 0 / historical 2/2 superseded unchanged.
The v0.6 failure evidence is not rewritten as a v0.7 success: the v0.6 QA
FAIL judgment stands in the audit record, and the five failures are closed
by NEW code measured by NEW regressions.

## 3. Stated limits

The sealed capsule still does not defend against source editing or
__closure__ cell writes (outside the Codex threat model). The persisted
ledger detects tampering; it cannot prevent deletion of the entire artifact
directory — a missing ledger is UNKNOWN history, which is itself a
fail-closed state under C-06.

## 4. Non-authority statement

REFERENCE_CONTRACT_IMPLEMENTATION only. A green Builder suite, package SHA,
persisted ledger, reconciled protocol report, or remote branch is evidence
to inspect, not authority to consume. Nothing here authorizes merge, push,
authority promotion, provenance closure, P4 opening, production
integration, canonical memory promotion, or external contact.

FINAL_STATE: GDM_CONSUMPTION_BOUNDARY_V0_7_COMPLETE
INDEPENDENT_QA_REQUIRED
STOP_FOR_HUMAN_CEO
