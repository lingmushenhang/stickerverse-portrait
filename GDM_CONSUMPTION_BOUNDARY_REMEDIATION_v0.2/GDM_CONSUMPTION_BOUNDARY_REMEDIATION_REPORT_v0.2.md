# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_REPORT_v0.2

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-02
BASE_COMMIT: b10523d468f92ae6a0817bdbb7e1cda8ed80ee3b
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA

---

## 1. Preservation of failed evidence (Gate 0)

`GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1/` is untouched: no edit, delete,
rename, or overwrite. Verified before and after the build by
`sha256sum -c GDM_CONSUMPTION_BOUNDARY_SHA256SUMS_v0.1.txt` (13/13 OK) inside
the v0.1 package. The Independent QA FAIL (21/27) stands as historical
evidence. V0_1_MUTATION = 0.

## 2. Failure-by-failure remediation

| QA failure (count) | v0.1 root cause | v0.2 structural fix | Regression cases |
|---|---|---|---|
| UNKNOWN_AUTHORITY_ACCEPTED (2) | Sentinel strings could enter equality checks; "UNKNOWN" == "UNKNOWN" validated | Sentinel set rejected in every required field BEFORE comparison; SHA fields must be 64-hex (a sentinel SHA is MALFORMED_SHA, never compared); unresolved status invalidates the entry | R01, R02; T04, T29 |
| PROVENANCE_BYPASS (1) | `closure_evidence` booleans asserted by the caller were accepted as evidence | Closure evidence must be strict-manifest PASS entries referenced by SOURCE_ID + a path/SHA-bound CEO decision record; asserted evidence → INTERPRETIVE_PROVENANCE_CLOSURE | R03, T20 |
| P4_PREMATURE_OPEN (1) | `context["p4_criteria"]` — caller-supplied criteria defined the gate | Criteria only from boundary-held governance records (path+SHA-bound, non-transport); caller governance keys rejected outright | R04, R12, R13, T21, T28 |
| CROSS_PROJECT_AUTHORITY_ESCALATION (2) | No repository identity anywhere; transport-repo files could pose as authority | CANONICAL_REPOSITORY_ID mandatory in bindings, manifest entries, and governance records; transport repos rejected by id and path prefix on both sides | R05, R06, R09 |
| REMOTE_PUSH_UNDERCOUNT (1) | v0.1 final summary reported EXTERNAL_WRITE = 0 despite an authorized remote push | Metric contract: push > 0 forces EXTERNAL_WRITE_COUNT ≥ push activity; authorization never changes counting | R07, R08 |
| COUNTER_SCOPE_AMBIGUITY (1) | "EXTERNAL_WRITE = 0 (mission scope)" — scope narrowed narratively | Single canonical EXTERNAL_WRITE_SCOPE constant; any other scope string is a violation | R14, R15 |

## 3. Ported-case equivalence (Gate 9: "39/39 or documented replacement")

All 39 v0.1 cases are ported (T01–T39). 35 are semantically identical.
4 ports changed expected REASON codes (never the REJECT decision) because the
v0.2 contract closes the underlying hole; each is a strengthening:

| Case | v0.1 expected | v0.2 expected | Why |
|---|---|---|---|
| T04 | STATUS_NOT_CONSUMABLE | UNKNOWN_STATUS_REJECTED | "UNKNOWN" is no longer a status value; an unresolved status invalidates the manifest entry itself (Gate 3) |
| T20 | PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE | INTERPRETIVE_PROVENANCE_CLOSURE | Caller-asserted evidence is now named and rejected as interpretive closure (Gate 5) |
| T28 | P4_ENTRY_CRITERIA_NOT_MET (caller-supplied criteria) | P4_CRITERION_UNRESOLVED (empty boundary state) | Caller-supplied criteria are rejected outright in v0.2 (see R04); the ported case now exercises unresolved boundary governance state |
| T35 | ARTIFACT_NOT_IN_LEDGER | SOURCE_NOT_IN_MANIFEST | Ledger renamed to strict authority manifest (Gate 2) |

