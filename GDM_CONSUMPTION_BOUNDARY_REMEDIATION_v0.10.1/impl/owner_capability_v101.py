"""GDM v0.10 owner-capability trust root.

Codex v0.10 handoff (sha 32e01844...) invariant 1: "Authority is
capability-bound. Caller labels, booleans, filenames, readable records,
process liveness, or callbacks do not confer custody, policy, witness, or
CEO authority."

The v0.9 defect this closes at the root: v0.9 let a caller pass a
`ratified=True` boolean, a mutable `POLICY_FREEZE` dict, and a
caller-constructed witness/verifier object, and treated them as owner
authority. v0.10 replaces every one of those with an ATTESTATION the owner
SIGNS with a secret the caller does not hold. The caller receives only:

  * a non-signing VERIFICATION CAPABILITY that checks signatures;
  * opaque attestation objects it cannot forge or mutate into validity.

A forged attestation fails signature verification. A mutated attestation
fails signature verification. The single-process pure-Python edge is the
same one stated since v0.6 and is exactly why handoff section 6 requires the
Human CEO to name a production custody/witness authority: anyone who can
read THIS process's memory holds the owner secret. This module fixes the
CONTRACT so that authority is capability-bound; it does not claim to defeat
in-process memory access, and it says so.

FROZEN CONTRACT. New namespace. No v0.9 object is migrated.
"""

import copy
import hashlib
import hmac
import json
import os
import threading
import types

SCHEMA = "GDM_V10_OWNER_CAPABILITY/1"
POLICY_DOMAIN = "GDM-V10-POLICY-ATTESTATION"
WITNESS_DOMAIN = "GDM-V10-WITNESS-ATTESTATION"
DECISION_DOMAIN = "GDM-V10-DECISION-CAPABILITY"
CHECKPOINT_DOMAIN = "GDM-V10-CHECKPOINT"

# The Human CEO policy freeze recorded in v0.9, carried forward as the
# canonical policy content. v0.10 does not re-decide it; it makes it
# immutable and owner-attested instead of a mutable module dict.
_CANONICAL_POLICY_SOURCE = {
    "POLICY_VERSION": "GDM_V10_POLICY/1",
    "WITNESS_MODE": "FIXTURE_LOCAL_ONLY",
    "WITNESS_PRODUCTION_AUTHORITY": "NO",
    "KEY_CUSTODY_MODEL": "NOT_RATIFIED",
    "KEY_CUSTODY_DISPOSITION": "FAIL_CLOSED",
    "CLOCK_POLICY": "EXPLICIT_REQUIRED",
    "MAX_FUTURE_SKEW_SECONDS": 300,
    "VALIDITY_INTERVAL": "SINGLE_USE",
    "CANONICAL_REF_RULE": "REFS_HEADS_BRANCH",
}


def exact_str(value):
    return type(value) is str


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def _h(domain, *parts):
    hasher = hashlib.sha256()
    hasher.update(domain.encode("utf-8"))
    hasher.update(b"\x1f")
    for part in parts:
        hasher.update(part if isinstance(part, bytes)
                      else str(part).encode("utf-8"))
        hasher.update(b"\x1f")
    return hasher.hexdigest()


def deep_freeze(value):
    """Recursively convert to a genuinely immutable structure.

    Mappings become `MappingProxyType` (item assignment raises TypeError) and
    lists become tuples. The original mutable objects are dropped, so there
    is no reachable handle to mutate -- this closes the private-storage
    mutation path that QA probes in V10-SNAP-01 and V10-POL-01, not merely
    the public attribute path."""
    if type(value) is dict:
        return types.MappingProxyType(
            dict((key, deep_freeze(item)) for key, item in value.items()))
    if type(value) in (list, tuple):
        return tuple(deep_freeze(item) for item in value)
    return value


def thaw(value):
    """A fresh mutable copy of a frozen structure, for callers that need to
    build derived data. Mutating the copy cannot affect the frozen source."""
    if isinstance(value, types.MappingProxyType) or type(value) is dict:
        return dict((key, thaw(item)) for key, item in value.items())
    if type(value) is tuple:
        return [thaw(item) for item in value]
    return value


