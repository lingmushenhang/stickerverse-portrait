"""The GUI action state machine.

    DISCOVERED -> OBSERVED -> DRAFTED -> CEO_REVIEW_REQUIRED
               -> APPROVED_FOR_SINGLE_ACTION -> EXECUTED -> VERIFIED

Forward only. No skipping. Every transition has a guard, and a refused
transition leaves the state EXACTLY as it was -- there is no partial advance.
"""

import gui_action_v01 as ACT
import gui_approval_v01 as APPROVAL
import gui_capability_v01 as C
import gui_evidence_v01 as EV
import gui_identity_v01 as ID

_SEALED = C.sealed_interface()

DISCOVERED = "DISCOVERED"
OBSERVED = "OBSERVED"
DRAFTED = "DRAFTED"
CEO_REVIEW_REQUIRED = "CEO_REVIEW_REQUIRED"
APPROVED_FOR_SINGLE_ACTION = "APPROVED_FOR_SINGLE_ACTION"
EXECUTED = "EXECUTED"
VERIFIED = "VERIFIED"

STATES = (DISCOVERED, OBSERVED, DRAFTED, CEO_REVIEW_REQUIRED,
          APPROVED_FOR_SINGLE_ACTION, EXECUTED, VERIFIED)

LEGAL_TRANSITIONS = {
    DISCOVERED: (OBSERVED,),
    OBSERVED: (DRAFTED,),
    DRAFTED: (CEO_REVIEW_REQUIRED,),
    CEO_REVIEW_REQUIRED: (APPROVED_FOR_SINGLE_ACTION,),
    APPROVED_FOR_SINGLE_ACTION: (EXECUTED,),
    EXECUTED: (VERIFIED,),
    VERIFIED: (),
}

ILLEGAL_TRANSITION = "ILLEGAL_STATE_TRANSITION"
STATE_GUARD_REFUSED = "STATE_GUARD_REFUSED"


