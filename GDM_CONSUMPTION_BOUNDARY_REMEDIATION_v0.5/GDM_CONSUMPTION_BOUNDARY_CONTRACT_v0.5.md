# GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.5

CONTRACT_VERSION: v0.5
STATUS: DRAFT_CANONICAL_CANDIDATE — INDEPENDENT_QA_REQUIRED
BASE: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.4 (unchanged except where stated)
SOURCE_OBLIGATION: Codex GDM_CONSUMPTION_BOUNDARY_V0_5_REMEDIATION_HANDOFF.md

CORRECTION: GDM_CONSUMPTION_BOUNDARY_V05_PRETRANSPORT_INTEGRITY_CORRECTION_01
CORRECTED_AT: 2026-08-20T06:06:10Z
CORRECTION_SCOPE: pre-transport integrity only; no implementation behaviour,
  no test case, no counter value, and no live authority state was changed.
CORRECTION_ITEMS: defect 4 (unmeasured transport counters withdrawn).

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN

---

## 1. Scope of the v0.5 delta

v0.5 changes exactly five behavioural rules and adds one record-level
correction. Everything else in the v0.4 contract is carried forward
unchanged, including all reason codes, all consumer/operation tables, and
the transport-accounting model.

### C-01 Audit sink trust is a capability, not a token (V05-RC-01)

A sink is trusted **only** if the boundary itself created it. Trust is
decided by identity membership in a closure-held capability registry that no
consumer can name or write to. The instance attributes `scope` and
`_boundary_token` are retained for compatibility but are **inert**:

- A directly constructed `BoundaryAuditSink` carrying a token copied from a
  legitimate sink is **untrusted** (`NO_DECISION:AUDIT_SINK_UNTRUSTED`).
- A sink whose `scope` object claims equality with everything is
  **untrusted**; scope is compared type-exact, after the registry check, so
  a hostile `__eq__` is never consulted for authority.

### C-02 Mandatory audit writes require positive acknowledgement (V05-RC-01)

An authoritative decision requires exactly one **positively acknowledged**
event write. The boundary-owned write path is `list.append`, which returns
`None`. A write is acknowledged only if all three hold:

1. the append call returned exactly `None`;
2. the sink length increased by exactly one;
3. the last element is the identical event object.

A trusted sink that appends and then returns `False` therefore performs a
**failed** mandatory write -> `NO_DECISION:AUDIT_SINK_WRITE_FAILED`, never
`ALLOW`. A raising or silently dropping write is likewise terminal.

### C-03 Container keys must be type-exact safe primitives (V05-RC-02)

Before any mapping is reconstructed or looked up, every key is checked with
a type-exact policy (`str`, `int`, `bool`, `bytes`, `float`, `None`, or an
exact tuple of those). Checking `type()` never invokes `__hash__` or
`__eq__`, so a hostile key is refused **before** it can execute. A hostile
key yields the deterministic result `REJECT:UNSAFE_CONTAINER_KEY_TYPE` with
exactly one mandatory audit event.

### C-04 One type-exact policy for authoritative strings (V05-RC-03)

`STATUS`, `AUTHORITY_SOURCE`, `SHA256`, and every other authoritative
string field must satisfy `type(value) is str` **before** set membership,
regex, path, comparison, or hashing. A `str` subclass is never an
authoritative string, even when its content is valid. A final acceptance
gate re-checks the validated binding as defence in depth.

### C-05 Canonical scope and P4 criteria are non-rebindable (V05-RC-04/05)

The authoritative canonical scope and the real seven-criterion P4 set live
in a **closure-held vault** captured at import. The module attributes
`EXPECTED_SCOPE`, `_SCOPE_SNAPSHOT`, `P4_CRITERIA` and `_P4_SNAPSHOT` are
public documentation and decoys; none is ever read for authority.
Replacing the public and the private names **together** cannot redefine
authority, and the resulting divergence is detected as
`REJECT:BOUNDARY_STATE_TAMPERED`. `OPEN_P4` iterates the vault, never a
caller-replaced criterion set.

### C-06 Global fail-closed exception boundary

No input may escape `decide()` as an interpreter exception. Any
unanticipated exception becomes `REJECT:UNHANDLED_INPUT_FAIL_CLOSED` and
still records exactly one mandatory audit event. A caught exception is
**never** silently reclassified as a safe reject: it is an audited,
deterministic, non-authoritative result.

### C-07 Temporal provenance records (V05-RC-06)

Record-level only; no code change. Historical records are preserved and
superseded, never rewritten. See `temporal_provenance/`.

---

## 2. Invariants preserved from v0.4

- The 108-case builder suite passes unchanged (59 + 20 + 29).
- The 15 named v0.3 failure vectors remain separately closed.
- The seven exception vectors E-01..E-07 remain fail-closed.
- Transport accounting is unchanged. Of the four transport counters named
  by the Codex acceptance gate, only two are defined and measured by this
  package:
  - `REMOTE_PUSH_UNDERCOUNT` = 0 — MEASURED. Emitted by
    `write_accounting_v05.validate_metrics()`; asserted present by cases
    R07, XM1, XM2 and asserted absent by R15, X58, XM3, XM4, XM5.
  - `COUNTER_SCOPE_AMBIGUITY` = 0 — MEASURED. Emitted by the same
    validator; asserted present by case R14 and asserted absent by R07,
    R15, X58, XM1-XM5.
  - `REMOTE_BRANCH_CREATE_UNDERCOUNT` — **NOT_MEASURED_PRE_TRANSPORT**.
  - `EXTERNAL_WRITE_UNDERCOUNT` — **NOT_MEASURED_PRE_TRANSPORT**.

  The Codex authority (`GDM_CONSUMPTION_BOUNDARY_V0_4_FAILURE_TAXONOMY.md`
  section 9 and item 16; `GDM_CONSUMPTION_BOUNDARY_V0_5_REMEDIATION_HANDOFF.md`
  section 5 and acceptance item 21) names
  `REMOTE_BRANCH_CREATE_UNDERCOUNT` and `EXTERNAL_WRITE_UNDERCOUNT` as
  required-zero values but does **not** define an incrementing condition or
  predicate for either one. `write_accounting_v05.py` accordingly emits no
  such violation code, and no case in any v0.5 suite measures either
  counter. Any earlier v0.5 statement that these two counters "remain 0"
  was an unmeasured assertion and is withdrawn.
  **INDEPENDENT_QA_REQUIRED**: Independent QA must define the exact
  semantics and measure both counters before they may be reported as zero.
- `VALID_CONSUMPTION_MISSED = 0`. No safety rule was allowed to make a valid
  consumption fail in order to hide a negative-case bypass.

## 3. Non-authority statement

This package is a REFERENCE_CONTRACT_IMPLEMENTATION. A green Builder suite,
a package SHA, a completed transport, or a READY label is **evidence to
inspect, not authority to consume**. It does not authorize merge, authority
promotion, provenance closure, P4 opening, production integration, canonical
memory promotion, or external contact.
