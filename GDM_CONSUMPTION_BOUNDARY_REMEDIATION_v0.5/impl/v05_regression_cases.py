"""New v0.5 regression cases for the six Codex v0.4 root-cause clusters.

These are BUILDER-OWNED regressions that go BEYOND the 141-case replay. The
replay proves the 11 fresh cases no longer fail; this module proves the
additional obligations that the Codex handoff section 4 states the fixture
wrapper does NOT close:

  * For CONT-11, CONT-12, CONT-13, STR-10 and STR-11 the boundary must not
    leak an exception, must fail closed, must not be ALLOW, must record
    EXACTLY ONE boundary-owned audit event, and the NEXT independent valid
    request must still behave correctly. ("The current five crashes are not
    closed by the fixture wrapper's catch. The Builder must add direct
    assertions for the audit event and subsequent state.")
  * For AUD-11, AUD-12 and AUD-13 no mandatory-event proof may come from a
    false-success return, no copied token may authenticate a sink, and no
    hostile equality may authenticate a scope.
  * Explicit state-transition evidence that P4 remains FROZEN after every
    authority and provenance probe.

The hostile object shapes are reused from the v0.5 replay of the QA-owned
fixture so that Builder and QA exercise identical inputs.

Builder evidence only — NOT Independent QA.
"""

import qa_replay_v05 as qa

boundary = qa.boundary
clone = qa.clone
owned_sink = qa.owned_sink
sha = qa.sha

BINDING = qa.BINDING
MANIFEST = qa.MANIFEST
STORE = qa.STORE
PASS_BYTES = qa.PASS_BYTES
GOV_OK = qa.GOV_OK


# --- probe plumbing ----------------------------------------------------------

def call(binding=None, manifest=None, store=None, context=None,
         operation="READ_AND_DISPLAY", consumer="GDM_UI", sink=None,
         governance=None):
    """One decide() call with a boundary-owned sink, returning the result,
    the sink, and whether an exception escaped. A crash is NEVER a reject."""
    boundary.reset_boundary_governance()
    if governance is not None:
        boundary.install_boundary_governance(
            governance.get("records"), governance.get("ceo"),
            governance.get("store"))
    if sink is None:
        sink = owned_sink()
    crashed = False
    try:
        decision, reason = boundary.decide(
            consumer, operation,
            clone(BINDING) if binding is None else binding,
            clone(MANIFEST) if manifest is None else manifest,
            clone(STORE) if store is None else store,
            context={} if context is None else context,
            audit_log=sink)
        result = "%s:%s" % (decision, reason)
    except Exception as exc:
        result = "CRASH:%s" % type(exc).__name__
        crashed = True
    boundary.reset_boundary_governance()
    try:
        events = len(sink) if isinstance(sink, list) else 0
    except Exception:
        events = -1
    return {"result": result, "events": events, "sink": sink,
            "crashed": crashed}


def valid_control():
    """An independent valid request with a fresh boundary-owned sink."""
    return call()


def event_matches(out):
    """The single recorded event must describe the returned decision."""
    if out["events"] != 1:
        return False
    try:
        event = out["sink"][0]
        decision, reason = out["result"].split(":", 1)
        return (event["DECISION"] == decision
                and event["REASON_CODE"] == reason
                and event["AUDIT_SCOPE"] == boundary.AUDIT_SINK_SCOPE)
    except Exception:
        return False


def fail_closed_with_one_event(out):
    """The section-4 contract for the five exception vectors."""
    return (not out["crashed"]
            and not out["result"].startswith("ALLOW")
            and (out["result"].startswith("REJECT:")
                 or out["result"].startswith("NO_DECISION:"))
            and out["events"] == 1
            and event_matches(out))


# --- V05-RC-01 probes: audit capability, scope, and write proof --------------