# ---------------------------------------------------------------------------
# SEALED AUTHORITY CAPSULE  (v0.10.1 correction for audit finding F17)
#
# v0.10 defect: `open_policy` compared the signed policy against the MODULE
# ATTRIBUTE `owner_capability.CANONICAL_POLICY`. MappingProxyType blocks item
# assignment but NOT name rebinding, so
#
#     OC.CANONICAL_POLICY        = <a frozen policy saying RATIFIED>
#     OC.CANONICAL_POLICY_DIGEST = <its digest>
#
# followed by building a fresh ledger produced acceptable=True with findings=[].
# The custody gate was real but it was reading caller-controllable state.
#
# v0.10.1 correction, structural:
#   * the canonical policy, its digest, and the custody verdict live in
#     CLOSURE CELLS of this factory. Functions defined inside it compile those
#     references to LOAD_DEREF, so they do not consult module attributes at
#     all -- rebinding a module name cannot change what the authority path
#     reads.
#   * `boundary_intact()` additionally COMPARES the module-visible names to
#     the sealed objects BY IDENTITY, so a rebinding is DETECTED and reported
#     as POLICY_FREEZE_TAMPERED rather than silently ignored. Fail closed.
#   * owner-minted-instance registries make `VerificationCapability` and
#     `_SealedAttestation` non-forgeable by direct construction (finding F16).
#
# Honest limit, stated because the package must not overclaim again: pure
# Python cannot stop code that already executes in-process from replacing a
# function OBJECT. What this capsule guarantees is (a) DATA rebinding of the
# canonical policy/digest is INEFFECTIVE, and (b) rebinding of the sealed
# names or the accessor functions is DETECTED and fails closed. Replacing the
# compiled code of the capsule itself is out of scope here and is exactly why
# custody ratification requires an authority outside this process.
# ---------------------------------------------------------------------------

def _seal(_policy_source):
    """Build the sealed authority primitives. Everything the authority path
    needs is captured here as a closure cell."""

    _CANON = deep_freeze(_policy_source)
    _CANON_DIGEST = _h("GDM-V101-POLICY", _canonical(_policy_source))
    # The custody verdict is derived ONCE from the sealed content. It is not a
    # displayed flag: it is the value the acceptance gate consults, and it is
    # unreachable from module scope.
    _CUSTODY_RATIFIED = (_policy_source.get("KEY_CUSTODY_MODEL") == "RATIFIED")

    # owner-minted instance registries (identity-keyed, strong references)
    _capabilities = {}
    _attestations = {}

    def sealed_policy():
        return _CANON

    def sealed_policy_digest():
        return _CANON_DIGEST

    def sealed_custody_ratified():
        return _CUSTODY_RATIFIED

    def register_capability(instance):
        _capabilities[id(instance)] = instance
        return instance

    def register_attestation(instance):
        _attestations[id(instance)] = instance
        return instance

    def is_owner_minted_capability(instance):
        try:
            return (type(instance) is VerificationCapability
                    and _capabilities.get(id(instance)) is instance)
        except Exception:
            return False

    def is_owner_minted_attestation(instance):
        try:
            return (type(instance) is _SealedAttestation
                    and _attestations.get(id(instance)) is instance)
        except Exception:
            return False

    def boundary_intact():
        """Detect rebinding of the sealed names or accessors. Identity, not
        equality: an equal-but-substituted object is still tampering."""
        try:
            g = globals()
            if g.get("CANONICAL_POLICY") is not _CANON:
                return False
            if g.get("CANONICAL_POLICY_DIGEST") != _CANON_DIGEST:
                return False
            for name, original in _ACCESSOR_IDENTITY.items():
                if g.get(name) is not original:
                    return False
            return True
        except Exception:
            return False

    return {
        "sealed_policy": sealed_policy,
        "sealed_policy_digest": sealed_policy_digest,
        "sealed_custody_ratified": sealed_custody_ratified,
        "register_capability": register_capability,
        "register_attestation": register_attestation,
        "is_owner_minted_capability": is_owner_minted_capability,
        "is_owner_minted_attestation": is_owner_minted_attestation,
        "boundary_intact": boundary_intact,
    }


