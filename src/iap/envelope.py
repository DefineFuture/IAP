"""Signer and verifier roles (IAP-2): an in-toto Statement carried in a DSSE envelope, signed with Ed25519.

A signature shows who issued these bytes and that they were not altered. It does not show that the
record's findings are right.
"""
from __future__ import annotations

import base64
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from . import ed25519
from .canon import jcs, sha256_hex
from .problems import Problem
from .record import check_record, is_valid_record
from .testkeys import TEST_KEYIDS

STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
PREDICATE_TYPE = "https://capalens.com/iap/predicate/evidence-record/0.1-draft"
PAYLOAD_TYPE = "application/vnd.in-toto+json"

_RULE_TEXT = {
    "V1": "the envelope is not well formed (payloadType, Base64 of payload and sig, at least one signature)",
    "V2": "no signature verifies with a public key the verifier has accepted",
    "V3": "the payload is not an in-toto Statement with the IAP predicate type",
    "V4": "the predicate is not a valid IAP-1 record",
    "V5": "the subjects of the statement are not exactly the definitions of the record",
    "V6": "no verifying key was in use when the record was finished (notBefore, notAfter, revoked)",
}


# ----------------------------------------------------------------------------- statement and envelope
def keyid(public: bytes) -> str:
    """IAP-2 section 5.2: lowercase hex SHA-256 of the 32-byte public key."""
    return sha256_hex(public)


def statement_subjects(record: dict[str, Any]) -> list[dict[str, Any]]:
    """IAP-2 section 3.2: one entry per definition; when none was read, one entry for the reference itself."""
    subj = record["subject"]
    if not subj["definitions"]:
        ref = subj["ref"]["value"]
        return [{"name": ref, "digest": {"sha256": sha256_hex(ref.encode("utf-8"))},
                 "annotations": {"kind": "reference"}}]
    return [
        {"name": d["name"], "digest": {"sha256": d["digest"]["value"]},
         "annotations": {"kind": d["kind"], "canonicalization": d["digest"]["canonicalization"]}}
        for d in subj["definitions"]
    ]


def statement(record: dict[str, Any]) -> dict[str, Any]:
    """IAP-2 section 3: the in-toto Statement that carries one record."""
    return {"_type": STATEMENT_TYPE, "subject": statement_subjects(record), "predicateType": PREDICATE_TYPE,
            "predicate": record}


def pae(payload_type: str, payload: bytes) -> bytes:
    """DSSE pre-authentication encoding: the bytes that are actually signed."""
    t = payload_type.encode("utf-8")
    return b"DSSEv1 %d %s %d %s" % (len(t), t, len(payload), payload)


def _envelope(record: dict[str, Any], seeds: list[bytes], sign: Callable[[bytes, bytes], bytes],
              public: Callable[[bytes], bytes]) -> dict[str, Any]:
    payload = jcs(statement(record))
    msg = pae(PAYLOAD_TYPE, payload)
    sigs = [{"keyid": keyid(public(s)), "sig": base64.b64encode(sign(s, msg)).decode()} for s in seeds]
    return {"payloadType": PAYLOAD_TYPE, "payload": base64.b64encode(payload).decode(), "signatures": sigs}


def envelope(record: dict[str, Any], seeds: list[bytes]) -> dict[str, Any]:
    """Envelope signed with the pure-Python reference code. **For the published test seeds only.**"""
    return _envelope(record, seeds, ed25519.sign_reference, ed25519.public_reference)


class SigningRefused(ValueError):
    """The record or the key must not be signed with."""


def sign_record(record: dict[str, Any], seeds: list[bytes], *, test_keys: bool = False) -> dict[str, Any]:
    """Signer role: validate the record, then put it in an envelope signed by each seed.

    A record that is not valid is never signed (IAP-4 section 4.3). The published test seeds are refused
    unless ``test_keys`` is true, and with ``test_keys`` only those seeds are accepted, so that a real
    key never goes through the reference code.
    """
    problems = check_record(record)
    if problems:
        raise SigningRefused("the record is not valid and was not signed: " + "; ".join(map(str, problems[:3])))
    if not seeds:
        raise SigningRefused("no key was given")
    ids = [keyid(ed25519.public_reference(s) if test_keys else ed25519.public(s)) for s in seeds]
    if test_keys:
        if any(i not in TEST_KEYIDS for i in ids):
            raise SigningRefused("test_keys=True accepts only the published test seeds")
        return envelope(record, seeds)
    if any(i in TEST_KEYIDS for i in ids):
        raise SigningRefused("this is a published test key: its seed is public, a signature by it protects nothing")
    return _envelope(record, seeds, ed25519.sign, ed25519.public)


# ----------------------------------------------------------------------------- keys
def key_object(public: bytes, not_before: str, **more: Any) -> dict[str, Any]:
    """IAP-2 section 5.3."""
    return {"keyid": keyid(public), "alg": "ed25519", "publicKey": base64.b64encode(public).decode(),
            "notBefore": not_before, **more}


def key_in_use(key: dict[str, Any], finished_at: str) -> bool:
    """IAP-2 rule V6 for one key object."""
    if "revoked" in key or finished_at < key["notBefore"]:
        return False
    return "notAfter" not in key or finished_at < key["notAfter"]


# ----------------------------------------------------------------------------- verification
def _b64(text: Any) -> bytes | None:
    try:
        return base64.b64decode(text, validate=True) if isinstance(text, str) else None
    except ValueError:
        return None


