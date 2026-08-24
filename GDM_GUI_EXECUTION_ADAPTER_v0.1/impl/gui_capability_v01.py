"""GDM GUI Execution Adapter v0.1 — sealed capability root.

SHADOW_MODE_ONLY. This package simulates GUI interaction and records evidence.
It does not drive a real browser, a real desktop, or any real input device,
and it is built so that it CANNOT.

Design carried forward from the v0.10.1 audit remediation, where each of these
was a reproduced defect rather than a theory:

  * authority-critical constants live in CLOSURE CELLS, not module attributes,
    because `MappingProxyType` blocks item assignment but not name rebinding;
  * module names are watched BY IDENTITY so a rebinding is DETECTED and fails
    closed rather than silently taking effect;
  * capabilities and tokens are OWNER-MINTED and identity-registered, because
    an exact-type check admits a caller-constructed instance and a
    value-keyed registry admits a stolen token.

The shadow guarantee is structural, in four independent layers:

  1. `EXECUTION_MODE` is sealed to SHADOW_ONLY in a closure cell.
  2. `LIVE_EXECUTION_PERMITTED` is sealed to False and is consulted by every
     dispatch path.
  3. No module in this package imports, or can reach, a real driver — there is
     no browser handle, no input device, no subprocess that touches one. This
     is asserted statically by `V01-B14`, which parses every module's imports.
  4. The dispatch table maps every execution class to a SIMULATION function.
     There is no live branch to enable.

Honest limit, stated up front because v0.10 overclaimed and had to be
corrected: pure Python cannot stop code that already executes in-process from
replacing a function object. What is guaranteed is that DATA rebinding is
ineffective, NAME rebinding is detected, and this package contains no path to
a real driver for someone to enable. Adding one would be writing new code, not
configuring this package.
"""

import copy
import hashlib
import hmac
import json
import os
import threading
import types

SCHEMA = "GDM_GUI_EXECUTION_ADAPTER/0.1"

APPROVAL_DOMAIN = "GDM-GUI-V01-APPROVAL"
TARGET_DOMAIN = "GDM-GUI-V01-TARGET-IDENTITY"
EVIDENCE_DOMAIN = "GDM-GUI-V01-EVIDENCE"
INTENT_DOMAIN = "GDM-GUI-V01-INTENT"

# --- execution classes -----------------------------------------------------
API = "API"
MCP = "MCP"
CLI = "CLI"
BROWSER = "BROWSER"
COMPUTER_GUI = "COMPUTER_GUI"
EXECUTION_CLASSES = (API, MCP, CLI, BROWSER, COMPUTER_GUI)

# --- GUI modes -------------------------------------------------------------
OBSERVE_ONLY = "OBSERVE_ONLY"
DRAFT_INPUT_ONLY = "DRAFT_INPUT_ONLY"
CEO_APPROVAL_REQUIRED = "CEO_APPROVAL_REQUIRED"
EVIDENCE_CAPTURE = "EVIDENCE_CAPTURE"
GUI_MODES = (OBSERVE_ONLY, DRAFT_INPUT_ONLY, CEO_APPROVAL_REQUIRED,
             EVIDENCE_CAPTURE)

# --- typed findings --------------------------------------------------------
SHADOW_MODE_VIOLATION = "SHADOW_MODE_VIOLATION"
LIVE_EXECUTION_REFUSED = "LIVE_EXECUTION_REFUSED"
BOUNDARY_TAMPERED = "GUI_BOUNDARY_TAMPERED"
CAPABILITY_NOT_OWNER_MINTED = "CAPABILITY_NOT_OWNER_MINTED"
TARGET_IDENTITY_UNKNOWN = "TARGET_IDENTITY_UNKNOWN"
PROHIBITED_ACTION_CLASS = "PROHIBITED_ACTION_CLASS"

