"""Dedicated regressions for the Codex v0.8 handoff failures.

V08-LEDGER-001  IMMUTABLE_LEDGER_FAILURE
V08-BIND-001    DECISION_BINDING_FAILURE
V08-REPLAY-001  DECISION_REPLAY_ACCEPTED

Each reproduces the exact v0.7 attack against the v0.8 trust core and proves
it is now closed. Builder evidence only. NOT Independent QA.
"""

import copy
import json
import os
import shutil
import tempfile

import ledger_v08 as L
import transport_v08 as T

KEY = b"owner-held-evidence-signing-key-v08"
KID = "GDM_V08_ROOT_KEY_2026Q3"


def _decision(commit="C1", branch="B1", remote="R1"):
    return L.build_decision(
        "DEC-1", remote, branch, commit, "P1", "PKG-SHA-1", "MAN-SHA-1",
        "PUSH_BRANCH", 1, L.RETRY_FORBIDDEN, "2026-08-20T11:00:00Z",
        "2026-08-20T11:00:00Z", "2026-08-21T11:00:00Z", "AUTH-REC-1")


def _fresh_ledger(tmp):
    anchor = os.path.join(tmp, L.ANCHOR_FILE)
    return L.AuthenticatedLedger("LEDGER-V08-REG-1", 1, KEY, KID, anchor,
                                 "2026-08-20T11:00:00Z")


def _full_lifecycle(led, decision):
    led.append_event(L.DECISION_BOUND, "E0", decision, "HUMAN_CEO",
                     "HUMAN_CEO", "2026-08-20T11:00:00Z",
                     "2026-08-20T11:00:00Z", "REQ-0",
                     payload={"RETRY_POLICY": decision["RETRY_POLICY"],
                              "ATTEMPT_LIMIT": decision["ATTEMPT_LIMIT"]})
    led.append_event(L.LOCAL_TRANSPORT_PREPARATION, "E1", decision, "BUILDER",
                     "BUILDER", "2026-08-20T11:00:01Z",
                     "2026-08-20T11:00:01Z", "REQ-1")
    led.append_event(L.PUSH_ATTEMPT, "E2", decision, "BUILDER", "BUILDER",
                     "2026-08-20T11:00:02Z", "2026-08-20T11:00:02Z", "REQ-2",
                     payload={"AUTH_MECHANISM_CLASS": "HTTPS",
                              "OUTCOME": "SUCCEEDED"}, attempt_id="ATT-1")
    led.append_event(L.PUSH_SUCCESS, "E3", decision, "BUILDER", "BUILDER",
                     "2026-08-20T11:00:03Z", "2026-08-20T11:00:03Z", "REQ-3",
                     payload={"RESULT_COMMIT_SHA":
                              decision["TARGET_TUPLE"]["TARGET_COMMIT"],
                              "REMOTE_REF": "refs/heads/B1"},
                     attempt_id="ATT-1")
    led.append_event(L.REMOTE_BRANCH_CREATION, "E4", decision, "REMOTE",
                     "REMOTE", "2026-08-20T11:00:04Z", "2026-08-20T11:00:04Z",
                     "REQ-4", payload={"RESULT_SHA":
                              decision["TARGET_TUPLE"]["TARGET_COMMIT"],
                              "SUCCESS_ID": "E3", "CREATE_OR_UPDATE": "CREATE"})
    led.append_event(L.REMOTE_OBSERVATION, "E5", decision, "QA", "INDEPENDENT",
                     "2026-08-20T11:00:05Z", "2026-08-20T11:00:05Z", "REQ-5",
                     payload={"OBSERVED_SHA":
                              decision["TARGET_TUPLE"]["TARGET_COMMIT"],
                              "BRANCH_EVENT_ID": "E4", "READ_ONLY": True})
    return led


