"""GDM GUI Execution Adapter v0.4 — untrusted caller (zero fallback authority).

Handoff section 6 requires the deletion, not the hardening, of caller-side
authority. This module therefore does not contain — and cannot be made to
contain by rebinding anything inside it — a service path, an interpreter path,
a store selection, a CEO key or authenticator, an owner registry or factory, an
adapter, a policy source, an allowlist, a live gate, an evidence minter, an
evidence verifier, or a fallback authority path.

What the caller holds is the supervisor's ticket: an endpoint, a session id, a
session epoch and a session key. What it can do is submit bounded requests,
verify that a response is framed, MACed and bound to its own request, and
display the result as NON-AUTHORITATIVE.

If the owner is unavailable, replaced, silent, sequence-inconsistent, or fails
peer authentication, the ONLY outcome is a typed refusal:

    OWNER_UNAVAILABLE / OWNER_IDENTITY_REFUSED

There is no branch that answers the question locally. Rebinding any name in
this module changes what the caller *displays*, never what the owner decided,
because nothing here is consulted by the owner.
"""

import secrets
import socket

import core_v04 as CORE
import wire_v04 as WIRE

CALLER_IDENTITY = "GDM_GUI_V04_CALLER"

OWNER_UNAVAILABLE = "OWNER_UNAVAILABLE"
OWNER_IDENTITY_REFUSED = "OWNER_IDENTITY_REFUSED"
TICKET_INVALID = "CALLER_TICKET_INVALID"
REQUEST_NOT_ENCODABLE = "CALLER_REQUEST_NOT_ENCODABLE"

TICKET_KEYS = ("ENDPOINT", "SESSION_ID", "EPOCH", "SESSION_KEY_HEX",
               "OWNER_PROCESS_IDENTITY", "RELEASE_DIGEST", "PROTOCOL_VERSION")


class OwnerRefusal(Exception):
    """The owner refused. Carries the owner's typed codes verbatim. The caller
    never reinterprets a refusal into an acceptance."""

    __slots__ = ("codes",)

    def __init__(self, codes):
        clean = tuple(c for c in codes if type(c) is str) \
            if type(codes) in (list, tuple) else ("REFUSAL_CODE_INVALID",)
        super(OwnerRefusal, self).__init__(":".join(clean) or "REFUSED")
        self.codes = clean


class RequestRefusal(Exception):
    """The caller refused to SUBMIT a request that is outside the closed wire
    contract. It is a refusal to ask — never a locally computed answer."""

    __slots__ = ("code",)

    def __init__(self, code):
        super(RequestRefusal, self).__init__(code)
        self.code = code


class TransportRefusal(Exception):
    """The owner could not be reached, authenticated, or believed. This is a
    TERMINAL result. It never selects a local answer."""

    __slots__ = ("code",)

    def __init__(self, code):
        super(TransportRefusal, self).__init__(code)
        self.code = code


def check_ticket(ticket):
    code = CORE.check_closed_document(ticket, TICKET_INVALID)
    if code:
        raise TransportRefusal(code)
    if type(ticket) is not dict:
        raise TransportRefusal(TICKET_INVALID + ":NOT_OBJECT")
    if tuple(sorted(ticket.keys())) != tuple(sorted(TICKET_KEYS)):
        raise TransportRefusal(TICKET_INVALID + ":SHAPE")
    for key in ("ENDPOINT", "SESSION_ID", "SESSION_KEY_HEX",
                "OWNER_PROCESS_IDENTITY", "RELEASE_DIGEST",
                "PROTOCOL_VERSION"):
        if not CORE.exact_nonempty_str(ticket[key]):
            raise TransportRefusal(TICKET_INVALID + ":" + key)
    if not CORE.exact_int(ticket["EPOCH"]) or ticket["EPOCH"] < 1:
        raise TransportRefusal(TICKET_INVALID + ":EPOCH")
    if ticket["PROTOCOL_VERSION"] != WIRE.PROTOCOL_VERSION:
        raise TransportRefusal(TICKET_INVALID + ":PROTOCOL_VERSION")
    if len(ticket["SESSION_KEY_HEX"]) != 64:
        raise TransportRefusal(TICKET_INVALID + ":SESSION_KEY_HEX")
    try:
        bytes.fromhex(ticket["SESSION_KEY_HEX"])
    except ValueError:
        raise TransportRefusal(TICKET_INVALID + ":SESSION_KEY_HEX")
    return ticket


