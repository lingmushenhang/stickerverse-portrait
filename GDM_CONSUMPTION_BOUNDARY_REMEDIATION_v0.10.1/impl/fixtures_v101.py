"""GDM v0.10 QA fixtures. FIXTURE_LOCAL_ONLY -- no production authority."""

import os
import shutil
import tempfile

import bundle_store_v101 as BS
import evidence_core_v101 as CORE
import owner_capability_v101 as OC
import witness_v101 as WIT

LEDGER_ID = "GDM-V10-LEDGER"
EPOCH = 1
OWNER_KEY = b"v10-fixture-owner-key-not-production"
OWNER_KEY_ID = "GDM_V10_FIXTURE_OWNER_KEY"
TRUSTED_NOW = "2026-08-21T12:00:00Z"
ACTION_SCOPE = "PUSH_BRANCH"
TARGET_TUPLE = "stickerverse-portrait|gdm/consumption-boundary-remediation-v10"


UNSET = object()


def _t(offset_seconds):
    minute, second = divmod(offset_seconds, 60)
    return "2026-08-21T11:%02d:%02dZ" % (minute, second)


class Environment(object):
    """One isolated owner world: authority, witness service, bundle store."""

    def __init__(self, root, epoch=EPOCH, ledger_id=LEDGER_ID,
                 fault_hook=None, authority=None):
        self.root = root
        self.epoch = epoch
        self.ledger_id = ledger_id
        os.makedirs(root, exist_ok=True)
        self.spend_path = os.path.join(root, "owner_spend_record.json")
        self.authority = authority or OC.OwnerAuthority(
            OWNER_KEY, OWNER_KEY_ID, self.spend_path)
        self.capability = self.authority.verification_capability()
        self.witness = WIT.OwnerWitnessService(
            self.authority, os.path.join(root, "owner_witness_state"))
        self.store = BS.BundleStore(
            os.path.join(root, "artifact_store_epoch_%d" % epoch),
            fault_hook=fault_hook)
        self.writer = CORE.WitnessedLedgerWriter(
            ledger_id, epoch, self.authority, self.witness, self.store)

    def policy(self, trusted_now=TRUSTED_NOW):
        return self.authority.issue_policy_attestation(
            self.ledger_id, self.epoch, trusted_now)

    def decision(self, decision_id="DEC-V10-1", nonce="NONCE-V10-1",
                 epoch=None, ledger_id=None, schema=None,
                 action_scope=ACTION_SCOPE, target=TARGET_TUPLE):
        return self.authority.issue_decision_capability({
            "DECISION_ID": decision_id,
            "DECISION_NONCE": nonce,
            "LEDGER_ID": ledger_id or self.ledger_id,
            "LEDGER_SCHEMA": schema or CORE.LEDGER_SCHEMA,
            "LEDGER_EPOCH": self.epoch if epoch is None else epoch,
            "ACTION_SCOPE": action_scope,
            "TARGET_TUPLE": target,
        })

    def append(self, decision, event_id="EV-1", request_id="REQ-1",
               at=UNSET, recorded_at=UNSET, event_type="PUSH_SUCCESS",
               payload=None, policy=None):
        # UNSET, not `or`: "" and None are REAL hostile timestamps and must
        # reach the core, not silently fall back to a valid default.
        at = _t(0) if at is UNSET else at
        recorded_at = at if recorded_at is UNSET else recorded_at
        return self.writer.append_event(
            event_type, event_id, decision, "CLOUD_CODE_BUILDER", "BUILDER",
            at, recorded_at, request_id,
            payload if payload is not None else
            {"ACTION_SCOPE": ACTION_SCOPE, "TARGET_TUPLE": TARGET_TUPLE},
            policy or self.policy(), self.capability)

    def verify(self, observed_at=TRUSTED_NOW, policy=None, capability=UNSET):
        """`capability=None` is a REAL argument (hostile input), so the
        default is a sentinel -- otherwise None silently means "use mine"."""
        return CORE.verify_and_load(
            self.store, self.witness, self.authority, self.ledger_id,
            self.epoch, policy or self.policy(),
            self.capability if capability is UNSET else capability,
            observed_at)


class Sandbox(object):
    """Context manager giving a fresh temp root."""

    def __init__(self, prefix="gdm_v10_"):
        self.prefix = prefix

    def __enter__(self):
        self.path = tempfile.mkdtemp(prefix=self.prefix)
        return self.path

    def __exit__(self, *exc):
        shutil.rmtree(self.path, ignore_errors=True)
        return False


def environment(root, **kwargs):
    return Environment(root, **kwargs)
