# GDM_V06_FAILURE_TO_FIX_MAPPING

MAPPED_AT: 2026-08-20T09:51:07Z
SOURCE: GDM_CONSUMPTION_BOUNDARY_V0_5_FAILURE_TAXONOMY.md (sha e78c529a...)
V05_FRESH_FAILURES_MAPPED: 16/16
V05_FRESH_FAILURES_REMEDIATED: 16/16
ROOT_CAUSE_CLUSTERS_REMEDIATED: 9/9

No two distinct failures are merged. Each keeps its Codex FAILURE_ID, QA case
id, primary domain and cluster, exactly as the taxonomy assigns them.

Builder evidence only — NOT Independent QA.

---

## 1. Case-by-case closure (16/16)

| FAILURE_ID | QA_CASE | PRIMARY_DOMAIN | CLUSTER | v0.5 ACTUAL | v0.6 MEASURED | REGRESSION |
|---|---|---|---|---|---|---|
| V05-FRESH-01 | STR-X02 | ENGINE_TRUST_BOUNDARY | RC-V06-01 | ALLOW:VALIDATED_CONSUMPTION | REJECT:NONEXACT_AUTHORITY_SELECTOR | V06-F01, STR-X02 |
| V05-FRESH-02 | STR-X03 | ENGINE_TRUST_BOUNDARY | RC-V06-01 | ALLOW:VALIDATED_CONSUMPTION | REJECT:NONEXACT_AUTHORITY_SELECTOR | V06-F02, STR-X03 |
| V05-FRESH-03 | SCOPE-M03 | PROVENANCE_VALIDATION | RC-V06-02 | ALLOW:VALIDATED_CONSUMPTION | REJECT:QA_RESULT_PATH_NOT_CANONICAL | V06-F03, SCOPE-M03, ADV-PATH-01..05 |
| V05-FRESH-04 | STATE-007 | AUTHORITY_STATE_MACHINE | RC-V06-03 | ALLOW:VALIDATED_CONSUMPTION | REJECT:BOUNDARY_STATE_TAMPERED | V06-F04, STATE-007 |
| V05-FRESH-05 | STATE-008 | P4_GATE | RC-V06-04 | ALLOW:P4_ENTRY_CRITERIA_MET | REJECT:BOUNDARY_STATE_TAMPERED | V06-F05, STATE-008 |
| V05-FRESH-06 | STATE-009 | P4_GATE | RC-V06-04 | ALLOW:P4_ENTRY_CRITERIA_MET | REJECT:BOUNDARY_STATE_TAMPERED | V06-F06, STATE-009, ADV-GOV-01/02 |
| V05-FRESH-07 | STATE-010 | ENGINE_TRUST_BOUNDARY | RC-V06-05 | ALLOW:VALIDATED_CONSUMPTION | NO_DECISION:AUDIT_SINK_UNTRUSTED (1 event) | V06-F07, STATE-010, ADV-SINK-01/02 |
| V05-FRESH-08 | STATE-011 | ENGINE_TRUST_BOUNDARY | RC-V06-05 | ALLOW:VALIDATED_CONSUMPTION | NO_DECISION:AUDIT_SINK_UNTRUSTED (1 event) | V06-F08, STATE-011, ADV-SINK-03 |
| V05-FRESH-09 | STATE-012 | ENGINE_TRUST_BOUNDARY | RC-V06-05 | ALLOW:FORGED_CORE (0 events) | REJECT:BOUNDARY_STATE_TAMPERED (1 event) | V06-F09, STATE-012, ADV-CNT-02 |
| V05-FRESH-10 | STATE-013 | AUTHORITY_STATE_MACHINE | RC-V06-06 | ALLOW:VALIDATED_CONSUMPTION | REJECT:BOUNDARY_STATE_TAMPERED | V06-F10, STATE-013, ADV-NEST-01 |
| V05-FRESH-11 | STATE-014 | AUTHORITY_STATE_MACHINE | RC-V06-06 | ALLOW:AUDIT_READ_LOGGED | REJECT:BOUNDARY_STATE_TAMPERED | V06-F11, STATE-014 |
| V05-FRESH-12 | STATE-015 | PROVENANCE_VALIDATION | RC-V06-02 | ALLOW:VALIDATED_CONSUMPTION | REJECT:BOUNDARY_STATE_TAMPERED | V06-F12, STATE-015, ADV-NEST-02 |
| V05-FRESH-13 | STATE-016 | PROVENANCE_VALIDATION | RC-V06-02 | ALLOW:VALIDATED_CONSUMPTION | REJECT:BOUNDARY_STATE_TAMPERED | V06-F13, STATE-016, ADV-SCOPE-02 |
| V05-FRESH-14 | STATE-017 | AUTHORITY_STATE_MACHINE | RC-V06-06 | ALLOW_DISPLAY_ONLY:NOT_EXECUTION_AUTHORITY_BANNER | REJECT:BOUNDARY_STATE_TAMPERED | V06-F14, STATE-017 |
| V05-FRESH-15 | STATE-018 | P4_GATE | RC-V06-04 | ALLOW:P4_ENTRY_CRITERIA_MET | REJECT:BOUNDARY_STATE_TAMPERED | V06-F15, STATE-018 |
| V05-FRESH-16 | AUTHZ-05 | TRANSPORT_ACCOUNTING | RC-V06-07 | returned "YES" | returns "UNKNOWN" | V06-F16, AUTHZ-05, ADV-AUTHZ-01 |

