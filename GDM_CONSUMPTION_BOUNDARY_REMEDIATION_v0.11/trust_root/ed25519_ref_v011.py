"""Ed25519 SIGNING -- trust-root process only.

This module exists on the trust-root side of the process boundary and is the
only place in the package where a signature can be produced. It imports the
shared field arithmetic from `shared/ed25519_verify_v011.py` and adds exactly
two things the caller must never have: secret expansion and `sign`.

Nothing under `impl/` may import this module. That is asserted structurally
by `tests/cases_authority_v011.py`
(CALLER_SIGNING_CAPABILITY_PRESENT = 0), because the whole v0.11 authority
argument rests on it: the caller can verify and cannot mint.

REFERENCE STATUS: the seed is `os.urandom(32)` held in process memory. That
is a reference stand-in for owner custody, not owner custody. Production
custody (KMS/HSM, key naming, rotation) is an explicit Human CEO decision and
KEY_CUSTODY_MODEL remains NOT_RATIFIED.
"""

import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared"))

import ed25519_verify_v011 as V  # noqa: E402

L = V.L
p = V.p
verify = V.verify


def _secret_expand(secret):
    if type(secret) is not bytes or len(secret) != 32:
        raise ValueError("BAD_SECRET_LENGTH")
    h = V.sha512(secret)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= (1 << 254)
    return (a, h[32:])


def secret_to_public(secret):
    a, _prefix = _secret_expand(secret)
    return V.point_compress(V.point_mul(a, V.G))


def sign(secret, msg):
    """Produce an Ed25519 signature. TRUST-ROOT PROCESS ONLY."""
    a, prefix = _secret_expand(secret)
    public = V.point_compress(V.point_mul(a, V.G))
    r = V.sha512_int(prefix + msg) % L
    big_r = V.point_mul(r, V.G)
    rs = V.point_compress(big_r)
    h = V.sha512_int(rs + public + msg) % L
    s = (r + h * a) % L
    return rs + int.to_bytes(s, 32, "little")
