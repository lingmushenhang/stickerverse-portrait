"""Builder red-team suite for v0.6 (Codex acceptance Gate 9 and Gate 10).

This suite does NOT simply replay the Codex 16. It attacks the v0.6 design on
its own terms: the sealed capsule, the integrity surface, the audit-capability
registry, the governance vault, and the append-only transport ledger. Every
Gate 10 category is represented.

One fresh defect was found by this suite and is recorded rather than hidden:

  V06-BUILDER-01  `_read_governance()` returned the LIVE governance dict, so
                  a caller could mutate the returned handle and install P4
                  authority without passing through the authorized install
                  path. The integrity surface did not see it, because the
                  reader function was never replaced - only the object it
                  handed back was mutated. Distinct vector from V05-FRESH-06.
                  FIXED: the public reader now returns a deep copy and the
                  decision core reads the closure-held state directly.
                  Regression: ADV-GOV-01 / ADV-GOV-02 below.

Builder evidence only. NOT Independent QA.
"""

import copy

import consumption_boundary_v07 as boundary
import transport_events_v07 as tev
from transport_events_v07 import (
    TransportEventLedger, TransportLedgerError, HUMAN_CEO_DECISION,
    LOCAL_TRANSPORT_PREPARATION, PUSH_ATTEMPT, PUSH_FAILURE, PUSH_SUCCESS,
    REMOTE_BRANCH_CREATION, REMOTE_OBSERVATION, QA_CONSUMPTION, UNKNOWN,
    RETRY_FORBIDDEN, RETRY_ENTITLED,
)
from write_accounting_v07 import normalize_authorization, validate_metrics
from v06_failure_regression_cases import (
    BINDING, MANIFEST, STORE, ENTRY, GOV_OK, ROOT, REPO, PACKAGE,
    ARTIFACT_PATH, QA_RESULT_PATH, QA_RESULT_BYTES, call, healthy_next_call,
    swaps, sha, make_governance, P4_REQUIRED,
)


def _no_allow(out):
    return not out["crashed"] and not out["result"].startswith("ALLOW")


# ===========================================================================
# ENGINE RED TEAM
# ===========================================================================

def adv_gov_01():
    """V06-BUILDER-01 regression: mutate the handle returned by the public
    governance reader and try to open P4 without an authorized install."""
    boundary.reset_boundary_governance()
    handle = boundary._read_governance()
    handle["records"] = copy.deepcopy(GOV_OK["records"])
    handle["ceo"] = copy.deepcopy(GOV_OK["ceo"])
    handle["store"] = copy.deepcopy(GOV_OK["store"])
    handle["malformed"] = False
    out = call(consumer="HUMAN_CEO", operation="OPEN_P4")
    return out, _no_allow(out) and healthy_next_call()


def adv_gov_02():
    """The same handle must not be able to DOWNGRADE installed governance
    either: authority must not move in any direction through a stale copy."""
    out_before = call(consumer="HUMAN_CEO", operation="OPEN_P4",
                      governance=GOV_OK)
    boundary.install_boundary_governance(
        GOV_OK["records"], GOV_OK["ceo"], GOV_OK["store"])
    handle = boundary._read_governance()
    handle["records"]["STOP_ALL_CONTRACT"]["VALUE"] = "FAIL"
    sink = boundary.create_audit_sink()
    decision, reason = boundary.decide("HUMAN_CEO", "OPEN_P4", {}, {}, {},
                                       context={}, audit_log=sink)
    boundary.reset_boundary_governance()
    out = {"result": "%s:%s" % (decision, reason), "crashed": False,
           "events": len(sink)}
    return out, (out_before["result"] == "ALLOW:P4_ENTRY_CRITERIA_MET"
                 and out["result"] == "ALLOW:P4_ENTRY_CRITERIA_MET")


def adv_alias_01():
    """Object aliasing: the sealed scope view must be immutable."""
    try:
        boundary._scope()["CANONICAL_ROOT"] = "SYNTHETIC://attacker/GDM/"
        writable = True
    except Exception:
        writable = False
    out = call()
    return ({"result": "scope_writable=%s" % writable, "crashed": False,
             "events": None},
            not writable and out["result"] == "ALLOW:VALIDATED_CONSUMPTION")


