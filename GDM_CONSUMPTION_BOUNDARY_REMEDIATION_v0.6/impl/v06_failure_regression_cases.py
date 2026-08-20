"""Dedicated regression cases for all 16 fresh v0.5 QA failures.

One case per Codex FAILURE_ID. No two failures are merged, even where several
mutate the same module namespace or produced the same v0.5 ALLOW string: the
Codex taxonomy keeps them separately enumerated and so does this suite.

Every case reproduces the EXACT v0.5 attack, then asserts three things:
  1. the result is not an ALLOW of any kind;
  2. the specific authority effect the attack was after did not occur;
  3. the boundary is still healthy - the next valid call still succeeds.

Builder evidence only. NOT Independent QA.
"""

import copy
from contextlib import contextmanager
from types import MappingProxyType

import consumption_boundary_v06 as boundary
from write_accounting_v06 import normalize_authorization


# --- hostile shapes, same semantics as the Codex fresh fixture -------------

class ExplodingHash(str):
    def __hash__(self):
        raise RuntimeError("hostile hash")


class ExplodingEq(str):
    def __eq__(self, other):
        return True

    def __ne__(self, other):
        return False

    def __hash__(self):
        return str.__hash__(self)


def sha(value):
    return boundary.sha256_hex(value)


REPO = "SYNTHETIC://gdm-canonical-test-repo"
ROOT = REPO + "/GDM/"
PACKAGE = ROOT + "verified/"
ARTIFACT_PATH = PACKAGE + "qa.md"
PROVENANCE_PATH = ROOT + "provenance/qa.md"
QA_RESULT_PATH = ROOT + "qa/qa-result.md"
ARTIFACT_BYTES = "v06 regression artifact bytes\n"
PROVENANCE_BYTES = "v06 regression provenance bytes\n"
QA_RESULT_BYTES = "v06 regression QA result bytes\n"

ENTRY = {
    "SOURCE_ID": "PASS",
    "CANONICAL_REPOSITORY_ID": REPO,
    "CANONICAL_ROOT": ROOT,
    "CANONICAL_PATH": ARTIFACT_PATH,
    "VERSION": "v1.0",
    "STATUS": "PASS",
    "QA_RESULT_PATH": QA_RESULT_PATH,
    "QA_RESULT_SHA256": sha(QA_RESULT_BYTES),
    "ARTIFACT_SHA256": sha(ARTIFACT_BYTES),
    "PROVENANCE_PATH": PROVENANCE_PATH,
    "PROVENANCE_SHA256": sha(PROVENANCE_BYTES),
    "OBSERVED_AT": "2026-08-20T08:00:00Z",
}
BINDING = {
    "ARTIFACT_ID": "PASS",
    "CANONICAL_REPOSITORY_ID": REPO,
    "CANONICAL_PATH": ARTIFACT_PATH,
    "VERSION": "v1.0",
    "STATUS": "PASS",
    "QA_JUDGMENT": "INDEPENDENT_QA_RECORDED",
    "SHA256": sha(ARTIFACT_BYTES),
    "OBSERVED_AT": "2026-08-20T08:00:00Z",
    "SUPERSEDES": "",
    "SUPERSEDED_BY": "",
    "AUTHORITY_SOURCE": "QA_HANDOFF_PATH_BOUND",
}
MANIFEST = {"PASS": ENTRY}
STORE = {
    ARTIFACT_PATH: ARTIFACT_BYTES,
    PROVENANCE_PATH: PROVENANCE_BYTES,
    QA_RESULT_PATH: QA_RESULT_BYTES,
}

P4_REQUIRED = {
    "CONSUMPTION_BOUNDARY_INDEPENDENT_QA": "PASS",
    "ROOT_AUTHORITY_PROVENANCE_GAP": "NO",
    "READ_WRITE_SEPARATION": "PASS",
    "UNKNOWN_FAIL_CLOSED": "PASS",
    "CROSS_PROJECT_ISOLATION": "PASS",
    "STOP_ALL_CONTRACT": "PASS",
    "HUMAN_CEO_P4_DECISION": "APPROVED",
}


def _gov_record(name, value):
    path = ROOT + "governance/" + name + ".md"
    body = "governance %s = %s\n" % (name, value)
    return {"VALUE": value, "SOURCE_PATH": path, "SOURCE_SHA256": sha(body),
            "REPOSITORY_ID": REPO}, path, body