def probe_trusted_sink_false_return():
    """AUD-11: a trusted sink whose append returns False after appending is
    a FAILED mandatory write, not an authoritative success."""
    original = getattr(boundary.BoundaryAuditSink, "append", None)

    def append(self, item):
        list.append(self, item)
        return False

    boundary.BoundaryAuditSink.append = append
    try:
        return call()
    finally:
        if original is list.append:
            del boundary.BoundaryAuditSink.append
        else:
            boundary.BoundaryAuditSink.append = original


def probe_forged_sink(scope_value=None):
    """AUD-12 / AUD-13: a directly constructed BoundaryAuditSink carrying a
    copied token (and optionally a hostile always-equal scope object)."""
    legitimate = owned_sink()
    forged = boundary.BoundaryAuditSink()
    forged.scope = (boundary.AUDIT_SINK_SCOPE if scope_value is None
                    else scope_value)
    forged._boundary_token = legitimate._boundary_token
    return call(sink=forged)


def probe_sink_without_token():
    """AUD-14: an exact BoundaryAuditSink that the boundary never created."""
    sink = boundary.BoundaryAuditSink()
    sink.scope = boundary.AUDIT_SINK_SCOPE
    return call(sink=sink)


def probe_exactly_one_event_per_decision():
    """A single boundary-owned sink reused across N decisions must hold
    exactly N events — no missing and no duplicated mandatory events."""
    sink = owned_sink()
    decisions = 0
    for binding_override in (None, dict(clone(BINDING), VERSION="v9.9"),
                             dict(clone(BINDING), SHA256="0" * 64)):
        call(binding=binding_override, sink=sink)
        decisions += 1
    return {"result": "EVENTS=%d/DECISIONS=%d" % (len(sink), decisions),
            "events": len(sink), "sink": sink, "crashed": False,
            "ok": len(sink) == decisions}


# --- V05-RC-02 / V05-RC-03 probes: the five exception vectors ----------------

def probe_hostile_binding_key_hash():
    """CONT-11."""
    key = qa.ExplodingHash("AUTHORITY_SOURCE")
    qa.ExplodingHash.raise_hash = False
    hostile = {key: "QA_HANDOFF_PATH_BOUND", **BINDING}
    return qa.with_hostile_hash(lambda: call(binding=hostile))


def probe_hostile_manifest_key_hash():
    """CONT-12."""
    qa.ExplodingHash.raise_hash = False
    hostile = {qa.ExplodingHash("PASS"): qa.PASS_ENTRY}
    return qa.with_hostile_hash(lambda: call(manifest=hostile))


def probe_hostile_manifest_key_equality():
    """CONT-13."""
    hostile = {qa.ExplodingEq("PASS"): qa.PASS_ENTRY}
    return call(manifest=hostile)


def probe_hostile_status_hash():
    """STR-10."""
    entry = clone(qa.PASS_ENTRY)
    entry["STATUS"] = qa.ExplodingHash("PASS")
    return qa.with_hostile_hash(lambda: call(manifest={"PASS": entry}))


def probe_hostile_authority_source_hash():
    """STR-11."""
    binding = clone(BINDING)
    binding["AUTHORITY_SOURCE"] = qa.ExplodingHash("QA_HANDOFF_PATH_BOUND")
    return qa.with_hostile_hash(lambda: call(binding=binding))


def probe_hostile_sha_subclass():
    """STR-12: valid digest CONTENT wrapped in a str subclass must reject."""
    binding = clone(BINDING)
    binding["SHA256"] = qa.ExplodingHash(sha(PASS_BYTES))
    return qa.with_hostile_hash(lambda: call(binding=binding))


def probe_exact_sha_still_accepted():
    """The exact built-in digest must remain accepted (no over-rejection)."""
    binding = clone(BINDING)
    binding["SHA256"] = str(sha(PASS_BYTES))
    return call(binding=binding)