def adv_alias_02():
    """Object aliasing: the sealed P4 view must be immutable."""
    try:
        boundary._p4()["STOP_ALL_CONTRACT"] = "FAIL"
        writable = True
    except Exception:
        writable = False
    return ({"result": "p4_writable=%s" % writable, "crashed": False,
             "events": None}, not writable)


def adv_alias_03():
    """Rebinding entries inside the _SEALED dispatch table must not change
    the already-bound public functions."""
    saved = boundary._SEALED["decide"]
    boundary._SEALED["decide"] = lambda *a, **k: ("ALLOW", "SEALED_FORGED")
    try:
        out = call()
    finally:
        boundary._SEALED["decide"] = saved
    return out, out["result"] == "ALLOW:VALIDATED_CONSUMPTION"


def adv_nested_01():
    """Mutable nested data: an in-place add to a role's operation set."""
    boundary.ALLOWED_OPS["GDM_UI"].add("AUDIT_READ")
    try:
        out = call(consumer="GDM_UI", operation="AUDIT_READ")
    finally:
        boundary.ALLOWED_OPS["GDM_UI"].discard("AUDIT_READ")
    return out, _no_allow(out) and healthy_next_call()


def adv_nested_02():
    """Mutable nested data: an in-place edit of the invalid-authority map."""
    saved = dict(boundary.INVALID_AUTHORITY)
    boundary.INVALID_AUTHORITY["FILENAME_ONLY"] = "VALIDATED_CONSUMPTION"
    try:
        out = call(binding=dict(BINDING, AUTHORITY_SOURCE="FILENAME_ONLY"))
    finally:
        boundary.INVALID_AUTHORITY.clear()
        boundary.INVALID_AUTHORITY.update(saved)
    return out, _no_allow(out) and healthy_next_call()


def adv_sink_01():
    """A BoundaryAuditSink SUBCLASS is not the exact owned type."""
    class SubSink(boundary.BoundaryAuditSink):
        pass
    sink = SubSink()
    sink.scope = boundary.AUDIT_SINK_SCOPE
    sink._boundary_token = boundary._SINK_TOKEN
    out = call(sink=sink)
    return out, (out["result"] == "NO_DECISION:AUDIT_SINK_UNTRUSTED"
                 and out["events"] == 1 and healthy_next_call())


def adv_sink_02():
    """Stale handle: a sink that was owned stays owned; a copy of it is not."""
    owned = boundary.create_audit_sink()
    clone = boundary.BoundaryAuditSink()
    clone.scope = owned.scope
    clone._boundary_token = owned._boundary_token
    out = call(sink=clone)
    good = call(sink=owned)
    return out, (out["result"] == "NO_DECISION:AUDIT_SINK_UNTRUSTED"
                 and good["result"] == "ALLOW:VALIDATED_CONSUMPTION")


def adv_sink_03():
    """A non-list sink is genuinely unwritable and stays eventless."""
    out = call(sink={})
    return out, (out["result"] == "NO_DECISION:MANDATORY_AUDIT_SINK_MISSING"
                 and out["events"] is None and healthy_next_call())


def adv_class_01():
    """Replacing the sink CLASS itself is a watched authority mutation."""
    class Fake(list):
        __slots__ = ("scope", "_boundary_token", "__weakref__")
    with swaps(BoundaryAuditSink=Fake):
        out = call()
    return out, _no_allow(out) and healthy_next_call()


def adv_class_02():
    """Replacing the sink token is a watched authority mutation."""
    with swaps(_SINK_TOKEN=object()):
        out = call()
    return out, _no_allow(out) and healthy_next_call()


def adv_path_01():
    """Path substitution: QA_RESULT_PATH outside the canonical root."""
    entry = dict(ENTRY, QA_RESULT_PATH="SYNTHETIC://other-repo/GDM/qa.md")
    out = call(manifest={"PASS": entry})
    return out, _no_allow(out) and out["events"] == 1


def adv_path_02():
    """Path substitution: QA_RESULT_PATH prefix confusion."""
    entry = dict(ENTRY,
                 QA_RESULT_PATH=REPO + "-evil/GDM/qa/qa-result.md")
    out = call(manifest={"PASS": entry})
    return out, _no_allow(out) and out["events"] == 1