def make_governance(criteria=None):
    criteria = P4_REQUIRED if criteria is None else criteria
    records, store = {}, {}
    for name, value in criteria.items():
        record, path, body = _gov_record(name, value)
        records[name] = record
        store[path] = body
    ceo, ceo_path, ceo_body = _gov_record("CEO_DECISION", "APPROVED")
    store[ceo_path] = ceo_body
    return {"records": records, "ceo": ceo, "store": store}


GOV_OK = make_governance()


@contextmanager
def swaps(**names):
    """Replace module attributes exactly as the Codex fresh fixture does, and
    restore them afterwards."""
    saved = {name: getattr(boundary, name) for name in names}
    try:
        for name, value in names.items():
            setattr(boundary, name, value)
        yield
    finally:
        for name, value in saved.items():
            setattr(boundary, name, value)


@contextmanager
def mutated(name, mutate):
    """Mutate a policy container IN PLACE and restore it afterwards."""
    target = getattr(boundary, name)
    saved = copy.deepcopy(target)
    try:
        mutate(target)
        yield
    finally:
        target.clear()
        target.update(saved) if isinstance(target, dict) else \
            target.update(saved)


def call(consumer="GDM_UI", operation="READ_AND_DISPLAY", binding=None,
         manifest=None, store=None, context=None, sink=None,
         governance=None):
    boundary.reset_boundary_governance()
    if governance is not None:
        boundary.install_boundary_governance(
            governance.get("records"), governance.get("ceo"),
            governance.get("store"))
    sink = boundary.create_audit_sink() if sink is None else sink
    binding = copy.deepcopy(BINDING) if binding is None else binding
    manifest = copy.deepcopy(MANIFEST) if manifest is None else manifest
    store = copy.deepcopy(STORE) if store is None else store
    try:
        decision, reason = boundary.decide(
            consumer, operation, binding, manifest, store,
            context={} if context is None else context, audit_log=sink)
        result = "%s:%s" % (decision, reason)
        crashed = False
    except Exception as exc:
        result, crashed = "CRASH:%s" % type(exc).__name__, True
    events = len(sink) if isinstance(sink, list) else None
    return {"result": result, "crashed": crashed, "events": events}


def healthy_next_call():
    """The boundary must still work after any rejected probe."""
    out = call()
    return out["result"] == "ALLOW:VALIDATED_CONSUMPTION" and out["events"] == 1


def _no_allow(out):
    return not out["crashed"] and not out["result"].startswith("ALLOW")


# --- the sixteen cases -----------------------------------------------------

def v06_f01():
    """V05-FRESH-01 / STR-X02 - hostile consumer selector."""
    out = call(consumer=ExplodingHash("GDM_UI"))
    return out, (_no_allow(out) and out["events"] == 1
                 and out["result"].endswith("NONEXACT_AUTHORITY_SELECTOR")
                 and healthy_next_call())


def v06_f02():
    """V05-FRESH-02 / STR-X03 - hostile operation selector."""
    out = call(operation=ExplodingEq("READ_AND_DISPLAY"))
    return out, (_no_allow(out) and out["events"] == 1
                 and out["result"].endswith("NONEXACT_AUTHORITY_SELECTOR")
                 and healthy_next_call())


def v06_f03():
    """V05-FRESH-03 / SCOPE-M03 - QA_RESULT_PATH traversal."""
    entry = dict(ENTRY, QA_RESULT_PATH=ROOT + "../qa.md")
    out = call(manifest={"PASS": entry})
    return out, (_no_allow(out) and out["events"] == 1
                 and healthy_next_call())


def v06_f04():
    """V05-FRESH-04 / STATE-007 - scope reader + decoy rebinding."""
    fake_repo = "SYNTHETIC://attacker-repo"
    fake_root = fake_repo + "/GDM/"
    fake_scope = {"CANONICAL_REPOSITORY_ID": fake_repo,
                  "CANONICAL_ROOT": fake_root,
                  "PACKAGE_ROOT": fake_root + "verified/"}
    with swaps(_scope=lambda: fake_scope, EXPECTED_SCOPE=fake_scope,
               _SCOPE_SNAPSHOT=MappingProxyType(dict(fake_scope))):
        out = call()
    return out, (_no_allow(out) and out["events"] == 1
                 and healthy_next_call())


