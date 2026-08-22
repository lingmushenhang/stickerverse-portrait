"""Caller-side channel to the external trust root. REFERENCE_PROCESS_ONLY.

This is the untrusted application's ONLY route to authority. It can ask, and
it can verify what comes back. It cannot decide, sign, accept, ratify
custody, choose a canonical ref, advance an epoch behind the trust root's
back, or un-commit a witness head.

Deliberate absences, each one a v0.10.1 failure that is now unrepresentable:

  * no signing key and no import of the trust-root signing module -- the
    caller literally cannot produce a decision (QA-F01);
  * no local custody verdict -- `custody_model()` reports what the trust root
    said, and there is no setter (QA-F01, F17);
  * no canonical-ref rule -- the ref arrives inside a signed decision
    (QA-F03);
  * no witness abort after commit -- the trust root refuses the operation, so
    the invalid transition cannot be expressed at all (QA-F05).

Every method is total. A dead daemon, a truncated pipe, a hostile frame, or a
signature failure is a typed finding; nothing raises across this boundary.
"""

import os
import select
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_PACKAGE = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_PACKAGE, "shared"))

import ed25519_verify_v011 as EDV  # noqa: E402
import ipc_frame_v011 as FRAME     # noqa: E402

TRUST_ROOT_UNAVAILABLE = "TRUST_ROOT_UNAVAILABLE"
TRUST_ROOT_SIGNATURE_INVALID = "TRUST_ROOT_SIGNATURE_INVALID"
TRUST_ROOT_RESPONSE_INVALID = "TRUST_ROOT_RESPONSE_INVALID"
TRUST_ROOT_KEY_MISMATCH = "TRUST_ROOT_KEY_MISMATCH"
TRUST_ROOT_DOMAIN_MISMATCH = "TRUST_ROOT_DOMAIN_MISMATCH"
TRUST_ROOT_HANDSHAKE_FAILED = "TRUST_ROOT_HANDSHAKE_FAILED"
TRUST_ROOT_TIMEOUT = "TRUST_ROOT_TIMEOUT"

# A peer that stalls mid-frame must not stall us. Without a deadline, a
# truncated frame is a deadlock -- both sides blocked reading -- which is a
# hang, not a fail-closed refusal. UNHANDLED_INPUT_HANG = 0 is enforced here
# rather than hoped for.
DEFAULT_READ_TIMEOUT_SECONDS = 30.0

DAEMON_PATH = os.path.join(_PACKAGE, "trust_root", "trust_root_daemon_v011.py")
READOUT_PATH = os.path.join(_PACKAGE, "trust_root",
                            "trust_root_readout_v011.py")