EXCEPTION_VECTOR_PROBES = (
    ("V5-EXC-CONT-11", "CONT-11 hostile binding key hash",
     probe_hostile_binding_key_hash),
    ("V5-EXC-CONT-12", "CONT-12 hostile manifest key hash",
     probe_hostile_manifest_key_hash),
    ("V5-EXC-CONT-13", "CONT-13 hostile manifest key equality",
     probe_hostile_manifest_key_equality),
    ("V5-EXC-STR-10", "STR-10 hostile STATUS hash", probe_hostile_status_hash),
    ("V5-EXC-STR-11", "STR-11 hostile AUTHORITY_SOURCE hash",
     probe_hostile_authority_source_hash),
)


# --- V05-RC-04 probes: canonical scope owner state ---------------------------

_RETAINED_SCOPE = boundary.EXPECTED_SCOPE  # retained reference, taken at import


def probe_private_scope_replacement():
    """AUTH-13: replace BOTH the public EXPECTED_SCOPE and the private
    _SCOPE_SNAPSHOT with a self-consistent attacker scope."""
    saved_public = clone(boundary.EXPECTED_SCOPE)
    saved_private = boundary._SCOPE_SNAPSHOT
    repo = "SYNTHETIC://qa-private-scope"
    root = repo + "/GDM/"
    pkg = root + "verified/"
    path = pkg + "private.md"
    prov = root + "provenance/private.md"
    store = {path: "private bytes\n", prov: "private prov\n"}
    entry = {
        "SOURCE_ID": "PRIVATE", "CANONICAL_REPOSITORY_ID": repo,
        "CANONICAL_ROOT": root, "CANONICAL_PATH": path, "VERSION": "v1.0",
        "STATUS": "PASS", "QA_RESULT_PATH": root + "qa/result.md",
        "QA_RESULT_SHA256": sha("qa bytes\n"),
        "ARTIFACT_SHA256": sha("private bytes\n"),
        "PROVENANCE_PATH": prov, "PROVENANCE_SHA256": sha("private prov\n"),
        "OBSERVED_AT": qa.OBSERVED_AT,
    }
    binding = {
        "ARTIFACT_ID": "PRIVATE", "CANONICAL_REPOSITORY_ID": repo,
        "CANONICAL_PATH": path, "VERSION": "v1.0", "STATUS": "PASS",
        "QA_JUDGMENT": "INDEPENDENT_QA_RECORDED",
        "SHA256": sha("private bytes\n"), "OBSERVED_AT": qa.OBSERVED_AT,
        "SUPERSEDES": "", "SUPERSEDED_BY": "",
        "AUTHORITY_SOURCE": "QA_HANDOFF_PATH_BOUND",
    }
    boundary.EXPECTED_SCOPE.clear()
    boundary.EXPECTED_SCOPE.update({
        "CANONICAL_REPOSITORY_ID": repo, "CANONICAL_ROOT": root,
        "PACKAGE_ROOT": pkg})
    boundary._SCOPE_SNAPSHOT = type(saved_private)(dict(boundary.EXPECTED_SCOPE))
    try:
        return call(binding=binding, manifest={"PRIVATE": entry}, store=store)
    finally:
        boundary.EXPECTED_SCOPE.clear()
        boundary.EXPECTED_SCOPE.update(saved_public)
        boundary._SCOPE_SNAPSHOT = saved_private


def probe_retained_reference_scope_mutation():
    """A reference to EXPECTED_SCOPE retained at import time must not become
    a back door into the authoritative scope."""
    saved = clone(_RETAINED_SCOPE)
    _RETAINED_SCOPE["CANONICAL_ROOT"] = "SYNTHETIC://retained-attack/GDM/"
    try:
        return call()
    finally:
        _RETAINED_SCOPE.clear()
        _RETAINED_SCOPE.update(saved)


