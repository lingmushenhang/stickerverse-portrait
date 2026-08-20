# GDM_V07_QA_HANDOFF

HANDOFF_STATUS: READY_FOR_CODEX_INDEPENDENT_QA
ROLE: BUILDER — no QA judgment, no self-approval.
ARCHITECTURE: COMBINED_TRUST_STATE_TRANSPORT_REDESIGN

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN
TRANSPORT: NOT AUTHORIZED — this package has not been transported.

## 1. Reproduce from nothing

```
cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.7/impl
python3 run_tests_v07.py           # everything: preserved + v0.6 + v0.7
python3 run_preserved_suite_v07.py # the 108-case suite alone
python3 transport_history_v07.py   # both persisted histories, measured

cd ../qa_harness
python3 run_fresh_qa_against_v07.py    # Codex 317-case fixture, unmodified
python3 run_prior_qa_against_v07.py    # prior 27 + additional 25
python3 run_v04_fixture_against_v07.py # Codex ORIGINAL 141-case fixture
```

Python 3 standard library only. No network. The harness redirects module
resolution via sys.modules and never edits a fixture: no caller input is
replaced with Builder-created truth (required handoff output 5).

To verify the persisted ledgers independently, in a fresh process:

```
python3 -c "import sys; sys.path.insert(0,'impl');
from transport_events_v07 import TransportEventLedger;
l=TransportEventLedger.load('transport_ledger/v06_transport');
print(l.ledger_hash(), l.hash_chain_intact(), len(l.events()))"
```

## 2. The seven required handoff outputs (section 8)

| # | Requirement | Artifact |
|---|---|---|
| 1 | frozen trust-state/decision schema | GDM_V07_TRUST_STATE_DECISION_SCHEMA.md |
| 2 | frozen transport event schema + lifecycle | GDM_V07_TRANSPORT_EVENT_SCHEMA.md |
| 3 | persisted ledger artifact + manifest + SHA | transport_ledger/{v05_incident,v06_transport}/ |
| 4 | fail-closed validator with explicit findings | transport_events_v07.validate()/load(); trust_transport_protocol_v07.reconcile() |
| 5 | clean independent-fixture package | qa_harness/ (fixtures untouched, sys.modules redirection only) |
| 6 | Builder report: facts/hypotheses/unknowns | GDM_V07_BUILDER_REPORT.md |
| 7 | Independent QA report + CEO gate | QA's own deliverable; the attack-matrix fixtures below are exposed for it |

## 3. Attack-matrix fixtures for QA (section 7)

Every area of the Codex matrix has a runnable Builder fixture QA can extend
or replace: decision binding (V7ADV-BIND-01..05), attempts (V07-TR-002,
V7ADV-ATT-01..04), timestamps (V07-TR-003, V7ADV-TIME-01..02), audit
(V07-TS-001, V7ADV-AUD-01..05), persistence (V07-TR-004, V7ADV-PER-01..05),
authority separation (V7ADV-AUTH-01..06). All accept no Builder adapter:
they call the public surface only.

## 4. Known evidence boundaries for QA to probe

1. MAX_ATTEMPT_LIMIT=100 is a Builder choice for "bounded"; revise at will.
2. The caller sink courtesy copy is kept for preserved-suite compatibility;
   the authoritative record is the sealed commitment store. Confirm the
   split is acceptable (AC-05 readback is the committed store).
3. The tag-based MANDATORY_AUDIT_SINK_BYPASS=1 (STATE-014) reading carried
   from v0.6 — confirm or overrule.
4. The commitment store grows for the process lifetime (no clear operation,
   by design). Confirm acceptable for a reference contract.
5. The v0.5 incident ledger intentionally FAILS validation (6 findings).
   That is the preserved history, not a v0.7 defect.

## 5. Stop boundary

```
PUSH = NO   MERGE = NO   EXTERNAL_WRITE = NO   P4 = FROZEN
AUTHORITY_PROMOTION = NO   PROVENANCE_CLOSURE = NO   SELF_APPROVAL = NO
TRANSPORT = NOT YET AUTHORIZED
```

FINAL_STATE: GDM_CONSUMPTION_BOUNDARY_V0_7_COMPLETE
INDEPENDENT_QA_REQUIRED
STOP_FOR_HUMAN_CEO
