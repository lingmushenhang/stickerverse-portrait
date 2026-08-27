"""GDM GUI Execution Adapter v0.2 — public facade.

The ONLY supported caller surface. Every function is TOTAL: it returns an
immutable ``Outcome`` (ok/value or typed refusal codes) and never lets an
exception escape for any input, hostile objects included. No function here
accepts a caller policy, a caller adapter object, a caller authority, or a
caller-settable state; the authority-bearing decisions all happen inside the
sealed owner boundary, whose accessor is captured in closures at import so
that rebinding module names cannot redirect it.

Shadow facts: EXECUTION_MODE=SHADOW_MODE_ONLY, LIVE_GUI_CAPABILITY=NO,
LIVE_ACTION_ALLOWLIST=EMPTY, PRODUCTION_AUTHORITY=NO, GUI evidence is never
GDM authority.
"""

import gui_core_v02 as CORE
import gui_owner_v02 as OWNER

Outcome = CORE.Outcome

# capture once, at import, into this module's function closures
_GET_OWNER, _RESTART_OWNER = OWNER.owner_accessors()

EVIDENCE_PROMOTION_REFUSED = OWNER.EVIDENCE_PROMOTION_REFUSED


def _total(entry_code, fn):
    """Totality wrapper: typed refusals pass through as refused Outcomes;
    anything unexpected is contained as one deterministic typed code."""

    def wrapped(*args, **kwargs):
        try:
            return CORE.ok(fn(*args, **kwargs))
        except CORE.Refusal as refusal:
            return CORE.refused(refusal.code)
        except Exception:
            return CORE.refused(entry_code + ":CONTAINED")

    wrapped.__name__ = fn.__name__
    return wrapped


# -- boundary status and policy (read-only) ---------------------------------

def status():
    try:
        return CORE.ok(_GET_OWNER().status())
    except CORE.Refusal as refusal:
        return CORE.refused(refusal.code)
    except Exception:
        return CORE.refused("STATUS:CONTAINED")


def policy():
    try:
        return CORE.ok(_GET_OWNER().policy())
    except Exception:
        return CORE.refused("POLICY:CONTAINED")


def policy_digest():
    try:
        return CORE.ok(_GET_OWNER().policy_digest())
    except Exception:
        return CORE.refused("POLICY:CONTAINED")


def live_action_permitted(verb):
    """THE live gate. Total; returns a plain bool and never raises. In the
    v0.2 Shadow target this is False for every possible input: the owner
    policy forbids live execution and the owner allowlist is empty. There
    is no caller policy parameter and no denylist-only path."""
    try:
        return bool(_GET_OWNER().live_action_permitted(verb))
    except Exception:
        return False


# -- CEO credential and targets ---------------------------------------------

claim_ceo_credential = _total(
    "CEO_CREDENTIAL", lambda: _GET_OWNER().claim_ceo_credential())

register_target = _total(
    CORE.TARGET_IDENTITY_INVALID,
    lambda credential, target_id, execution_class, surface_kind, locator,
    description: _GET_OWNER().register_target(
        credential, target_id, execution_class, surface_kind, locator,
        description))


# -- lifecycle --------------------------------------------------------------

discover = _total(CORE.INTENT_INPUT_INVALID,
                  lambda intent: _GET_OWNER().discover(intent))

observe = _total(
    OWNER.ILLEGAL_STATE_TRANSITION,
    lambda handle, expected_sequence, surface_summary:
    _GET_OWNER().observe(handle, expected_sequence, surface_summary))

draft = _total(
    OWNER.ILLEGAL_STATE_TRANSITION,
    lambda handle, expected_sequence, draft_summary:
    _GET_OWNER().draft(handle, expected_sequence, draft_summary))

submit_for_review = _total(
    OWNER.ILLEGAL_STATE_TRANSITION,
    lambda handle, expected_sequence:
    _GET_OWNER().submit_for_review(handle, expected_sequence))

approve = _total(
    CORE.APPROVAL_INPUT_INVALID,
    lambda credential, handle, expected_sequence:
    _GET_OWNER().approve(credential, handle, expected_sequence))