class OwnerClient(object):
    """Transport only. Holds no authority and interprets no policy."""

    def __init__(self, ticket, deadline_s=WIRE.DEFAULT_DEADLINE_S):
        check_ticket(ticket)
        # Only four ticket fields are BOUND: the endpoint to reach, and the
        # session id, epoch and key that authenticate every frame. The other
        # two — OWNER_PROCESS_IDENTITY and RELEASE_DIGEST — are validated for
        # shape and then deliberately NOT used as authority. They are
        # supervisor-supplied facts for display only. A caller that "checked"
        # them would be doing caller-side attestation, which FT-027 proved is
        # worth nothing: the peer is authenticated by possession of the session
        # key, not by anything it or its ticket asserts about itself.
        self._endpoint = ticket["ENDPOINT"]
        self._sid = ticket["SESSION_ID"]
        self._epoch = ticket["EPOCH"]
        self._key = bytes.fromhex(ticket["SESSION_KEY_HEX"])
        self._owner_process_identity_display = ticket["OWNER_PROCESS_IDENTITY"]
        self._release_digest_display = ticket["RELEASE_DIGEST"]
        self._deadline_s = float(deadline_s)
        self._seq = 0
        self._min_response_seq = 0
        self._sock = None

    # -- connection ---------------------------------------------------------

    def connect(self):
        if self._sock is not None:
            return self._sock
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(self._deadline_s)
        try:
            sock.connect(self._endpoint)
        except (FileNotFoundError, ConnectionRefusedError, PermissionError):
            sock.close()
            raise TransportRefusal(OWNER_UNAVAILABLE + ":CONNECT")
        except OSError:
            sock.close()
            raise TransportRefusal(OWNER_UNAVAILABLE + ":ENDPOINT")
        self._sock = sock
        return sock

    def close(self):
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    # -- one request ---------------------------------------------------------

    def request(self, op, arg=None, idem=None):
        """Submit one bounded request and return the owner's RESULT document.

        Every failure mode — unreachable, silent, truncated, wrong binding,
        replayed, out-of-order, epoch-rotated — is a typed refusal. None of
        them selects a local answer."""
        sock = self.connect()
        self._seq += 1
        rid = "RID-" + secrets.token_hex(16)
        if idem is None:
            idem = "IDEM-" + secrets.token_hex(16)
        try:
            payload = WIRE.encode_request(self._key, self._epoch, self._sid,
                                          rid, self._seq, op, arg or {}, idem)
        except CORE.Refusal as refusal:
            # an argument outside the closed wire contract is refused HERE, as
            # a typed refusal to submit. No local answer is produced.
            raise RequestRefusal(REQUEST_NOT_ENCODABLE + ":" + refusal.code)
        deadline = WIRE.Deadline(self._deadline_s)
        try:
            WIRE.send_frame(sock, payload, deadline)
            response_bytes = WIRE.recv_frame(sock, deadline)
        except CORE.Refusal as refusal:
            self.close()
            raise TransportRefusal(OWNER_UNAVAILABLE + ":" + refusal.code)
        try:
            envelope = WIRE.decode_envelope(response_bytes)
            status, payload_out, seq = WIRE.verify_response(
                envelope, self._key, self._epoch, self._sid, rid,
                self._min_response_seq)
        except CORE.Refusal as refusal:
            self.close()
            raise TransportRefusal(OWNER_IDENTITY_REFUSED + ":" + refusal.code)
        self._min_response_seq = seq
        if status == WIRE.STATUS_REFUSED:
            raise OwnerRefusal(payload_out)
        return payload_out


