"""Producer role (IAP-1): helpers for a program that writes records.

A producer validates before output and outputs nothing that fails (IAP-4 section 4.1). What a
producer cannot get from here is the substance: which checks it ran and what it observed. A check
that was not run must not appear among the findings, and a version that the subject does not report
is written with ``unknownReason``, never guessed.
"""
from __future__ import annotations

import json
from typing import Any

from .canon import digest_bytes, digest_json
from .problems import Problem
from .record import check_record
from .schemas import registry


class ProducerError(ValueError):
    """The record is not valid and must not be output."""

    def __init__(self, problems: list[Problem]) -> None:
        super().__init__("the record is not valid: " + "; ".join(map(str, problems[:5])))
        self.problems = problems


def definition_entry(name: str, kind: str, value: Any) -> dict[str, Any]:
    """One entry of ``subject.definitions`` (IAP-1 section 5): the name, the kind and the digest.

    ``value`` is the parsed JSON of the definition, or ``bytes`` for a definition that is a file taken
    as it is (a ``SKILL.md``, for example). JSON is digested in its RFC 8785 form, bytes as they are.
    """
    kinds = registry("vocabulary")["definitionKinds"]
    if kind not in kinds:
        raise ValueError(f"unknown definition kind {kind!r}; registered: {', '.join(kinds)}")
    digest = digest_bytes(bytes(value)) if isinstance(value, (bytes, bytearray)) else digest_json(value)
    return {"name": name, "kind": kind, "digest": digest}


def finalize(record: dict[str, Any]) -> dict[str, Any]:
    """Return the record when it is valid; raise :class:`ProducerError` otherwise. Call it before any output."""
    problems = check_record(record)
    if problems:
        raise ProducerError(problems)
    return record


def to_text(record: dict[str, Any]) -> str:
    """A validated record as the text of a ``.iap.json`` file: UTF-8, two-space indent, one final newline."""
    return json.dumps(finalize(record), ensure_ascii=False, indent=2) + "\n"