def statement_matches(stmt: Any) -> str | None:
    """IAP-2 rule V3 on a decoded statement."""
    if not isinstance(stmt, dict) or stmt.get("_type") != STATEMENT_TYPE:
        return "V3"
    if stmt.get("predicateType") != PREDICATE_TYPE or not isinstance(stmt.get("predicate"), dict):
        return "V3"
    return None


def subjects_match(stmt: dict[str, Any]) -> bool:
    """IAP-2 rule V5: the statement's subjects are exactly the record's definitions."""
    want = {s["name"]: s["digest"]["sha256"] for s in statement_subjects(stmt["predicate"])}
    got: dict[str, Any] = {}
    for s in stmt.get("subject") or []:
        if not isinstance(s, dict) or not isinstance(s.get("name"), str) or s["name"] in got:
            return False
        got[s["name"]] = (s.get("digest") or {}).get("sha256") if isinstance(s.get("digest"), dict) else None
    return got == want


@dataclass
class VerifyResult:
    """The conclusion of IAP-2 section 6 for one envelope.

    ``rule`` is None when the envelope verified, otherwise the first rule that failed (V1 to V6).
    ``signatures`` reports each signature separately: ``verified``, ``unknown-key`` or ``bad-signature``,
    and for a verified one whether its key was ``inUse`` when the record was finished.
    """

    rule: str | None
    record: dict[str, Any] | None = None
    signatures: list[dict[str, Any]] = field(default_factory=list)
    ignored_test_keys: list[str] = field(default_factory=list)

    @property
    def verified(self) -> bool:
        return self.rule is None

    @property
    def problems(self) -> list[Problem]:
        return [] if self.rule is None else [Problem(self.rule, _RULE_TEXT[self.rule])]


def _verify(env: Any, keys: list[dict[str, Any]], record_ok: Callable[[dict[str, Any]], bool]) -> VerifyResult:
    sigs = env.get("signatures") if isinstance(env, dict) else None
    if not isinstance(sigs, list) or not sigs or env.get("payloadType") != PAYLOAD_TYPE:
        return VerifyResult("V1")
    payload = _b64(env.get("payload"))
    if payload is None or any(not isinstance(s, dict) or _b64(s.get("sig")) is None for s in sigs):
        return VerifyResult("V1")
    msg = pae(PAYLOAD_TYPE, payload)
    by_id = {k["keyid"]: k for k in keys}
    good: list[dict[str, Any]] = []
    report: list[dict[str, Any]] = []
    for s in sigs:
        kid = s.get("keyid") if isinstance(s.get("keyid"), str) else None
        key = by_id.get(kid) if kid else None
        pub = _b64(key["publicKey"]) if key else None
        if key is None or pub is None:
            report.append({"keyid": kid, "status": "unknown-key"})
        elif keyid(pub) == kid and ed25519.verify(pub, msg, _b64(s["sig"]) or b""):
            good.append(key)
            report.append({"keyid": kid, "status": "verified"})
        else:
            report.append({"keyid": kid, "status": "bad-signature"})
    if not good:
        return VerifyResult("V2", signatures=report)
    try:
        stmt = json.loads(payload.decode("utf-8"))
    except ValueError:
        return VerifyResult("V3", signatures=report)
    if statement_matches(stmt):
        return VerifyResult("V3", signatures=report)
    if not record_ok(stmt["predicate"]):
        return VerifyResult("V4", signatures=report)
    if not subjects_match(stmt):
        return VerifyResult("V5", signatures=report)
    finished = stmt["predicate"]["time"]["finishedAt"]
    for item in report:
        if item["status"] == "verified":
            item["inUse"] = key_in_use(by_id[item["keyid"]], finished)
    if not any(key_in_use(k, finished) for k in good):
        return VerifyResult("V6", signatures=report)
    return VerifyResult(None, stmt["predicate"], report)


def verify_envelope(env: Any, keys: list[dict[str, Any]],
                    record_ok: Callable[[dict[str, Any]], bool]) -> tuple[str | None, dict[str, Any] | None]:
    """IAP-2 section 6 with the steps in their order. Returns (None, record) or (the first rule broken, None).

    Low-level form used by the test vectors: it accepts exactly the keys it is given.
    """
    result = _verify(env, keys, record_ok)
    return result.rule, result.record


def verify(env: Any, keys: list[dict[str, Any]], *, allow_test_keys: bool = False) -> VerifyResult:
    """Verifier role. ``keys`` are the key objects the verifier has **accepted**; whether to accept a key
    is the consumer's decision (IAP-2 section 6.2).

    The published test keys are dropped from ``keys`` unless ``allow_test_keys`` is true: their seeds are
    public, so accepting them accepts anyone's signature (IAP-4 section 8).
    """
    ignored = [] if allow_test_keys else [k["keyid"] for k in keys if k.get("keyid") in TEST_KEYIDS]
    usable = keys if allow_test_keys else [k for k in keys if k.get("keyid") not in TEST_KEYIDS]
    result = _verify(env, usable, is_valid_record)
    result.ignored_test_keys = ignored
    return result


def record_of(doc: Any) -> dict[str, Any] | None:
    """The record a file carries: the file itself when it is a record, the predicate when it is an envelope.

    Nothing is verified here; use :func:`verify` for that.
    """
    if isinstance(doc, dict) and "payloadType" in doc and "signatures" in doc:
        payload = _b64(doc.get("payload"))
        if payload is None:
            return None
        try:
            stmt = json.loads(payload.decode("utf-8"))
        except ValueError:
            return None
        pred = stmt.get("predicate") if isinstance(stmt, dict) else None
        return pred if isinstance(pred, dict) else None
    return doc if isinstance(doc, dict) else None