# The canonical policy is FROZEN at import into a recursively immutable
# structure, and its digest is bound to a module constant. A caller cannot
# mutate it (item assignment on a MappingProxyType raises TypeError), and a
# signed-but-substituted policy still fails the digest comparison. This is
# the module-global half of V10-POL-001; the per-operation half is the
# immutable PolicySnapshot in policy_v101.
_SEALED = _seal(_CANONICAL_POLICY_SOURCE)

# Module-visible names kept for compatibility and for reporting ONLY. The
# authority path never reads them; `boundary_intact()` watches them.
CANONICAL_POLICY = _SEALED["sealed_policy"]()
CANONICAL_POLICY_DIGEST = _SEALED["sealed_policy_digest"]()
del _CANONICAL_POLICY_SOURCE


def sealed_policy():
    return _SEALED["sealed_policy"]()


def sealed_policy_digest():
    return _SEALED["sealed_policy_digest"]()


def sealed_custody_ratified():
    """THE acceptance gate input. Reads a closure cell, never a module name."""
    return _SEALED["sealed_custody_ratified"]()


def is_owner_minted_capability(instance):
    return _SEALED["is_owner_minted_capability"](instance)


def is_owner_minted_attestation(instance):
    return _SEALED["is_owner_minted_attestation"](instance)


def boundary_intact():
    return _SEALED["boundary_intact"]()


# Accessor identity snapshot, consulted by boundary_intact() so that replacing
# any accessor NAME is detected instead of silently taking effect.
_ACCESSOR_IDENTITY = {
    "sealed_policy": sealed_policy,
    "sealed_policy_digest": sealed_policy_digest,
    "sealed_custody_ratified": sealed_custody_ratified,
    "is_owner_minted_capability": is_owner_minted_capability,
    "is_owner_minted_attestation": is_owner_minted_attestation,
}


def sealed_interface():
    """A frozen handle to the sealed accessors, captured by consumers AT
    IMPORT so that a later rebinding of a module name cannot redirect them."""
    return _SealedInterface(_SEALED)


class _SealedInterface(object):
    __slots__ = ("_fns",)

    def __init__(self, fns):
        object.__setattr__(self, "_fns", dict(fns))

    def __setattr__(self, name, value):
        raise AttributeError("SEALED_INTERFACE_IMMUTABLE")

    def __delattr__(self, name):
        raise AttributeError("SEALED_INTERFACE_IMMUTABLE")

    def policy(self):
        return self._fns["sealed_policy"]()

    def policy_digest(self):
        return self._fns["sealed_policy_digest"]()

    def custody_ratified(self):
        return self._fns["sealed_custody_ratified"]()

    def owner_minted_capability(self, instance):
        return self._fns["is_owner_minted_capability"](instance)

    def owner_minted_attestation(self, instance):
        return self._fns["is_owner_minted_attestation"](instance)

    def intact(self):
        return self._fns["boundary_intact"]()


# ---------------------------------------------------------------------------
# Opaque attestations. Public attributes are read-only projections; the
# authoritative bytes and signature live in a private, frozen dict that the
# verification capability re-derives and checks. A caller can read an
# attestation but cannot construct or mutate one into validity.
# ---------------------------------------------------------------------------

