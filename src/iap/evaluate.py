"""Evaluator role (IAP-5): the status of evidence for one consumer at one moment, and an evaluation.

An evaluation has no overall verdict, by design: the decision stays with the consumer. When the
evidence is not ``current``, every requirement is ``unknown``.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

IAP_VERSION = "0.1-draft"
STATUSES = ("invalid", "unverified", "withdrawn", "superseded", "unbound", "stale", "expired", "current")
_FMT = "%Y-%m-%dT%H:%M:%SZ"


def now_utc() -> str:
    """The current time in the timestamp form the records use."""
    return dt.datetime.now(dt.UTC).strftime(_FMT)


def _days_between(earlier: str, later: str) -> float:
    return (dt.datetime.strptime(later, _FMT) - dt.datetime.strptime(earlier, _FMT)).total_seconds() / 86400


def evidence_status(rec: dict[str, Any], profile: dict[str, Any], *, now: str, current: dict[str, str],
                    valid: bool = True, verified: bool = False, superseded: bool = False) -> tuple[str, str]:
    """IAP-5 section 4: the status of one record for one consumer at one moment, and the reason.

    ``current`` maps the name of each definition the consumer reads now to its digest, computed by the
    consumer. The order of the tests is part of the specification.
    """
    if not valid:
        return "invalid", "The record is not a valid IAP-1 record."
    if profile.get("requireSignature") and not verified:
        return "unverified", "A signature is required and no accepted key signed this record."
    if "withdrawn" in rec.get("relations", {}):
        return "withdrawn", "The checker withdrew the record: " + rec["relations"]["withdrawn"]["reason"]
    if superseded:
        return "superseded", "A newer record replaces this one."
    then = {d["name"]: d["digest"]["value"] for d in rec["subject"]["definitions"]}
    if not then:
        return "unbound", "The record read no definition: " + rec["subject"]["definitionsUnreadReason"]
    changed = sorted(n for n in then if n in current and current[n] != then[n])
    gone, new = sorted(set(then) - set(current)), sorted(set(current) - set(then))
    if changed or gone or new:
        parts = [f"{label}: {', '.join(names)}" for label, names in
                 (("changed", changed), ("no longer offered", gone), ("not in the record", new)) if names]
        return "stale", "The definitions differ from those the record read (" + "; ".join(parts) + ")."
    finished = rec["time"]["finishedAt"]
    if "validUntil" in rec["time"] and rec["time"]["validUntil"] <= now:
        return "expired", "The re-check date the checker gave has passed."
    if "maxAgeDays" in profile and _days_between(finished, now) > profile["maxAgeDays"]:
        return "expired", f"The check is older than the {profile['maxAgeDays']} days this consumer allows."
    return "current", "The record is about the definitions at hand and within its period."


def evaluate(rec: dict[str, Any], profile: dict[str, Any], *, now: str, current: dict[str, str],
             valid: bool = True, verified: bool = False, superseded: bool = False) -> dict[str, Any]:
    """IAP-5 section 5: one evaluation. There is no overall verdict in it, by design."""
    status, why = evidence_status(rec, profile, now=now, current=current, valid=valid, verified=verified,
                                  superseded=superseded)
    out = []
    for req in profile["requirements"]:
        item: dict[str, Any] = {"id": req["id"]}
        if status != "current":
            item.update(state="unknown", reason=f"The evidence is {status}; it says nothing reliable about now.")
        elif rec["checker"]["ruleSet"]["id"] != req["ruleSet"]:
            item.update(state="unknown", reason="The record uses another rule set.")
        else:
            outcomes = [f["outcome"] for f in rec["findings"] if f["checkId"] == req["checkId"]]
            accept = req.get("accept", ["pass"])
            item["outcomes"] = outcomes
            if not outcomes:
                item.update(state="unknown", reason="The record has no finding for this check.")
            elif "fail" in outcomes:
                item.update(state="unsatisfied", reason="A finding for this check is fail.")
            elif all(o in accept for o in outcomes):
                item.update(state="satisfied",
                            reason="Every finding for this check is an outcome this consumer accepts.")
            else:
                item.update(state="unknown", reason="A finding for this check is neither fail nor an accepted outcome.")
        out.append(item)
    return {"iapEvaluation": IAP_VERSION, "recordId": rec.get("recordId") if valid else None, "evaluatedAt": now,
            "status": status, "statusReason": why, "requirements": out,
            "notCovered": list(rec["scope"]["notCovered"]) if valid else []}
