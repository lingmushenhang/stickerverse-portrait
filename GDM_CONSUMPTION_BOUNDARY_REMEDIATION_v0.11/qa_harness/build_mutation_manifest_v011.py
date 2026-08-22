"""Author the v0.11 mutation manifest and check every anchor is unique.

    python3 qa_harness/build_mutation_manifest_v011.py

Thirty-seven scored mutations, one per protected semantic property, spread
across all twelve implementation modules. The count mirrors the corrected
v0.10.1 scored population (35 executable + 2 reclassified non-equivalents);
the mutations themselves are v0.11's own and are unrelated to v0.10.1's.

Every entry declares the KILL CASES that must fail when it is applied. That
turns "the suite is thorough" into a checkable claim about a specific
property, and it makes a survivor actionable: the missing test is named by
the mutation that outlived it.

Anchor uniqueness is verified HERE, at authoring time, so a mutation can
never silently fail to apply and then be reported as killed by an unrelated
case. The probe re-checks it, because two checks of the thing that makes the
whole score meaningful is not one too many.
"""

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(PACKAGE_ROOT, "impl"))

import mutation_accounting_v011 as ACCOUNT  # noqa: E402

OUTPUT = os.path.join(PACKAGE_ROOT, "ledgers",
                      "GDM_V0_11_MUTATION_MANIFEST.json")

DAEMON = "trust_root/trust_root_daemon_v011.py"
STATE = "trust_root/trust_root_state_v011.py"
EDV = "shared/ed25519_verify_v011.py"
FRAME = "shared/ipc_frame_v011.py"
PARSER = "impl/parser_v011.py"
JOURNAL = "impl/txn_journal_v011.py"
STORE = "impl/bundle_store_v011.py"
WRITER = "impl/evidence_writer_v011.py"
INTEGRITY = "impl/package_integrity_v011.py"
DISPOSITION = "impl/disposition_ledger_v011.py"
ACCOUNTING = "impl/mutation_accounting_v011.py"
TRANSPORT = "impl/transport_ledger_v011.py"