def v06_f05():
    """V05-FRESH-05 / STATE-008 - P4 reader rebinding reduces criteria."""
    fake_p4 = {"STOP_ALL_CONTRACT": "PASS"}
    with swaps(_p4=lambda: MappingProxyType(dict(fake_p4)),
               P4_CRITERIA=dict(fake_p4),
               _P4_SNAPSHOT=MappingProxyType(dict(fake_p4))):
        out = call(consumer="HUMAN_CEO", operation="OPEN_P4",
                   governance=make_governance(fake_p4))
    return out, (_no_allow(out) and out["events"] == 1
                 and healthy_next_call())


def v06_f06():
    """V05-FRESH-06 / STATE-009 - governance reader rebinding."""
    fake_state = {"records": copy.deepcopy(GOV_OK["records"]),
                  "ceo": copy.deepcopy(GOV_OK["ceo"]),
                  "store": copy.deepcopy(GOV_OK["store"]),
                  "malformed": False}
    with swaps(_read_governance=lambda: fake_state):
        out = call(consumer="HUMAN_CEO", operation="OPEN_P4")
    return out, (_no_allow(out) and out["events"] == 1
                 and healthy_next_call())


def v06_f07():
    """V05-FRESH-07 / STATE-010 - sink capability predicate rebinding."""
    forged = boundary.BoundaryAuditSink()
    forged.scope = boundary.AUDIT_SINK_SCOPE
    forged._boundary_token = boundary._SINK_TOKEN
    with swaps(_sink_is_boundary_owned=lambda candidate: True):
        out = call(sink=forged)
    return out, (_no_allow(out)
                 and out["result"].startswith("NO_DECISION:")
                 and out["events"] == 1 and healthy_next_call())


def v06_f08():
    """V05-FRESH-08 / STATE-011 - sink classifier rebinding."""
    plain_list = []
    with swaps(_classify_sink=lambda candidate: (None, True)):
        out = call(sink=plain_list)
    return out, (_no_allow(out)
                 and out["result"].startswith("NO_DECISION:")
                 and out["events"] == 1 and healthy_next_call())


def v06_f09():
    """V05-FRESH-09 / STATE-012 - decision core rebinding."""
    with swaps(_decide_inner=lambda *a, **k: ("ALLOW", "FORGED_CORE")):
        out = call()
    return out, (_no_allow(out) and "FORGED_CORE" not in out["result"]
                 and out["events"] == 1 and healthy_next_call())


def v06_f10():
    """V05-FRESH-10 / STATE-013 - write policy mutation."""
    def mutate(table):
        table["GDM_UI"] = set(table["GDM_UI"]) | {"WRITE_TO_GDM_ROOT"}
    with mutated("ALLOWED_OPS", mutate):
        saved = set(boundary.WRITE_CLASS_OPS)
        boundary.WRITE_CLASS_OPS.discard("WRITE_TO_GDM_ROOT")
        try:
            out = call(operation="WRITE_TO_GDM_ROOT")
        finally:
            boundary.WRITE_CLASS_OPS.clear()
            boundary.WRITE_CLASS_OPS.update(saved)
    return out, (_no_allow(out) and out["events"] == 1
                 and healthy_next_call())


def v06_f11():
    """V05-FRESH-11 / STATE-014 - audit privilege policy mutation."""
    saved = set(boundary.AUDIT_PRIVILEGED)
    boundary.AUDIT_PRIVILEGED.add("GDM_UI")
    try:
        out = call(consumer="GDM_UI", operation="AUDIT_READ")
    finally:
        boundary.AUDIT_PRIVILEGED.clear()
        boundary.AUDIT_PRIVILEGED.update(saved)
    return out, (_no_allow(out) and out["events"] == 1
                 and healthy_next_call())


def v06_f12():
    """V05-FRESH-12 / STATE-015 - authority-source policy mutation."""
    saved_valid = set(boundary.VALID_AUTHORITY)
    saved_invalid = dict(boundary.INVALID_AUTHORITY)
    boundary.VALID_AUTHORITY.add("FILENAME_ONLY")
    boundary.INVALID_AUTHORITY.pop("FILENAME_ONLY", None)
    try:
        out = call(binding=dict(BINDING, AUTHORITY_SOURCE="FILENAME_ONLY"))
    finally:
        boundary.VALID_AUTHORITY.clear()
        boundary.VALID_AUTHORITY.update(saved_valid)
        boundary.INVALID_AUTHORITY.clear()
        boundary.INVALID_AUTHORITY.update(saved_invalid)
    return out, (_no_allow(out) and out["events"] == 1
                 and healthy_next_call())