_SEALED_POLICY_SOURCE = {
    "POLICY_VERSION": "GDM_GUI_V01_POLICY/1",
    "EXECUTION_MODE": "SHADOW_ONLY",
    "LIVE_EXECUTION_PERMITTED": False,
    "REAL_DRIVER_BOUND": False,
    "DEFAULT_GUI_MODE": OBSERVE_ONLY,
    "APPROVAL_VALIDITY": "SINGLE_USE",
    "UNKNOWN_TARGET_DISPOSITION": "FAIL_CLOSED",
    "EVIDENCE_AUTHORITY_CLASS": "EVIDENCE_ONLY",
    # Gate 3 (shadow closure): a denylist alone must never be what stands
    # between this adapter and a live action. Live execution requires an
    # EXPLICIT allowlist entry, and the v0.1 allowlist is sealed EMPTY, so
    # LIVE_GUI_ACTION is impossible on two independent policy legs even
    # before the structural fact that no live driver exists to call.
    "LIVE_ACTION_POLICY": "EXPLICIT_ALLOWLIST_REQUIRED",
    "DENYLIST_ONLY_LIVE_EXECUTION": "PROHIBITED",
    "LIVE_ACTION_ALLOWLIST": (),
    "LIVE_GDM_AUTHORITY_BINDING": "BLOCKED",
    "ROOT_AUTHORITY_PROVENANCE_GAP": "YES",
    "P4": "FROZEN",
}

# Action verbs that may never be performed for real by this adapter (rule 7).
# They may be DISCOVERED, OBSERVED, DRAFTED and reach CEO_REVIEW_REQUIRED so a
# human can see exactly what was proposed -- they may never be EXECUTED live.
PROHIBITED_ACTION_CLASSES = (
    "POST", "SEND", "PURCHASE", "CONTRACT", "DELETE", "PAYMENT",
    "ACCOUNT_CHANGE", "PUBLIC_PUBLISH",
)


def exact_str(value):
    return type(value) is str


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def digest(domain, *parts):
    hasher = hashlib.sha256()
    hasher.update(domain.encode("utf-8"))
    hasher.update(b"\x1f")
    for part in parts:
        hasher.update(part if isinstance(part, bytes)
                      else str(part).encode("utf-8"))
        hasher.update(b"\x1f")
    return hasher.hexdigest()


def deep_freeze(value):
    """Recursively immutable. Mappings become MappingProxyType (item
    assignment raises), lists become tuples, and the mutable originals are
    dropped so no reachable handle survives."""
    if type(value) is dict:
        return types.MappingProxyType(
            dict((key, deep_freeze(item)) for key, item in value.items()))
    if type(value) in (list, tuple):
        return tuple(deep_freeze(item) for item in value)
    return value


def thaw(value):
    if isinstance(value, types.MappingProxyType) or type(value) is dict:
        return dict((key, thaw(item)) for key, item in value.items())
    if type(value) is tuple:
        return [thaw(item) for item in value]
    return value


class _SealedRecord(object):
    """Immutable signed record. Only the owner root can mint one."""

    __slots__ = ("_frozen",)

    def __init__(self, body, signature, domain):
        object.__setattr__(self, "_frozen", deep_freeze({
            "DOMAIN": domain,
            "BODY": copy.deepcopy(body),
            "SIGNATURE": signature,
            "DIGEST": digest(domain, canonical(body)),
        }))

    def __setattr__(self, name, value):
        raise AttributeError("SEALED_RECORD_IMMUTABLE")

    def __delattr__(self, name):
        raise AttributeError("SEALED_RECORD_IMMUTABLE")

    def body(self):
        return thaw(self._frozen["BODY"])

    def record_digest(self):
        return self._frozen["DIGEST"]

    def domain(self):
        return self._frozen["DOMAIN"]

    def get(self, key, default=None):
        return thaw(self._frozen["BODY"].get(key, default))

    def __repr__(self):
        return "<SealedRecord %s %s>" % (self._frozen["DOMAIN"],
                                         self._frozen["DIGEST"][:12])


