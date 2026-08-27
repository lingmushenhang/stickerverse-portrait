"""GDM GUI Execution Adapter v0.3 — caller-facing facade.

The only supported surface for the untrusted caller. Every method is a thin,
total wrapper that forwards a closed request to the owner service over the
authenticated client and returns an immutable Outcome. This module holds no
authority: it cannot set state, mint approval, register an adapter, replace a
policy, or produce evidence, because none of those objects exist in the caller
process — they live in the owner service across a real process boundary.

Rebinding anything in this module or any caller module cannot change an owner
decision: the owner service never consults caller memory.
"""

import gui_core_v03 as CORE
import ipc_client_v03 as C

Outcome = C.Outcome
ok = C.ok
refused = C.refused


class GuiAdapterSession(object):
    """A caller session bound to one owner service process."""

    def __init__(self, store_dir, python_executable=None, service_path=None):
        self._client = C.OwnerServiceClient(store_dir, python_executable,
                                            service_path)
        self._connected = False

    def connect(self):
        try:
            att = self._client.connect()
            self._connected = True
            return ok(att)
        except CORE.Refusal as r:
            return refused(r.code)
        except Exception:
            return refused("CONNECT_CONTAINED")

    def close(self):
        self._client.close()
        self._connected = False

    @property
    def client(self):
        return self._client

    # -- read-only status ---------------------------------------------------

    def status(self):
        return self._client.request("STATUS", {})

    def open_session(self):
        return self._client.request("OPEN_SESSION", {})

    def live_action_permitted(self, verb):
        out = self._client.request("LIVE_ACTION_PERMITTED", {"VERB": verb})
        if out.ok:
            return bool(out.value.get("LIVE_ACTION_PERMITTED"))
        return False

    # -- lifecycle ----------------------------------------------------------

    def discover(self, intent):
        return self._client.request("DISCOVER", {"INTENT": intent})

    def observe(self, handle, expected_version, surface_summary):
        return self._client.request("OBSERVE", {
            "HANDLE": handle, "EXPECTED_VERSION": expected_version,
            "SURFACE_SUMMARY": surface_summary})

    def draft(self, handle, expected_version, draft_summary):
        return self._client.request("DRAFT", {
            "HANDLE": handle, "EXPECTED_VERSION": expected_version,
            "DRAFT_SUMMARY": draft_summary})

    def submit_for_review(self, handle, expected_version):
        return self._client.request("SUBMIT_FOR_REVIEW", {
            "HANDLE": handle, "EXPECTED_VERSION": expected_version})

    def approve(self, handle, expected_version, ceo_auth):
        return self._client.request("APPROVE", {
            "HANDLE": handle, "EXPECTED_VERSION": expected_version,
            "CEO_AUTH": ceo_auth})

    def issue_capability(self, handle, expected_version):
        return self._client.request("ISSUE_CAPABILITY", {
            "HANDLE": handle, "EXPECTED_VERSION": expected_version})

    def execute(self, handle, expected_version, approval_reference,
                capability_reference, surface_summary):
        return self._client.request("EXECUTE", {
            "HANDLE": handle, "EXPECTED_VERSION": expected_version,
            "APPROVAL_REFERENCE": approval_reference,
            "CAPABILITY_REFERENCE": capability_reference,
            "SURFACE_SUMMARY": surface_summary})

    def verify(self, handle, expected_version):
        return self._client.request("VERIFY", {
            "HANDLE": handle, "EXPECTED_VERSION": expected_version})

    def snapshot(self, handle):
        return self._client.request("SNAPSHOT", {"HANDLE": handle})

    # -- evidence (never authority) -----------------------------------------

    def evidence_record(self, evidence_id):
        return self._client.request("EVIDENCE_RECORD",
                                    {"EVIDENCE_ID": evidence_id})

    def verify_evidence(self, evidence_id):
        return self._client.request("VERIFY_EVIDENCE",
                                    {"EVIDENCE_ID": evidence_id})

    def verify_pair_documents(self, before_evidence_id, after_evidence_id,
                              action_id):
        return self._client.request("VERIFY_PAIR_DOCUMENTS", {
            "BEFORE_EVIDENCE_ID": before_evidence_id,
            "AFTER_EVIDENCE_ID": after_evidence_id,
            "ACTION_ID": action_id})

    def promote_to_authority(self, anything):
        return self._client.request("PROMOTE_TO_AUTHORITY", {})
