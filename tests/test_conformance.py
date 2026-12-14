"""The implementation against the IAP-4 vectors, and the wording it may use about that."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from iap import conformance


def test_every_role_passes_every_vector(root: Path) -> None:
    result = conformance.run(root)
    assert result.digest_ok
    assert [r.role for r in result.roles] == list(conformance.ROLES)
    for role in result.roles:
        assert role.total > 0 and role.failures == [], role.role
    assert result.passed


def test_statement_names_version_roles_and_the_full_digest(root: Path) -> None:
    result = conformance.run(root, ["validator", "verifier"])
    text = result.statement()
    assert text is not None
    assert '"validator", "verifier"' in text and "0.1-draft" in text
    assert result.suite_digest in text and len(result.suite_digest) == 64
    for forbidden in ("certified", "compliant", "meets the IAP standard"):
        assert forbidden not in text.lower()


def test_a_changed_vector_changes_the_digest_and_withholds_the_statement(root: Path, tmp_path: Path) -> None:
    for sub in ("examples", "conformance", "schemas", "registries"):
        shutil.copytree(root / sub, tmp_path / sub)
    target = tmp_path / "examples" / "valid" / "skill.json"
    target.write_text(target.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    result = conformance.run(tmp_path, ["validator"])
    assert not result.digest_ok and not result.passed
    assert result.statement() is None


def test_unknown_role_is_refused(root: Path) -> None:
    with pytest.raises(ValueError, match="unknown role"):
        conformance.run(root, ["certifier"])