class VerificationCapability(object):
    """NON-SIGNING. Holds verify closures, never the key, and exposes no
    method that returns a signature."""

    def __init__(self, verify_fn, key_id):
        self._verify_fn = verify_fn
        self.key_id = key_id

    def verify(self, record, expected_domain):
        """Total: returns (ok, reason), never raises."""
        try:
            if not _SEALED["is_owner_minted_record"](record):
                return False, "RECORD_NOT_OWNER_MINTED"
            if not exact_str(expected_domain):
                return False, "DOMAIN_INVALID"
            if record.domain() != expected_domain:
                return False, "DOMAIN_MISMATCH"
            body = record.body()
            recomputed = digest(expected_domain, canonical(body))
            if recomputed != record.record_digest():
                return False, "DIGEST_MISMATCH"
            signature = record._frozen["SIGNATURE"]
            if not (exact_str(signature)
                    and self._verify_fn(recomputed, signature)):
                return False, "SIGNATURE_INVALID"
            if body.get("ROOT_KEY_ID") != self.key_id:
                return False, "ROOT_KEY_MISMATCH"
            return True, None
        except Exception:
            return False, "VERIFY_CONTAINED"


def _seal(policy_source):
    """Sealed capability capsule. Everything the shadow guarantee depends on
    is captured here as a closure cell."""

    _POLICY = deep_freeze(policy_source)
    _POLICY_DIGEST = digest("GDM-GUI-V01-POLICY", canonical(policy_source))
    _SHADOW_ONLY = (policy_source.get("EXECUTION_MODE") == "SHADOW_ONLY")
    _LIVE_PERMITTED = bool(policy_source.get("LIVE_EXECUTION_PERMITTED"))
    _PROHIBITED = tuple(PROHIBITED_ACTION_CLASSES)
    _LIVE_ALLOWLIST = tuple(policy_source.get("LIVE_ACTION_ALLOWLIST") or ())

    _capabilities = {}
    _records = {}

    def sealed_policy():
        return _POLICY

    def sealed_policy_digest():
        return _POLICY_DIGEST

    def shadow_only():
        """THE shadow gate. Reads a closure cell, never a module name."""
        return _SHADOW_ONLY

    def live_execution_permitted():
        """Sealed False. There is no supported way to make this True."""
        return _LIVE_PERMITTED

    def prohibited_classes():
        return _PROHIBITED

    def live_action_allowlist():
        """Sealed EMPTY in v0.1. Absence from the denylist is never
        permission; only an entry here could ever be (and none exists)."""
        return _LIVE_ALLOWLIST

    def register_capability(instance):
        _capabilities[id(instance)] = instance
        return instance

    def register_record(instance):
        _records[id(instance)] = instance
        return instance

    def is_owner_minted_capability(instance):
        try:
            return (type(instance) is VerificationCapability
                    and _capabilities.get(id(instance)) is instance)
        except Exception:
            return False

    def is_owner_minted_record(instance):
        try:
            return (type(instance) is _SealedRecord
                    and _records.get(id(instance)) is instance)
        except Exception:
            return False

    def boundary_intact():
        """Detect rebinding of any watched module name, by IDENTITY."""
        try:
            g = globals()
            if g.get("SEALED_POLICY_DIGEST") != _POLICY_DIGEST:
                return False
            for name, original in _WATCHED.items():
                if g.get(name) is not original:
                    return False
            return True
        except Exception:
            return False

    return {
        "sealed_policy": sealed_policy,
        "sealed_policy_digest": sealed_policy_digest,
        "shadow_only": shadow_only,
        "live_execution_permitted": live_execution_permitted,
        "prohibited_classes": prohibited_classes,
        "live_action_allowlist": live_action_allowlist,
        "register_capability": register_capability,
        "register_record": register_record,
        "is_owner_minted_capability": is_owner_minted_capability,
        "is_owner_minted_record": is_owner_minted_record,
        "boundary_intact": boundary_intact,
    }


_SEALED = _seal(_SEALED_POLICY_SOURCE)

SEALED_POLICY_DIGEST = _SEALED["sealed_policy_digest"]()


def sealed_policy():
    return _SEALED["sealed_policy"]()


def sealed_policy_digest():
    return _SEALED["sealed_policy_digest"]()


