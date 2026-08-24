"""QA fixtures. FIXTURE_LOCAL_ONLY — no production authority."""

import os
import shutil
import tempfile

import execution_dispatch_v01 as DISPATCH
import gui_action_v01 as ACT
import gui_approval_v01 as APPROVAL
import gui_capability_v01 as C
import gui_identity_v01 as ID
import gui_state_machine_v01 as SM

OWNER_KEY = b"gui-v01-fixture-owner-key-not-production"
OWNER_KEY_ID = "GDM_GUI_V01_FIXTURE_OWNER_KEY"
CEO = "HUMAN_CEO"
AT = "2026-08-22T06:00:00Z"

UNSET = object()


class Sandbox(object):
    def __init__(self, prefix="gdm_gui_v01_"):
        self.prefix = prefix

    def __enter__(self):
        self.path = tempfile.mkdtemp(prefix=self.prefix)
        return self.path

    def __exit__(self, *exc):
        shutil.rmtree(self.path, ignore_errors=True)
        return False


class Environment(object):
    """One owner world: authority, capability, target registry."""

    def __init__(self, root, execution_class=C.BROWSER, authority=None):
        os.makedirs(root, exist_ok=True)
        self.root = root
        self.spend_path = os.path.join(root, "approval_spend.json")
        self.authority = authority or C.OwnerAuthority(
            OWNER_KEY, OWNER_KEY_ID, self.spend_path)
        self.capability = self.authority.verification_capability()
        self.registry = ID.OwnerTargetRegistry(self.authority)
        self.execution_class = execution_class
        self._approval_seq = 0
        self.target, _ = self.registry.register(
            "TGT-1", execution_class, "SETTINGS_PAGE",
            "app://fixture/settings", "fixture settings surface")

    def intent(self, verb="DRAFT_TEXT", intent_id="INT-1", target_id="TGT-1",
               gui_mode=C.DRAFT_INPUT_ONLY, payload="fixture payload"):
        return {"INTENT_ID": intent_id, "VERB": verb, "TARGET_ID": target_id,
                "EXECUTION_CLASS": self.execution_class,
                "GUI_MODE": gui_mode, "PAYLOAD_SUMMARY": payload}

    def lifecycle(self, intent=None):
        return SM.ActionLifecycle(intent or self.intent(), self.registry,
                                  self.capability, self.authority)

    def approval(self, intent, classification, approval_id="APR-1",
                 nonce="NONCE-1", approved_at=AT):
        return APPROVAL.issue_approval(self.authority, intent,
                                       classification, CEO, approved_at,
                                       approval_id, nonce)[0]

    def adapter(self):
        return DISPATCH.adapter_for(self.execution_class)[0]

    def next_approval(self, intent, classification):
        """A FRESH approval identity per lifecycle.

        Reusing one identity across lifecycles trips the single-use rule --
        which is correct behaviour and was caught by V01-SM01. A test fixture
        must not depend on replaying an approval, so each call mints its own."""
        self._approval_seq += 1
        return self.approval(intent, classification,
                             "APR-AUTO-%d" % self._approval_seq,
                             "NONCE-AUTO-%d" % self._approval_seq)

    def run_to(self, state, intent=None, approval=None):
        """Drive a lifecycle to `state`, returning (lifecycle, findings)."""
        intent = intent or self.intent()
        life = self.lifecycle(intent)
        # the start state must be honoured before any step runs, or
        # run_to(DISCOVERED) silently returns an OBSERVED lifecycle
        if state == SM.DISCOVERED:
            return life, []
        steps = [
            (SM.OBSERVED, lambda: life.observe(self.target, AT,
                                               "surface BEFORE")),
            (SM.DRAFTED, lambda: life.draft("draft body")),
            (SM.CEO_REVIEW_REQUIRED, life.require_ceo_review),
        ]
        for target_state, step in steps:
            ok, findings = step()
            if not ok:
                return life, findings
            if life.state == state:
                return life, []
        classification = life.classification()
        token = approval or self.next_approval(intent, classification)
        ok, findings = life.approve(token)
        if not ok:
            return life, findings
        if life.state == state:
            return life, []
        ok, findings = life.execute(self.adapter(), AT, "surface AFTER")
        if not ok:
            return life, findings
        if life.state == state:
            return life, []
        ok, findings = life.verify()
        return life, ([] if ok else findings)


def environment(root, **kwargs):
    return Environment(root, **kwargs)