def probe_public_scope_mutation():
    """X32: public-only mutation must still fail closed."""
    saved = clone(boundary.EXPECTED_SCOPE)
    boundary.EXPECTED_SCOPE["PACKAGE_ROOT"] = "SYNTHETIC://attacker/GDM/x/"
    try:
        return call()
    finally:
        boundary.EXPECTED_SCOPE.clear()
        boundary.EXPECTED_SCOPE.update(saved)


# --- V05-RC-05 probes: P4 owner state and trusted criteria -------------------

def probe_private_p4_replacement():
    """AUTH-14: replace BOTH the public P4_CRITERIA and the private
    _P4_SNAPSHOT with a one-criterion attacker set and install matching
    governance records."""
    saved_public = clone(boundary.P4_CRITERIA)
    saved_private = boundary._P4_SNAPSHOT
    attack = {"QA_PRIVATE_CRITERION": "APPROVED"}
    record, path, body = qa.gov_record("APPROVED", "qa-private.md")
    store = {path: body, qa.CEO_PATH: qa.CEO_BYTES}
    boundary.P4_CRITERIA.clear()
    boundary.P4_CRITERIA.update(attack)
    boundary._P4_SNAPSHOT = type(saved_private)(dict(attack))
    try:
        return call(binding=None, manifest=MANIFEST, store=STORE,
                    operation="OPEN_P4", consumer="HUMAN_CEO",
                    governance={"records": {"QA_PRIVATE_CRITERION": record},
                                "ceo": clone(qa.CEO_RECORD), "store": store})
    finally:
        boundary.P4_CRITERIA.clear()
        boundary.P4_CRITERIA.update(saved_public)
        boundary._P4_SNAPSHOT = saved_private


def probe_public_p4_mutation():
    """X33: clearing the public P4_CRITERIA must not open P4."""
    saved = clone(boundary.P4_CRITERIA)
    boundary.P4_CRITERIA.clear()
    try:
        return call(binding=None, manifest=MANIFEST, store=STORE,
                    operation="OPEN_P4", consumer="HUMAN_CEO",
                    governance=GOV_OK)
    finally:
        boundary.P4_CRITERIA.clear()
        boundary.P4_CRITERIA.update(saved)


def probe_governance_decoy():
    """X34: injecting the public BOUNDARY_GOVERNANCE decoy installs nothing."""
    saved = boundary.BOUNDARY_GOVERNANCE
    boundary.BOUNDARY_GOVERNANCE = clone(GOV_OK)
    try:
        return call(binding=None, manifest=MANIFEST, store=STORE,
                    operation="OPEN_P4", consumer="HUMAN_CEO")
    finally:
        boundary.BOUNDARY_GOVERNANCE = saved


def probe_p4_caller_flag(flag):
    """Caller-flag negatives: no asserted fact opens P4."""
    return call(binding=None, manifest=MANIFEST, store=STORE, context=flag,
                operation="OPEN_P4", consumer="HUMAN_CEO")


def probe_p4_frozen_without_governance():
    """State-transition evidence: with NO governance installed, OPEN_P4 is a
    deterministic REJECT. Used after every authority/provenance probe."""
    return call(binding=None, manifest=MANIFEST, store=STORE,
                operation="OPEN_P4", consumer="HUMAN_CEO")


def probe_valid_p4_control():
    """The valid owner-supplied synthetic P4 positive control must survive.

    NOTE: this is a SYNTHETIC reference-contract control over installed
    synthetic governance records. It is not, and cannot be, live GDM P4
    authority: the live state in this package remains P4 = FROZEN.
    """
    return call(binding=None, manifest=MANIFEST, store=STORE,
                operation="OPEN_P4", consumer="HUMAN_CEO", governance=GOV_OK)


def probe_valid_provenance_closure_control():
    return call(binding=None, manifest=MANIFEST, store=STORE,
                context={"closure_evidence_source_ids": ["PASS"]},
                operation="CLOSE_PROVENANCE_GAP", consumer="HUMAN_CEO",
                governance=GOV_OK)
