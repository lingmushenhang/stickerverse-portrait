# GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.6

CONTRACT_VERSION: v0.6
STATUS: DRAFT_CANONICAL_CANDIDATE — INDEPENDENT_QA_REQUIRED
BASE: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.5 (carried forward except where stated)
ARCHITECTURE: COMBINED_ENGINE_AND_TRANSPORT_REDESIGN
ARCHITECTURE_AUTHORITY: CODEX INDEPENDENT QA
SOURCE_OBLIGATION: GDM_CONSUMPTION_BOUNDARY_V0_6_ARCHITECTURE_HANDOFF.md
  (sha256 cc348e7e2530c8fad1283412fd0ac4ef7ce206566f280be77687f335c6e2310a)
SOURCE_TAXONOMY: GDM_CONSUMPTION_BOUNDARY_V0_5_FAILURE_TAXONOMY.md
  (sha256 e78c529a4b4e8dbd5d3ed019bdb882772d7de1972498ade24df5c485b10f99d6)
PREPARED_AT: 2026-08-20T09:50:30Z
PREPARED_BY: CLAUDE_CODE_BUILDER (Mac local session)

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN

---

## 1. What changed, and why it had to be structural

The Codex v0.5 taxonomy enumerates 16 fresh failures. Fifteen are one
structural bug wearing fifteen costumes: **the v0.5 authority was closure-held
but closure-REACHED through mutable module names.** Replace the name and the
authority moves with it. The sixteenth is a transport-side type-exactness
defect. Separately, the v0.5 transport incident exposed two authority-chain
defects and one accounting-completeness defect that no code change to the
engine could repair.

v0.6 therefore changes two things at once, exactly as Codex decided.

### C-01 The sealed capsule (RC-V06-01, 02, 03, 05, 06)

Every authority reader, policy table, validator and dispatch function now
lives inside a single factory, `_seal()`. Inner functions reach one another
through closure cells, never through module globals. The module-level names
`_scope`, `_p4`, `_read_governance`, `_classify_sink`, `_decide_inner`,
`_sink_is_boundary_owned`, `normalize_repository_identity` and every policy
table are published decoys: rebinding them cannot change one instruction the
boundary executes.

Policies are owner-held immutable values (`frozenset`, `MappingProxyType`)
captured at seal time. A caller cannot add a role, grant a privilege, remove
a deny rule, or redefine an authority source.

### C-02 The integrity surface (closes STATE-012)

Sealing makes a rebinding **inert**; it does not make it **detected**. A
caller who replaces the decision core and then submits a valid request would
otherwise receive a legitimate ALLOW and could present it as the forged
core's output. The boundary therefore freezes a snapshot of every
authority-bearing module attribute at import and compares the live module
dictionary against it before every decision. Functions are compared by
identity, data policies by deep value. Any divergence is
`REJECT:BOUNDARY_STATE_TAMPERED` with exactly one mandatory audit event.

Deliberately EXCLUDED, by contract:

- `_SCOPE_SNAPSHOT` and `_P4_SNAPSHOT` — the contract states these are inert
  decoys, and Codex cases STATE-005/STATE-006 require that mutating them
  alone changes nothing.
- `decide` — replacing the public entry point is not a bypass. The caller is
  simply calling something else, and the QA adapters legitimately do so.

### C-03 Type-exact authority selectors (RC-V06-01)

`consumer` and `operation` are authority-bearing inputs. Both must be
`type(x) is str` **before** any membership, hash, comparison or dispatch.
A hostile subclass is `REJECT:NONEXACT_AUTHORITY_SELECTOR`.

### C-04 QA_RESULT_PATH is a validated evidence location (RC-V06-02)

`QA_RESULT_PATH` is now checked with the same rigor as every other path:
exact string, non-sentinel, not a transport path, no dot or empty segments,
and inside the owner-held canonical root. When the path resolves in the
supplied store, its bytes must hash to `QA_RESULT_SHA256`.

The byte relationship is enforced **when the field is resolvable**, which is
the condition Codex stated ("if that field is authoritative"). The scope,
traversal and transport checks are unconditional — a fixture that carries no
QA-result bytes gets no free pass on those. An independent postcondition
re-checks the path on every ALLOW, so counter 4 measures acceptance, not
detection.

### C-05 Type-exact authorization state (RC-V06-07)

`normalize_authorization` requires `type(value) is str` before membership.
Every non-exact or unrecognized value becomes `UNKNOWN`. This policy is
implemented independently of the engine so transport accounting stays
truthful even if the engine module is absent.

### C-06 The audit sink contract, superseded

v0.5 treated an untrusted sink as "unusable, therefore eventless". Codex
acceptance criterion 11 requires a single audit event **"where a sink is
available"**, and Codex cases STATE-010/STATE-011 measure it with a predicate
demanding `event_count == 1`.

v0.6 therefore records exactly one deterministic event into any **list-shaped**
sink while still returning the terminal `NO_DECISION:AUDIT_SINK_UNTRUSTED`.
A non-list sink is genuinely unwritable and remains eventless with
`NO_DECISION:MANDATORY_AUDIT_SINK_MISSING`.

This is a **strengthening**: one event must now be proven where none was
required. No decision string changes. It is recorded here as an explicitly
superseding contract change, per the Codex rule that closed values hold
"unless an explicitly superseding QA record explains a changed contract".

### C-07 Append-only transport event ledger (RC-V06-08, RC-V06-09)

See `GDM_V06_TRANSPORT_AUTHORITY_MODEL.md` and
`GDM_V06_TRANSPORT_EVENT_AND_ACCOUNTING_SPEC.md`.

## 2. Invariants preserved from v0.5

- CORE_SUITE 108/108, V04_FRESH_FAILURES 11/11, V05_REGRESSION 21/21.
- PRIOR_QA 27/27 and ADDITIONAL_PRIOR_QA 25/25, re-executed against v0.6
  from the original QA-owned fixtures rather than reported as UNKNOWN.
- The Codex ORIGINAL 141-case v0.4 fixture: 141/141, 0 bypass.
- UNHANDLED_INPUT_CRASH = 0, VALID_CONSUMPTION_MISSED = 0.
- Current temporal provenance counters 0; historical defects 2/2 superseded
  with their original values unchanged.
- Transport accounting: `REMOTE_PUSH_UNDERCOUNT` = 0 and
  `COUNTER_SCOPE_AMBIGUITY` = 0, both MEASURED. In v0.6 the
  branch-create and external-write totals are no longer undefined: they are
  derived from the append-only event ledger (see C-07), which is what the
  v0.5 `NOT_MEASURED_PRE_TRANSPORT` marker was waiting for.

## 3. Stated limits of protection

The sealed capsule defeats module-attribute rebinding, in-place policy
mutation, stale-handle mutation, and caller-supplied authority input. It does
**not** defend against an attacker who edits the source file or writes through
`function.__closure__[i].cell_contents`. That access is outside the Codex
threat model and unreachable by every probe in the taxonomy. It is stated
here rather than left as an implied guarantee.

## 4. Non-authority statement

This package is a REFERENCE_CONTRACT_IMPLEMENTATION. A green Builder suite,
a package SHA, a READY label, a remote branch, or a completed transport is
**evidence to inspect, not authority to consume**. It authorizes no merge, no
authority promotion, no provenance closure, no P4 opening, no production
integration, no canonical memory promotion, and no external contact.

FINAL_STATE: GDM_CONSUMPTION_BOUNDARY_V0_6_COMBINED_REDESIGN_COMPLETE
INDEPENDENT_QA_REQUIRED
STOP_FOR_HUMAN_CEO
