"""Validator role (IAP-1): is this file a valid evidence record?

"Valid" means written as the specifications require, and nothing more. It says nothing about the
subject of the record.
"""
from __future__ import annotations

from typing import Any

from .problems import Problem
from .schemas import schema_ok, schema_problems

_SEMANTIC_TEXT = {
    "S1": "time.finishedAt is earlier than time.startedAt",
    "S2": "a condition names a basis that is not the checkId of any finding",
    "S3": "a finding names a target that is not among subject.definitions",
    "S4": "relations.supersedes is the record's own identifier",
    "S5": "two findings share check, target, source and reviewer",
    "S6": "a condition is 'met' although a finding in its basis is not 'pass'",
    "S7": "a declaration is about something that is not among subject.definitions",
    "S8": "time.validUntil is not later than time.finishedAt",
    "S9": "two definitions share one name",
}


def semantic(rec: dict[str, Any]) -> list[str]:
    """IAP-1 section 8: the rules a schema cannot express. Returns the ids of the rules the record breaks.

    Call it only on a record that already passed the schema.
    """
    bad = []
    t = rec["time"]
    if t["finishedAt"] < t["startedAt"]:
        bad.append("S1")
    by_id: dict[str, list[dict[str, Any]]] = {}
    for f in rec["findings"]:
        by_id.setdefault(f["checkId"], []).append(f)
    defs = {d["name"] for d in rec["subject"]["definitions"]}
    for c in rec.get("conditions", []):
        basis = c.get("basis", [])
        if any(b not in by_id for b in basis):
            bad.append("S2")
        elif c["state"] == "met" and any(f["outcome"] != "pass" for b in basis for f in by_id[b]):
            bad.append("S6")
    if any("target" in f and f["target"] not in defs for f in rec["findings"]):
        bad.append("S3")
    if rec.get("relations", {}).get("supersedes") == rec["recordId"]:
        bad.append("S4")
    # one result per check, target, source and reviewer: two reviewers who disagree are both recorded
    keys = [(f["checkId"], f.get("target"), f["source"], f.get("verifiedBy")) for f in rec["findings"]]
    if len(keys) != len(set(keys)):
        bad.append("S5")
    if any(d["about"] != "*" and d["about"] not in defs for d in rec.get("declarations", [])):
        bad.append("S7")
    if "validUntil" in t and t["validUntil"] <= t["finishedAt"]:
        bad.append("S8")
    names = [d["name"] for d in rec["subject"]["definitions"]]
    if len(names) != len(set(names)):
        bad.append("S9")
    return sorted(set(bad))


def check_record(doc: Any) -> list[Problem]:
    """Every rule the document breaks as an IAP-1 record: the schema first, then S1 to S9.

    An empty list means the record is valid. Unknown members of ``extensions`` are ignored (IAP-4 4.2).
    """
    problems = schema_problems("evidence-record", doc)
    if problems:
        return problems
    return [Problem(rule, _SEMANTIC_TEXT[rule]) for rule in semantic(doc)]


def is_valid_record(doc: Any) -> bool:
    return isinstance(doc, dict) and schema_ok("evidence-record", doc) and not semantic(doc)