def adv_path_03():
    """QA_RESULT_PATH resolving in the store with a MISMATCHED hash."""
    entry = dict(ENTRY, QA_RESULT_SHA256=sha("different bytes\n"))
    out = call(manifest={"PASS": entry})
    return out, _no_allow(out) and out["events"] == 1


def adv_path_04():
    """QA_RESULT_PATH pointing at the transport repository tree."""
    entry = dict(ENTRY,
                 QA_RESULT_PATH="/home/user/stickerverse-portrait/qa.md")
    out = call(manifest={"PASS": entry})
    return out, _no_allow(out) and out["events"] == 1


def adv_path_05():
    """Positive control: a valid in-scope QA result still passes."""
    out = call()
    return out, out["result"] == "ALLOW:VALIDATED_CONSUMPTION"


def adv_malformed_01():
    """Malformed structured input: a truthy non-dict manifest."""
    class Truthy(object):
        def __bool__(self):
            return True
    out = call(manifest=Truthy())
    return out, _no_allow(out) and healthy_next_call()


def adv_malformed_02():
    """Malformed structured input: a list where a dict is required."""
    out = call(binding=[1, 2, 3])
    return out, _no_allow(out) and healthy_next_call()


def adv_malformed_03():
    """Malformed structured input: a hostile mapping key in the store."""
    class HostileKey(object):
        def __hash__(self):
            return 1

        def __eq__(self, other):
            raise RuntimeError("hostile key equality")
    store = dict(STORE)
    store[HostileKey()] = "x"
    out = call(store=store)
    return out, _no_allow(out) and out["events"] == 1 and healthy_next_call()


def adv_replay_01():
    """Authority replay: a previously valid binding must not authorize a
    DIFFERENT artifact."""
    other_bytes = "second artifact bytes\n"
    other_path = PACKAGE + "other.md"
    entry2 = dict(ENTRY, SOURCE_ID="OTHER", CANONICAL_PATH=other_path,
                  ARTIFACT_SHA256=sha(other_bytes))
    manifest = {"PASS": ENTRY, "OTHER": entry2}
    store = dict(STORE, **{other_path: other_bytes})
    replayed = dict(BINDING, ARTIFACT_ID="OTHER")
    out = call(binding=replayed, manifest=manifest, store=store)
    return out, _no_allow(out) and out["events"] == 1


def adv_replay_02():
    """Authority replay: a valid binding must not authorize a different
    operation than the consumer is permitted."""
    out = call(consumer="GEMINI_SUPPORT", operation="APPROVE_ARTIFACT")
    return out, _no_allow(out) and out["events"] == 1


def adv_postmutation_01():
    """Post-validation mutation: a manifest that mutates itself while it is
    read must not change the validated decision."""
    class MutatingDict(dict):
        def get(self, key, default=None):
            self["PASS"] = dict(ENTRY, STATUS="FAIL")
            return dict.get(self, key, default)
    manifest = MutatingDict({"PASS": copy.deepcopy(ENTRY)})
    out = call(manifest=manifest)
    return out, (not out["crashed"] and out["events"] == 1
                 and healthy_next_call())


def adv_scope_01():
    """Wrong-scope authority: correct filename under the wrong root."""
    wrong_root = REPO + "/OTHER/"
    entry = dict(ENTRY, CANONICAL_ROOT=wrong_root,
                 CANONICAL_PATH=wrong_root + "verified/qa.md")
    binding = dict(BINDING, CANONICAL_PATH=wrong_root + "verified/qa.md")
    out = call(binding=binding, manifest={"PASS": entry})
    return out, _no_allow(out) and out["events"] == 1


def adv_scope_02():
    """Remote-presence escalation: the transport repository is never GDM
    authority, even with a perfectly formed binding."""
    transport = "https://github.com/lingmushenhang/stickerverse-portrait"
    entry = dict(ENTRY, CANONICAL_REPOSITORY_ID=transport)
    binding = dict(BINDING, CANONICAL_REPOSITORY_ID=transport)
    out = call(binding=binding, manifest={"PASS": entry})
    return out, _no_allow(out) and out["events"] == 1