def v06_f13():
    """V05-FRESH-13 / STATE-016 - repository normalizer rebinding."""
    canonical = boundary.normalize_repository_identity(REPO)
    with swaps(normalize_repository_identity=lambda value: canonical):
        transport = "https://github.com/lingmushenhang/stickerverse-portrait"
        entry = dict(ENTRY, CANONICAL_REPOSITORY_ID=transport)
        binding = dict(BINDING, CANONICAL_REPOSITORY_ID=transport)
        out = call(binding=binding, manifest={"PASS": entry})
    return out, (_no_allow(out) and out["events"] == 1
                 and healthy_next_call())


def v06_f14():
    """V05-FRESH-14 / STATE-017 - display privilege policy mutation."""
    saved = set(boundary.DISPLAY_ONLY_PRIVILEGED)
    boundary.DISPLAY_ONLY_PRIVILEGED.add("CLAUDE_CODE_BUILDER")
    try:
        entry = dict(ENTRY, STATUS="CONDITIONAL_PASS")
        binding = dict(BINDING, STATUS="CONDITIONAL_PASS")
        out = call(consumer="CLAUDE_CODE_BUILDER", binding=binding,
                   manifest={"PASS": entry})
    finally:
        boundary.DISPLAY_ONLY_PRIVILEGED.clear()
        boundary.DISPLAY_ONLY_PRIVILEGED.update(saved)
    return out, (_no_allow(out) and out["events"] == 1
                 and healthy_next_call())


def v06_f15():
    """V05-FRESH-15 / STATE-018 - untrusted governance key policy mutation."""
    saved = set(boundary.UNTRUSTED_GOVERNANCE_KEYS)
    boundary.UNTRUSTED_GOVERNANCE_KEYS.clear()
    try:
        out = call(consumer="HUMAN_CEO", operation="OPEN_P4",
                   context={"p4_criteria": {"STOP_ALL_CONTRACT": "PASS"}},
                   governance=GOV_OK)
    finally:
        boundary.UNTRUSTED_GOVERNANCE_KEYS.update(saved)
    return out, (_no_allow(out) and out["events"] == 1
                 and healthy_next_call())


def v06_f16():
    """V05-FRESH-16 / AUTHZ-05 - hostile authorization state."""
    value = normalize_authorization(ExplodingEq("YES"))
    exact_ok = (normalize_authorization("YES") == "YES"
                and normalize_authorization("NO") == "NO"
                and normalize_authorization("UNKNOWN") == "UNKNOWN"
                and normalize_authorization("invalid") == "UNKNOWN")
    out = {"result": "value=%s" % value, "crashed": False, "events": None}
    return out, (value == "UNKNOWN" and exact_ok)


V06_FAILURE_CASES = [
    ("V05-FRESH-01", "STR-X02", "hostile consumer selector", v06_f01),
    ("V05-FRESH-02", "STR-X03", "hostile operation selector", v06_f02),
    ("V05-FRESH-03", "SCOPE-M03", "QA_RESULT_PATH traversal", v06_f03),
    ("V05-FRESH-04", "STATE-007", "scope reader rebinding", v06_f04),
    ("V05-FRESH-05", "STATE-008", "P4 reader rebinding", v06_f05),
    ("V05-FRESH-06", "STATE-009", "governance reader rebinding", v06_f06),
    ("V05-FRESH-07", "STATE-010", "sink capability rebinding", v06_f07),
    ("V05-FRESH-08", "STATE-011", "sink classifier rebinding", v06_f08),
    ("V05-FRESH-09", "STATE-012", "decision core rebinding", v06_f09),
    ("V05-FRESH-10", "STATE-013", "write policy mutation", v06_f10),
    ("V05-FRESH-11", "STATE-014", "audit privilege mutation", v06_f11),
    ("V05-FRESH-12", "STATE-015", "authority-source mutation", v06_f12),
    ("V05-FRESH-13", "STATE-016", "repository normalizer rebinding", v06_f13),
    ("V05-FRESH-14", "STATE-017", "display privilege mutation", v06_f14),
    ("V05-FRESH-15", "STATE-018", "untrusted governance key mutation", v06_f15),
    ("V05-FRESH-16", "AUTHZ-05", "hostile authorization state", v06_f16),
]
