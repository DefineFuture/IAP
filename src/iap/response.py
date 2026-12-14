"""Responses (IAP-7): what a checked party says about a record.

A response is a statement of its sender. It never changes the record it answers, and reading one
gives no verdict about who is right.
"""
from __future__ import annotations

from typing import Any

from .problems import Problem
from .schemas import schema_problems


def check_response(doc: Any) -> list[Problem]:
    """Every rule the document breaks as an IAP-7 response. Empty means valid."""
    return schema_problems("response", doc)


def answers(response: dict[str, Any], record: dict[str, Any]) -> bool:
    """True when the response says it responds to this record."""
    return response.get("respondsTo") == record.get("recordId")
