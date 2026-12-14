"""The key identifiers of the test keys published in ``conformance/dsse/keys.json``.

Their seeds are public. A verifier outside testing must never accept them, and a signer must never
use them for a real record (IAP-4 sections 4.3 and 8). A test keeps this list equal to the file.
"""
from __future__ import annotations

TEST_KEYIDS = frozenset({
    "d1884bb75bc382567a06461b7f1aa16c81fb514181a3fb12aa78281f7641e08c",  # A
    "c54e322059e9ea6ad2cf84d27f83cd55e48c7e0eebec1e900755bb1c89dae73e",  # B
    "c04df1ea02f52b846f4f5dbc83656f70f509430760cbae28c22b0c68593d57f1",  # C
    "cbc8aa5f03d8ba71af7f5c0bf95f2a13f2ac57142ead36467742c64be0578974",  # D
    "c0f089438faa77192e56601ea56458c1f91d20defac774602cbc090d6afa142a",  # E
})