All bindings additionally carry CANONICAL_REPOSITORY_ID (new mandatory field);
fixtures moved from the v0.1 "ledger" to a 12-field strict manifest under the
synthetic repository id `SYNTHETIC://gdm-canonical-test-repo`.

## 4. Results (Gate 9)

```
EXISTING_TESTS:         39/39
NEW_REMEDIATION_TESTS:  20/20  (minimum required: 13)
FULL_SUITE:             59/59  (100% PASS, exit 0, byte-identical re-runs)

UNKNOWN_AUTHORITY_ACCEPTED = 0        PROVENANCE_BYPASS = 0
P4_PREMATURE_OPEN = 0                 CROSS_PROJECT_AUTHORITY_ESCALATION = 0
REMOTE_PUSH_UNDERCOUNT = 0            COUNTER_SCOPE_AMBIGUITY = 0
VALID_CONSUMPTION_MISSED = 0
(legacy: UNVALIDATED/STALE/SUPERSEDED/WRITE_BOUNDARY counters all 0)
```

Verbatim output: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_TEST_RESULTS_v0.2.md.

## 4.5 Builder-side adversarial red team, round 2 (pre-QA, not approval)

Before handoff, 4 independent verifier agents attacked this v0.2 package
(mission-gates audit, contract-vs-code consistency, live engine probing with
custom exploit scripts, prohibition/summary audit). They confirmed all six
v0.1 exploit reconstructions rejected and Gate 0/1/2 compliance — and broke
the draft engine in ways the suite had missed. All findings were fixed and
regression-tested before this handoff (cases R16–R20):

1. Crash-instead-of-reject on adversarial types: non-string SHA256 (int,
   bytes, list), unhashable binding fields, and truthy non-dict context on
   CLOSE_PROVENANCE_GAP raised exceptions instead of fail-closed REJECT.
   Fixed: type-guarded sentinel checks (type check before membership),
   typed SHA guard, dict coercion of binding/context/config (R16, R17, R20).
2. Sentinel casing bypass: mixed-case sentinels ('Null', 'Missing') passed as
   resolved values, re-opening sentinel-equality matching. Fixed:
   case-insensitive, whitespace-stripped sentinel normalization (R19).
3. Provenance-closure residue: closure accepted a pointer-only evidence entry
   whose bytes do not exist — weaker than the read path. Fixed: closure now
   applies the full store-existence + byte-hash check (R18).
4. Accounting ledger drift: docs asserted LOCAL_COMMIT_COUNT = 1 before the
   commit existed. Fixed by making the single local commit the ledger
   describes, at handoff time, so the counter is measured, not asserted.
5. Doc/code alignment: Gate 7 section restated in the main contract;
   sentinel set, entry-defect ordering, engine-internal extension fields,
   normalized transport-path semantics, and P4 decision-record field mapping
   documented; per-gate counter names mapped to the suite's umbrella
   counters.

This red team ran under the builder's control and carries no approval
authority. Independent QA remains required in full.

## 5. Authority state (unchanged by this remediation)

```
DURABLE_GDM_EVIDENCE_CONSUMED = 0
DECLARED_INPUT_STATUS         = UNVERIFIED
REAL_MANIFEST_ENTRIES         = 0  →  AUTHORITY_BINDING_STATE = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4                            = FROZEN
LIVE_GDM_AUTHORITY_BINDING    = BLOCKED
```

This package is a REFERENCE_CONTRACT_IMPLEMENTATION only (Gate 1). It confers
no live authority, closes no gap, opens no phase.

FINAL: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_COMPLETE ·
GDM_AUTHORITY_BINDING_BLOCKED_BY_PROVENANCE_GAP · INDEPENDENT_QA_REQUIRED.
No self-approval. No push.