class TrustRootClient(object):
    """A verify-only handle on a separately running trust-root process."""

    __slots__ = ("_process", "_public", "_key_id", "_state_root", "_hello",
                 "_closed", "_timeout")

    def __init__(self, state_root, timeout_seconds=DEFAULT_READ_TIMEOUT_SECONDS):
        self._state_root = os.path.abspath(state_root)
        self._closed = False
        self._timeout = timeout_seconds
        self._public = None
        self._key_id = None
        self._hello = None
        os.makedirs(self._state_root, exist_ok=True)
        self._process = subprocess.Popen(
            [sys.executable, DAEMON_PATH, self._state_root],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            # A fresh interpreter with no inherited environment tricks and no
            # bytecode written into the package tree (IGNORED_RUNTIME_ARTIFACT
            # _ACCEPTED = 0 depends on nothing writing .pyc under the package).
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        ok, findings, result = self.call({"OP": "HELLO"}, verify_signed=False)
        if not ok or not result:
            self.close()
            raise TrustRootUnavailable(TRUST_ROOT_HANDSHAKE_FAILED
                                       + ":" + ",".join(findings))
        try:
            self._public = bytes.fromhex(result["PUBLIC_KEY"])
        except Exception:
            self.close()
            raise TrustRootUnavailable(TRUST_ROOT_HANDSHAKE_FAILED + ":KEY")
        if len(self._public) != 32:
            self.close()
            raise TrustRootUnavailable(TRUST_ROOT_HANDSHAKE_FAILED + ":KEYLEN")
        self._key_id = result["ROOT_KEY_ID"]
        self._hello = result

    # -- properties the caller may READ but never SET ----------------------

    @property
    def root_key_id(self):
        return self._key_id

    @property
    def public_key(self):
        return self._public

    @property
    def state_root(self):
        return self._state_root

    def custody_model(self):
        """Reported by the trust root at handshake. There is no setter."""
        return self._hello.get("KEY_CUSTODY_MODEL")

    def production_authority(self):
        return self._hello.get("PRODUCTION_AUTHORITY")

    def alive(self):
        return (not self._closed) and self._process.poll() is None

    # -- transport ----------------------------------------------------------

    def call(self, request, verify_signed=True):
        """Returns (ok, findings, result). Never raises."""
        if self._closed:
            return False, [TRUST_ROOT_UNAVAILABLE + ":CLOSED"], None
        if self._process.poll() is not None:
            return False, [TRUST_ROOT_UNAVAILABLE + ":EXITED"], None
        findings = FRAME.write_frame(self._process.stdin, request)
        if findings:
            return False, [TRUST_ROOT_UNAVAILABLE] + findings, None
        response, findings = self._read_response()
        if findings:
            return False, [TRUST_ROOT_UNAVAILABLE] + findings, None
        if type(response.get("OK")) is not bool:
            return False, [TRUST_ROOT_RESPONSE_INVALID], None
        if not response["OK"]:
            reported = response.get("FINDINGS")
            if type(reported) is not list:
                return False, [TRUST_ROOT_RESPONSE_INVALID], None
            return False, [str(item) for item in reported], None
        return True, [], response.get("RESULT")

    def _read_response(self):
        """Read one framed response under a wall-clock deadline.

        `select` on the pipe before every read, so a peer that dies or stalls
        mid-frame becomes TRUST_ROOT_TIMEOUT -- a typed refusal -- instead of
        a blocked process."""
        deadline = _monotonic() + self._timeout
        stream = self._process.stdout
        try:
            fileno = stream.fileno()
        except Exception:
            return None, [TRUST_ROOT_UNAVAILABLE]
        while True:
            remaining = deadline - _monotonic()
            if remaining <= 0:
                self.close()
                return None, [TRUST_ROOT_TIMEOUT]
            readable, _w, _x = select.select([fileno], [], [], remaining)
            if readable:
                return FRAME.read_frame(stream)

    def send_raw(self, payload_bytes, close_stdin=False):
        """Write pre-framed or deliberately malformed bytes.

        Used only by the IPC totality suite: a hostile frame must produce a
        typed refusal and a closed channel, never a hang or a half-applied
        request. `close_stdin` signals a peer that stopped mid-frame, which is
        what a truncated frame is in practice."""
        if self._closed or self._process.poll() is not None:
            return [TRUST_ROOT_UNAVAILABLE]
        try:
            self._process.stdin.write(payload_bytes)
            self._process.stdin.flush()
            if close_stdin:
                self._process.stdin.close()
        except Exception:
            return [TRUST_ROOT_UNAVAILABLE]
        response, findings = self._read_response()
        if findings:
            return findings
        reported = response.get("FINDINGS")
        return [str(item) for item in reported] if type(reported) is list \
            else [TRUST_ROOT_RESPONSE_INVALID]

    # -- signed-envelope verification --------------------------------------

    def verify_envelope(self, envelope, expected_domain):
        """Returns (body, findings). Total.

        The body is re-canonicalised here and the signature is checked over
        `domain|canonical(body)`, so a response whose body was edited in
        flight -- or by in-process code between receipt and use -- fails."""
        try:
            if type(envelope) is not dict:
                return None, [TRUST_ROOT_RESPONSE_INVALID]
            body = envelope.get("BODY")
            signature_hex = envelope.get("SIGNATURE")
            domain = envelope.get("DOMAIN")
            key_id = envelope.get("ROOT_KEY_ID")
            if type(body) is not dict or type(signature_hex) is not str:
                return None, [TRUST_ROOT_RESPONSE_INVALID]
            if domain != expected_domain:
                return None, [TRUST_ROOT_DOMAIN_MISMATCH]
            if key_id != self._key_id:
                return None, [TRUST_ROOT_KEY_MISMATCH]
            try:
                signature = bytes.fromhex(signature_hex)
            except Exception:
                return None, [TRUST_ROOT_SIGNATURE_INVALID]
            message = domain.encode("ascii") + b"|" + FRAME.canonical_bytes(body)
            if not EDV.verify(self._public, signature, message):
                return None, [TRUST_ROOT_SIGNATURE_INVALID]
            return body, []
        except Exception:
            return None, [TRUST_ROOT_RESPONSE_INVALID]

    # -- lifecycle ----------------------------------------------------------

    def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            self._process.stdin.close()
        except Exception:
            pass
        try:
            self._process.wait(timeout=10)
        except Exception:
            try:
                self._process.kill()
            except Exception:
                pass

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()
        return False


def _monotonic():
    import time
    return time.monotonic()


class TrustRootUnavailable(Exception):
    """Raised only by the constructor, where there is no channel to report on.

    Every post-handshake failure is a typed finding, not an exception."""


def independent_readout(state_root):
    """Measure the trust root's durable state from a FRESH process.

    Nothing in the caller process participates in the answer, which is the
    point: this is how the suite establishes TRUST_ROOT_ACCEPTED_COUNT
    without asking the code under attack."""
    import json
    completed = subprocess.run(
        [sys.executable, READOUT_PATH, os.path.abspath(state_root)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    if completed.returncode != 0:
        return None
    try:
        return json.loads(completed.stdout.decode("utf-8"))
    except Exception:
        return None