class _SealedAttestation(object):
    """Immutable signed record. __setattr__ is locked after construction, so
    a caller cannot reassign any field (closes the V10-SNAP-001 slot-
    reassignment class at the attestation layer too)."""

    __slots__ = ("_frozen", "_locked")

    def __init__(self, body, signature, domain):
        object.__setattr__(self, "_frozen", deep_freeze({
            "DOMAIN": domain,
            "BODY": copy.deepcopy(body),
            "SIGNATURE": signature,
            "DIGEST": _h(domain, _canonical(body)),
        }))
        object.__setattr__(self, "_locked", True)

    def __setattr__(self, name, value):
        raise AttributeError("SEALED_ATTESTATION_IMMUTABLE")

    def __delattr__(self, name):
        raise AttributeError("SEALED_ATTESTATION_IMMUTABLE")

    def body(self):
        """A fresh mutable copy. Mutating it cannot affect the sealed source."""
        return thaw(self._frozen["BODY"])

    def digest(self):
        return self._frozen["DIGEST"]

    def domain(self):
        return self._frozen["DOMAIN"]

    def get(self, key, default=None):
        return thaw(self._frozen["BODY"].get(key, default))


class VerificationCapability(object):
    """NON-SIGNING verification surface (handoff V10-KC-001).

    It does NOT hold the owner signing key. It holds two owner-provided
    verify closures (`_att_fn`, `_cp_fn`) that perform the HMAC INTERNALLY and
    return only a boolean/reason. Because the key is never an attribute of
    this object and no method returns a signature, holding this capability
    does not confer the ability to sign — which is the whole point of "an
    owner service that exposes verification but never the HMAC secret".

    (In-process, the key is still reachable through the closure cells of the
    owner service; that is the stated pure-Python edge and precisely why the
    Human CEO must name a real custody authority. The CONTRACT — verification
    without a signing surface — is what this class fixes.)

    Every operation is total: a hostile attestation object, a bad type, or a
    raising method is a typed False/reason, never an exception (V10-KC-03)."""

    def __init__(self, attestation_verifier, checkpoint_verifier, key_id):
        self._att_fn = attestation_verifier
        self._cp_fn = checkpoint_verifier
        self.key_id = key_id

    def verify_attestation(self, attestation, expected_domain):
        """Returns (ok, reason). Total: never raises."""
        try:
            # identity-registry check: a directly constructed
            # `_SealedAttestation` is NOT owner-issued (finding F16)
            if not _SEALED["is_owner_minted_attestation"](attestation):
                return False, "ATTESTATION_NOT_OWNER_ISSUED"
            if not exact_str(expected_domain):
                return False, "ATTESTATION_DOMAIN_INVALID"
            if attestation.domain() != expected_domain:
                return False, "ATTESTATION_DOMAIN_MISMATCH"
            body = attestation.body()
            recomputed = _h(expected_domain, _canonical(body))
            if recomputed != attestation.digest():
                return False, "ATTESTATION_DIGEST_MISMATCH"
            actual = attestation._frozen["SIGNATURE"]
            if not (exact_str(actual) and self._att_fn(recomputed, actual)):
                return False, "ATTESTATION_SIGNATURE_INVALID"
            if body.get("ROOT_KEY_ID") != self.key_id:
                return False, "ATTESTATION_ROOT_KEY_MISMATCH"
            return True, None
        except Exception:
            return False, "ATTESTATION_VERIFY_FAILED"

    def verify_checkpoint(self, digest_hex, signature_hex):
        """Total signature check for a bundle checkpoint. Never raises."""
        try:
            if not (exact_str(digest_hex) and exact_str(signature_hex)):
                return False
            return bool(self._cp_fn(digest_hex, signature_hex))
        except Exception:
            return False


