"""Target identity. Rule 5: unknown target identity must FAIL CLOSED.

A target is a screen, window, page, or control surface the adapter may look
at. It is admissible only if the OWNER has registered an identity descriptor
for it and that descriptor is presented as an owner-minted sealed record.

A caller-supplied dictionary that merely LOOKS like a target descriptor is not
a target: that is the v0.9 witness lesson (copy isolation is not provenance).
"""

import gui_capability_v01 as C
import parser_v01 as PARSE

_SEALED = C.sealed_interface()

TARGET_IDENTITY_UNKNOWN = C.TARGET_IDENTITY_UNKNOWN
TARGET_IDENTITY_INVALID = "TARGET_IDENTITY_INVALID"
TARGET_IDENTITY_MISMATCH = "TARGET_IDENTITY_MISMATCH"

TARGET_KEYS = ("TARGET_ID", "EXECUTION_CLASS", "SURFACE_KIND",
               "IDENTITY_DIGEST", "DESCRIPTION", "ROOT_KEY_ID", "SCHEMA")
TARGET_TYPES = {"TARGET_ID": str, "EXECUTION_CLASS": str,
                "SURFACE_KIND": str, "IDENTITY_DIGEST": str,
                "DESCRIPTION": str}


def identity_digest(execution_class, surface_kind, locator):
    """A target's identity is derived from what it IS, not what it is called."""
    return C.digest(C.TARGET_DOMAIN, execution_class, surface_kind, locator)


class OwnerTargetRegistry(object):
    """Owner-held. Only registered targets are admissible."""

    def __init__(self, authority):
        self._authority = authority
        self._targets = {}

    def register(self, target_id, execution_class, surface_kind, locator,
                 description):
        if execution_class not in C.EXECUTION_CLASSES:
            return None, ["EXECUTION_CLASS_UNKNOWN:%s" % execution_class]
        record = self._authority.mint(C.TARGET_DOMAIN, {
            "TARGET_ID": target_id,
            "EXECUTION_CLASS": execution_class,
            "SURFACE_KIND": surface_kind,
            "IDENTITY_DIGEST": identity_digest(execution_class, surface_kind,
                                               locator),
            "DESCRIPTION": description,
        })
        self._targets[target_id] = record
        return record, []

    def lookup(self, target_id):
        """Unknown -> None. There is no permissive fallback."""
        if type(target_id) is not str:
            return None
        return self._targets.get(target_id)


def resolve_target(registry, target_record, capability, expect_class=None):
    """Total. Returns (body, findings).

    A target resolves only if it is an owner-minted record, its signature
    verifies, it is present in the owner registry BY IDENTITY, and its
    execution class matches what the caller expects."""
    try:
        if not _SEALED.intact():
            return None, [C.BOUNDARY_TAMPERED]
        if not _SEALED.minted_capability(capability):
            return None, [C.CAPABILITY_NOT_OWNER_MINTED]
        if not _SEALED.minted_record(target_record):
            return None, [TARGET_IDENTITY_UNKNOWN]
        ok, reason = capability.verify(target_record, C.TARGET_DOMAIN)
        if not ok:
            return None, [TARGET_IDENTITY_INVALID + ":" + str(reason)]
        body = target_record.body()
        shape = PARSE.exact_keys(body, TARGET_KEYS)
        if shape:
            return None, [TARGET_IDENTITY_INVALID + ":SHAPE"]
        typed = PARSE.exact_types(body, TARGET_TYPES)
        if typed:
            return None, [TARGET_IDENTITY_INVALID + ":" + typed[0]]
        registered = registry.lookup(body["TARGET_ID"]) if registry else None
        # IDENTITY comparison, not equality: an equal-looking record that the
        # owner never registered is not a registered target.
        if registered is not target_record:
            return None, [TARGET_IDENTITY_UNKNOWN]
        if body["EXECUTION_CLASS"] not in C.EXECUTION_CLASSES:
            return None, [TARGET_IDENTITY_INVALID + ":EXECUTION_CLASS"]
        if expect_class is not None \
                and body["EXECUTION_CLASS"] != expect_class:
            return None, [TARGET_IDENTITY_MISMATCH + ":EXECUTION_CLASS"]
        return body, []
    except Exception:
        return None, [TARGET_IDENTITY_INVALID + ":CONTAINED"]
