"""Ed25519 (RFC 8032) field arithmetic and VERIFY ONLY.

This module is the caller process's entire cryptographic surface. It can
check a trust-root signature and it can do nothing else: there is no signing
function, no secret expansion, no public-key derivation, and no key material
anywhere in it.

That split is the architectural point, not a tidiness preference. v0.10.1
authenticated owner artifacts with an HMAC whose secret the caller process
could reach, so "verify" and "mint" were the same capability and QA-F01
turned one into the other. In v0.11 the caller holds a 32-byte public key.
Replacing caller-side code cannot conjure the missing secret scalar, so no
amount of in-process code execution produces a signature the trust root
would have produced.

`tests/cases_authority_v011.py` asserts structurally that no module under
`impl/` imports the trust-root signing module
(CALLER_SIGNING_CAPABILITY_PRESENT = 0).

REFERENCE STATUS: not constant time; no side-channel claim. Production key
custody is a Human CEO decision and remains NOT_RATIFIED.
"""

import hashlib

p = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493


def sha512(payload):
    return hashlib.sha512(payload).digest()


def sha512_int(payload):
    return int.from_bytes(sha512(payload), "little")


def modp_inv(x):
    return pow(x, p - 2, p)


D = -121665 * modp_inv(121666) % p
SQRT_M1 = pow(2, (p - 1) // 4, p)


def recover_x(y, sign_bit):
    if y >= p:
        return None
    x2 = (y * y - 1) * modp_inv(D * y * y + 1) % p
    if x2 == 0:
        if sign_bit:
            return None
        return 0
    x = pow(x2, (p + 3) // 8, p)
    if (x * x - x2) % p != 0:
        x = x * SQRT_M1 % p
    if (x * x - x2) % p != 0:
        return None
    if (x & 1) != sign_bit:
        x = p - x
    return x


G_Y = 4 * modp_inv(5) % p
G_X = recover_x(G_Y, 0)
G = (G_X, G_Y, 1, G_X * G_Y % p)


def point_add(P, Q):
    a = (P[1] - P[0]) * (Q[1] - Q[0]) % p
    b = (P[1] + P[0]) * (Q[1] + Q[0]) % p
    c = 2 * P[3] * Q[3] * D % p
    dd = 2 * P[2] * Q[2] % p
    e, f, g, h = b - a, dd - c, dd + c, b + a
    return (e * f % p, g * h % p, f * g % p, e * h % p)


def point_mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            Q = point_add(Q, P)
        P = point_add(P, P)
        s >>= 1
    return Q


def point_equal(P, Q):
    if (P[0] * Q[2] - Q[0] * P[2]) % p != 0:
        return False
    if (P[1] * Q[2] - Q[1] * P[2]) % p != 0:
        return False
    return True


def point_compress(P):
    zinv = modp_inv(P[2])
    x = P[0] * zinv % p
    y = P[1] * zinv % p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def point_decompress(s):
    """Total: any malformed 32-byte encoding returns None, never raises."""
    if type(s) is not bytes or len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    sign_bit = y >> 255
    y &= (1 << 255) - 1
    x = recover_x(y, sign_bit)
    if x is None:
        return None
    return (x, y, 1, x * y % p)


def verify(public, signature, msg):
    """Total verification. Returns True/False and never raises.

    Hostile decision blobs arrive here from a pipe, so every malformed-input
    branch is a typed False rather than a propagating exception
    (UNHANDLED_INPUT_CRASH = 0)."""
    try:
        if type(public) is not bytes or len(public) != 32:
            return False
        if type(signature) is not bytes or len(signature) != 64:
            return False
        if type(msg) is not bytes:
            return False
        big_a = point_decompress(public)
        if big_a is None:
            return False
        big_r = point_decompress(signature[:32])
        if big_r is None:
            return False
        s = int.from_bytes(signature[32:], "little")
        if s >= L:
            return False
        h = sha512_int(signature[:32] + public + msg) % L
        sb = point_mul(s, G)
        rha = point_add(big_r, point_mul(h, big_a))
        return point_equal(sb, rha)
    except Exception:
        return False