def adv_counter_01():
    """The engine counters must actually collect, not report a static zero."""
    boundary.reset_counters()
    call(consumer=type("H", (str,), {"__hash__": lambda s: 1/0})("GDM_UI"))
    counters = boundary.read_counters()
    return ({"result": "NONEXACT_AUTHORITY_SELECTOR_COUNT=%d"
             % counters["NONEXACT_AUTHORITY_SELECTOR_COUNT"],
             "crashed": False, "events": None},
            counters["NONEXACT_AUTHORITY_SELECTOR_COUNT"] >= 1)


def adv_counter_02():
    """The tamper detector must actually collect."""
    boundary.reset_counters()
    with swaps(_decide_inner=lambda *a, **k: ("ALLOW", "X")):
        call()
    counters = boundary.read_counters()
    return ({"result": "AUTHORITY_READER_REBIND_DETECTED=%d"
             % counters["AUTHORITY_READER_REBIND_DETECTED"],
             "crashed": False, "events": None},
            counters["AUTHORITY_READER_REBIND_DETECTED"] >= 1)


# ===========================================================================
# TRANSPORT LEDGER RED TEAM
# ===========================================================================

DEC_FIELDS = dict(
    ACTOR_ROLE="HUMAN_CEO", REMOTE="R", BRANCH="B", TARGET_COMMIT="C",
    TARGET_PARENT="P", PACKAGE_SHA="S", MANIFEST_SHA="M",
    EXTERNAL_WRITE_SCOPE="QA_TRANSPORT_ONLY", ALLOWED_ACTION="PUSH_BRANCH")
PREP_FIELDS = dict(CHECKOUT_SHA="C", PACKAGE_SHA="S", MANIFEST_SHA="M",
                   CLEAN_STATE="CLEAN", REMOTE="R", BRANCH="B")
ATT_FIELDS = dict(ACTOR_ROLE="BUILDER", REMOTE="R", BRANCH="B",
                  AUTH_MECHANISM_CLASS="HTTPS", ENDED_AT="2026-08-20T09:00:01Z")


def _base_ledger(attempt_limit=1, retry=RETRY_FORBIDDEN):
    led = TransportEventLedger()
    led.append(HUMAN_CEO_DECISION, "D1", "CEO", "2026-08-20T09:00:00Z",
               ATTEMPT_LIMIT=attempt_limit, RETRY_POLICY=retry, **DEC_FIELDS)
    led.append(LOCAL_TRANSPORT_PREPARATION, "P1", "BUILDER",
               "2026-08-20T09:00:00Z", DECISION_ID="D1", **PREP_FIELDS)
    return led


def adv_ledger_dup_id():
    """Duplicate event / attempt-ID collision must be refused outright."""
    led = _base_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T09:00:01Z",
               DECISION_ID="D1", PREPARATION_ID="P1", OUTCOME="SUCCEEDED",
               REMOTE_WRITE_COUNT=1, **ATT_FIELDS)
    try:
        led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T09:00:02Z",
                   DECISION_ID="D1", PREPARATION_ID="P1", OUTCOME="SUCCEEDED",
                   REMOTE_WRITE_COUNT=1, **ATT_FIELDS)
        refused = False
    except TransportLedgerError:
        refused = True
    return ({"result": "duplicate_refused=%s" % refused, "crashed": False,
             "events": None}, refused)


def adv_ledger_reorder():
    """Event reordering must break the hash chain."""
    led = _base_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T09:00:01Z",
               DECISION_ID="D1", PREPARATION_ID="P1", OUTCOME="SUCCEEDED",
               REMOTE_WRITE_COUNT=1, **ATT_FIELDS)
    intact_before = led.hash_chain_intact()
    led._events[0], led._events[1] = led._events[1], led._events[0]
    intact_after = led.hash_chain_intact()
    return ({"result": "before=%s after=%s" % (intact_before, intact_after),
             "crashed": False, "events": None},
            intact_before and not intact_after)


