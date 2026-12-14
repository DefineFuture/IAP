"""Catalogue reader role (IAP-6): check catalogues, and records against the catalogue of their rule set."""
from __future__ import annotations

from typing import Any

from .problems import Problem
from .schemas import schema_problems

_CATALOGUE_TEXT = {
    "C1": "two checks share one id",
    "C2": "deprecated.replacedBy names the check itself or a check that is not in the catalogue",
    "C3": "sameAs names the check itself",
}
_USE_TEXT = {
    "K1": "the record uses another rule set or another version than this catalogue describes",
    "K2": "a finding names a check that is not in the catalogue",
    "K3": "a machine-checked finding gives another method than the catalogue",
    "K4": "a machine-checked finding gives an outcome the catalogue says the check cannot give",
    "K5": "a finding other than 'skip' is for a check that does not apply to the subject's form",
}


def catalogue_rules(cat: dict[str, Any]) -> list[str]:
    """IAP-6 section 6: rules a schema cannot express. Returns the ids of the rules the catalogue breaks."""
    bad = []
    ids = [c["id"] for c in cat["checks"]]
    if len(ids) != len(set(ids)):
        bad.append("C1")
    for c in cat["checks"]:
        target = c.get("deprecated", {}).get("replacedBy")
        if target is not None and (target == c["id"] or target not in ids):
            bad.append("C2")
        if any(s["ruleSet"] == cat["ruleSet"]["id"] and s["checkId"] == c["id"] for s in c.get("sameAs", [])):
            bad.append("C3")
    return sorted(set(bad))


def record_against_catalogue(rec: dict[str, Any], cat: dict[str, Any]) -> list[str]:
    """IAP-6 section 7: does a record use its rule set as the catalogue describes it?"""
    bad = []
    rs = rec["checker"]["ruleSet"]
    if (rs["id"], rs["version"]) != (cat["ruleSet"]["id"], cat["ruleSet"]["version"]):
        return ["K1"]
    checks = {c["id"]: c for c in cat["checks"]}
    for f in rec["findings"]:
        check = checks.get(f["checkId"])
        if check is None:
            bad.append("K2")
            continue
        if f["source"] == "machine-checked" and f["method"] != check["method"]:
            bad.append("K3")
        if f["outcome"] not in check["outcomes"] and f["source"] == "machine-checked":
            bad.append("K4")
        if rec["subject"]["form"] not in check["appliesTo"] and f["outcome"] != "skip":
            bad.append("K5")
    return sorted(set(bad))


def check_catalogue(doc: Any) -> list[Problem]:
    """Every rule the document breaks as an IAP-6 check catalogue. Empty means valid."""
    problems = schema_problems("catalogue", doc)
    if problems:
        return problems
    return [Problem(rule, _CATALOGUE_TEXT[rule]) for rule in catalogue_rules(doc)]


def check_record_against_catalogue(record: dict[str, Any], catalogue: dict[str, Any]) -> list[Problem]:
    """K1 to K5 for a valid record and a valid catalogue. Empty means the record follows the catalogue."""
    return [Problem(rule, _USE_TEXT[rule]) for rule in record_against_catalogue(record, catalogue)]