issue_shadow_capability = _total(
    OWNER.ADAPTER_CAPABILITY_INVALID,
    lambda handle, expected_sequence:
    _GET_OWNER().issue_shadow_capability(handle, expected_sequence))

execute = _total(
    OWNER.ILLEGAL_STATE_TRANSITION,
    lambda handle, expected_sequence, capability, token,
    surface_summary_after: _GET_OWNER().execute(
        handle, expected_sequence, capability, token,
        surface_summary_after))

verify = _total(
    OWNER.ILLEGAL_STATE_TRANSITION,
    lambda handle, expected_sequence:
    _GET_OWNER().verify(handle, expected_sequence))

snapshot = _total(OWNER.LIFECYCLE_HANDLE_INVALID,
                  lambda handle: _GET_OWNER().snapshot(handle))


# -- intent helpers (total, no authority) -----------------------------------

def intent_fingerprint(intent):
    try:
        owner = _GET_OWNER()
        normalized = owner.validate_intent(intent)
        return CORE.ok(owner.intent_fingerprint(normalized))
    except CORE.Refusal as refusal:
        return CORE.refused(refusal.code)
    except Exception:
        return CORE.refused(CORE.INTENT_INPUT_INVALID + ":CONTAINED")


def classify_intent(intent):
    try:
        owner = _GET_OWNER()
        normalized = owner.validate_intent(intent)
        return CORE.ok(owner.classify(normalized["VERB"]))
    except CORE.Refusal as refusal:
        return CORE.refused(refusal.code)
    except Exception:
        return CORE.refused(CORE.INTENT_INPUT_INVALID + ":CONTAINED")


# -- evidence (never authority) ---------------------------------------------

evidence_record = _total(
    OWNER.EVIDENCE_INVALID,
    lambda evidence_id: _GET_OWNER().evidence_record(evidence_id))

verify_evidence = _total(
    OWNER.EVIDENCE_INVALID,
    lambda record: _GET_OWNER().verify_evidence(record))

verify_pair_documents = _total(
    OWNER.EVIDENCE_PAIR_INCOMPLETE,
    lambda before_body, after_body, action_id:
    _GET_OWNER().verify_pair_bodies(before_body, after_body, action_id))


def promote_to_authority(evidence_anything):
    """Rule 4, executable: GUI evidence is never GDM authority. There is no
    argument, flag, capability or mode that changes this result."""
    return CORE.refused(EVIDENCE_PROMOTION_REFUSED,
                        "GUI_EVIDENCE_IS_NOT_CANONICAL_GDM_AUTHORITY")


# -- total wrappers over the closed input primitives ------------------------

def digest(domain, *parts):
    try:
        return CORE.ok(CORE.digest(domain, *parts))
    except CORE.Refusal as refusal:
        return CORE.refused(refusal.code)
    except Exception:
        return CORE.refused(CORE.DIGEST_INPUT_INVALID + ":CONTAINED")


def canonical(value):
    try:
        return CORE.ok(CORE.canonical(value))
    except CORE.Refusal as refusal:
        return CORE.refused(refusal.code)
    except Exception:
        return CORE.refused(CORE.CANONICAL_INPUT_INVALID + ":CONTAINED")


def deep_freeze(value):
    try:
        return CORE.ok(CORE.deep_freeze(value))
    except CORE.Refusal as refusal:
        return CORE.refused(refusal.code)
    except Exception:
        return CORE.refused(CORE.FREEZE_INPUT_INVALID + ":CONTAINED")


# -- QA support --------------------------------------------------------------

def simulate_process_restart():
    """QA helper. Rebuilds the owner boundary over the SAME durable store,
    as a process restart would: in-memory handles, tokens and capabilities
    become invalid (fail closed); durable spent-approval state and evidence
    identity survive. Nothing spent is ever cleared."""
    try:
        _RESTART_OWNER()
        return CORE.ok(True)
    except Exception:
        return CORE.refused("RESTART:CONTAINED")