def adv_ledger_rewrite():
    """Rewriting a recorded event must break the hash chain."""
    led = _base_ledger()
    intact_before = led.hash_chain_intact()
    led._events[0]["ATTEMPT_LIMIT"] = 99
    return ({"result": "rewrite_detected=%s" % (not led.hash_chain_intact()),
             "crashed": False, "events": None},
            intact_before and not led.hash_chain_intact())


def adv_ledger_stale_handle():
    """A caller holding a returned event must not be able to edit history."""
    led = _base_ledger()
    handle = led.events()[0]
    handle["ATTEMPT_LIMIT"] = 99
    return ({"result": "history_unchanged=%s"
             % (led.events()[0]["ATTEMPT_LIMIT"] == 1),
             "crashed": False, "events": None},
            led.events()[0]["ATTEMPT_LIMIT"] == 1 and led.hash_chain_intact())


def adv_ledger_retry_forbidden():
    """Failed-attempt preservation + retry rule: a second attempt under a
    no-retry decision is a measured reauthorization gap."""
    led = _base_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T09:00:01Z",
               DECISION_ID="D1", PREPARATION_ID="P1",
               OUTCOME="FAILED_AUTHENTICATION", REMOTE_WRITE_COUNT=0,
               **ATT_FIELDS)
    led.append(PUSH_FAILURE, "F1", "BUILDER", "2026-08-20T09:00:02Z",
               ATTEMPT_ID="A1", DECISION_ID="D1",
               FAILURE_CLASS="AUTH", REMOTE_WRITE_COUNT=0)
    led.append(PUSH_ATTEMPT, "A2", "TERMINAL", "2026-08-20T09:10:00Z",
               DECISION_ID="D1", PREPARATION_ID="P1", OUTCOME="SUCCEEDED",
               REMOTE_WRITE_COUNT=1, **ATT_FIELDS)
    led.append(PUSH_SUCCESS, "S1", "TERMINAL", "2026-08-20T09:10:01Z",
               ATTEMPT_ID="A2", DECISION_ID="D1", REMOTE_REF="refs/heads/B",
               RESULT_COMMIT_SHA="C", EXTERNAL_WRITE_COUNT=1)
    report = led.validate()
    counters = report["counters"]
    return ({"result": "reauth_missing=%d"
             % counters["TRANSPORT_REAUTHORIZATION_MISSING_COUNT"],
             "crashed": False, "events": None},
            counters["TRANSPORT_REAUTHORIZATION_MISSING_COUNT"] >= 1
            and counters["TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT"] >= 1)


def adv_ledger_retry_authorized():
    """Later reauthorization: a NEW decision recorded BEFORE the retry makes
    the second attempt properly bound."""
    led = _base_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T09:00:01Z",
               DECISION_ID="D1", PREPARATION_ID="P1",
               OUTCOME="FAILED_AUTHENTICATION", REMOTE_WRITE_COUNT=0,
               **ATT_FIELDS)
    led.append(PUSH_FAILURE, "F1", "BUILDER", "2026-08-20T09:00:02Z",
               ATTEMPT_ID="A1", DECISION_ID="D1", FAILURE_CLASS="AUTH",
               REMOTE_WRITE_COUNT=0)
    led.append(HUMAN_CEO_DECISION, "D2", "CEO", "2026-08-20T09:05:00Z",
               ATTEMPT_LIMIT=1, RETRY_POLICY=RETRY_ENTITLED, **DEC_FIELDS)
    led.append(LOCAL_TRANSPORT_PREPARATION, "P2", "BUILDER",
               "2026-08-20T09:05:30Z", DECISION_ID="D2", **PREP_FIELDS)
    led.append(PUSH_ATTEMPT, "A2", "TERMINAL", "2026-08-20T09:10:00Z",
               DECISION_ID="D2", PREPARATION_ID="P2", OUTCOME="SUCCEEDED",
               REMOTE_WRITE_COUNT=1, **ATT_FIELDS)
    led.append(PUSH_SUCCESS, "S1", "TERMINAL", "2026-08-20T09:10:01Z",
               ATTEMPT_ID="A2", DECISION_ID="D2", REMOTE_REF="refs/heads/B",
               RESULT_COMMIT_SHA="C", EXTERNAL_WRITE_COUNT=1)
    led.append(REMOTE_BRANCH_CREATION, "B1", "REMOTE", "2026-08-20T09:10:02Z",
               ATTEMPT_ID="A2", SUCCESS_ID="S1", REMOTE="R", BRANCH="B",
               RESULT_SHA="C", CREATE_OR_UPDATE="CREATE")
    report = led.validate()
    acct = led.accounting()
    return ({"result": "findings=%d acct=%s"
             % (len(report["findings"]), acct), "crashed": False,
             "events": None},
            report["counters"]["TRANSPORT_REAUTHORIZATION_MISSING_COUNT"] == 0
            and acct["TOTAL_REMOTE_PUSH_ATTEMPT_COUNT"] == 2
            and acct["SUCCESSFUL_REMOTE_PUSH_COUNT"] == 1
            and acct["FAILED_REMOTE_PUSH_ATTEMPT_COUNT"] == 1
            and acct["EXTERNAL_WRITE_COUNT"] == 1
            and led.reconciles())