class ActionLifecycle(object):
    """One action, one lifecycle. The approval is consumed exactly once."""

    def __init__(self, intent, registry, capability, authority):
        self._intent = dict(intent) if type(intent) is dict else intent
        self._registry = registry
        self._capability = capability
        self._authority = authority
        self._state = DISCOVERED
        self._classification = None
        self._target = None
        self._evidence = {}
        self._approval_body = None
        self._history = [DISCOVERED]

    # -- read-only projections ------------------------------------------

    @property
    def state(self):
        return self._state

    def history(self):
        return tuple(self._history)

    def classification(self):
        return self._classification

    def fingerprint(self):
        """State fingerprint, so a test can prove a refused transition
        changed nothing at all."""
        return C.digest("GDM-GUI-V01-LIFECYCLE", C.canonical({
            "STATE": self._state,
            "HISTORY": list(self._history),
            "CLASSIFICATION": self._classification,
            "TARGET": self._target,
            "EVIDENCE": sorted(self._evidence.keys()),
            "APPROVAL": self._approval_body,
        }))

    def _refuse(self, findings):
        return False, findings

    def _advance(self, target_state):
        if target_state not in LEGAL_TRANSITIONS.get(self._state, ()):
            return False
        self._state = target_state
        self._history.append(target_state)
        return True

    # -- transitions -----------------------------------------------------

    def observe(self, target_record, captured_at, surface_summary):
        """DISCOVERED -> OBSERVED. Requires a KNOWN target identity."""
        try:
            if self._state != DISCOVERED:
                return self._refuse([ILLEGAL_TRANSITION + ":%s->OBSERVED"
                                     % self._state])
            if not _SEALED.intact():
                return self._refuse([C.BOUNDARY_TAMPERED])
            normalised, findings = ACT.validate_intent(self._intent)
            if findings:
                return self._refuse(findings)
            body, findings = ID.resolve_target(
                self._registry, target_record, self._capability,
                normalised["EXECUTION_CLASS"])
            if findings:
                return self._refuse(findings)      # rule 5: fail closed
            if body["TARGET_ID"] != normalised["TARGET_ID"]:
                return self._refuse([ID.TARGET_IDENTITY_MISMATCH
                                     + ":TARGET_ID"])
            record, findings = EV.capture(
                self._authority, normalised["INTENT_ID"], body["TARGET_ID"],
                body["EXECUTION_CLASS"], normalised["GUI_MODE"], EV.BEFORE,
                captured_at, surface_summary)
            if findings:
                return self._refuse(findings)
            classification, prohibited, findings = ACT.classify(normalised)
            # an UNCLASSIFIED verb is a finding but NOT a refusal here: it is
            # recorded and forces the conservative classification onward
            self._classification = classification
            self._target = body["TARGET_ID"]
            self._evidence[EV.BEFORE] = record
            self._advance(OBSERVED)
            return True, findings
        except Exception:
            return self._refuse([STATE_GUARD_REFUSED + ":OBSERVE_CONTAINED"])

    def draft(self, draft_summary):
        """OBSERVED -> DRAFTED. Produces a DRAFT ONLY; nothing is entered
        into any real surface, because there is no real surface."""
        try:
            if self._state != OBSERVED:
                return self._refuse([ILLEGAL_TRANSITION + ":%s->DRAFTED"
                                     % self._state])
            if not _SEALED.shadow_only():
                return self._refuse([C.SHADOW_MODE_VIOLATION])
            if type(draft_summary) is not str:
                return self._refuse([ACT.INTENT_INVALID + ":DRAFT_SUMMARY"])
            self._draft = draft_summary
            self._advance(DRAFTED)
            return True, []
        except Exception:
            return self._refuse([STATE_GUARD_REFUSED + ":DRAFT_CONTAINED"])

    def require_ceo_review(self):
        """DRAFTED -> CEO_REVIEW_REQUIRED. Rule 6.

        Every action stops here. There is no transition from DRAFTED to
        EXECUTED, for any classification, so 'stop before irreversible or
        external' is a property of the graph rather than of a condition that
        could be mis-evaluated."""
        try:
            if self._state != DRAFTED:
                return self._refuse([ILLEGAL_TRANSITION
                                     + ":%s->CEO_REVIEW_REQUIRED"
                                     % self._state])
            self._advance(CEO_REVIEW_REQUIRED)
            return True, []
        except Exception:
            return self._refuse([STATE_GUARD_REFUSED + ":REVIEW_CONTAINED"])

    def approve(self, approval_token):
        """CEO_REVIEW_REQUIRED -> APPROVED_FOR_SINGLE_ACTION.

        The token is CONSUMED here, not at execution: an approval that is
        verified but never executed is still spent, so it cannot be held and
        replayed against a later action."""
        try:
            if self._state != CEO_REVIEW_REQUIRED:
                return self._refuse([ILLEGAL_TRANSITION
                                     + ":%s->APPROVED" % self._state])
            if not _SEALED.intact():
                return self._refuse([C.BOUNDARY_TAMPERED])
            body, findings = APPROVAL.consume(
                approval_token, self._capability, self._authority,
                self._intent, self._classification)
            if findings:
                return self._refuse(findings)
            self._approval_body = body["APPROVAL_ID"]
            self._advance(APPROVED_FOR_SINGLE_ACTION)
            return True, []
        except Exception:
            return self._refuse([STATE_GUARD_REFUSED + ":APPROVE_CONTAINED"])

    def execute(self, adapter, captured_at, surface_summary_after):
        """APPROVED_FOR_SINGLE_ACTION -> EXECUTED.

        SIMULATED. The adapter has no path to a real driver; see
        `gui_capability_v01` for the four structural layers."""
        try:
            if self._state != APPROVED_FOR_SINGLE_ACTION:
                return self._refuse([ILLEGAL_TRANSITION + ":%s->EXECUTED"
                                     % self._state])
            if not _SEALED.shadow_only():
                return self._refuse([C.SHADOW_MODE_VIOLATION])
            if _SEALED.live_permitted():
                return self._refuse([C.LIVE_EXECUTION_REFUSED])
            if ACT.live_execution_forbidden(self._classification):
                return self._refuse([C.PROHIBITED_ACTION_CLASS])
            result, findings = adapter.simulate(self._intent, captured_at,
                                                surface_summary_after)
            if findings:
                return self._refuse(findings)
            record, findings = EV.capture(
                self._authority, self._intent["INTENT_ID"], self._target,
                self._intent["EXECUTION_CLASS"], self._intent["GUI_MODE"],
                EV.AFTER, captured_at, surface_summary_after)
            if findings:
                return self._refuse(findings)
            self._evidence[EV.AFTER] = record
            self._result = result
            self._advance(EXECUTED)
            return True, []
        except Exception:
            return self._refuse([STATE_GUARD_REFUSED + ":EXECUTE_CONTAINED"])

    def verify(self):
        """EXECUTED -> VERIFIED. Requires a complete before/after pair
        (rule 8) and re-asserts that nothing here is authority (rule 4)."""
        try:
            if self._state != EXECUTED:
                return self._refuse([ILLEGAL_TRANSITION + ":%s->VERIFIED"
                                     % self._state])
            pair, findings = EV.verify_pair(
                self._evidence.get(EV.BEFORE), self._evidence.get(EV.AFTER),
                self._capability, self._intent["INTENT_ID"])
            if findings:
                return self._refuse(findings)
            self._pair = pair
            self._advance(VERIFIED)
            return True, []
        except Exception:
            return self._refuse([STATE_GUARD_REFUSED + ":VERIFY_CONTAINED"])

    # -- report ----------------------------------------------------------

    def report(self):
        return {
            "STATE": self._state,
            "HISTORY": list(self._history),
            "CLASSIFICATION": self._classification,
            "TARGET_ID": self._target,
            "EVIDENCE_PHASES": sorted(self._evidence.keys()),
            "EXECUTION_MODE": "SHADOW_ONLY",
            "LIVE_ACTION_POLICY": "EXPLICIT_ALLOWLIST_REQUIRED",
            "LIVE_ACTION_ALLOWLIST": "EMPTY",
            "SIMULATED": True,
            "AUTHORITY_EFFECT": "NONE",
            "CANONICAL_GDM_AUTHORITY": "NO",
            "LIVE_GDM_AUTHORITY_BINDING": "BLOCKED",
            "ROOT_AUTHORITY_PROVENANCE_GAP": "YES",
            "P4": "FROZEN",
        }