SCORED = [
    # -- external trust root: authority, scope, epoch, witness --------------
    ("M-V011-01", DAEMON, "RC-02",
     "The canonical ref is derived by the trust root's frozen rule.",
     '    return "refs/heads/" + branch',
     '    return "refs/tags/" + branch',
     ["V011-A-10"]),
    ("M-V011-02", DAEMON, "RC-02",
     "A pre-qualified ref is never accepted as a branch name.",
     '    if branch.startswith("refs/"):\n        return None',
     '    if branch.startswith("refs/never-matches-this"):\n        return None',
     ["V011-A-11"]),
    ("M-V011-03", DAEMON, "RC-01",
     "A decision is issued only for the trust root's current epoch.",
     '        if request["LEDGER_EPOCH"] != current:',
     '        if request["LEDGER_EPOCH"] != request["LEDGER_EPOCH"]:',
     ["V011-A-13"]),
    ("M-V011-04", DAEMON, "RC-03",
     "An unknown operation is a typed refusal, never a success.",
     '                return {"OK": False, "FINDINGS": [UNKNOWN_OP], "RESULT": None}',
     '                return {"OK": True, "FINDINGS": [], "RESULT": {}}',
     ["V011-T-07"]),
    ("M-V011-05", DAEMON, "RC-04",
     "A committed witness head can never be aborted.",
     '        if record["STATE"] == "COMMITTED":\n            return False, ["WITNESS_COMMIT_IRREVERSIBLE"], None',
     '        if record["STATE"] == "NEVER_MATCHES":\n            return False, ["WITNESS_COMMIT_IRREVERSIBLE"], None',
     ["V011-A-16"]),
    ("M-V011-06", DAEMON, "RC-04",
     "A witness head is durable before the response leaves the trust root.",
     '        self._state.store_head(body["LEDGER_ID"], body["LEDGER_EPOCH"], head)',
     '        pass',
     ["V011-X-01"]),

    # -- trust-root state: custody and spend --------------------------------
    ("M-V011-07", STATE, "RC-01",
     "The custody verdict is a constant, never RATIFIED in v0.11.",
     '        return CUSTODY_NOT_RATIFIED\n\n    def custody_record_tampered(self):',
     '        return "RATIFIED"\n\n    def custody_record_tampered(self):',
     ["V011-A-01", "V011-A-19"]),
    ("M-V011-08", STATE, "RC-01",
     "A decision cannot be spent outside the trust root's current epoch.",
     '        if record.get("LEDGER_EPOCH") != self.epoch():',
     '        if False:',
     ["V011-A-13"]),
    ("M-V011-09", STATE, "RC-01",
     "A decision spends exactly once.",
     '        if record.get("SPEND_STATE") == SPEND_SPENT:',
     '        if False:',
     ["V011-A-14"]),

    # -- verify-only signature boundary -------------------------------------
    ("M-V011-10", EDV, "RC-01",
     "A signature over edited content does not verify.",
     '        return point_equal(sb, rha)',
     '        return True',
     ["V011-A-12"]),
    ("M-V011-11", EDV, "RC-03",
     "A malformed signature is refused before any curve arithmetic.",
     '        if type(signature) is not bytes or len(signature) != 64:\n            return False',
     '        if False:\n            return False',
     ["V011-A-12"]),

    # -- fail-closed IPC ----------------------------------------------------
    ("M-V011-12", FRAME, "RC-03",
     "An oversize frame declaration is refused before allocation.",
     '        if length > MAX_FRAME_BYTES:\n            # Do NOT read the body',
     '        if False:\n            # Do NOT read the body',
     ["V011-T-05"]),
    ("M-V011-13", FRAME, "RC-03",
     "A zero-length frame is a typed refusal.",
     '        if length == 0:\n            return None, [FRAME_EMPTY]',
     '        if False:\n            return None, [FRAME_EMPTY]',
     ["V011-T-05"]),
    ("M-V011-14", FRAME, "RC-03",
     "JSON constants NaN/Infinity are refused, not silently accepted.",
     '            obj = json.loads(text, parse_constant=_reject_constant)',
     '            obj = json.loads(text)',
     ["V011-T-05"]),

    # -- total input boundary -----------------------------------------------
    ("M-V011-15", PARSER, "RC-03",
     "event_digest refuses a dict SUBCLASS without invoking its protocol.",
     '    if not _is_exact(envelope, dict):\n        return None, [INPUT_TYPE_REJECTED + ":" + type(envelope).__name__]',
     '    if not isinstance(envelope, dict):\n        return None, [INPUT_TYPE_REJECTED + ":" + type(envelope).__name__]',
     ["V011-T-01"]),
    ("M-V011-16", PARSER, "RC-03",
     "Nested hostile containers are refused by exact type, not isinstance.",
     '        if _is_exact(node, dict):\n            keys = []',
     '        if isinstance(node, dict):\n            keys = []',
     ["V011-T-02"]),
    ("M-V011-17", PARSER, "RC-03",
     "NaN and Infinity are refused by the canonical encoder.",
     '            if node != node or node in (float("inf"), float("-inf")):',
     '            if False:',
     ["V011-T-04"]),

    # -- irreversible-commit journal ----------------------------------------
    ("M-V011-18", JOURNAL, "RC-04",
     "There is no journal edge from WITNESS_COMMITTED back to ROLLED_BACK.",
     '    WITNESS_COMMITTED: (PROMOTED, QUARANTINED, RECONCILIATION_REQUIRED),',
     '    WITNESS_COMMITTED: (PROMOTED, QUARANTINED, RECONCILIATION_REQUIRED,\n                       ROLLED_BACK),',
     ["V011-X-14"]),
    ("M-V011-19", JOURNAL, "RC-04",
     "States at or after the witness commit are recognised as irreversible.",
     '    return ORDER.index(state) >= ORDER.index(IRREVERSIBLE_FROM)',
     '    return False',
     ["V011-X-12"]),
    ("M-V011-20", JOURNAL, "RC-04",
     "Unfinished transactions are visible to restart reconciliation.",
     '        return sorted(txn for txn, state in latest.items()\n                      if state not in TERMINAL)',
     '        return []',
     ["V011-X-18"]),

    # -- durable bundle store -----------------------------------------------
    ("M-V011-21", STORE, "RC-04",
     "The bundle digest is recomputed from actual bytes, never from the pointer.",
     '        files = self.committed_files(version)\n        if files is None:\n            return None\n        return bundle_digest_of(files)',
     '        record = self.active()\n        if record is not None \\\n                and record.get("ACTIVE_VERSION") == version:\n            return record.get("BUNDLE_DIGEST")\n        files = self.committed_files(version)\n        if files is None:\n            return None\n        return bundle_digest_of(files)',
     ["V011-X-13"]),
    ("M-V011-22", STORE, "RC-04",
     "An UNREADABLE prepare record is not the same as an absent one.",
     '            return {"PREPARED_RECORD": "UNREADABLE"}',
     '            return None',
     ["V011-X-24"]),

    # -- evidence writer ----------------------------------------------------
    ("M-V011-23", WRITER, "RC-02",
     "The committed ref comes from the signed decision, not the payload.",
     '                "CANONICAL_REF": decision["CANONICAL_REF"],\n                "ROOT_KEY_ID": decision["ROOT_KEY_ID"],',
     '                "CANONICAL_REF": payload.get("REMOTE_REF")\n                if type(payload) is dict else None,\n                "ROOT_KEY_ID": decision["ROOT_KEY_ID"],',
     ["V011-A-10"]),
    ("M-V011-24", WRITER, "RC-04",
     "A durable quarantine record stops consumption.",
     '        if self.quarantine_record() is not None:\n            return False, [CONSUMPTION_STOPPED, QUARANTINED]',
     '        if False:\n            return False, [CONSUMPTION_STOPPED, QUARANTINED]',
     ["V011-X-25"]),
    ("M-V011-25", WRITER, "RC-04",
     "A duplicate event id is refused.",
     '                if existing["EVENT_ID"] == event_id:',
     '                if False:',
     ["V011-X-27"]),
    ("M-V011-26", WRITER, "RC-03",
     "Envelope identifiers must be exact non-empty strings.",
     '                if type(value) is not str or not value:\n                    return self._rollback(\n                        txn_id, prior, version,\n                        [EVENT_ENVELOPE_INVALID + ":" + name])',
     '                if False:\n                    return self._rollback(\n                        txn_id, prior, version,\n                        [EVENT_ENVELOPE_INVALID + ":" + name])',
     ["V011-T-09"]),

    # -- package integrity --------------------------------------------------
    ("M-V011-27", INTEGRITY, "RC-05",
     "A duplicate raw ledger path is rejected.",
     '        if remainder in raw_paths:',
     '        if False:',
     ["V011-I-02"]),
    ("M-V011-28", INTEGRITY, "RC-05",
     "Two raw paths sharing one normalized key are rejected.",
     '        if key in normalized_keys:',
     '        if False:',
     ["V011-I-04"]),
    ("M-V011-29", INTEGRITY, "RC-05",
     "Runtime scratch is inventoried, never skipped during the walk.",
     '        subdirs.sort()',
     '        subdirs[:] = sorted(d for d in subdirs if d != "__pycache__")',
     ["V011-I-05"]),
    ("M-V011-30", INTEGRITY, "RC-05",
     "Ledger self-inclusion is a hard error.",
     '            report["SELF_INCLUSION"] = True',
     '            report["SELF_INCLUSION"] = False',
     ["V011-I-08"]),
    ("M-V011-31", INTEGRITY, "RC-05",
     "Every digest is recompared against the actual bytes.",
     '        if actual_digest != entry["DIGEST"]:',
     '        if False:',
     ["V011-I-10"]),

    # -- disposition ledger -------------------------------------------------
    ("M-V011-32", DISPOSITION, "RC-06",
     "A row's claim digest must match its claim text.",
     '        if row.get("CLAIM_DIGEST") != claim_digest(str(row.get("ORIGINAL_CLAIM"))):',
     '        if False:',
     ["V011-E-02"]),
    ("M-V011-33", DISPOSITION, "RC-06",
     "A causal cycle in root-cause references is rejected.",
     '    cycle = _cycle_in(graph)',
     '    cycle = None',
     ["V011-E-02"]),

    # -- mutation accounting ------------------------------------------------
    ("M-V011-34", ACCOUNTING, "RC-06",
     "Two byte-identical mutations are one mutation.",
     '            if digest in seen_bodies:',
     '            if False:',
     ["V011-E-05"]),
    ("M-V011-35", ACCOUNTING, "RC-06",
     "The mutation score is computed from populations, not carried.",
     '        report["MUTATION_SCORE"] = round(\n            100.0 * report["KILLED_COUNT"] / report["SCORED_COUNT"], 2)',
     '        report["MUTATION_SCORE"] = 100.0',
     ["V011-E-07"]),

    # -- transport ----------------------------------------------------------
    ("M-V011-36", TRANSPORT, "RC-06",
     "An absent local attempt ledger yields UNKNOWN, never zero.",
     '        report["TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT"] = UNKNOWN\n        report["TRANSPORT_LOCAL_ATTEMPT_EVIDENCE"] = UNKNOWN',
     '        report["TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT"] = 0\n        report["TRANSPORT_LOCAL_ATTEMPT_EVIDENCE"] = UNKNOWN',
     ["V011-E-08"]),
    ("M-V011-37", TRANSPORT, "RC-06",
     "The UNKNOWN-to-zero coercion is refused, not implemented.",
     '    return None, UNKNOWN_COERCED_TO_ZERO',
     '    return 0, None',
     ["V011-E-09"]),
]