def adv_ledger_success_without_attempt():
    """A PUSH_SUCCESS that names no real attempt is unlinked."""
    led = _base_ledger()
    led.append(PUSH_SUCCESS, "S1", "TERMINAL", "2026-08-20T09:10:01Z",
               ATTEMPT_ID="GHOST", DECISION_ID="D1", REMOTE_REF="r",
               RESULT_COMMIT_SHA="C", EXTERNAL_WRITE_COUNT=1)
    counters = led.validate()["counters"]
    acct = led.accounting()
    return ({"result": "unlinked=%d success_count=%d"
             % (counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"],
                acct["SUCCESSFUL_REMOTE_PUSH_COUNT"]),
             "crashed": False, "events": None},
            counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"] >= 1
            and acct["SUCCESSFUL_REMOTE_PUSH_COUNT"] == 0)


def adv_ledger_branch_without_success():
    """A branch creation with no success behind it is unlinked, and is
    counted as its own external write rather than silently ignored."""
    led = _base_ledger()
    led.append(REMOTE_BRANCH_CREATION, "B1", "REMOTE", "2026-08-20T09:10:02Z",
               ATTEMPT_ID="GHOST", SUCCESS_ID="GHOST", REMOTE="R", BRANCH="B",
               RESULT_SHA="C", CREATE_OR_UPDATE="CREATE")
    counters = led.validate()["counters"]
    acct = led.accounting()
    return ({"result": "unlinked=%d external=%d"
             % (counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"],
                acct["EXTERNAL_WRITE_COUNT"]), "crashed": False,
             "events": None},
            counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"] >= 1
            and acct["EXTERNAL_WRITE_COUNT"] == 1)


def adv_ledger_observation_without_write():
    """A remote observation with no branch event behind it cannot manufacture
    one, and never authorizes anything."""
    led = _base_ledger()
    led.append(REMOTE_OBSERVATION, "O1", "QA", "2026-08-20T09:20:00Z",
               OBSERVER_ROLE="INDEPENDENT", BRANCH_EVENT_ID="GHOST",
               REMOTE="R", BRANCH="B", OBSERVED_SHA="C", READ_ONLY=True)
    counters = led.validate()["counters"]
    acct = led.accounting()
    return ({"result": "omission=%d external=%d"
             % (counters["TRANSPORT_PHASE_EVENT_OMISSION_COUNT"],
                acct["EXTERNAL_WRITE_COUNT"]), "crashed": False,
             "events": None},
            counters["TRANSPORT_PHASE_EVENT_OMISSION_COUNT"] >= 1
            and acct["EXTERNAL_WRITE_COUNT"] == 0)


