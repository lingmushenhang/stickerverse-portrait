# GDM_V08_QA_HANDOFF

HANDOFF_STATUS: READY_FOR_CODEX_INDEPENDENT_QA
ROLE: BUILDER — no QA judgment, no self-approval.
ARCHITECTURE: COMBINED_EVENT_IDENTITY_AND_LEDGER_REDESIGN

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN
TRANSPORT: NOT AUTHORIZED — this package has not been transported.

## 1. Reproduce from nothing

```
cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.8/impl
python3 run_tests_v08.py              # everything: preserved + v0.6/07 + v0.8
python3 run_preserved_suite_v08.py    # the 108-case suite alone
python3 transport_history_v08.py      # build + persist + verify the reference ledger

cd ../qa_harness
python3 run_fresh_qa_against_v08.py       # Codex 317-case, unmodified
python3 run_prior_qa_against_v08.py       # prior 27 + additional 25
python3 run_v04_fixture_against_v08.py    # Codex ORIGINAL 141-case
```

Independent verification of the authenticated ledger in a FRESH process,
with the pinned reference key and no Builder object:

```
python3 -c "import sys; sys.path.insert(0,'impl');
import ledger_v08 as L, transport_history_v08 as H;
r = L.verify('reference_ledger', H.LEDGER_ID, H.EPOCH, H.REFERENCE_KEY,
             H.REFERENCE_KEY_ID, 0, 5);
print(r['acceptable'], r['event_count'], r['findings'])"
```

## 2. The QA attack surface (handoff section 11, no Builder truth)

Every V08-AC case is a runnable fixture in impl/v08_adversarial_cases.py that
calls only the public writer/verifier/protocol. QA should ALSO attack with
its OWN fixtures — in particular:

- Try to make verify() accept ANY change to the persisted artifact without
  the ROOT_KEY. The trust root is the signed, anchored checkpoint; if QA can
  forge acceptance without the key, that is a v0.8 failure.
- Omit each binding member from every downstream phase.
- Copy a success event between two ledgers/epochs.
- Attack the anchor: rollback, fork, truncate, replace.

## 3. Known evidence boundaries for QA to probe

1. **Key custody is a Human-CEO unknown** (handoff 13). The reference ledger
   signs with a process-held FIXTURE key. QA should confirm the verifier
   contract is correct and that the key is the only forgery barrier — then the
   CEO chooses the real KMS/HSM. The pure-Python edge (read process memory /
   edit source / hold key) is stated in the contract and is out of scope.
2. **Anchor is a file here**, not a WORM service (handoff 13 unknown). A QA
   that can edit the anchor file cannot forge a valid signature, so an edited
   anchor fails — but the canonical WORM choice is a CEO decision.
3. **V08-BUILDER-01** was found and fixed mid-build (event digest omitted
   envelope fields). QA should re-attack the digest coverage directly.
4. **The tag-based MANDATORY_AUDIT_SINK_BYPASS=1** (STATE-014 artifact)
   carries from v0.6 unchanged; confirm or overrule.
5. **The reference ledger is SYNTHETIC** and authorizes nothing; its
   TARGET_COMMIT is all-zero. It demonstrates the schema and root contract.
6. **v0.7 history is NOT migrated** into the v0.8 namespace (handoff 5.5).

## 4. Stop boundary

```
PUSH = NO   MERGE = NO   EXTERNAL_WRITE = NO   P4 = FROZEN
AUTHORITY_PROMOTION = NO   PROVENANCE_CLOSURE = NO   SELF_APPROVAL = NO
TRANSPORT = NOT YET AUTHORIZED
```

FINAL_STATE: GDM_CONSUMPTION_BOUNDARY_V08_COMPLETE
INDEPENDENT_QA_REQUIRED
STOP_FOR_HUMAN_CEO
