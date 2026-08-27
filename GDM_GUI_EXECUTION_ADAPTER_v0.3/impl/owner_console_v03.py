"""GDM GUI Execution Adapter v0.3 — owner / CEO console helper.

This models the Human CEO's authenticated approval console. It is an OWNER-side
tool: it can read the owner store (owner_key.bin), which the untrusted caller
process cannot (OS 0600 permissions in production; and in this reference the
caller library never imports this module and never receives the owner key).

`ceo_authorize` computes the CEO authenticator for one lifecycle at one exact
state version. The caller may relay this authenticator to the service in an
APPROVE request, but the caller can never mint one, because minting requires
the owner key. The authenticator is bound to (lifecycle_id, state_version), so
it cannot be replayed against a different lifecycle or a stale/advanced
version.
"""

import os

import gui_core_v03 as CORE

CEO_CONSOLE_UNAVAILABLE = "CEO_CONSOLE_STORE_UNAVAILABLE"


def _owner_key(store_dir):
    path = os.path.join(store_dir, "owner_key.bin")
    with open(path, "rb") as h:
        key = h.read()
    if type(key) is not bytes or len(key) != 32:
        raise CORE.Refusal(CEO_CONSOLE_UNAVAILABLE + ":KEY")
    return key


def ceo_authorize(store_dir, lifecycle_id, state_version):
    """Return the CEO authenticator for (lifecycle_id, state_version).

    Requires read access to the owner store. Only the owner / Human CEO
    console has that access; the untrusted caller does not.
    """
    key = _owner_key(store_dir)
    return CORE.mac_hex(key, CORE.canonical(
        {"CEO_APPROVE": True, "LIFECYCLE_ID": lifecycle_id,
         "STATE_VERSION": state_version}))