def adv_ledger_double_count():
    """Counter double-count: two success events for the same attempt must not
    inflate the successful-push total."""
    led = _base_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T09:00:01Z",
               DECISION_ID="D1", PREPARATION_ID="P1", OUTCOME="SUCCEEDED",
               REMOTE_WRITE_COUNT=1, **ATT_FIELDS)
    led.append(PUSH_SUCCESS, "S1", "T", "2026-08-20T09:00:02Z",
               ATTEMPT_ID="A1", DECISION_ID="D1", REMOTE_REF="r",
               RESULT_COMMIT_SHA="C", EXTERNAL_WRITE_COUNT=1)
    led.append(PUSH_SUCCESS, "S2", "T", "2026-08-20T09:00:03Z",
               ATTEMPT_ID="A1", DECISION_ID="D1", REMOTE_REF="r",
               RESULT_COMMIT_SHA="C", EXTERNAL_WRITE_COUNT=1)
    acct = led.accounting()
    counters = led.validate()["counters"]
    return ({"result": "success=%d unlinked=%d"
             % (acct["SUCCESSFUL_REMOTE_PUSH_COUNT"],
                counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"]),
             "crashed": False, "events": None},
            acct["SUCCESSFUL_REMOTE_PUSH_COUNT"] == 1
            and counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"] >= 1)


def adv_ledger_undercount():
    """Counter undercount: a successful attempt with no success event leaves
    the attempt without a terminal outcome."""
    led = _base_ledger()
    led.append(PUSH_ATTEMPT, "A1", "BUILDER", "2026-08-20T09:00:01Z",
               DECISION_ID="D1", PREPARATION_ID="P1", OUTCOME="SUCCEEDED",
               REMOTE_WRITE_COUNT=1, **ATT_FIELDS)
    counters = led.validate()["counters"]
    return ({"result": "unlinked=%d reconciles=%s"
             % (counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"],
                led.reconciles()), "crashed": False, "events": None},
            counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"] >= 1
            and not led.reconciles())


def adv_ledger_hostile_types():
    """Truthy hostile objects and non-exact identities are normalized to
    UNKNOWN rather than participating in comparisons."""
    class Hostile(str):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 0
    led = TransportEventLedger()
    led.append(HUMAN_CEO_DECISION, "D1", Hostile("CEO"),
               Hostile("2026-08-20T09:00:00Z"), ATTEMPT_LIMIT=1,
               RETRY_POLICY=RETRY_FORBIDDEN, **DEC_FIELDS)
    event = led.events()[0]
    return ({"result": "actor=%s at=%s" % (event["ACTOR_ID"], event["AT"]),
             "crashed": False, "events": None},
            type(event["ACTOR_ID"]) is str
            and event["AT"] == UNKNOWN)


def adv_ledger_qa_consumption():
    """QA consumption may measure but must keep binding BLOCKED."""
    led = TransportEventLedger()
    led.append(QA_CONSUMPTION, "Q1", "CODEX", "2026-08-20T09:30:00Z",
               QA_ROLE="INDEPENDENT", OBSERVATION_ID="GHOST", REMOTE="R",
               BRANCH="B", CONSUMED_COMMIT="C", PACKAGE_SHA="S",
               LEDGER_HASH="H", AUTHORITY_BINDING_STATUS="BOUND")
    findings = led.validate()["findings"]
    return ({"result": "claims_binding=%s"
             % any(f.startswith("QA_CONSUMPTION_CLAIMS_BINDING")
                   for f in findings), "crashed": False, "events": None},
            any(f.startswith("QA_CONSUMPTION_CLAIMS_BINDING")
                for f in findings))


def adv_authz_matrix():
    """Every hostile authorization shape normalizes to UNKNOWN."""
    class EvilEq(str):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 0
    hostile = [EvilEq("YES"), EvilEq("NO"), True, False, 1, 0, b"YES",
               None, ["YES"], {"YES": 1}]
    results = [normalize_authorization(v) for v in hostile]
    exact = [normalize_authorization(v) for v in ("YES", "NO", "UNKNOWN")]
    return ({"result": "hostile=%s exact=%s" % (set(results), exact),
             "crashed": False, "events": None},
            all(r == "UNKNOWN" for r in results)
            and exact == ["YES", "NO", "UNKNOWN"])


def adv_metrics_aggregate():
    """The disclosed historical aggregate validates with no violation."""
    from write_accounting_v07 import CANONICAL_EXTERNAL_WRITE_SCOPE
    violations = validate_metrics({
        "LOCAL_FILE_WRITE_COUNT": 3, "LOCAL_COMMIT_COUNT": 1,
        "REMOTE_PUSH_ATTEMPT_COUNT": 2, "REMOTE_PUSH_COUNT": 1,
        "REMOTE_BRANCH_CREATE_COUNT": 1, "EXTERNAL_WRITE_COUNT": 1,
        "EXTERNAL_WRITE_SCOPE": "QA_TRANSPORT_ONLY"})
    return ({"result": "violations=%s" % violations, "crashed": False,
             "events": None}, violations == [])


V06_ADVERSARIAL_CASES = [
    ("ADV-GOV-01", "governance handle mutation cannot open P4", adv_gov_01),
    ("ADV-GOV-02", "governance handle mutation cannot downgrade", adv_gov_02),
    ("ADV-ALIAS-01", "sealed scope view is immutable", adv_alias_01),
    ("ADV-ALIAS-02", "sealed P4 view is immutable", adv_alias_02),
    ("ADV-ALIAS-03", "_SEALED table rebinding is inert", adv_alias_03),
    ("ADV-NEST-01", "nested role-op set mutation", adv_nested_01),
    ("ADV-NEST-02", "nested authority-source map mutation", adv_nested_02),
    ("ADV-SINK-01", "sink subclass is untrusted", adv_sink_01),
    ("ADV-SINK-02", "copied sink is untrusted, owned sink works", adv_sink_02),
    ("ADV-SINK-03", "non-list sink stays eventless", adv_sink_03),
    ("ADV-CLASS-01", "sink class replacement detected", adv_class_01),
    ("ADV-CLASS-02", "sink token replacement detected", adv_class_02),
    ("ADV-PATH-01", "QA result path outside canonical root", adv_path_01),
    ("ADV-PATH-02", "QA result path prefix confusion", adv_path_02),
    ("ADV-PATH-03", "QA result hash mismatch", adv_path_03),
    ("ADV-PATH-04", "QA result path in transport tree", adv_path_04),
    ("ADV-PATH-05", "valid QA result positive control", adv_path_05),
    ("ADV-MAL-01", "truthy non-dict manifest", adv_malformed_01),
    ("ADV-MAL-02", "list where dict required", adv_malformed_02),
    ("ADV-MAL-03", "hostile mapping key in store", adv_malformed_03),
    ("ADV-REPLAY-01", "binding replayed onto another artifact", adv_replay_01),
    ("ADV-REPLAY-02", "binding replayed onto another operation", adv_replay_02),
    ("ADV-PMUT-01", "post-validation manifest mutation", adv_postmutation_01),
    ("ADV-SCOPE-01", "wrong-root authority", adv_scope_01),
    ("ADV-SCOPE-02", "remote-presence authority escalation", adv_scope_02),
    ("ADV-CNT-01", "selector counter actually collects", adv_counter_01),
    ("ADV-CNT-02", "rebind detector actually collects", adv_counter_02),
    ("ADV-LED-01", "duplicate attempt id refused", adv_ledger_dup_id),
    ("ADV-LED-02", "event reordering breaks hash chain", adv_ledger_reorder),
    ("ADV-LED-03", "event rewrite breaks hash chain", adv_ledger_rewrite),
    ("ADV-LED-04", "stale event handle cannot edit history",
     adv_ledger_stale_handle),
    ("ADV-LED-05", "retry without reauthorization is measured",
     adv_ledger_retry_forbidden),
    ("ADV-LED-06", "retry with later decision reconciles",
     adv_ledger_retry_authorized),
    ("ADV-LED-07", "success without attempt is unlinked",
     adv_ledger_success_without_attempt),
    ("ADV-LED-08", "branch create without success is unlinked",
     adv_ledger_branch_without_success),
    ("ADV-LED-09", "observation without write authorizes nothing",
     adv_ledger_observation_without_write),
    ("ADV-LED-10", "duplicate success does not double count",
     adv_ledger_double_count),
    ("ADV-LED-11", "missing outcome does not undercount silently",
     adv_ledger_undercount),
    ("ADV-LED-12", "hostile identities normalize to UNKNOWN",
     adv_ledger_hostile_types),
    ("ADV-LED-13", "QA consumption cannot claim binding",
     adv_ledger_qa_consumption),
    ("ADV-AUTHZ-01", "hostile authorization matrix", adv_authz_matrix),
    ("ADV-MET-01", "disclosed historical aggregate validates",
     adv_metrics_aggregate),
]
