"""The JSON Schema files of the suite (2020-12) and the registries, loaded once.

In an installed package the files are under ``iap/data``; in a checkout of the repository they are
read from the repository root, so the specification and the implementation share one copy.
"""
from __future__ import annotations

import json
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from .problems import Problem

SCHEMA_NAMES = (
    "evidence-record", "statement", "envelope", "key", "index", "requirements", "evaluation", "catalogue", "response",
)
_HERE = Path(__file__).resolve().parent


def data_root() -> Path:
    """The directory that holds ``schemas/`` and ``registries/``."""
    packaged = _HERE / "data"
    if (packaged / "schemas").is_dir():
        return packaged
    repo = _HERE.parent.parent
    if (repo / "schemas").is_dir():
        return repo
    raise FileNotFoundError("the IAP schema files were not found next to the package")


def repository_root() -> Path | None:
    """The root of a repository checkout (it holds ``conformance/manifest.json``), or None."""
    repo = _HERE.parent.parent
    return repo if (repo / "conformance" / "manifest.json").is_file() else None


@cache
def schema(name: str) -> dict[str, Any]:
    if name not in SCHEMA_NAMES:
        raise KeyError(f"no schema named {name!r}; known: {', '.join(SCHEMA_NAMES)}")
    doc: dict[str, Any] = json.loads((data_root() / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))
    return doc


@cache
def validator(name: str) -> Draft202012Validator:
    doc = schema(name)
    Draft202012Validator.check_schema(doc)
    return Draft202012Validator(doc)


@cache
def registry(name: str) -> dict[str, Any]:
    """``forms`` or ``vocabulary``."""
    doc: dict[str, Any] = json.loads((data_root() / "registries" / f"{name}.json").read_text(encoding="utf-8"))
    return doc


def schema_problems(name: str, doc: Any, *, limit: int = 20) -> list[Problem]:
    """Structural errors of ``doc`` against the named schema, as problems with rule ``schema``."""
    out = []
    for err in sorted(validator(name).iter_errors(doc), key=lambda e: list(map(str, e.absolute_path))):
        where = "/" + "/".join(str(p) for p in err.absolute_path) if err.absolute_path else ""
        message = err.message if len(err.message) <= 300 else err.message[:297] + "..."
        out.append(Problem("schema", message, where))
        if len(out) >= limit:
            break
    return out


def schema_ok(name: str, doc: Any) -> bool:
    return bool(validator(name).is_valid(doc))
