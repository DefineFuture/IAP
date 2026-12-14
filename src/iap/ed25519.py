"""Ed25519 (RFC 8032) for IAP-2.

Two implementations sit side by side:

* The pure-Python functions follow the reference code of RFC 8032 section 6. They are slow and **not
  hardened against side channels**. They exist so that the test vectors can be generated and checked
  with no dependency, and so that verification works everywhere. Verification handles no secret, so
  side channels do not matter there.
* Signing with a real key goes through the ``cryptography`` package (``pip install iap-protocol[sign]``)
  and nowhere else. :func:`sign_reference` is for the published test seeds only.
"""
from __future__ import annotations

import hashlib

_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_SQRT_M1 = pow(2, (_P - 1) // 4, _P)
_Point = tuple[int, int, int, int]


def _inv(x: int) -> int:
    return pow(x, _P - 2, _P)


def _add(p: _Point, q: _Point) -> _Point:
    a = (p[1] - p[0]) * (q[1] - q[0]) % _P
    b = (p[1] + p[0]) * (q[1] + q[0]) % _P
    c = 2 * p[3] * q[3] * _D % _P
    d = 2 * p[2] * q[2] % _P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _mul(s: int, p: _Point) -> _Point:
    q: _Point = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            q = _add(q, p)
        p = _add(p, p)
        s >>= 1
    return q


def _recover_x(y: int, sign: int) -> int | None:
    if y >= _P:
        return None
    x2 = (y * y - 1) * _inv(_D * y * y + 1) % _P
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P != 0:
        x = x * _SQRT_M1 % _P
    if (x * x - x2) % _P != 0:
        return None
    return _P - x if (x & 1) != sign else x


_GY = 4 * _inv(5) % _P
_GX = _recover_x(_GY, 0) or 0
_G: _Point = (_GX, _GY, 1, _GX * _GY % _P)


def _compress(p: _Point) -> bytes:
    zinv = _inv(p[2])
    x, y = p[0] * zinv % _P, p[1] * zinv % _P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _decompress(s: bytes) -> _Point | None:
    y = int.from_bytes(s, "little")
    sign, y = y >> 255, y & ((1 << 255) - 1)
    x = _recover_x(y, sign)
    return None if x is None else (x, y, 1, x * y % _P)


def _expand(seed: bytes) -> tuple[int, bytes]:
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little") & ((1 << 254) - 8) | (1 << 254)
    return a, h[32:]


def _h(data: bytes) -> int:
    return int.from_bytes(hashlib.sha512(data).digest(), "little") % _L


def public_reference(seed: bytes) -> bytes:
    """The public key of a 32-byte seed (pure Python)."""
    return _compress(_mul(_expand(seed)[0], _G))


def sign_reference(seed: bytes, msg: bytes) -> bytes:
    """Sign with the pure-Python code. **Test seeds only**: this code is not constant-time."""
    a, prefix = _expand(seed)
    pub = _compress(_mul(a, _G))
    r = _h(prefix + msg)
    rs = _compress(_mul(r, _G))
    return rs + ((r + _h(rs + pub + msg) * a) % _L).to_bytes(32, "little")


def verify_reference(public: bytes, msg: bytes, signature: bytes) -> bool:
    """Verify with the pure-Python code. Verification handles no secret."""
    if len(public) != 32 or len(signature) != 64:
        return False
    a, r = _decompress(public), _decompress(signature[:32])
    s = int.from_bytes(signature[32:], "little")
    if a is None or r is None or s >= _L:
        return False
    left, right = _mul(s, _G), _add(r, _mul(_h(signature[:32] + public + msg), a))
    return (left[0] * right[2] - right[0] * left[2]) % _P == 0 and (left[1] * right[2] - right[1] * left[2]) % _P == 0


def have_cryptography() -> bool:
    try:
        import cryptography  # noqa: F401
    except ImportError:
        return False
    return True


def verify(public: bytes, msg: bytes, signature: bytes) -> bool:
    """Verify a signature; uses ``cryptography`` when it is installed, the reference code otherwise."""
    if len(public) != 32 or len(signature) != 64:
        return False
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError:
        return verify_reference(public, msg, signature)
    try:
        Ed25519PublicKey.from_public_bytes(public).verify(signature, msg)
    except (InvalidSignature, ValueError):
        return False
    return True


class SigningUnavailable(RuntimeError):
    """Signing with a real key needs the ``cryptography`` package."""


def sign(seed: bytes, msg: bytes) -> bytes:
    """Sign with a real key through ``cryptography``. Raises :class:`SigningUnavailable` without it."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError as exc:
        raise SigningUnavailable(
            "signing with a real key needs the 'cryptography' package: pip install 'iap-protocol[sign]'"
        ) from exc
    return Ed25519PrivateKey.from_private_bytes(seed).sign(msg)


def public(seed: bytes) -> bytes:
    """The public key of a seed; uses ``cryptography`` when present."""
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError:
        return public_reference(seed)
    key = Ed25519PrivateKey.from_private_bytes(seed).public_key()
    return key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
