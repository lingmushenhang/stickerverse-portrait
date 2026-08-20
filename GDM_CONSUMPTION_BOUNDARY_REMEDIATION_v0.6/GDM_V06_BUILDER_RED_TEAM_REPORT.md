# GDM_V06_BUILDER_RED_TEAM_REPORT

PREPARED_AT: 2026-08-20T09:52:45Z
GATE: Codex Gate 10 — attack your own implementation
SUITE: `impl/v06_adversarial_cases.py` (42 cases)
BUILDER_FRESH_ADVERSARIAL: 42/42

Builder evidence only — NOT Independent QA.

---

## 1. Fresh Builder-discovered defect: V06-BUILDER-01

**This was a real bypass in the first v0.6 build. It is reported, not hidden.**

DEFECT_ID: V06-BUILDER-01

TITLE: public governance reader returned the live mutable state

DISCOVERED_BY: Builder red team, category "stale handles / mutable nested data"

WHAT HAPPENED: `_read_governance()` returned a reference to the live
`gov_state` dict. A caller could therefore write

    module._read_governance()["records"] = fake_records
    module._read_governance()["ceo"]     = fake_ceo
    module._read_governance()["store"]   = fake_store

and then call `OPEN_P4`. The measured result was
`('ALLOW', 'P4_ENTRY_CRITERIA_MET')` — P4 opened against caller-installed
governance that never passed through `install_boundary_governance`.

WHY THE NEW DEFENCES MISSED IT: the sealed capsule stops a caller from
**replacing** the reader, and the integrity surface detects it. Neither
applies here. The reader function was never replaced; only the object it
handed back was mutated. This is a genuinely different vector from
V05-FRESH-06 (STATE-009), which replaces the reader itself.

SEVERITY: CRITICAL — it re-opens the P4 gate that RC-V06-04 exists to close.

FIX: `read_governance()` now returns `copy.deepcopy(gov_state)`, and the
decision core reads the closure-held `gov_state` directly rather than through
the public view. A caller now holds an inert snapshot in both directions: it
can neither install authority nor downgrade installed authority.

REGRESSION: ADV-GOV-01 (cannot open P4 through the handle) and ADV-GOV-02
(cannot downgrade installed governance through the handle).

POST-FIX MEASUREMENT: `REJECT:P4_CRITERION_UNRESOLVED`; all preserved suites
re-run green afterwards.

## 2. Attack categories and results

Every Gate 10 category was exercised.

| Category | Cases | Result |
|---|---|---|
| object aliasing | ADV-ALIAS-01, 02, 03 | sealed scope and P4 views are immutable (TypeError on write); rebinding entries in the `_SEALED` dispatch table is inert because the public names were already bound |
| copy / deepcopy | ADV-GOV-01, 02; ADV-LED-04 | governance and ledger hand out deep copies; mutating a copy changes nothing |
| serialization / deserialization | ADV-LED-02, 03 | ledger events are canonically serialized for hashing; any rewrite or reorder breaks the chain |
| stale handles | ADV-GOV-01, 02; ADV-LED-04; ADV-SINK-02 | **found V06-BUILDER-01 here**; now closed. A copied sink is not the owned sink; a stale event handle cannot edit history |
| mutable nested data | ADV-NEST-01, 02 | in-place `ALLOWED_OPS["GDM_UI"].add(...)` and in-place edits to the invalid-authority map are detected by deep-value comparison |
| path substitution | ADV-PATH-01, 02, 03, 04 | QA result path outside root, prefix confusion, hash mismatch, and transport-tree path all reject |
| event reordering | ADV-LED-02 | hash chain intact before, broken after |
| duplicate event IDs | ADV-LED-01 | refused at append with `DUPLICATE_EVENT_ID` |
| replayed authorization | ADV-REPLAY-01, 02 | a valid binding does not authorize a different artifact or a different operation |
| attempt-ID collision | ADV-LED-01 | same mechanism as duplicate ids |
| success-without-attempt | ADV-LED-07 | unlinked, and contributes 0 to the successful-push total |
| branch-create-without-success | ADV-LED-08 | unlinked, and counted as its own external write rather than ignored |
| remote-observation-without-write | ADV-LED-09 | omission recorded; external write count stays 0 |
| truthy hostile objects | ADV-MAL-01; ADV-LED-12 | truthy non-dict manifest fails closed; hostile identities normalize to UNKNOWN |
| malformed dict/list/object inputs | ADV-MAL-01, 02, 03 | list-where-dict, hostile mapping key, and truthy non-dict all fail closed with one event and a healthy next call |
| counter undercount | ADV-LED-11 | attempt with no outcome fails `reconciles()` |
| counter double-count | ADV-LED-10 | two successes for one attempt still count one push |
| post-validation mutation | ADV-PMUT-01 | a manifest that mutates itself while being read cannot change the validated decision |
| wrong-scope authority | ADV-SCOPE-01, 02 | wrong root rejects; transport repository presence never escalates |
| later reauthorization | ADV-LED-05, 06 | forbidden retry is measured; a properly recorded later decision reconciles cleanly |
| failed-attempt preservation | ADV-LED-05 | the failure remains a terminal recorded fact |
| valid positive controls | ADV-PATH-05, ADV-SINK-02, ADV-ALIAS-01, ADV-MET-01 | valid consumption still succeeds; no safety rule was allowed to break a valid case |
| counter collection proof | ADV-CNT-01, 02 | the instruments actually increment; a zero is not a silent instrument |

## 3. Attacks that were tried and correctly failed to achieve anything

Recorded so Independent QA knows they were considered:

- Replacing `BoundaryAuditSink` and `_SINK_TOKEN` (ADV-CLASS-01/02) — both
  are watched; detected and failed closed.
- Subclassing `BoundaryAuditSink` (ADV-SINK-01) — the classifier requires the
  exact type, so a subclass is untrusted.
- Rebinding `_SEALED["decide"]` after import (ADV-ALIAS-03) — the public name
  was bound at import, so the table entry is decorative.
- Writing through the `MappingProxyType` scope and P4 views — TypeError.

## 4. Limit of this red team, stated plainly

This suite does not attack the Python object model itself. Writing through
`function.__closure__[i].cell_contents`, patching bytecode, or editing the
source file would defeat the sealed capsule, and nothing in a pure-Python
boundary can prevent that. It is outside the Codex threat model and outside
every probe in the v0.5 taxonomy. It is named here so the guarantee is not
overstated: v0.6 defeats **module-level and caller-level** authority
manipulation, which is the entire measured attack surface of the 16 failures.
