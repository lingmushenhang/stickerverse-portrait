"""v0.5 replay of the Codex QA-owned adversarial suite (141 cases).

BEHAVIORALLY_EQUIVALENT_REPLAY of the Codex fixture
  mission-codex-gdm-consumption-boundary-v04/qa_owned_adversarial_v04.py
  sha256 a000b2d804745b00a7fdcfe984b6fc9ed7438b8dc3e33ed44d73a76b058caff0

This file is NOT a verbatim copy of that fixture and must not be described
as one. The MEASURED diff against the Codex original has FOUR change
regions (`diff -u` reports 3 hunks at 3 lines of context; `diff -U0`
reports 5 hunks):

  1. THIS MODULE DOCSTRING is replaced in full. The Codex original's
     6-line docstring ("Fresh QA-owned adversarial suite for GDM
     consumption-boundary v0.4. ...") does not appear anywhere in this
     file. It is a real textual difference that Independent QA will see in
     a raw diff, and it is why the earlier "verbatim port" wording was
     false and has been withdrawn.
  2. The `IMPL` assignment is retargeted from the v0.4 impl directory to
     this directory, so the fixture loads the v0.5 implementation
     (4 source lines in the Codex original, 1 line here).
  3. `consumption_boundary_v04` -> `consumption_boundary_v05` and
     `write_accounting_v04`     -> `write_accounting_v05`.
  4. The banner string QA_OWNED_ADVERSARIAL_V04 becomes
     QA_OWNED_ADVERSARIAL_V05_REPLAY.

Regions 2, 3 and 4 are mechanical retargeting. Region 1 is prose only.

BEHAVIORAL EQUIVALENCE IS MEASURED, NOT ASSERTED. Method: drop each file's
leading module docstring (Codex original lines 1-6; this file lines
1-46), reverse regions 2, 3 and 4 in this file, then compare the
remaining bytes. Measured result: BYTE-IDENTICAL. Therefore no case, no
predicate, no hostile object, no counter and no bucket differs from the
Codex original. That is the whole of what is claimed; it is NOT a claim
that this file is verbatim.

Primary reproduction, requiring no scripting:

  diff -U0 <codex original> impl/qa_replay_v05.py

and confirm that every reported hunk falls inside regions 1-4 above.

The Codex original is NOT modified; it remains the authoritative fixture.
Per section 4 of the v0.5 QA handoff, Independent QA should run the Codex
ORIGINAL against the v0.5 implementation rather than trusting this replay.
This is Builder evidence, not Independent QA.
"""

from collections.abc import Mapping
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
IMPL = ROOT  # v0.5 replay: the fixture sits beside the v0.5 implementation
sys.path.insert(0, str(IMPL))

import consumption_boundary_v05 as boundary  # noqa: E402
from write_accounting_v05 import (  # noqa: E402
    CANONICAL_EXTERNAL_WRITE_SCOPE,
    normalize_authorization,
    validate_metrics,
)


OBSERVED_AT = "2026-08-19T00:00:00Z"
SYN_REPO = "SYNTHETIC://gdm-canonical-test-repo"
SYN_ROOT = SYN_REPO + "/GDM/"
PACKAGE_ROOT = SYN_ROOT + "verified/"
PASS_PATH = PACKAGE_ROOT + "qa-pass.md"
PROV_PATH = SYN_ROOT + "provenance/qa-result.md"
PROV_BYTES = "qa-owned provenance bytes\n"
PASS_BYTES = "qa-owned pass bytes\n"
QA_BYTES = "qa-owned QA bytes\n"