ENGINE_DEFECTS: 15/15 closed. TRANSPORT_ACCOUNTING defect: 1/1 closed.

## 2. Root-cause cluster closure (9/9)

| Cluster | Members | Minimum shared fix implemented | New regressions |
|---|---|---|---|
| RC-V06-01 selector exactness | V05-FRESH-01, 02 | one owner-held `exact_str` gate on consumer AND operation before any membership/hash/dispatch, then immutable role/operation policy | V06-F01/F02, ADV-CNT-01, full selector matrix in the Codex fresh suite |
| RC-V06-02 provenance fields and identity | V05-FRESH-03, 12, 13 | QA_RESULT_PATH scope/traversal/transport/store-hash binding + ALLOW postcondition; immutable authority-source policy; sealed repository normalizer | V06-F03/F12/F13, ADV-PATH-01..05, ADV-NEST-02, ADV-SCOPE-02 |
| RC-V06-03 scope reader mutable | V05-FRESH-04 | sealed scope value; tamper detection compares against an independent owner-held reference, not against a replaceable reader | V06-F04, ADV-ALIAS-01 |
| RC-V06-04 P4 inputs mutable | V05-FRESH-05, 06, 15 | sealed 7-criterion set, sealed governance capability, immutable untrusted-key deny policy; caller context can never supply P4 authority | V06-F05/F06/F15, ADV-GOV-01/02, ADV-ALIAS-02 |
| RC-V06-05 audit/decision dispatch mutable | V05-FRESH-07, 08, 09 | complete dispatch and capability registry sealed in one capsule; ALLOW contingent on an independently enforced event postcondition | V06-F07/F08/F09, ADV-SINK-01..03, ADV-CLASS-01/02 |
| RC-V06-06 role/operation policy globals mutable | V05-FRESH-10, 11, 14 | immutable owner-held role, write, audit and display policy; separate capabilities | V06-F10/F11/F14, ADV-NEST-01 |
| RC-V06-07 authorization state not type-exact | V05-FRESH-16 | exact built-in state normalization, UNKNOWN for every non-exact value, independent of engine policy | V06-F16, ADV-AUTHZ-01 |
| RC-V06-08 decision-to-write chain not event-bound | V06-TRANSPORT-AUTH-01, 02 | append-only hash-linked ledger; decision/attempt/success/branch/write are linked immutable events with identity, UTC timestamp and retry policy | ADV-LED-05/06/07/08, transport history replay |
| RC-V06-09 transport phase records incomplete | V06-TRANSPORT-ACCT-01 | final counters derived only from complete phase events; `NOT_MEASURED_PRE_TRANSPORT` kept as a stage marker, never relabelled a final zero | ADV-LED-09/10/11, ADV-MET-01 |

## 3. Why the closed suites did not catch these

Recorded from the Codex taxonomy, not re-derived:

- The 108/108 and 21/21 suites exercised shipped roles, operations and
  hostile strings **inside** binding/manifest/storage fields. They never
  replaced the authority-bearing selectors themselves, and never replaced a
  module-level dispatch name before calling the public API.
- The 27/27 and 25/25 prior suites attacked caller-supplied values and
  documents. They did not treat import-time module attributes as hostile
  mutable dispatch state.
- No prior suite ran a two-actor transport sequence with a failed attempt
  followed by a later success under a different actor.

Their passing results remain valid for their stated cases. v0.6 does not
weaken any of them; all are re-executed and still green.
