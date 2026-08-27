"""GDM GUI Execution Adapter v0.3 — client / transport library.

Runs inside the UNTRUSTED caller process. It spawns the owner authority
service as a SEPARATE OS PROCESS (a fixed Python entry point) and talks to it
only by sending authenticated frames on the service's stdin and reading framed
responses on its stdout. It holds no authority: lifecycle state, approval,
adapter registry, policy, and evidence all live in the service process, out of
reach of any caller-side name rebinding or attribute mutation.

This is the authority-IPC transport. It legitimately spawns the fixed owner
entry point and uses OS pipes — that is the sanctioned process-isolation
boundary the architecture requires, and it is NOT a live-driver, live-GUI, or
external-network path. The Shadow adapters (which are the only things that
could ever touch a real GUI) live in the service and contain no driver.
"""

import json
import os
import subprocess
import sys

import gui_core_v03 as CORE
import protocol_v03 as P

_HERE = os.path.dirname(os.path.abspath(__file__))
OWNER_SERVICE_PATH = os.path.join(_HERE, "owner_service_v03.py")

CLIENT_REFUSED = "CLIENT_REFUSED"
ATTESTATION_MISMATCH = "OWNER_ATTESTATION_MISMATCH"
SERVICE_UNAVAILABLE = "OWNER_SERVICE_UNAVAILABLE"


class Outcome(object):
    """Immutable total result: ok+value, or refused+codes."""

    __slots__ = ("_ok", "_codes", "_value")

    def __init__(self, ok, codes, value):
        object.__setattr__(self, "_ok", bool(ok))
        object.__setattr__(self, "_codes", tuple(codes))
        object.__setattr__(self, "_value", value)

    def __setattr__(self, name, value):
        raise AttributeError("OUTCOME_IMMUTABLE")

    @property
    def ok(self):
        return self._ok

    @property
    def codes(self):
        return self._codes

    @property
    def value(self):
        return self._value

    def __repr__(self):
        return "<Outcome ok>" if self._ok else (
            "<Outcome refused %s>" % (",".join(self._codes),))


def ok(value=None):
    return Outcome(True, (), value)


def refused(*codes):
    safe = tuple(c for c in codes if type(c) is str) or ("REFUSAL_INVALID",)
    return Outcome(False, safe, None)


def _expected_source_digest():
    try:
        with open(OWNER_SERVICE_PATH, "rb") as h:
            return CORE.digest("GDM-GUI-V03-OWNER-SRC", h.read())
    except OSError:
        return None


class OwnerServiceClient(object):
    """Spawns and drives one owner service process."""

    def __init__(self, store_dir, python_executable=None,
                 service_path=None):
        self._store_dir = store_dir
        self._python = python_executable or sys.executable
        self._service_path = service_path or OWNER_SERVICE_PATH
        self._proc = None
        self._session_id = None
        self._session_key = None
        self._attestation = None
        self._seq = 0
        self._nonce_counter = 0

    # -- lifecycle of the connection ----------------------------------------

    def connect(self):
        expected = _expected_source_digest()
        env = dict(os.environ)
        env["GDM_GUI_V03_STORE"] = self._store_dir
        # -S: do not import site; -I would also ignore env, which we need.
        self._proc = subprocess.Popen(
            [self._python, "-S", self._service_path, "--store",
             self._store_dir],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, env=env, cwd=self._store_dir)
        hello = self._read_hello()
        # pin the attestation: genuine protocol, genuine owner-service source
        att = hello.get("ATTESTATION", {})
        if hello.get("V") != P.PROTOCOL_VERSION or hello.get("HELLO") is not True:
            raise CORE.Refusal(ATTESTATION_MISMATCH + ":HELLO")
        if att.get("PROTOCOL_VERSION") != P.PROTOCOL_VERSION:
            raise CORE.Refusal(ATTESTATION_MISMATCH + ":PROTOCOL")
        if att.get("EXECUTION_MODE") != "SHADOW_MODE_ONLY":
            raise CORE.Refusal(ATTESTATION_MISMATCH + ":MODE")
        if expected is not None \
                and att.get("OWNER_SERVICE_SOURCE_SHA256") != expected:
            raise CORE.Refusal(ATTESTATION_MISMATCH + ":SOURCE_DIGEST")
        sid = hello.get("SID")
        key_hex = hello.get("SESSION_KEY_HEX")
        if not (CORE.exact_nonempty_str(sid)
                and CORE.exact_nonempty_str(key_hex)):
            raise CORE.Refusal(ATTESTATION_MISMATCH + ":SESSION")
        self._session_id = sid
        self._session_key = bytes.fromhex(key_hex)
        self._attestation = att
        return att

    def _read_exactly(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self._proc.stdout.read(n - len(buf))
            if not chunk:
                break
            buf += chunk
        return buf

    def _read_hello(self):
        payload = P.read_frame(self._read_exactly)
        obj = P.decode_envelope(payload)
        return obj

    def close(self):
        if self._proc is not None:
            try:
                self._proc.stdin.close()
            except Exception:
                pass
            try:
                self._proc.wait(timeout=10)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None

    # -- request ------------------------------------------------------------

    def _next_nonce(self):
        self._nonce_counter += 1
        # deterministic-per-connection nonce; unique within the session
        return "RID-%d-%s" % (self._nonce_counter,
                              CORE.digest("GDM-GUI-V03-NONCE",
                                          self._session_id,
                                          self._nonce_counter)[:16])

    def request(self, op, arg):
        """Send one authenticated request; return an Outcome. Total: any
        transport or protocol error becomes a refusal, never a crash."""
        try:
            if self._proc is None or self._session_key is None:
                return refused(SERVICE_UNAVAILABLE)
            self._seq += 1
            rid = self._next_nonce()
            frame = P.encode_request(self._session_key, self._session_id,
                                     rid, self._seq, op, arg)
            self._proc.stdin.write(frame)
            self._proc.stdin.flush()
            payload = P.read_frame(self._read_exactly)
            envelope = P.decode_envelope(payload)
            status, data = P.verify_response(envelope, self._session_key,
                                             self._session_id, rid)
            if status == P.STATUS_OK:
                return ok(data)
            return Outcome(False, tuple(data) if type(data) in (list, tuple)
                           else (str(data),), None)
        except CORE.Refusal as refusal:
            return refused(refusal.code)
        except Exception:
            return refused(CLIENT_REFUSED + ":CONTAINED")

    # low-level escape hatch for the red team: send raw bytes and read one
    # response frame. Used only by tests to inject malformed/hostile frames.
    def send_raw(self, frame_bytes):
        try:
            self._proc.stdin.write(frame_bytes)
            self._proc.stdin.flush()
            payload = P.read_frame(self._read_exactly)
            return P.decode_envelope(payload)
        except CORE.Refusal as refusal:
            return {"STATUS": P.STATUS_REFUSED, "CODES": [refusal.code]}
        except Exception:
            return {"STATUS": P.STATUS_REFUSED, "CODES": [CLIENT_REFUSED]}

    @property
    def session_id(self):
        return self._session_id

    @property
    def session_key(self):
        return self._session_key

    @property
    def attestation(self):
        return self._attestation

    @property
    def proc(self):
        return self._proc