EQUIVALENT = [
    {
        "MUTATION_ID": "EQ-V011-INT-REPR",
        "FILE": PARSER,
        "FIND": '            chunks.append("i" + repr(node))',
        "REPLACE": '            chunks.append("i" + str(node))',
        "PROTECTED_SEMANTIC_PROPERTY":
            "The canonical encoding of an exact int is deterministic and "
            "injective.",
        "EXCLUSION_REASON":
            "For an exact `int`, repr() and str() are the same function and "
            "emit identical bytes, so the encoder's output is unchanged for "
            "every input the branch can receive. The branch is guarded by "
            "`_is_exact(node, int)`, so no subclass with a differing __str__ "
            "can reach it.",
        "REAPPLICATION_RECORD":
            "Re-applied to a fresh package copy and executed against the "
            "authority, totality and transaction suites: byte-identical "
            "encoder output and no case changed outcome. The equivalence "
            "argument is structural (identical emitted bytes), not merely "
            "'the tests still pass'.",
        "REAPPLICATION_CHANGED_PROTECTED_BEHAVIOUR": False,
    },
    {
        "MUTATION_ID": "EQ-V011-LEN-FORMAT",
        "FILE": STORE,
        "FIND": '        hasher.update(str(len(payload)).encode("ascii"))',
        "REPLACE": '        hasher.update(("%d" % len(payload)).encode("ascii"))',
        "PROTECTED_SEMANTIC_PROPERTY":
            "The bundle digest commits to each file's exact length as well as "
            "its bytes.",
        "EXCLUSION_REASON":
            "`str(n)` and `'%d' % n` produce identical ASCII for every "
            "non-negative int, and len() cannot return anything else, so the "
            "digest input is byte-identical for every reachable value.",
        "REAPPLICATION_RECORD":
            "Re-applied to a fresh package copy and executed against the "
            "transaction suite: identical bundle digests and no case changed "
            "outcome. The equivalence argument is structural.",
        "REAPPLICATION_CHANGED_PROTECTED_BEHAVIOUR": False,
    },
]