class GuiAdapterCaller(object):
    """The untrusted caller facade.

    Each method submits ONE owner operation and returns the owner's own
    document, deep-frozen.

    What the freeze is, precisely: hygiene for an HONEST caller, so an
    accidental local mutation cannot be mistaken for a change of record. It is
    NOT a boundary against a hostile caller and is not claimed as one — this
    module runs in the untrusted process, so anything in it can be bypassed by
    that process (`OwnerClient.request` returns the same document unfrozen).
    That is not a gap: it is RCA-08's lesson. In-process Python cannot be an
    authority boundary against same-process code, which is exactly why the
    authority is in the owner service and why bypassing this freeze changes
    nothing the owner decided.

    Nothing returned here is GDM authority; `EXECUTED` means
    SIMULATED_EVIDENCE_ONLY."""

    def __init__(self, ticket, deadline_s=WIRE.DEFAULT_DEADLINE_S):
        self._client = OwnerClient(ticket, deadline_s)

    def close(self):
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    def _call(self, op, arg=None, idem=None):
        return CORE.deep_freeze(self._client.request(op, arg, idem))

    # -- read-only ----------------------------------------------------------

    def status(self):
        return self._call("STATUS")

    def recovery_state(self):
        return self._call("RECOVERY_STATE")

    def snapshot(self, handle):
        return self._call("SNAPSHOT", {"HANDLE": handle})

    def live_action_permitted(self, verb):
        """The answer is the OWNER's. The caller has no allowlist, no policy
        cache, and no live gate to consult (FT-032/FT-033)."""
        return self._call("LIVE_ACTION_PERMITTED", {"VERB": verb})

    def evidence_record(self, evidence_id):
        return self._call("EVIDENCE_RECORD", {"EVIDENCE_ID": evidence_id})

    def verify_evidence(self, document):
        """Submitted to the owner for verification. The caller has no local
        verifier, so a forged document cannot be locally 'confirmed'."""
        return self._call("VERIFY_EVIDENCE", {"EVIDENCE": document})

    def verify_pair_documents(self, before, after):
        return self._call("VERIFY_PAIR_DOCUMENTS",
                          {"BEFORE": before, "AFTER": after})

    def promote_to_authority(self, document):
        """Always refused by the owner. Present for negative-control coverage;
        there is no caller-side promotion path to test."""
        return self._call("PROMOTE_TO_AUTHORITY", {"EVIDENCE": document})

    # -- lifecycle ----------------------------------------------------------

    def discover(self, intent, idem=None):
        return self._call("DISCOVER", {"INTENT": intent}, idem)

    def observe(self, handle, version, surface_summary, idem=None):
        return self._call("OBSERVE", {"HANDLE": handle,
                                      "EXPECTED_VERSION": version,
                                      "SURFACE_SUMMARY": surface_summary},
                          idem)

    def draft(self, handle, version, draft_summary, idem=None):
        return self._call("DRAFT", {"HANDLE": handle,
                                    "EXPECTED_VERSION": version,
                                    "DRAFT_SUMMARY": draft_summary}, idem)

    def submit_for_review(self, handle, version, idem=None):
        return self._call("SUBMIT_FOR_REVIEW",
                          {"HANDLE": handle, "EXPECTED_VERSION": version},
                          idem)

    def approve(self, handle, version, ceo_auth, idem=None):
        """`ceo_auth` is produced OUTSIDE this process by the Human CEO through
        the owner-side console. The caller transports an opaque string; it
        cannot derive, verify, or mint one (FT-012)."""
        return self._call("APPROVE", {"HANDLE": handle,
                                      "EXPECTED_VERSION": version,
                                      "CEO_AUTH": ceo_auth}, idem)

    def issue_capability(self, handle, version, idem=None):
        return self._call("ISSUE_CAPABILITY",
                          {"HANDLE": handle, "EXPECTED_VERSION": version},
                          idem)

    def execute(self, handle, version, approval_reference,
                capability_reference, surface_summary, idem=None):
        return self._call("EXECUTE", {
            "HANDLE": handle, "EXPECTED_VERSION": version,
            "APPROVAL_REFERENCE": approval_reference,
            "CAPABILITY_REFERENCE": capability_reference,
            "SURFACE_SUMMARY": surface_summary}, idem)

    def verify(self, handle, version, idem=None):
        return self._call("VERIFY",
                          {"HANDLE": handle, "EXPECTED_VERSION": version},
                          idem)


# The caller module's entire authority surface, asserted structurally.
CALLER_HOLDS = ("ENDPOINT", "SESSION_ID", "SESSION_EPOCH", "SESSION_KEY",
                "REQUEST_SEQUENCE", "RESPONSE_SEQUENCE_FLOOR")
CALLER_DOES_NOT_HOLD = (
    "OWNER_SERVICE_PATH", "PYTHON_EXECUTABLE", "STORE_SELECTION",
    "CEO_KEY", "CEO_AUTHENTICATOR", "OWNER_REGISTRY", "ADAPTER_FACTORY",
    "ADAPTER_DISPATCH", "POLICY_SOURCE", "LIVE_ALLOWLIST", "LIVE_GATE",
    "EVIDENCE_MINTER", "EVIDENCE_VERIFIER", "FALLBACK_AUTHORITY_PATH",
)
