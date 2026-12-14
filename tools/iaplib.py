"""The names the generators and the self-check use, taken from the reference implementation in ``src/iap``.

There is one implementation. This module only keeps the short names ``tools/make_examples.py``,
``tools/make_vectors.py`` and ``tools/check.py`` were written against, so that the vectors are
generated and checked by the same code that is published as the ``iap`` package.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from iap.canon import CanonError, digest_bytes, digest_json, jcs, sha256_hex  # noqa: E402,F401
from iap.catalogue import catalogue_rules, record_against_catalogue  # noqa: E402,F401
from iap.ed25519 import public_reference as ed25519_public  # noqa: E402,F401
from iap.ed25519 import sign_reference as ed25519_sign  # noqa: E402,F401
from iap.ed25519 import verify_reference as ed25519_verify  # noqa: E402,F401
from iap.envelope import (  # noqa: E402,F401
    PAYLOAD_TYPE,
    PREDICATE_TYPE,
    STATEMENT_TYPE,
    envelope,
    key_in_use,
    key_object,
    keyid,
    pae,
    statement,
    statement_matches,
    statement_subjects,
    subjects_match,
    verify_envelope,
)
from iap.evaluate import IAP_VERSION, evaluate, evidence_status  # noqa: E402,F401
from iap.record import semantic  # noqa: E402,F401