def v08_ledger_001():
    """IMMUTABLE_LEDGER_FAILURE: rewrite the whole artifact, re-chain every
    event, update the checkpoint file — verify() must still reject because
    the authenticated (signed) checkpoint cannot be forged without the key."""
    tmp = tempfile.mkdtemp(prefix="v08L")
    try:
        led = _full_lifecycle(_fresh_ledger(tmp), _decision())
        directory = os.path.join(tmp, "artifact")
        led.persist(directory)
        base = L.verify(directory, "LEDGER-V08-REG-1", 1, KEY, KID, 0, 5)
        # ATTACK: modify an event, re-chain all digests, rewrite checkpoint
        path = os.path.join(directory, L.LEDGER_FILE)
        events = [json.loads(l) for l in open(path).read().splitlines()
                  if l.strip()]
        events[2]["ACTOR_ROLE"] = "ATTACKER"
        prev = L.GENESIS_DIGEST
        for e in events:
            e["PREV_EVENT_DIGEST"] = prev
            e.pop("EVENT_DIGEST", None)
            e["EVENT_DIGEST"] = L._event_digest(e)
            prev = e["EVENT_DIGEST"]
        open(path, "w").write(
            "\n".join(L._canonical_bytes(e).decode() for e in events) + "\n")
        cp = json.loads(open(os.path.join(directory, L.CHECKPOINT_FILE)).read())
        cp["LAST_EVENT_DIGEST"] = prev
        open(os.path.join(directory, L.CHECKPOINT_FILE), "w").write(
            json.dumps(cp, indent=2, sort_keys=True) + "\n")
        after = L.verify(directory, "LEDGER-V08-REG-1", 1, KEY, KID, 0, 5)
        out = {"result": "base=%s attacked=%s findings=%s"
               % (base["acceptable"], after["acceptable"], after["findings"]),
               "crashed": False}
        return out, (base["acceptable"] and not after["acceptable"]
                     and after["findings"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def v08_bind_001():
    """DECISION_BINDING_FAILURE: a success whose result commit differs from
    the bound target, or which omits a binding member, is refused."""
    tmp = tempfile.mkdtemp(prefix="v08B")
    try:
        led = _fresh_ledger(tmp)
        d = _decision(commit="C1")
        led.append_event(L.DECISION_BOUND, "E0", d, "HUMAN_CEO", "HUMAN_CEO",
                         "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
                         "REQ-0")
        # wrong result commit
        try:
            led.append_event(L.PUSH_SUCCESS, "E1", d, "BUILDER", "BUILDER",
                             "2026-08-20T11:00:03Z", "2026-08-20T11:00:03Z",
                             "REQ-1", payload={"RESULT_COMMIT_SHA": "EVIL"},
                             attempt_id="ATT-1")
            wrong_refused = False
        except L.LedgerError as e:
            wrong_refused = str(e).startswith("TARGET_TUPLE_MISMATCH")
        # omitted result field entirely
        try:
            led.append_event(L.PUSH_SUCCESS, "E2", d, "BUILDER", "BUILDER",
                             "2026-08-20T11:00:03Z", "2026-08-20T11:00:03Z",
                             "REQ-2", payload={"REMOTE_REF": "x"},
                             attempt_id="ATT-1")
            omit_refused = False
        except L.LedgerError as e:
            omit_refused = str(e) == "MISSING_DECISION_BINDING"
        # decision snapshot with a tampered tuple cannot even bind
        tampered = dict(d, TARGET_TUPLE=dict(d["TARGET_TUPLE"],
                                             TARGET_COMMIT="EVIL"))
        try:
            led.append_event(L.PUSH_SUCCESS, "E3", tampered, "BUILDER",
                             "BUILDER", "2026-08-20T11:00:03Z",
                             "2026-08-20T11:00:03Z", "REQ-3",
                             payload={"RESULT_COMMIT_SHA": "EVIL"},
                             attempt_id="ATT-1")
            snap_refused = False
        except L.LedgerError as e:
            snap_refused = str(e) == "DECISION_SNAPSHOT_ALTERED"
        out = {"result": "wrong=%s omit=%s snapshot=%s"
               % (wrong_refused, omit_refused, snap_refused), "crashed": False}
        return out, (wrong_refused and omit_refused and snap_refused)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def v08_replay_001():
    """DECISION_REPLAY_ACCEPTED: a valid decision+attempt for target A cannot
    be followed by a success/observation reporting target B with a clean
    chain. In v0.8 the success cannot even be appended (result != target); if
    an attacker hand-forges the JSONL, the verifier's target-equality and
    digest checks reject it."""
    tmp = tempfile.mkdtemp(prefix="v08R")
    try:
        led = _fresh_ledger(tmp)
        d = _decision(commit="C1")
        led.append_event(L.DECISION_BOUND, "E0", d, "HUMAN_CEO", "HUMAN_CEO",
                         "2026-08-20T11:00:00Z", "2026-08-20T11:00:00Z",
                         "REQ-0")
        led.append_event(L.PUSH_ATTEMPT, "E1", d, "BUILDER", "BUILDER",
                         "2026-08-20T11:00:02Z", "2026-08-20T11:00:02Z",
                         "REQ-1", payload={"OUTCOME": "SUCCEEDED"},
                         attempt_id="ATT-1")
        directory = os.path.join(tmp, "artifact")
        led.persist(directory)
        # ATTACK: hand-forge a success for target B, appended to the JSONL,
        # with a self-consistent digest but no valid checkpoint over it.
        path = os.path.join(directory, L.LEDGER_FILE)
        events = [json.loads(l) for l in open(path).read().splitlines()
                  if l.strip()]
        forged = copy.deepcopy(events[-1])
        forged["SEQ"] = len(events)
        forged["EVENT_ID"] = "E2-FORGED"
        forged["EVENT_TYPE"] = L.PUSH_SUCCESS
        forged["PAYLOAD"] = {"RESULT_COMMIT_SHA": "ATTACKER_COMMIT",
                             "ATTEMPT_ID": "ATT-1"}
        forged["PREV_EVENT_DIGEST"] = events[-1]["EVENT_DIGEST"]
        forged.pop("EVENT_DIGEST", None)
        forged["EVENT_DIGEST"] = L._event_digest(forged)
        events.append(forged)
        open(path, "w").write(
            "\n".join(L._canonical_bytes(e).decode() for e in events) + "\n")
        report = L.verify(directory, "LEDGER-V08-REG-1", 1, KEY, KID, 0, 1)
        out = {"result": "forged_success_acceptable=%s findings=%s"
               % (report["acceptable"], report["findings"]),
               "crashed": False}
        # rejected: EVENT_COUNT_MISMATCH (checkpoint signed 2 events, not 3)
        return out, (not report["acceptable"] and report["findings"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


V08_FAILURE_CASES = [
    ("V08-LEDGER-001", "IMMUTABLE_LEDGER_FAILURE", v08_ledger_001),
    ("V08-BIND-001", "DECISION_BINDING_FAILURE", v08_bind_001),
    ("V08-REPLAY-001", "DECISION_REPLAY_ACCEPTED", v08_replay_001),
]