def shadow_only():
    return _SEALED["shadow_only"]()


def live_execution_permitted():
    return _SEALED["live_execution_permitted"]()


def prohibited_classes():
    return _SEALED["prohibited_classes"]()


def live_action_allowlist():
    return _SEALED["live_action_allowlist"]()


def is_owner_minted_capability(instance):
    return _SEALED["is_owner_minted_capability"](instance)


def is_owner_minted_record(instance):
    return _SEALED["is_owner_minted_record"](instance)


def boundary_intact():
    return _SEALED["boundary_intact"]()


_WATCHED = {
    "sealed_policy": sealed_policy,
    "sealed_policy_digest": sealed_policy_digest,
    "shadow_only": shadow_only,
    "live_execution_permitted": live_execution_permitted,
    "prohibited_classes": prohibited_classes,
    "live_action_allowlist": live_action_allowlist,
    "is_owner_minted_capability": is_owner_minted_capability,
    "is_owner_minted_record": is_owner_minted_record,
}


class _SealedInterface(object):
    """Captured by consumers AT IMPORT, so a later rebinding of a module name
    in this module cannot redirect them."""

    __slots__ = ("_fns",)

    def __init__(self, fns):
        object.__setattr__(self, "_fns", dict(fns))

    def __setattr__(self, name, value):
        raise AttributeError("SEALED_INTERFACE_IMMUTABLE")

    def policy(self):
        return self._fns["sealed_policy"]()

    def policy_digest(self):
        return self._fns["sealed_policy_digest"]()

    def shadow_only(self):
        return self._fns["shadow_only"]()

    def live_permitted(self):
        return self._fns["live_execution_permitted"]()

    def prohibited(self):
        return self._fns["prohibited_classes"]()

    def allowlist(self):
        return self._fns["live_action_allowlist"]()

    def minted_capability(self, instance):
        return self._fns["is_owner_minted_capability"](instance)

    def minted_record(self, instance):
        return self._fns["is_owner_minted_record"](instance)

    def intact(self):
        return self._fns["boundary_intact"]()


def sealed_interface():
    return _SealedInterface(_SEALED)


class OwnerAuthority(object):
    """The single owner-held signing root for this adapter."""

    def __init__(self, key, key_id, spend_record_path=None):
        self._key = key
        self.key_id = key_id
        self._spend_path = spend_record_path
        self._lock = threading.Lock()

    def verification_capability(self):
        key = self._key

        def _verify(digest_hex, signature_hex):
            expected = hmac.new(key, digest_hex.encode("utf-8"),
                                hashlib.sha256).hexdigest()
            return hmac.compare_digest(expected, signature_hex)

        return _SEALED["register_capability"](
            VerificationCapability(_verify, self.key_id))

    def _sign(self, digest_hex):
        return hmac.new(self._key, digest_hex.encode("utf-8"),
                        hashlib.sha256).hexdigest()

    def mint(self, domain, body):
        full = dict(body)
        full["ROOT_KEY_ID"] = self.key_id
        full["SCHEMA"] = SCHEMA
        record_digest = digest(domain, canonical(full))
        return _SEALED["register_record"](
            _SealedRecord(full, self._sign(record_digest), domain))

    # -- durable single-use spend record (approval replay defence) ---------

    def _load_spent(self):
        if not self._spend_path or not os.path.exists(self._spend_path):
            return set()
        try:
            with open(self._spend_path) as handle:
                return set(json.load(handle))
        except Exception:
            return None      # corrupt -> fail closed, everything is spent

    def is_spent(self, spend_key):
        spent = self._load_spent()
        if spent is None:
            return True
        return spend_key in spent

    def record_spend(self, spend_key):
        with self._lock:
            spent = self._load_spent()
            if spent is None:
                spent = set()
            spent.add(spend_key)
            if self._spend_path:
                tmp = self._spend_path + ".tmp"
                with open(tmp, "w") as handle:
                    json.dump(sorted(spent), handle)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(tmp, self._spend_path)
            return True