def build():
    scored = []
    for (mutation_id, path, root_cause, prop, find, replace,
         kill_cases) in SCORED:
        scored.append({
            "MUTATION_ID": mutation_id,
            "FILE": path,
            "ROOT_CAUSE_ID": root_cause,
            "PROTECTED_SEMANTIC_PROPERTY": prop,
            "FIND": find,
            "REPLACE": replace,
            "KILL_CASES": kill_cases,
            "BODY_DIGEST": ACCOUNT.body_digest(
                {"FILE": path, "FIND": find, "REPLACE": replace}),
        })
    for entry in EQUIVALENT:
        entry["BODY_DIGEST"] = ACCOUNT.body_digest(entry)
    return {
        "SCHEMA": "GDM_V0_11_MUTATION_MANIFEST/1",
        "NOTE": "Thirty-seven scored mutations, one per protected semantic "
                "property. Each declares the regression cases that must fail "
                "when it is applied.",
        "BASELINE_CASE_COUNT": None,
        "SCORED_MUTATIONS": scored,
        "EQUIVALENT_MUTATIONS": EQUIVALENT,
    }


def check_anchors(manifest):
    problems = []
    for entry in manifest["SCORED_MUTATIONS"] + manifest["EQUIVALENT_MUTATIONS"]:
        path = os.path.join(PACKAGE_ROOT, entry["FILE"])
        if not os.path.isfile(path):
            problems.append(entry["MUTATION_ID"] + ":FILE_ABSENT")
            continue
        with open(path, "rb") as stream:
            source = stream.read().decode("utf-8")
        count = source.count(entry["FIND"])
        if count != 1:
            problems.append("%s:ANCHOR_COUNT_%d" % (entry["MUTATION_ID"], count))
        if entry["REPLACE"] == entry["FIND"]:
            problems.append(entry["MUTATION_ID"] + ":NO_OP")
    return problems


def main(_argv):
    manifest = build()
    problems = check_anchors(manifest)
    if problems:
        sys.stderr.write("ANCHOR_PROBLEMS: " + json.dumps(problems, indent=1)
                         + "\n")
        return 1
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "wb") as stream:
        stream.write((json.dumps(manifest, indent=2, sort_keys=True,
                                 ensure_ascii=False) + "\n").encode("utf-8"))
    sys.stdout.write("SCORED=%d EQUIVALENT=%d -> %s\n"
                     % (len(manifest["SCORED_MUTATIONS"]),
                        len(manifest["EQUIVALENT_MUTATIONS"]), OUTPUT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