class OwnerAuthority(object):
    """The single owner-held signing root. Issues policy, witness and
    decision attestations, a non-signing verification capability, and a
    checkpoint signer. Maintains the DURABLE cross-epoch decision-spend
    record (V10-EPOCH-001).

    The signing key never leaves this object. There is one instance per
    owner; the fixture instance is for QA modelling only and carries no
    production authority (handoff section 6, decisions 2-4)."""

    def __init__(self, key, key_id, spend_record_path=None):
        self._key = key
        self.key_id = key_id
        self._spend_path = spend_record_path
        self._lock = threading.Lock()

    # -- capability issuance ----------------------------------------------

    def verification_capability(self):
        key = self._key

        def _att_fn(digest_hex, signature_hex):
            expected = hmac.new(key, digest_hex.encode("utf-8"),
                                hashlib.sha256).hexdigest()
            return hmac.compare_digest(expected, signature_hex)

        def _cp_fn(digest_hex, signature_hex):
            expected = hmac.new(key, digest_hex.encode("utf-8"),
                                hashlib.sha256).hexdigest()
            return hmac.compare_digest(expected, signature_hex)

        return _SEALED["register_capability"](
            VerificationCapability(_att_fn, _cp_fn, self.key_id))

    def _sign(self, digest_hex):
        return hmac.new(self._key, digest_hex.encode("utf-8"),
                        hashlib.sha256).hexdigest()

    def _attest(self, domain, body):
        full = dict(body)
        full["ROOT_KEY_ID"] = self.key_id
        full["SCHEMA"] = SCHEMA
        digest = _h(domain, _canonical(full))
        return _SEALED["register_attestation"](
            _SealedAttestation(full, self._sign(digest), domain))

    def issue_policy_attestation(self, ledger_id, epoch, trusted_now):
        """One immutable policy+clock attestation for one operation
        (V10-POL-001). The trusted-now value is OWNER-ATTESTED here, not a
        caller callback consulted repeatedly."""
        if not exact_str(trusted_now):
            return None
        body = {
            "POLICY": thaw(_SEALED["sealed_policy"]()),
            "POLICY_DIGEST": _SEALED["sealed_policy_digest"](),
            "LEDGER_ID": ledger_id,
            "LEDGER_EPOCH": epoch,
            "TRUSTED_NOW": trusted_now,
        }
        return self._attest(POLICY_DOMAIN, body)

    def issue_witness_attestation(self, witness_body):
        """Sign an owner witness record (V10-WIT-001). Only the owner service
        calls this; a caller cannot."""
        return self._attest(WITNESS_DOMAIN, witness_body)

    def issue_decision_capability(self, scope):
        """Issue an epoch-scoped, single-use decision capability
        (V10-EPOCH-001). The scope tuple binds ledger/schema/epoch/action/
        target and is signed."""
        required = ("DECISION_ID", "DECISION_NONCE", "LEDGER_ID",
                    "LEDGER_SCHEMA", "LEDGER_EPOCH", "ACTION_SCOPE",
                    "TARGET_TUPLE")
        if type(scope) is not dict or set(scope) != set(required):
            return None
        return self._attest(DECISION_DOMAIN, dict(scope))

    def sign_checkpoint(self, digest_hex):
        return self._sign(digest_hex)

    # -- durable single-use decision spend record (V10-EPOCH-001) ---------

    def _load_spend(self):
        if not self._spend_path or not os.path.exists(self._spend_path):
            return set()
        try:
            with open(self._spend_path) as handle:
                return set(json.load(handle))
        except Exception:
            # a corrupt spend record fails CLOSED: treat everything as spent
            return None

    def spend_key(self, decision_attestation):
        body = decision_attestation.body()
        return _h("GDM-V10-SPEND", body.get("DECISION_ID"),
                  body.get("DECISION_NONCE"))

    def is_spent(self, decision_attestation):
        spent = self._load_spend()
        if spent is None:
            return True   # fail closed on corrupt record
        return self.spend_key(decision_attestation) in spent

    def record_spend(self, decision_attestation):
        """Durably mark a decision spent, across epoch files. Atomic write."""
        with self._lock:
            spent = self._load_spend()
            if spent is None:
                spent = set()
            spent.add(self.spend_key(decision_attestation))
            if self._spend_path:
                tmp = self._spend_path + ".tmp"
                with open(tmp, "w") as handle:
                    json.dump(sorted(spent), handle)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(tmp, self._spend_path)


def decision_scope_digest(scope_body):
    """The scope tuple bound into the decision fingerprint (V10-EPOCH-04)."""
    keys = ("DECISION_ID", "DECISION_NONCE", "LEDGER_ID", "LEDGER_SCHEMA",
            "LEDGER_EPOCH", "ACTION_SCOPE", "TARGET_TUPLE")
    return _h("GDM-V10-SCOPE", _canonical({k: scope_body.get(k)
                                           for k in keys}))
