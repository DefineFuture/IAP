"""Key files for signing (IAP-2 section 5).

Custody of a private key is the signer's responsibility and outside the protocol. This module only
creates a key, writes it to a file readable by its owner, and reads it back. Keep the file out of
version control and out of any record, index or log.
"""
from __future__ import annotations

import contextlib
import json
import os
import stat
from pathlib import Path
from typing import Any

from . import ed25519
from .envelope import key_object, keyid

PRIVATE_KEY_FORMAT = "iap-private-key/1"


class KeyFileError(ValueError):
    """The key file is missing, malformed or does not match its own identifier."""


def generate() -> bytes:
    """A new 32-byte Ed25519 seed from the operating system's random source."""
    if not ed25519.have_cryptography():
        raise ed25519.SigningUnavailable(
            "creating a signing key needs the 'cryptography' package: pip install 'iap-protocol[sign]'"
        )
    return os.urandom(32)


def write_private(path: Path, seed: bytes) -> dict[str, Any]:
    """Write a private key file that only its owner can read. Refuses to overwrite a file."""
    public = ed25519.public(seed)
    doc = {"format": PRIVATE_KEY_FORMAT, "alg": "ed25519", "keyid": keyid(public), "seedHex": seed.hex(),
           "warning": "PRIVATE KEY. Do not commit, publish, log or share this file."}
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(doc, handle, indent=2)
        handle.write("\n")
    with contextlib.suppress(OSError):  # best effort on file systems without POSIX modes
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    return doc


def read_private(path: Path) -> bytes:
    """The seed in a private key file, after checking that it matches the identifier in the file."""
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        seed = bytes.fromhex(doc["seedHex"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise KeyFileError(f"cannot read a private key from {path}") from exc
    if doc.get("format") != PRIVATE_KEY_FORMAT or len(seed) != 32:
        raise KeyFileError(f"{path} is not an {PRIVATE_KEY_FORMAT} file")
    if keyid(ed25519.public(seed)) != doc.get("keyid"):
        raise KeyFileError(f"{path}: the seed does not match the key identifier in the file")
    return seed


def public_object(seed: bytes, not_before: str, not_after: str | None = None) -> dict[str, Any]:
    """The public key object to publish in an index (IAP-2 section 5.3, IAP-3 section 8)."""
    more = {"notAfter": not_after} if not_after else {}
    return key_object(ed25519.public(seed), not_before, **more)