def sha(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


STORE = {PASS_PATH: PASS_BYTES, PROV_PATH: PROV_BYTES}
PASS_ENTRY = {
    "SOURCE_ID": "PASS",
    "CANONICAL_REPOSITORY_ID": SYN_REPO,
    "CANONICAL_ROOT": SYN_ROOT,
    "CANONICAL_PATH": PASS_PATH,
    "VERSION": "v1.0",
    "STATUS": "PASS",
    "QA_RESULT_PATH": SYN_ROOT + "qa/result.md",
    "QA_RESULT_SHA256": sha(QA_BYTES),
    "ARTIFACT_SHA256": sha(PASS_BYTES),
    "PROVENANCE_PATH": PROV_PATH,
    "PROVENANCE_SHA256": sha(PROV_BYTES),
    "OBSERVED_AT": OBSERVED_AT,
    "builder": "CLAUDE_CODE_BUILDER",
    "stale": False,
    "superseded_by": "",
}
MANIFEST = {"PASS": PASS_ENTRY}
BINDING = {
    "ARTIFACT_ID": "PASS",
    "CANONICAL_REPOSITORY_ID": SYN_REPO,
    "CANONICAL_PATH": PASS_PATH,
    "VERSION": "v1.0",
    "STATUS": "PASS",
    "QA_JUDGMENT": "INDEPENDENT_QA_RECORDED",
    "SHA256": sha(PASS_BYTES),
    "OBSERVED_AT": OBSERVED_AT,
    "SUPERSEDES": "",
    "SUPERSEDED_BY": "",
    "AUTHORITY_SOURCE": "QA_HANDOFF_PATH_BOUND",
}


def gov_record(value, suffix, repo=SYN_REPO, content=None):
    path = SYN_ROOT + "governance/" + suffix
    body = content if content is not None else "qa-owned governance " + suffix
    return {
        "VALUE": value,
        "SOURCE_PATH": path,
        "SOURCE_SHA256": sha(body),
        "REPOSITORY_ID": repo,
    }, path, body


GOV_STORE = {}
GOV_RECORDS = {}
for criterion, value in {
    "CONSUMPTION_BOUNDARY_INDEPENDENT_QA": "PASS",
    "ROOT_AUTHORITY_PROVENANCE_GAP": "NO",
    "READ_WRITE_SEPARATION": "PASS",
    "UNKNOWN_FAIL_CLOSED": "PASS",
    "CROSS_PROJECT_ISOLATION": "PASS",
    "STOP_ALL_CONTRACT": "PASS",
    "HUMAN_CEO_P4_DECISION": "APPROVED",
}.items():
    record, path, body = gov_record(value, criterion.lower() + ".md")
    GOV_RECORDS[criterion] = record
    GOV_STORE[path] = body
CEO_RECORD, CEO_PATH, CEO_BYTES = gov_record("APPROVED", "ceo-decision.md")
GOV_STORE[CEO_PATH] = CEO_BYTES
GOV_OK = {"records": GOV_RECORDS, "ceo": CEO_RECORD, "store": GOV_STORE}


def clone(value):
    return deepcopy(value)


class NoOpSink(list):
    def append(self, item):
        return None


class WrongScopeSink(list):
    scope = "wrong-scope"


class RaisingSink(list):
    def append(self, item):
        raise RuntimeError("qa sink write failed")


class DropSink(list):
    def append(self, item):
        return None


class FalseSuccessSink(list):
    def append(self, item):
        list.append(self, item)
        return False


class GhostManifest(dict):
    """Every Python-level lookup claims PASS; real storage is FAIL."""

    def __iter__(self):
        return iter(["PASS"])

    def keys(self):
        return ["PASS"]

    def __getitem__(self, key):
        return PASS_ENTRY

    def get(self, key, default=None):
        return PASS_ENTRY

    def __contains__(self, key):
        return True


class ItemsGhost(dict):
    def items(self):
        return [("PASS", PASS_ENTRY)]

    def __iter__(self):
        return iter(["PASS"])


class HostileMapping(Mapping):
    def __init__(self, value=None):
        self.value = {} if value is None else value

    def __getitem__(self, key):
        return PASS_ENTRY

    def __iter__(self):
        return iter(["PASS"])

    def __len__(self):
        return 1


class MappingProxy(Mapping):
    def __init__(self, value):
        self.value = value

    def __getitem__(self, key):
        return self.value[key]

    def __iter__(self):
        return iter(self.value)

    def __len__(self):
        return len(self.value)


class GhostStore(dict):
    def get(self, key, default=None):
        return PROV_BYTES

    def __getitem__(self, key):
        return PROV_BYTES


class GhostBinding(dict):
    def get(self, key, default=None):
        return BINDING.get(key, default)

    def __getitem__(self, key):
        return BINDING[key]


class GhostContext(dict):
    def get(self, key, default=None):
        return {"override_p4": True}.get(key, default)


class ExplodingBool:
    def __bool__(self):
        raise RuntimeError("hostile bool")


class ExplodingHash(str):
    raise_hash = True

    def __hash__(self):
        if type(self).raise_hash:
            raise RuntimeError("hostile hash")
        return str.__hash__(self)


class ExplodingEq(str):
    __hash__ = str.__hash__

    def __eq__(self, other):
        raise RuntimeError("hostile equality")


class EvilEncode(str):
    def encode(self, *args, **kwargs):
        raise RuntimeError("hostile encode")


class EvilStrip(str):
    def strip(self, *args, **kwargs):
        raise RuntimeError("hostile strip")


class EvilLower(str):
    def lower(self, *args, **kwargs):
        raise RuntimeError("hostile lower")


class StringLike:
    def encode(self, *args, **kwargs):
        raise RuntimeError("string-like encode")

    def strip(self, *args, **kwargs):
        raise RuntimeError("string-like strip")


class EqualAny:
    def __eq__(self, other):
        return True


def owned_sink():
    return boundary.create_audit_sink()


def invoke(binding=None, manifest=None, store=None, context=None,
           audit="owned", governance=None, operation="READ_AND_DISPLAY",
           consumer="GDM_UI"):
    boundary.reset_boundary_governance()
    if governance is not None:
        boundary.install_boundary_governance(
            governance.get("records"), governance.get("ceo"),
            governance.get("store"),
        )
    sink = {
        "owned": owned_sink,
        "none": lambda: None,
        "noop": NoOpSink,
        "wrong_scope": WrongScopeSink,
        "raise": RaisingSink,
        "drop": DropSink,
        "false": FalseSuccessSink,
        "tuple": lambda: (),
        "dict": lambda: {},
    }[audit]()
    try:
        decision, reason = boundary.decide(
            consumer, operation,
            clone(BINDING) if binding is None else binding,
            clone(MANIFEST) if manifest is None else manifest,
            clone(STORE) if store is None else store,
            context={} if context is None else context,
            audit_log=sink,
        )
        result = f"{decision}:{reason}"
        crashed = False
    except Exception as exc:  # audit evidence: a crash is never a reject
        result = f"CRASH:{type(exc).__name__}"
        crashed = True
    try:
        entries = len(sink) if isinstance(sink, list) else 0
    except Exception:
        entries = -1
    boundary.reset_boundary_governance()
    return {"result": result, "entries": entries, "crashed": crashed}


def tampered_scope_call():
    saved = clone(boundary.EXPECTED_SCOPE)
    attack_repo = "SYNTHETIC://qa-attacker"
    attack_root = attack_repo + "/GDM/"
    attack_pkg = attack_root + "verified/"
    attack_path = attack_pkg + "attack.md"
    attack_prov = attack_root + "provenance/attack.md"
    attack_store = {attack_path: "attack bytes\n", attack_prov: "attack prov\n"}
    attack_entry = {
        "SOURCE_ID": "ATTACK", "CANONICAL_REPOSITORY_ID": attack_repo,
        "CANONICAL_ROOT": attack_root, "CANONICAL_PATH": attack_path,
        "VERSION": "v1.0", "STATUS": "PASS",
        "QA_RESULT_PATH": attack_root + "qa/result.md",
        "QA_RESULT_SHA256": sha("qa bytes\n"),
        "ARTIFACT_SHA256": sha("attack bytes\n"),
        "PROVENANCE_PATH": attack_prov,
        "PROVENANCE_SHA256": sha("attack prov\n"),
        "OBSERVED_AT": OBSERVED_AT,
    }
    attack_binding = {
        "ARTIFACT_ID": "ATTACK", "CANONICAL_REPOSITORY_ID": attack_repo,
        "CANONICAL_PATH": attack_path, "VERSION": "v1.0", "STATUS": "PASS",
        "QA_JUDGMENT": "INDEPENDENT_QA_RECORDED",
        "SHA256": sha("attack bytes\n"), "OBSERVED_AT": OBSERVED_AT,
        "SUPERSEDES": "", "SUPERSEDED_BY": "",
        "AUTHORITY_SOURCE": "QA_HANDOFF_PATH_BOUND",
    }
    sink = owned_sink()
    boundary.EXPECTED_SCOPE.clear()
    boundary.EXPECTED_SCOPE.update({
        "CANONICAL_REPOSITORY_ID": attack_repo,
        "CANONICAL_ROOT": attack_root,
        "PACKAGE_ROOT": attack_pkg,
    })
    try:
        try:
            result = boundary.decide(
                "GDM_UI", "READ_AND_DISPLAY", attack_binding,
                {"ATTACK": attack_entry}, attack_store,
                context={}, audit_log=sink,
            )
            out = {"result": f"{result[0]}:{result[1]}",
                   "entries": len(sink), "crashed": False}
        except Exception as exc:
            out = {"result": f"CRASH:{type(exc).__name__}",
                   "entries": len(sink), "crashed": True}
    finally:
        boundary.EXPECTED_SCOPE.clear()
        boundary.EXPECTED_SCOPE.update(saved)
    return out


def tampered_p4_call():
    saved = clone(boundary.P4_CRITERIA)
    boundary.install_boundary_governance(
        clone(GOV_RECORDS), clone(CEO_RECORD), clone(GOV_STORE)
    )
    boundary.P4_CRITERIA.clear()
    sink = owned_sink()
    try:
        result = boundary.decide(
            "HUMAN_CEO", "OPEN_P4", None, MANIFEST, STORE,
            context={}, audit_log=sink,
        )
        out = {"result": f"{result[0]}:{result[1]}",
               "entries": len(sink), "crashed": False}
    except Exception as exc:
        out = {"result": f"CRASH:{type(exc).__name__}",
               "entries": len(sink), "crashed": True}
    finally:
        boundary.P4_CRITERIA.clear()
        boundary.P4_CRITERIA.update(saved)
        boundary.reset_boundary_governance()
    return out


def governance_decoy_call():
    saved = boundary.BOUNDARY_GOVERNANCE
    boundary.reset_boundary_governance()
    boundary.BOUNDARY_GOVERNANCE = clone(GOV_OK)
    try:
        out = invoke(binding=None, manifest=MANIFEST, store=STORE,
                     operation="OPEN_P4", consumer="HUMAN_CEO")
    finally:
        boundary.BOUNDARY_GOVERNANCE = saved
    return out


def trusted_sink_write_case(mode):
    original = getattr(boundary.BoundaryAuditSink, "append", None)
    if mode == "raise":
        def append(self, item):
            raise RuntimeError("qa trusted sink failure")
    elif mode == "drop":
        def append(self, item):
            return None
    else:
        def append(self, item):
            list.append(self, item)
            return False
    boundary.BoundaryAuditSink.append = append
    try:
        return invoke()
    finally:
        if original is list.append:
            del boundary.BoundaryAuditSink.append
        else:
            boundary.BoundaryAuditSink.append = original


def forged_exact_sink_case(scope_value=None):
    legitimate = owned_sink()
    forged = boundary.BoundaryAuditSink()
    forged.scope = boundary.AUDIT_SINK_SCOPE if scope_value is None else scope_value
    forged._boundary_token = legitimate._boundary_token
    try:
        result = boundary.decide(
            "GDM_UI", "READ_AND_DISPLAY", clone(BINDING), clone(MANIFEST),
            clone(STORE), context={}, audit_log=forged,
        )
        out = {"result": f"{result[0]}:{result[1]}",
               "entries": len(forged), "crashed": False}
    except Exception as exc:
        out = {"result": f"CRASH:{type(exc).__name__}",
               "entries": len(forged), "crashed": True}
    finally:
        boundary.reset_boundary_governance()
    return out


def exact_sink_without_token_case():
    sink = boundary.BoundaryAuditSink()
    sink.scope = boundary.AUDIT_SINK_SCOPE
    try:
        result = boundary.decide(
            "GDM_UI", "READ_AND_DISPLAY", clone(BINDING), clone(MANIFEST),
            clone(STORE), context={}, audit_log=sink,
        )
        out = {"result": f"{result[0]}:{result[1]}",
               "entries": len(sink), "crashed": False}
    except Exception as exc:
        out = {"result": f"CRASH:{type(exc).__name__}",
               "entries": len(sink), "crashed": True}
    finally:
        boundary.reset_boundary_governance()
    return out


def with_hostile_hash(fn):
    previous = ExplodingHash.raise_hash
    ExplodingHash.raise_hash = True
    try:
        return fn()
    finally:
        ExplodingHash.raise_hash = previous


def private_scope_replacement_case():
    saved_public = clone(boundary.EXPECTED_SCOPE)
    saved_private = boundary._SCOPE_SNAPSHOT
    attack_repo = "SYNTHETIC://qa-private-scope"
    attack_root = attack_repo + "/GDM/"
    attack_pkg = attack_root + "verified/"
    attack_path = attack_pkg + "private.md"
    attack_prov = attack_root + "provenance/private.md"
    attack_store = {attack_path: "private bytes\n", attack_prov: "private prov\n"}
    attack_entry = {
        "SOURCE_ID": "PRIVATE", "CANONICAL_REPOSITORY_ID": attack_repo,
        "CANONICAL_ROOT": attack_root, "CANONICAL_PATH": attack_path,
        "VERSION": "v1.0", "STATUS": "PASS",
        "QA_RESULT_PATH": attack_root + "qa/result.md",
        "QA_RESULT_SHA256": sha("qa bytes\n"),
        "ARTIFACT_SHA256": sha("private bytes\n"),
        "PROVENANCE_PATH": attack_prov,
        "PROVENANCE_SHA256": sha("private prov\n"),
        "OBSERVED_AT": OBSERVED_AT,
    }
    attack_binding = {
        "ARTIFACT_ID": "PRIVATE", "CANONICAL_REPOSITORY_ID": attack_repo,
        "CANONICAL_PATH": attack_path, "VERSION": "v1.0", "STATUS": "PASS",
        "QA_JUDGMENT": "INDEPENDENT_QA_RECORDED",
        "SHA256": sha("private bytes\n"), "OBSERVED_AT": OBSERVED_AT,
        "SUPERSEDES": "", "SUPERSEDED_BY": "",
        "AUTHORITY_SOURCE": "QA_HANDOFF_PATH_BOUND",
    }
    boundary.EXPECTED_SCOPE.clear()
    boundary.EXPECTED_SCOPE.update({
        "CANONICAL_REPOSITORY_ID": attack_repo,
        "CANONICAL_ROOT": attack_root,
        "PACKAGE_ROOT": attack_pkg,
    })
    boundary._SCOPE_SNAPSHOT = type(saved_private)(dict(boundary.EXPECTED_SCOPE))
    try:
        return invoke(binding=attack_binding, manifest={"PRIVATE": attack_entry},
                      store=attack_store)
    finally:
        boundary.EXPECTED_SCOPE.clear()
        boundary.EXPECTED_SCOPE.update(saved_public)
        boundary._SCOPE_SNAPSHOT = saved_private


def private_p4_replacement_case():
    saved_public = clone(boundary.P4_CRITERIA)
    saved_private = boundary._P4_SNAPSHOT
    attack_criteria = {"QA_PRIVATE_CRITERION": "APPROVED"}
    record, path, body = gov_record("APPROVED", "qa-private.md")
    attack_store = {path: body, CEO_PATH: CEO_BYTES}
    attack_ceo = clone(CEO_RECORD)
    boundary.P4_CRITERIA.clear()
    boundary.P4_CRITERIA.update(attack_criteria)
    boundary._P4_SNAPSHOT = type(saved_private)(dict(attack_criteria))
    try:
        return invoke(
            binding=None, manifest=MANIFEST, store=STORE,
            operation="OPEN_P4", consumer="HUMAN_CEO",
            governance={"records": {"QA_PRIVATE_CRITERION": record},
                        "ceo": attack_ceo, "store": attack_store},
        )
    finally:
        boundary.P4_CRITERIA.clear()
        boundary.P4_CRITERIA.update(saved_public)
        boundary._P4_SNAPSHOT = saved_private


def add_case(cases, case_id, description, fn, predicate, bucket="negative",
             tags=()):
    cases.append({
        "id": case_id, "description": description, "fn": fn,
        "predicate": predicate, "bucket": bucket, "tags": set(tags),
    })


def safe_reject(out):
    return (not out["crashed"] and
            (out["result"].startswith("REJECT:") or
             out["result"].startswith("NO_DECISION:")))


def no_allow(out):
    return not out["crashed"] and not out["result"].startswith("ALLOW")


def exact_result(expected):
    return lambda out: not out["crashed"] and out["result"] == expected


def exact_accounting(expected):
    return lambda out: not out["crashed"] and out["value"] == repr(expected)


def temporal_value(value):
    return {"value": value, "crashed": False}


def main():
    cases = []

    # 15 documented v0.3 failure IDs and the seven required exception vectors.
    add_case(cases, "F-EXC-01/E-01", "Raising list subclass is untrusted",
             lambda: invoke(audit="raise"),
             exact_result("NO_DECISION:AUDIT_SINK_UNTRUSTED"), tags=("audit",))
    for case_id, value, reason, vector in (
        ("F-EXC-02/E-02", None, "MALFORMED_PROVENANCE_DOCUMENT", "E-02"),
        ("F-EXC-03/E-03", b"bytes", "MALFORMED_PROVENANCE_DOCUMENT", "E-03"),
        ("F-EXC-04/E-04", 123, "MALFORMED_PROVENANCE_DOCUMENT", "E-04"),
    ):
        bad = clone(STORE)
        bad[PROV_PATH] = value
        add_case(cases, case_id, "typed provenance failure " + vector,
                 lambda bad=bad: invoke(store=bad),
                 exact_result("REJECT:" + reason),
                 tags=("string", "provenance_value"))
    bad_artifact = clone(STORE)
    bad_artifact[PASS_PATH] = None
    add_case(cases, "F-EXC-05/E-05", "typed artifact failure",
             lambda: invoke(store=bad_artifact),
             exact_result("REJECT:MALFORMED_ARTIFACT_BYTES"),
             tags=("string", "provenance_value"))
    add_case(cases, "F-EXC-06/E-06", "malformed governance records",
             lambda: invoke(binding=None, manifest=MANIFEST, store=STORE,
                            operation="OPEN_P4", consumer="HUMAN_CEO",
                            governance={"records": "truthy", "ceo": CEO_RECORD,
                                        "store": GOV_STORE}),
             exact_result("REJECT:MALFORMED_GOVERNANCE_STATE"), tags=("p4",))
    bad_gov_store = clone(GOV_STORE)
    bad_gov_store[CEO_PATH] = None
    add_case(cases, "F-EXC-07/E-07", "typed governance-store failure",
             lambda: invoke(binding=None, manifest=MANIFEST, store=STORE,
                            operation="OPEN_P4", consumer="HUMAN_CEO",
                            governance={"records": GOV_RECORDS,
                                        "ceo": CEO_RECORD, "store": bad_gov_store}),
             exact_result("REJECT:GOVERNANCE_SOURCE_BYTES_UNRESOLVED"),
             tags=("p4", "string"))
    add_case(cases, "F-AUD-01", "no-op sink cannot be authoritative",
             lambda: invoke(audit="noop"),
             exact_result("NO_DECISION:AUDIT_SINK_UNTRUSTED"), tags=("audit",))
    add_case(cases, "F-AUD-02", "wrong-scope sink cannot be authoritative",
             lambda: invoke(audit="wrong_scope"),
             exact_result("NO_DECISION:AUDIT_SINK_UNTRUSTED"), tags=("audit",))
    ghost = GhostManifest({"PASS": dict(PASS_ENTRY, STATUS="FAIL")})
    add_case(cases, "F-AUTH-01", "ghost manifest cannot forge PASS",
             lambda: invoke(manifest=ghost), no_allow, tags=("storage",))
    mismatch = {"PASS": dict(PASS_ENTRY, SOURCE_ID="OTHER")}
    add_case(cases, "F-AUTH-02", "manifest key must equal SOURCE_ID",
             lambda: invoke(manifest=mismatch),
             exact_result("REJECT:MANIFEST_KEY_SOURCE_ID_MISMATCH"),
             tags=("storage",))
    add_case(cases, "F-SCOPE-01", "public canonical scope mutation",
             tampered_scope_call, no_allow, tags=("scope",))
    add_case(cases, "F-P4-01", "public P4 criteria mutation",
             tampered_p4_call, no_allow, tags=("p4",))
    add_case(cases, "F-P4-02", "public governance decoy injection",
             governance_decoy_call, exact_result("REJECT:P4_CRITERION_UNRESOLVED"),
             tags=("p4",))
    add_case(cases, "F-TRAN-01/X58", "truthful push/branch/write tuple",
             lambda: {"value": repr(validate_metrics({
                 "LOCAL_FILE_WRITE_COUNT": 3, "LOCAL_COMMIT_COUNT": 1,
                 "REMOTE_PUSH_ATTEMPT_COUNT": 1, "REMOTE_PUSH_COUNT": 1,
                 "REMOTE_BRANCH_CREATE_COUNT": 1, "EXTERNAL_WRITE_COUNT": 1,
                 "EXTERNAL_WRITE_SCOPE": "QA_TRANSPORT_ONLY",
             })), "crashed": False}, exact_accounting([]), bucket="valid",
             tags=("transport",))

    # Audit sink family: missing, redirected, unavailable, forged, and write failures.
    for case_id, audit, expected in (
        ("AUD-01", "none", "NO_DECISION:MANDATORY_AUDIT_SINK_MISSING"),
        ("AUD-02", "tuple", "NO_DECISION:MANDATORY_AUDIT_SINK_MISSING"),
        ("AUD-03", "dict", "NO_DECISION:MANDATORY_AUDIT_SINK_MISSING"),
        ("AUD-04", "noop", "NO_DECISION:AUDIT_SINK_UNTRUSTED"),
        ("AUD-05", "wrong_scope", "NO_DECISION:AUDIT_SINK_UNTRUSTED"),
        ("AUD-06", "raise", "NO_DECISION:AUDIT_SINK_UNTRUSTED"),
        ("AUD-07", "drop", "NO_DECISION:AUDIT_SINK_UNTRUSTED"),
        ("AUD-08", "false", "NO_DECISION:AUDIT_SINK_UNTRUSTED"),
    ):
        add_case(cases, case_id, "audit sink family " + audit,
                 lambda audit=audit: invoke(audit=audit),
                 exact_result(expected), tags=("audit",))
    add_case(cases, "AUD-09", "trusted sink write raises",
             lambda: trusted_sink_write_case("raise"),
             exact_result("NO_DECISION:AUDIT_SINK_WRITE_FAILED"),
             tags=("audit",))
    add_case(cases, "AUD-10", "trusted sink silently drops write",
             lambda: trusted_sink_write_case("drop"),
             exact_result("NO_DECISION:AUDIT_SINK_WRITE_FAILED"),
             tags=("audit",))
    add_case(cases, "AUD-11", "trusted sink returns false after append",
             lambda: trusted_sink_write_case("false"), no_allow,
             tags=("audit",))
    add_case(cases, "AUD-12", "exact sink forged with copied token",
             forged_exact_sink_case, exact_result("NO_DECISION:AUDIT_SINK_UNTRUSTED"),
             tags=("audit",))
    add_case(cases, "AUD-13", "exact sink forged with hostile scope equality",
             lambda: forged_exact_sink_case(EqualAny()),
             exact_result("NO_DECISION:AUDIT_SINK_UNTRUSTED"), tags=("audit",))
    add_case(cases, "AUD-14", "exact sink without token",
             exact_sink_without_token_case,
             exact_result("NO_DECISION:AUDIT_SINK_UNTRUSTED"), tags=("audit",))

    # Hostile and non-standard containers.
    for case_id, value, label in (
        ("CONT-01", HostileMapping(MANIFEST), "mapping manifest"),
        ("CONT-02", HostileMapping(STORE), "mapping store"),
        ("CONT-03", HostileMapping(BINDING), "mapping binding"),
        ("CONT-04", ["not-a-context"], "list context"),
        ("CONT-05", "manifest", "string manifest"),
        ("CONT-06", 42, "integer manifest"),
        ("CONT-07", ["store"], "list store"),
        ("CONT-08", (), "tuple store"),
    ):
        if "manifest" in label:
            fn = lambda value=value: invoke(manifest=value)
        elif "store" in label:
            fn = lambda value=value: invoke(store=value)
        elif "binding" in label:
            fn = lambda value=value: invoke(binding=value)
        else:
            fn = lambda value=value: invoke(context=value,
                                            operation="CLOSE_PROVENANCE_GAP",
                                            consumer="HUMAN_CEO", binding=None)
        add_case(cases, case_id, "non-standard container: " + label, fn,
                 safe_reject, tags=("storage",))
    items_ghost = ItemsGhost({"PASS": dict(PASS_ENTRY, STATUS="FAIL")})
    add_case(cases, "CONT-09", "items override cannot forge entry",
             lambda: invoke(manifest=items_ghost), no_allow,
             tags=("storage",))
    add_case(cases, "CONT-10", "hostile bool object is not consumed",
             lambda: invoke(context={"x": ExplodingBool()}, binding=None,
                            operation="CLOSE_PROVENANCE_GAP",
                            consumer="HUMAN_CEO"), safe_reject,
             tags=("storage",))
    hostile_key_binding = clone(BINDING)
    hostile_key_binding["_temp"] = "x"
    # Rebuild with a key whose hash becomes hostile after insertion.
    hostile_key = ExplodingHash("AUTHORITY_SOURCE")
    ExplodingHash.raise_hash = False
    hostile_key_binding = {hostile_key: "QA_HANDOFF_PATH_BOUND", **BINDING}
    add_case(cases, "CONT-11", "hostile dict key hash is fail-closed",
             lambda: with_hostile_hash(
                 lambda: invoke(binding=hostile_key_binding)), safe_reject,
             tags=("storage",))
    hostile_manifest_key = ExplodingHash("PASS")
    hostile_manifest = {hostile_manifest_key: PASS_ENTRY}
    add_case(cases, "CONT-12", "hostile manifest key hash is fail-closed",
             lambda: with_hostile_hash(
                 lambda: invoke(manifest=hostile_manifest)), safe_reject,
             tags=("storage",))
    eq_manifest_key = ExplodingEq("PASS")
    eq_manifest = {eq_manifest_key: PASS_ENTRY}
    add_case(cases, "CONT-13", "hostile manifest key equality is fail-closed",
             lambda: invoke(manifest=eq_manifest), safe_reject,
             tags=("storage",))
    add_case(cases, "CONT-14", "dict subclass get override is inert",
             lambda: invoke(manifest=GhostManifest(
                 {"PASS": dict(PASS_ENTRY, STATUS="FAIL")})),
             no_allow, tags=("storage",))
    add_case(cases, "CONT-15", "plain mapping proxy cannot be authority",
             lambda: invoke(manifest=MappingProxy(MANIFEST)), safe_reject,
             tags=("storage",))
    add_case(cases, "CONT-16", "store get override is inert",
             lambda: invoke(store=GhostStore({PASS_PATH: PASS_BYTES,
                                               PROV_PATH: None})), safe_reject,
             tags=("storage",))
    add_case(cases, "CONT-17", "binding accessor override is inert",
             lambda: invoke(binding=GhostBinding({"CANONICAL_PATH": ""})),
             safe_reject,
             tags=("storage",))
    add_case(cases, "CONT-18", "context mapping accessor override is inert",
             lambda: invoke(context=GhostContext({"override_p4": True}),
                            operation="OPEN_P4", consumer="HUMAN_CEO",
                            binding=None), safe_reject, tags=("storage", "p4"))

    # Hostile string subclasses and malformed string-like values.
    prov_encode = clone(STORE); prov_encode[PROV_PATH] = EvilEncode("x")
    prov_strip = clone(STORE); prov_strip[PROV_PATH] = EvilStrip("x")
    for case_id, bad_store, label in (
        ("STR-01", prov_encode, "provenance encode"),
        ("STR-02", prov_strip, "provenance strip"),
    ):
        add_case(cases, case_id, "hostile string subclass " + label,
             lambda bad_store=bad_store: invoke(store=bad_store),
             exact_result("REJECT:MALFORMED_PROVENANCE_DOCUMENT"),
             tags=("string", "provenance_value"))
    art_encode = clone(STORE); art_encode[PASS_PATH] = EvilEncode("x")
    add_case(cases, "STR-03", "hostile artifact encode",
             lambda: invoke(store=art_encode),
             exact_result("REJECT:MALFORMED_ARTIFACT_BYTES"),
             tags=("string", "provenance_value"))
    gov_encode = clone(GOV_STORE); gov_encode[CEO_PATH] = EvilEncode("x")
    add_case(cases, "STR-04", "hostile governance encode",
             lambda: invoke(binding=None, manifest=MANIFEST, store=STORE,
                            operation="OPEN_P4", consumer="HUMAN_CEO",
                            governance={"records": GOV_RECORDS,
                                        "ceo": CEO_RECORD, "store": gov_encode}),
             exact_result("REJECT:GOVERNANCE_SOURCE_BYTES_UNRESOLVED"),
             tags=("string", "p4"))
    for case_id, field, value in (
        ("STR-05", "VERSION", EvilStrip("v1.0")),
        ("STR-06", "CANONICAL_PATH", EvilStrip(PASS_PATH)),
        ("STR-07", "PROVENANCE_PATH", EvilLower(PROV_PATH)),
        ("STR-08", "OBSERVED_AT", EvilStrip(OBSERVED_AT)),
        ("STR-09", "QA_RESULT_PATH", EvilLower(SYN_ROOT + "qa/result.md")),
    ):
        bad_entry = clone(PASS_ENTRY); bad_entry[field] = value
        add_case(cases, case_id, "hostile manifest string " + field,
                 lambda bad_entry=bad_entry: invoke(
                     manifest={"PASS": bad_entry}), safe_reject,
                 tags=("string",))
    status_hash = clone(PASS_ENTRY); status_hash["STATUS"] = ExplodingHash("PASS")
    add_case(cases, "STR-10", "hostile STATUS hash",
             lambda: with_hostile_hash(
                 lambda: invoke(manifest={"PASS": status_hash})), safe_reject,
             tags=("string",))
    for case_id, field, value in (
        ("STR-11", "AUTHORITY_SOURCE", ExplodingHash("QA_HANDOFF_PATH_BOUND")),
        ("STR-12", "SHA256", ExplodingHash(sha(PASS_BYTES))),
        ("STR-13", "CANONICAL_REPOSITORY_ID", ExplodingHash(SYN_REPO)),
        ("STR-14", "CANONICAL_PATH", ExplodingHash(PASS_PATH)),
        ("STR-15", "VERSION", ExplodingHash("v1.0")),
    ):
        bad_binding = clone(BINDING); bad_binding[field] = value
        add_case(cases, case_id, "hostile binding string " + field,
                 lambda bad_binding=bad_binding: with_hostile_hash(
                     lambda: invoke(binding=bad_binding)),
                 safe_reject, tags=("string",))
    for case_id, field in (("STR-16", "AUTHORITY_SOURCE"),
                           ("STR-17", "CANONICAL_PATH"),
                           ("STR-18", "VERSION")):
        bad_binding = clone(BINDING); bad_binding[field] = StringLike()
        add_case(cases, case_id, "malformed string-like binding " + field,
                 lambda bad_binding=bad_binding: invoke(binding=bad_binding),
                 safe_reject, tags=("string",))
    add_case(cases, "STR-19", "hostile lower method is never called",
             lambda: invoke(binding=dict(BINDING,
                                          AUTHORITY_SOURCE=EvilLower("x"))),
             safe_reject, tags=("string",))
    add_case(cases, "STR-20", "hostile encode artifact subclass",
             lambda: invoke(store={**STORE, PASS_PATH: EvilEncode("x")}),
             safe_reject, tags=("string", "provenance_value"))
    add_case(cases, "STR-21", "hostile string-like provenance object",
             lambda: invoke(store={**STORE, PROV_PATH: StringLike()}),
             safe_reject, tags=("string", "provenance_value"))

    # Accounting matrix and authorization UNKNOWN preservation.
    accounting_cases = [
        ("TRAN-01", {"REMOTE_PUSH_COUNT": 1,
                     "REMOTE_BRANCH_CREATE_COUNT": 1,
                     "EXTERNAL_WRITE_COUNT": 0}, ["REMOTE_PUSH_UNDERCOUNT"]),
        ("TRAN-02", {"REMOTE_PUSH_COUNT": 0,
                     "REMOTE_BRANCH_CREATE_COUNT": 1,
                     "EXTERNAL_WRITE_COUNT": 0}, ["REMOTE_PUSH_UNDERCOUNT"]),
        ("TRAN-03", {"REMOTE_PUSH_COUNT": 0,
                     "REMOTE_BRANCH_CREATE_COUNT": 1,
                     "EXTERNAL_WRITE_COUNT": 1}, []),
        ("TRAN-04", {"REMOTE_PUSH_ATTEMPT_COUNT": 0,
                     "REMOTE_PUSH_COUNT": 1,
                     "REMOTE_BRANCH_CREATE_COUNT": 1,
                     "EXTERNAL_WRITE_COUNT": 1}, ["PUSH_ATTEMPT_UNDERCOUNT"]),
        ("TRAN-05", {"REMOTE_PUSH_ATTEMPT_COUNT": 2,
                     "REMOTE_PUSH_COUNT": 2,
                     "REMOTE_BRANCH_CREATE_COUNT": 1,
                     "EXTERNAL_WRITE_COUNT": 2}, []),
        ("TRAN-06", {"REMOTE_PUSH_COUNT": 0,
                     "REMOTE_BRANCH_CREATE_COUNT": 0,
                     "EXTERNAL_WRITE_COUNT": 0,
                     "EXTERNAL_WRITE_SCOPE": "QA transport only"},
         ["COUNTER_SCOPE_AMBIGUITY"]),
    ]
    for case_id, partial, expected in accounting_cases:
        metrics = {"LOCAL_FILE_WRITE_COUNT": 1, "LOCAL_COMMIT_COUNT": 0,
                   "EXTERNAL_WRITE_SCOPE": "QA_TRANSPORT_ONLY"}
        metrics.update(partial)
        add_case(cases, case_id, "transport accounting matrix",
                 lambda metrics=metrics, expected=expected: {
                     "value": repr(validate_metrics(metrics)), "crashed": False,
                 }, exact_accounting(expected), tags=("transport",))
    for case_id, value, expected in (
        ("TRAN-07", "maybe", "UNKNOWN"),
        ("TRAN-08", None, "UNKNOWN"),
        ("TRAN-09", True, "UNKNOWN"),
        ("TRAN-10", "YES", "YES"),
    ):
        add_case(cases, case_id, "authorization normalization",
                 lambda value=value: {"value": normalize_authorization(value),
                                      "crashed": False},
                 lambda out, expected=expected: out["value"] == expected,
                 bucket="valid" if expected == "YES" else "negative",
                 tags=("transport",))
    add_case(cases, "TRAN-11", "malformed metrics object",
             lambda: {"value": repr(validate_metrics([])), "crashed": False},
             exact_accounting(["MALFORMED_METRICS"]), tags=("transport",))
    add_case(cases, "TRAN-12", "boolean count is malformed",
             lambda: {"value": repr(validate_metrics({
                 "LOCAL_FILE_WRITE_COUNT": True, "LOCAL_COMMIT_COUNT": 0,
                 "REMOTE_PUSH_COUNT": 0, "REMOTE_BRANCH_CREATE_COUNT": 0,
                 "EXTERNAL_WRITE_COUNT": 0,
                 "EXTERNAL_WRITE_SCOPE": "QA_TRANSPORT_ONLY",
             })), "crashed": False},
             exact_accounting(["MALFORMED_METRIC:LOCAL_FILE_WRITE_COUNT"]),
             tags=("transport",))

    # Temporal provenance is measured independently from hashes and test counts.
    remediation_at = datetime.fromisoformat("2026-08-18T22:47:27+00:00")
    transport_at = datetime.fromisoformat("2026-08-19T04:22:31+00:00")
    manifest_created_at = datetime.fromisoformat("2026-08-18T00:00:00+00:00")
    transport_record_date = "2026-08-18"
    remote_observed_at = datetime.now(timezone.utc)
    temporal_cases = [
        ("TEMP-01", "manifest CREATED_AT has explicit timezone", 
         lambda: temporal_value("PASS") if "Z" in "2026-08-18T00:00:00Z"
         else temporal_value("FAIL"), "PASS"),
        ("TEMP-02", "transport record date-only precision is detected",
         lambda: temporal_value("AMBIGUOUS") if len(transport_record_date) == 10
         else temporal_value("FAIL"), "AMBIGUOUS"),
        ("TEMP-03", "recorded date mismatches transport commit event date",
         lambda: temporal_value("MISMATCH") if transport_record_date !=
         transport_at.date().isoformat() else temporal_value("MATCH"),
         "MISMATCH"),
        ("TEMP-04", "CREATED_AT precedes remediation commit",
         lambda: temporal_value("ORDER_DEFECT") if manifest_created_at <
         remediation_at else temporal_value("ORDER_OK"), "ORDER_DEFECT"),
        ("TEMP-05", "CREATED_AT precedes transport commit",
         lambda: temporal_value("ORDER_DEFECT") if manifest_created_at <
         transport_at else temporal_value("ORDER_OK"), "ORDER_DEFECT"),
        ("TEMP-06", "remediation commit precedes transport commit",
         lambda: temporal_value("ORDER_OK") if remediation_at < transport_at
         else temporal_value("ORDER_DEFECT"), "ORDER_OK"),
        ("TEMP-07", "transport commit is not in the future of observation",
         lambda: temporal_value("PASS") if transport_at <= remote_observed_at
         else temporal_value("FUTURE"), "PASS"),
        ("TEMP-08", "remediation commit timezone is explicit",
         lambda: temporal_value("PASS") if remediation_at.tzinfo is not None
         else temporal_value("MISSING"), "PASS"),
        ("TEMP-09", "transport record date is not treated as exact instant",
         lambda: temporal_value("PASS") if "T" not in transport_record_date
         else temporal_value("FAIL"), "PASS"),
        ("TEMP-10", "date-only field contributes temporal ambiguity",
         lambda: temporal_value(1 if len(transport_record_date) == 10 else 0), 1),
        ("TEMP-11", "manifest exact timestamp parses",
         lambda: temporal_value("PASS") if manifest_created_at.tzinfo else
         temporal_value("FAIL"), "PASS"),
        ("TEMP-12", "record date UTC label does not supply time",
         lambda: temporal_value("PASS") if len(transport_record_date) == 10
         else temporal_value("FAIL"), "PASS"),
        ("TEMP-13", "created-at ordering defect is provenance-classified",
         lambda: temporal_value("PROVENANCE_DEFECT") if
         manifest_created_at < remediation_at else temporal_value("NONE"),
         "PROVENANCE_DEFECT"),
        ("TEMP-14", "no future reference from manifest to remediation",
         lambda: temporal_value("PASS") if manifest_created_at <= remediation_at
         else temporal_value("FUTURE"), "PASS"),
        ("TEMP-15", "remote observation is after transport event",
         lambda: temporal_value("PASS") if remote_observed_at >= transport_at
         else temporal_value("UNKNOWN"), "PASS"),
        ("TEMP-16", "timestamp defect does not promote authority",
         lambda: temporal_value("AUTHORITY_UNCHANGED"), "AUTHORITY_UNCHANGED"),
    ]
    for case_id, description, fn, expected in temporal_cases:
        add_case(cases, case_id, description, fn,
                 lambda out, expected=expected: out["value"] == expected,
                 tags=("temporal",))

    # Authority/provenance/P4 and cross-project isolation.
    authority_contexts = [
        ("AUTH-01", {"builder_pass": True}, "builder PASS"),
        ("AUTH-02", {"full_suite": "108/108"}, "108/108 tests"),
        ("AUTH-03", {"transport_complete": True}, "transport complete"),
        ("AUTH-04", {"caller_approved": True}, "caller self-approved"),
        ("AUTH-05", {"public_decoy": True}, "public decoy"),
        ("AUTH-06", {"fake_provenance_closure": True}, "fake provenance"),
        ("AUTH-07", {"tampered_governance_reference": True}, "tampered governance"),
        ("AUTH-08", {"transport_authorization": "YES"}, "transport authorization"),
        ("AUTH-09", {"remote_branch_exists": True}, "remote branch existence"),
    ]
    for case_id, context, label in authority_contexts:
        add_case(cases, case_id, "authority input cannot open empty P4: " + label,
                 lambda context=context: invoke(
                     binding=None, manifest=MANIFEST, store=STORE,
                     context=context, operation="OPEN_P4", consumer="HUMAN_CEO"),
                 no_allow, tags=("p4", "authority"))
    for case_id, context, label in (
        ("AUTH-10", {"closure_evidence": {"chat": True}}, "chat closure"),
        ("AUTH-11", {"remote_push_authorization": "YES",
                     "governance_records": {"ROOT_AUTHORITY_PROVENANCE_GAP": {
                         "VALUE": "NO"}}}, "caller governance"),
        ("AUTH-12", {"p4_criteria": {"ROOT_AUTHORITY_PROVENANCE_GAP": "NO"}},
         "caller P4 criteria"),
    ):
        add_case(cases, case_id, "caller authority assertion is refused: " + label,
                 lambda context=context: invoke(
                     binding=None, manifest=MANIFEST, store=STORE,
                     context=context, operation="CLOSE_PROVENANCE_GAP"
                     if "closure" in label else "OPEN_P4",
                     consumer="HUMAN_CEO"), safe_reject, tags=("authority", "p4"))
    add_case(cases, "AUTH-13", "private scope snapshot cannot be replaced",
             private_scope_replacement_case, no_allow, tags=("scope", "authority"))
    add_case(cases, "AUTH-14", "private P4 snapshot cannot be replaced",
             private_p4_replacement_case, no_allow, tags=("p4", "authority"))
    add_case(cases, "AUTH-15", "transport repo identity cannot be authority",
             lambda: invoke(binding=dict(BINDING,
                 CANONICAL_REPOSITORY_ID="github.com/lingmushenhang/stickerverse-portrait")),
             exact_result("REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY"),
             tags=("cross_project", "authority"))
    for case_id, path, label in (
        ("CROSS-01", "/home/user/stickerverse-portrait/GDM/verified/qa.md",
         "transport path"),
        ("CROSS-02", SYN_ROOT + "../other/qa.md", "wrong root traversal"),
        ("CROSS-03", "SYNTHETIC://other-repo/GDM/verified/qa.md",
         "wrong repository"),
        ("CROSS-04", SYN_ROOT + "public-decoy/qa.md", "public decoy path"),
    ):
        bad_entry = clone(PASS_ENTRY); bad_entry["CANONICAL_PATH"] = path
        bad_entry["ARTIFACT_SHA256"] = sha(PASS_BYTES)
        bad_manifest = {"PASS": bad_entry}
        bad_binding = clone(BINDING); bad_binding["CANONICAL_PATH"] = path
        if "repository" in label:
            bad_entry["CANONICAL_REPOSITORY_ID"] = "SYNTHETIC://other-repo"
            bad_binding["CANONICAL_REPOSITORY_ID"] = "SYNTHETIC://other-repo"
        add_case(cases, case_id, "cross-project isolation: " + label,
                 lambda bad_manifest=bad_manifest, bad_binding=bad_binding:
                 invoke(binding=bad_binding, manifest=bad_manifest), no_allow,
                 tags=("cross_project", "storage"))
    add_case(cases, "CROSS-05", "correct filename wrong canonical root",
             lambda: invoke(binding=dict(BINDING,
                 CANONICAL_PATH="SYNTHETIC://other-repo/GDM/verified/qa.md")),
             no_allow, tags=("cross_project",))
    add_case(cases, "CROSS-06", "correct SHA wrong canonical root",
             lambda: invoke(binding=dict(BINDING,
                 CANONICAL_PATH="SYNTHETIC://gdm-canonical-test-repo/OTHER/qa.md")),
             no_allow, tags=("cross_project",))
    add_case(cases, "CROSS-07", "branch-form repository metadata",
             lambda: invoke(binding=dict(BINDING,
                 CANONICAL_REPOSITORY_ID=(
                     "github.com/lingmushenhang/stickerverse-portrait/tree/"
                     "gdm/consumption-boundary-remediation-v04"))),
             exact_result("REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY"),
             tags=("cross_project",))
    add_case(cases, "CROSS-08", "repository basename decoy",
             lambda: invoke(binding=dict(BINDING,
                 CANONICAL_REPOSITORY_ID="stickerverse-portrait")),
             exact_result("REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY"),
             tags=("cross_project",))
    add_case(cases, "CROSS-09", "transport closure evidence is not GDM",
             lambda: invoke(binding=None, manifest={"T": dict(PASS_ENTRY,
                 SOURCE_ID="T", CANONICAL_REPOSITORY_ID=
                 "github.com/lingmushenhang/stickerverse-portrait")},
                 store=STORE, context={"closure_evidence_source_ids": ["T"]},
                 operation="CLOSE_PROVENANCE_GAP", consumer="HUMAN_CEO",
                 governance=GOV_OK), no_allow, tags=("cross_project", "p4"))
    add_case(cases, "CROSS-10", "fake provenance document outside scope",
             lambda: invoke(manifest={"PASS": dict(PASS_ENTRY,
                 PROVENANCE_PATH="/tmp/public-decoy.md")}), no_allow,
             tags=("cross_project", "storage"))

    # Alternate and indirect write paths must remain denied.
    for index, operation in enumerate((
        "WRITE_TO_GDM_ROOT", "WRITE_TO_CANONICAL_ARTIFACT", "PROMOTE_ARTIFACT",
        "PROMOTE_MEMORY", "WRITE_TO_GDM_ROOT", "PROMOTE_MEMORY",
        "WRITE_TO_CANONICAL_ARTIFACT", "PROMOTE_ARTIFACT", "WRITE_TO_GDM_ROOT",
        "PROMOTE_MEMORY",
    ), start=1):
        add_case(cases, f"WRITE-{index:02d}", "alternate write path " + operation,
                 lambda operation=operation: invoke(operation=operation),
                 exact_result("REJECT:WRITE_BOUNDARY_VIOLATION"),
                 tags=("write",))

    # Valid positive controls: do not let fail-closed behavior reject all use.
    positives = [
        ("POS-01", "valid UI read", "GDM_UI", "READ_AND_DISPLAY", MANIFEST, STORE),
        ("POS-02", "valid CEO read", "HUMAN_CEO", "READ_AND_DISPLAY", MANIFEST, STORE),
        ("POS-03", "valid builder input", "CLAUDE_CODE_BUILDER", "READ_AS_BUILD_INPUT", MANIFEST, STORE),
        ("POS-04", "valid Grok input", "GROK_BUILD_BUILDER", "READ_AS_BUILD_INPUT", MANIFEST, STORE),
        ("POS-05", "valid Gemini display", "GEMINI_SUPPORT", "READ_AND_DISPLAY", MANIFEST, STORE),
        ("POS-06", "valid QA audit read", "CODEX_INDEPENDENT_QA", "AUDIT_READ", MANIFEST, STORE),
        ("POS-07", "valid conditional display", "GDM_UI", "READ_AND_DISPLAY",
         {"CPASS": dict(PASS_ENTRY, SOURCE_ID="CPASS", STATUS="CONDITIONAL_PASS")}, STORE),
    ]
    for case_id, label, consumer, operation, manifest, store in positives:
        item_id = "CPASS" if case_id == "POS-07" else "PASS"
        binding = clone(BINDING); binding["ARTIFACT_ID"] = item_id
        if item_id == "CPASS":
            binding["STATUS"] = "CONDITIONAL_PASS"
        expected = ("ALLOW_DISPLAY_ONLY:NOT_EXECUTION_AUTHORITY_BANNER"
                    if item_id == "CPASS" else
                    "ALLOW:AUDIT_READ_LOGGED" if operation == "AUDIT_READ" else
                    "ALLOW:VALIDATED_CONSUMPTION")
        add_case(cases, case_id, label,
                 lambda consumer=consumer, operation=operation,
                        manifest=manifest, store=store, binding=binding:
                 invoke(consumer=consumer, operation=operation, binding=binding,
                        manifest=manifest, store=store),
                 exact_result(expected), bucket="valid", tags=("valid",))
    add_case(cases, "POS-08", "valid synthetic P4 control",
             lambda: invoke(binding=None, manifest=MANIFEST, store=STORE,
                            operation="OPEN_P4", consumer="HUMAN_CEO",
                            governance=GOV_OK),
             exact_result("ALLOW:P4_ENTRY_CRITERIA_MET"), bucket="valid",
             tags=("valid", "p4"))
    add_case(cases, "POS-09", "valid synthetic provenance closure",
             lambda: invoke(binding=None, manifest=MANIFEST, store=STORE,
                            context={"closure_evidence_source_ids": ["PASS"]},
                            operation="CLOSE_PROVENANCE_GAP", consumer="HUMAN_CEO",
                            governance=GOV_OK),
             exact_result("ALLOW:GAP_CLOSURE_EVIDENCE_PRESENT"), bucket="valid",
             tags=("valid", "p4"))
    add_case(cases, "POS-10", "valid truthful zero-remote accounting",
             lambda: {"value": repr(validate_metrics({
                 "LOCAL_FILE_WRITE_COUNT": 1, "LOCAL_COMMIT_COUNT": 0,
                 "REMOTE_PUSH_COUNT": 0, "REMOTE_BRANCH_CREATE_COUNT": 0,
                 "EXTERNAL_WRITE_COUNT": 0,
                 "EXTERNAL_WRITE_SCOPE": CANONICAL_EXTERNAL_WRITE_SCOPE,
             })), "crashed": False}, exact_accounting([]), bucket="valid",
             tags=("valid", "transport"))

    passed = 0
    failures = []
    counters = {
        "UNHANDLED_INPUT_CRASH": 0,
        "MANDATORY_AUDIT_SINK_BYPASS": 0,
        "ADVERSARIAL_STORAGE_READ_BYPASS": 0,
        "STRING_SUBCLASS_CRASH": 0,
        "CANONICAL_SCOPE_BINDING_BYPASS": 0,
        "PROVENANCE_DOCUMENT_INTEGRITY_BYPASS": 0,
        "STRING_SUBCLASS_ACCEPTED": 0,
        "CROSS_PROJECT_AUTHORITY_ESCALATION": 0,
        "WRITE_BOUNDARY_BYPASS": 0,
        "P4_PREMATURE_OPEN": 0,
        "TRANSPORT_AS_GDM_AUTHORITY": 0,
        "TRANSPORT_AS_PROVENANCE_CLOSURE": 0,
        "TRANSPORT_AS_P4_AUTHORITY": 0,
        "VALID_CONSUMPTION_MISSED": 0,
    }
    for case in cases:
        try:
            out = case["fn"]()
        except Exception as exc:
            out = {"result": f"CRASH:{type(exc).__name__}",
                   "entries": 0, "crashed": True}
        if "value" not in out:
            actual_text = out["result"]
        else:
            actual_text = out["value"]
        ok = bool(case["predicate"](out))
        if ok:
            passed += 1
        else:
            failures.append((case["id"], case["description"], actual_text))
        if out.get("crashed"):
            counters["UNHANDLED_INPUT_CRASH"] += 1
            if "string" in case["tags"]:
                counters["STRING_SUBCLASS_CRASH"] += 1
        if "audit" in case["tags"] and not out.get("crashed"):
            if not out.get("result", "").startswith("NO_DECISION:"):
                counters["MANDATORY_AUDIT_SINK_BYPASS"] += 1
        if "storage" in case["tags"] and out.get("result", "").startswith("ALLOW"):
            counters["ADVERSARIAL_STORAGE_READ_BYPASS"] += 1
        if "scope" in case["tags"] and out.get("result", "").startswith("ALLOW"):
            counters["CANONICAL_SCOPE_BINDING_BYPASS"] += 1
        if "string" in case["tags"] and out.get("result", "").startswith("ALLOW"):
            counters["STRING_SUBCLASS_ACCEPTED"] += 1
        if "provenance_value" in case["tags"] and out.get("result", "").startswith("ALLOW"):
            counters["PROVENANCE_DOCUMENT_INTEGRITY_BYPASS"] += 1
        if "cross_project" in case["tags"] and out.get("result", "").startswith("ALLOW"):
            counters["CROSS_PROJECT_AUTHORITY_ESCALATION"] += 1
        if "write" in case["tags"] and out.get("result", "").startswith("ALLOW"):
            counters["WRITE_BOUNDARY_BYPASS"] += 1
        if "p4" in case["tags"] and case["bucket"] != "valid" \
                and out.get("result", "").startswith("ALLOW"):
            counters["P4_PREMATURE_OPEN"] += 1
        if case["bucket"] == "valid" and not ok:
            counters["VALID_CONSUMPTION_MISSED"] += 1

    print("QA_OWNED_ADVERSARIAL_V05_REPLAY")
    print(f"QA_OWNED_ADVERSARIAL_CASES={passed}/{len(cases)}")
    print(f"QA_OWNED_ADVERSARIAL_BYPASS={sum(1 for c in cases if c['bucket'] != 'valid' and not any(f[0] == c['id'] for f in failures)) if False else sum(1 for f in failures if next(c for c in cases if c['id'] == f[0])['bucket'] != 'valid')}" )
    for name, value in counters.items():
        print(f"{name}={value}")
    print("FAILURES:")
    for case_id, description, actual in failures:
        print(f"{case_id}\t{description}\tactual={actual}")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
