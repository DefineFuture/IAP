from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent


def load(rel: str) -> Any:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def test_keys() -> dict[str, Any]:
    return load("conformance/dsse/keys.json")


@pytest.fixture()
def full_record() -> dict[str, Any]:
    return load("examples/valid/mcp-full.json")


@pytest.fixture(scope="session")
def seed_a(test_keys: dict[str, Any]) -> bytes:
    return bytes.fromhex(test_keys["testSeeds"]["A"]["seedHex"])
