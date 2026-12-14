"""Canonical JSON (RFC 8785, JCS), digests, and strict parsing (IAP-1 section 5.2).

``jcs`` reproduces every result under ``accept`` in ``conformance/jcs/vectors.json`` and refuses every
item under ``reject``. ``loads_strict`` covers two requirements that cannot be tested at the
canonicalization layer (IAP-4 section 7): duplicate member names, and integers a double cannot hold.
"""
from __future__ import annotations

import decimal
import hashlib
import json
import math
from typing import Any


class CanonError(ValueError):
    """The value has no RFC 8785 form, or the text is not acceptable JSON for a digest."""


def _number(x: int | float) -> str:
    if isinstance(x, int):
        try:
            exact = float(x) == x
        except OverflowError:
            exact = False
        if not exact:
            raise CanonError(f"integer {x} is not exactly an IEEE 754 double; rounding it could hide a change")
        if abs(x) <= 2**53:
            return str(x)
        x = float(x)
    if not math.isfinite(x):
        raise CanonError("NaN and Infinity are not JSON")
    if x == 0:
        return "0"
    sign, digits, exp = decimal.Decimal(repr(x)).as_tuple()
    assert isinstance(exp, int)
    text = "".join(map(str, digits)).rstrip("0") or "0"
    exp += len(digits) - len(text)  # the zeros just stripped
    k, n = len(text), len(text) + exp  # value = 0.text * 10**n
    if k <= n <= 21:
        body = text + "0" * (n - k)
    elif 0 < n <= 21:
        body = text[:n] + "." + text[n:]
    elif -6 < n <= 0:
        body = "0." + "0" * -n + text
    else:
        e = n - 1
        body = text[0] + ("." + text[1:] if k > 1 else "") + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return ("-" if sign else "") + body


def _string(s: str) -> str:
    try:
        s.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise CanonError("lone surrogate in a string") from exc
    return json.dumps(s, ensure_ascii=False)  # same escapes as RFC 8785: \" \\ \b \f \n \r \t and \u00xx


def _canon(v: Any) -> str:
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return _number(v)
    if isinstance(v, str):
        return _string(v)
    if isinstance(v, (list, tuple)):
        return "[" + ",".join(_canon(i) for i in v) + "]"
    if isinstance(v, dict):
        if not all(isinstance(k, str) for k in v):
            raise CanonError("object keys must be strings")
        keys = sorted(v, key=lambda k: k.encode("utf-16-be"))  # UTF-16 code units, as RFC 8785 requires
        return "{" + ",".join(_string(k) + ":" + _canon(v[k]) for k in keys) + "}"
    raise CanonError(f"{type(v).__name__} is not a JSON value")


def jcs(value: Any) -> bytes:
    """The RFC 8785 canonical form of a JSON value, as UTF-8 bytes."""
    return _canon(value).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_json(value: Any) -> dict[str, str]:
    """The digest object of IAP-1 section 5.2 for a JSON value."""
    return {"alg": "sha-256", "value": sha256_hex(jcs(value)), "canonicalization": "RFC8785"}


def digest_bytes(data: bytes) -> dict[str, str]:
    """The digest object of IAP-1 section 5.2 for a file taken as bytes."""
    return {"alg": "sha-256", "value": sha256_hex(data), "canonicalization": "raw-bytes"}


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise CanonError(f"duplicate member name {key!r}: a parser that keeps one of them hides the other")
        out[key] = value
    return out


def _exact_int(text: str) -> int:
    value = int(text)
    try:
        exact = float(value) == value
    except OverflowError:
        exact = False
    if not exact:
        raise CanonError(f"integer {text} is not exactly an IEEE 754 double")
    return value


def _refuse_constant(text: str) -> Any:
    raise CanonError(f"{text} is not JSON")


def loads_strict(text: str | bytes) -> Any:
    """Parse JSON for digesting: refuse duplicate member names, inexact integers, NaN and Infinity.

    Use this instead of ``json.loads`` on any text whose digest matters. ``json.loads`` keeps the last of
    two members with one name, so two different texts could give one digest.
    """
    if isinstance(text, bytes):
        if text.startswith(b"\xef\xbb\xbf"):
            raise CanonError("the file starts with a byte order mark; IAP files are UTF-8 without one")
        try:
            text = text.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise CanonError("the file is not UTF-8") from exc
    try:
        return json.loads(text, object_pairs_hook=_no_duplicates, parse_int=_exact_int, parse_constant=_refuse_constant)
    except json.JSONDecodeError as exc:
        raise CanonError(f"not JSON: {exc.msg} at line {exc.lineno}, column {exc.colno}") from exc
