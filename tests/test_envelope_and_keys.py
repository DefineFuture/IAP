"""Signer and verifier, and the handling of key files and of the published test keys."""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any

import pytest

from iap import ed25519, keys, sign_record, verify
from iap.envelope import SigningRefused, envelope, key_object, keyid, record_of
from iap.testkeys import TEST_KEYIDS

from .conftest import load

cryptography = pytest.importorskip("cryptography")


def test_the_built_in_test_key_list_equals_the_published_file(test_keys: dict[str, Any]) -> None:
    assert {t["keyid"] for t in test_keys["testSeeds"].values()} == TEST_KEYIDS
    for t in test_keys["testSeeds"].values():
        assert keyid(ed25519.public_reference(bytes.fromhex(t["seedHex"]))) == t["keyid"]


def test_reference_and_cryptography_agree(seed_a: bytes) -> None:
    assert ed25519.public(seed_a) == ed25519.public_reference(seed_a)
    assert ed25519.sign(seed_a, b"IAP") == ed25519.sign_reference(seed_a, b"IAP")
    sig = ed25519.sign_reference(seed_a, b"IAP")
    pub = ed25519.public_reference(seed_a)
    assert ed25519.verify(pub, b"IAP", sig) and ed25519.verify_reference(pub, b"IAP", sig)
    assert not ed25519.verify(pub, b"IAQ", sig) and not ed25519.verify_reference(pub, b"IAQ", sig)
    assert not ed25519.verify(pub, b"IAP", sig[:-1]) and not ed25519.verify(b"short", b"IAP", sig)


def test_a_real_key_signs_and_verifies(full_record: dict[str, Any]) -> None:
    seed = keys.generate()
    env = sign_record(full_record, [seed])
    accepted = [keys.public_object(seed, "2026-01-01T00:00:00Z")]
    result = verify(env, accepted)
    assert result.verified and result.record == full_record
    assert result.signatures == [{"keyid": accepted[0]["keyid"], "status": "verified", "inUse": True}]
    assert record_of(env) == full_record


def test_an_invalid_record_is_never_signed(full_record: dict[str, Any]) -> None:
    full_record["score"] = 99
    with pytest.raises(SigningRefused, match="not valid"):
        sign_record(full_record, [keys.generate()])


def test_test_seeds_are_refused_for_real_signing_and_real_seeds_for_test_signing(
        full_record: dict[str, Any], seed_a: bytes) -> None:
    with pytest.raises(SigningRefused, match="published test key"):
        sign_record(full_record, [seed_a])
    with pytest.raises(SigningRefused, match="only the published test seeds"):
        sign_record(full_record, [keys.generate()], test_keys=True)
    assert sign_record(full_record, [seed_a], test_keys=True) == envelope(full_record, [seed_a])


def test_a_verifier_ignores_the_published_test_keys_unless_told_otherwise(
        full_record: dict[str, Any], seed_a: bytes, test_keys: dict[str, Any]) -> None:
    env = envelope(full_record, [seed_a])
    refused = verify(env, test_keys["accepted"])
    assert not refused.verified and refused.rule == "V2"
    assert len(refused.ignored_test_keys) == len(test_keys["accepted"])
    assert verify(env, test_keys["accepted"], allow_test_keys=True).verified


def test_tampering_and_unknown_signers_are_reported(full_record: dict[str, Any]) -> None:
    seed, other = keys.generate(), keys.generate()
    env = sign_record(full_record, [seed])
    accepted = [keys.public_object(seed, "2026-01-01T00:00:00Z")]
    tampered = base64.b64decode(env["payload"]).replace(b"pass", b"fail", 1)
    changed = dict(env, payload=base64.b64encode(tampered).decode())
    assert verify(changed, accepted).rule == "V2"
    assert verify(changed, accepted).signatures[0]["status"] == "bad-signature"
    assert verify(env, [keys.public_object(other, "2026-01-01T00:00:00Z")]).signatures[0]["status"] == "unknown-key"
    assert verify({"payloadType": "x", "payload": "", "signatures": []}, accepted).rule == "V1"
    assert verify("not an envelope", accepted).rule == "V1"


def test_a_key_not_yet_in_use_does_not_verify(full_record: dict[str, Any]) -> None:
    seed = keys.generate()
    env = sign_record(full_record, [seed])
    late = key_object(ed25519.public(seed), "2099-01-01T00:00:00Z")
    result = verify(env, [late])
    assert result.rule == "V6"
    assert result.signatures[0] == {"keyid": late["keyid"], "status": "verified", "inUse": False}


def test_one_good_signature_among_several_is_enough(full_record: dict[str, Any]) -> None:
    known, stranger = keys.generate(), keys.generate()
    env = sign_record(full_record, [stranger, known])
    result = verify(env, [keys.public_object(known, "2026-01-01T00:00:00Z")])
    assert result.verified
    assert [s["status"] for s in result.signatures] == ["unknown-key", "verified"]


def test_private_key_files(tmp_path: Path) -> None:
    seed = keys.generate()
    path = tmp_path / "signing-key.json"
    doc = keys.write_private(path, seed)
    assert keys.read_private(path) == seed and doc["keyid"] == keyid(ed25519.public(seed))
    with pytest.raises(FileExistsError):
        keys.write_private(path, seed)
    if os.name == "posix":
        assert (path.stat().st_mode & 0o077) == 0
    broken = json.loads(path.read_text(encoding="utf-8"))
    broken["keyid"] = "0" * 64
    path.write_text(json.dumps(broken), encoding="utf-8")
    with pytest.raises(keys.KeyFileError, match="does not match"):
        keys.read_private(path)
    with pytest.raises(keys.KeyFileError):
        keys.read_private(tmp_path / "missing.json")


def test_record_of_reads_a_record_or_an_envelope_and_nothing_else() -> None:
    rec = load("examples/valid/skill.json")
    assert record_of(rec) is rec
    assert record_of({"payloadType": "x", "payload": "!!", "signatures": []}) is None
    assert record_of([1, 2]) is None
