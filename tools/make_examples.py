"""Build the example records: three valid ones and, by one mutation each, the invalid ones.

Usage: python tools/make_examples.py
Everything is fictional. Digests are real: SHA-256 over the RFC 8785 form of the files in examples/definitions/.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from iaplib import digest_bytes, digest_json as digest  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EX = ROOT / "examples"


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


DEFS = {
    "query_inventory": {
        "name": "query_inventory",
        "description": "Return the stock level of one item in one warehouse.",
        "inputSchema": {"type": "object", "required": ["sku"], "properties": {"sku": {"type": "string"},
                                                                              "warehouse": {"type": "string"}}},
        "annotations": {"readOnlyHint": True},
    },
    "adjust_inventory": {
        "name": "adjust_inventory",
        "description": "Change the stock level of one item. Writes to the inventory database.",
        "inputSchema": {"type": "object", "required": ["sku", "delta"],
                        "properties": {"sku": {"type": "string"}, "delta": {"type": "integer"}}},
        "annotations": {"readOnlyHint": False, "destructiveHint": True},
    },
}
SKILL = {"name": "release-notes", "description": "Draft release notes from merged changes.",
         "files": ["SKILL.md", "scripts/collect.py"]}

CHECKER = {"name": "Example Checker Team", "tool": {"name": "example-ia-checker", "version": "0.3.0"},
           "ruleSet": {"id": "example-rules", "version": "2026.11"}}
MCP = ["mcp"]


def _check(cid, title, statement, method, outcomes, applies=MCP, **more):
    return {"id": cid, "title": title, "statement": statement, "appliesTo": applies, "method": method,
            "outcomes": outcomes, "since": "2026.09", **more}


def catalogue() -> dict:
    """The check catalogue (IAP-6) of the fictional rule set the example records use."""
    full_set, screen = ["pass", "fail", "unknown", "skip"], ["pass", "review", "unknown", "skip"]
    return {
        "iapCatalogue": "0.1-draft",
        "ruleSet": dict(CHECKER["ruleSet"]),
        "publisher": {"name": "Example Checker Team", "url": "https://checker.example.org"},
        "updatedAt": "2026-11-01T00:00:00Z",
        "language": "en",
        "checks": [
            _check("TRANSPORT-HTTPS", "The endpoint uses HTTPS", "Requests to the endpoint travel over TLS.",
                   "deterministic", full_set, MCP + ["a2a", "web_api"]),
            _check("TOOL-NAMES-UNIQUE", "Tool names are unique", "No two tools in the list share a name.",
                   "deterministic", full_set, specRef=SPEC),
            _check("TOOL-SCHEMA-VALID", "Tool input schemas are valid",
                   "The input schema of the tool is a JSON Schema object.", "deterministic", full_set, specRef=SPEC),
            _check("AUTH-OAUTH-METADATA", "OAuth metadata is published",
                   "The authorization server metadata document can be fetched and parsed.", "deterministic", full_set),
            _check("AUTH-TOKEN-HANDLING", "Tokens are not echoed", "A token sent to the server does not come back in a response.",
                   "deterministic", full_set, invokes=False),
            _check("PROMPTS-LIST", "The prompt list can be read", "A server that declares prompts returns a prompt list.",
                   "deterministic", full_set),
            _check("DESC-SUSPICIOUS-INSTRUCTION", "No instruction-like wording in descriptions",
                   "The description holds no wording from the public word list of instruction overrides.",
                   "heuristic", screen),
            _check("DEFS-UNCHANGED-SINCE-BASELINE", "Definitions unchanged since an earlier record",
                   "Every definition has the digest an earlier record gives.", "heuristic", screen),
            _check("DESC-CONTRADICTS-ANNOTATIONS", "Description and annotations agree",
                   "A language model reading the description finds nothing that contradicts the declared annotations.",
                   "model", screen, since="2026.11"),
            _check("DOC-MATCHES-TOOLS", "Public documentation matches the server",
                   "A person compared the public documentation with the tool list and found them the same.",
                   "manual", ["pass", "fail", "unknown"]),
            _check("SKILL-FRONTMATTER", "SKILL.md has readable front matter",
                   "SKILL.md starts with front matter that names and describes the skill.", "deterministic", full_set,
                   ["skill"], specRef={"title": "Agent Skills format"}),
        ],
        "wordLists": [{"id": "instruction-overrides", "title": "Wording that tells a model to ignore its instructions",
                       "url": "https://checker.example.org/rules/instruction-overrides-2026.11.txt",
                       "sha256": "9f2b" + "0" * 60}],
    }
SPEC = {"title": "Model Context Protocol specification 2026-07-28", "section": "server/tools", "requirement": "must"}


def minimal() -> dict:
    return {
        "iapVersion": "0.1-draft",
        "recordId": "urn:uuid:5b0c2a1e-6d7f-4c3a-9e2b-1f0a8d4c7b61",
        "subject": {
            "ref": {"scheme": "url", "value": "https://inventory.example.com/mcp"},
            "form": "mcp",
            "name": "Example Inventory Service",
            "version": {"value": "2.3.1"},
            "definitions": [{"kind": "mcp-tool", "name": n, "digest": digest(d)} for n, d in DEFS.items()],
        },
        "checker": CHECKER,
        "scope": {
            "covered": ["Handshake and tool list", "Tool names and input schemas"],
            "notCovered": ["No tool was called", "Resources and prompts", "Behaviour of adjust_inventory"],
            "invokedCapabilities": False,
        },
        "time": {"startedAt": "2026-11-20T08:00:00Z", "finishedAt": "2026-11-20T08:00:21Z"},
        "findings": [
            {"checkId": "TOOL-NAMES-UNIQUE", "title": "Tool names are unique", "source": "machine-checked",
             "method": "deterministic", "outcome": "pass", "specRef": SPEC},
            {"checkId": "TOOL-SCHEMA-VALID", "target": "query_inventory", "source": "machine-checked",
             "method": "deterministic", "outcome": "pass", "specRef": SPEC},
        ],
    }


def full() -> dict:
    r = minimal()
    r["recordId"] = "urn:uuid:9a4e7c20-3b1d-4f58-8a6c-2e5d0b9f1c34"
    r = {"iapVersion": r.pop("iapVersion"), "recordId": r.pop("recordId"), "language": "en", **r}
    r["subject"]["publisher"] = {"name": "Example Logistics Ltd.", "official": "unknown"}
    cat = EX / "catalogue" / "example-rules-2026.11.json"
    r["checker"] = {**CHECKER, "contact": "https://checker.example.org/contact", "relationship": "independent",
                    "ruleSet": {**CHECKER["ruleSet"], "url": "https://checker.example.org/rules/example-rules-2026.11.json",
                                "digest": digest_bytes(cat.read_bytes())}}
    r["scope"]["conditionsOfCheck"] = ["Unauthenticated", "Runner in region eu-west"]
    r["time"]["validUntil"] = "2027-02-18T08:00:21Z"
    r["findings"] += [
        {"checkId": "DESC-SUSPICIOUS-INSTRUCTION", "target": "adjust_inventory", "source": "machine-checked",
         "method": "heuristic", "outcome": "review",
         "evidence": [{"summary": "Description states a database write while another server lists it as read-only."}]},
        {"checkId": "AUTH-OAUTH-METADATA", "source": "machine-checked", "method": "deterministic",
         "outcome": "unknown", "reason": "The metadata endpoint answered 503 on three attempts."},
        {"checkId": "PROMPTS-LIST", "source": "machine-checked", "method": "deterministic", "outcome": "skip",
         "reason": "The server does not declare the prompts capability."},
        {"checkId": "DEFS-UNCHANGED-SINCE-BASELINE", "source": "machine-checked", "method": "heuristic",
         "outcome": "skip", "reason": "No earlier record was given to compare with."},
        {"checkId": "DOC-MATCHES-TOOLS", "source": "human-verified", "method": "manual", "outcome": "fail",
         "verifiedBy": "Reviewer R-014",
         "evidence": [{"summary": "The public documentation lists three tools; the server offers two.",
                       "url": "https://inventory.example.com/docs/tools"}]},
        # a second reviewer saw it differently: both results stay in the record
        {"checkId": "DOC-MATCHES-TOOLS", "source": "human-verified", "method": "manual", "outcome": "pass",
         "verifiedBy": "Reviewer R-021", "reason": "The third tool is documented as planned, not as available."},
        {"checkId": "DESC-CONTRADICTS-ANNOTATIONS", "target": "adjust_inventory", "source": "machine-checked",
         "method": "model", "outcome": "review",
         "evidence": [{"summary": "A language model read the description as allowing deletion; the annotations do not say so."}]},
        {"checkId": "AUTH-TOKEN-HANDLING", "source": "machine-checked", "method": "deterministic", "outcome": "fail",
         "evidence": [{"summary": "A weakness in how tokens are handled was observed and reported to the publisher."}],
         "disclosure": {"detail": "withheld", "until": "2027-02-18T00:00:00Z",
                        "reason": "Reported to the publisher on 2026-11-20; details follow once it is fixed or the date passes."}},
    ]
    r["conditions"] = [
        {"id": "tool-names-stable", "statement": "Tool names are unique and schemas are valid", "state": "met",
         "basis": ["TOOL-NAMES-UNIQUE", "TOOL-SCHEMA-VALID"]},
        {"id": "docs-current", "statement": "The public documentation matches the server", "state": "unmet",
         "basis": ["DOC-MATCHES-TOOLS"]},
        {"id": "oauth", "statement": "Supports OAuth", "state": "unknown",
         "reason": "The only check that looks at it ended unknown."},
    ]
    r["declarations"] = [
        {"about": "query_inventory", "source": "self-declared", "declaredBy": "Example Logistics Ltd.",
         "actions": ["read"], "requiresConfirmation": False},
        {"about": "adjust_inventory", "source": "self-declared", "declaredBy": "Example Logistics Ltd.",
         "actions": ["write"], "sideEffects": ["Changes stock levels"], "dataCategories": ["Inventory"],
         "requiredPermissions": ["inventory:write"], "requiresConfirmation": True,
         "returnsExternalContent": False, "sendsDataExternally": False},
    ]
    r["attestations"] = [
        {"title": "Information security management certificate", "issuer": "Example Certification Body",
         "scope": "Hosting operations of Example Logistics Ltd.", "standard": "ISO/IEC 27001:2022",
         "validFrom": "2026-03-01T00:00:00Z", "validUntil": "2029-02-28T00:00:00Z",
         "url": "https://inventory.example.com/trust/certificate"},
    ]
    r["relations"] = {"supersedes": "urn:uuid:5b0c2a1e-6d7f-4c3a-9e2b-1f0a8d4c7b61"}
    r["extensions"] = {"com.example.runner": {"attempts": 3}}
    return r


def skill() -> dict:
    return {
        "iapVersion": "0.1-draft",
        "recordId": "urn:uuid:0d3f6b7a-8c21-4e9d-b5a4-7c6e1f2a3b90",
        "subject": {
            "ref": {"scheme": "repo-path", "value": "https://git.example.org/tools/skills#release-notes"},
            "form": "skill",
            "version": {"unknownReason": "The skill carries no version; the commit is not part of the definition."},
            "definitions": [{"kind": "skill-definition", "name": "release-notes", "digest": digest(SKILL)}],
        },
        "checker": CHECKER,
        "scope": {"covered": ["Front matter of SKILL.md", "List of bundled files"],
                  "notCovered": ["Scripts were not run", "Instructions were not followed by a model"],
                  "invokedCapabilities": False},
        "time": {"startedAt": "2026-11-21T10:15:00Z", "finishedAt": "2026-11-21T10:15:02Z"},
        "findings": [{"checkId": "SKILL-FRONTMATTER", "target": "release-notes", "source": "machine-checked",
                      "method": "deterministic", "outcome": "pass",
                      "specRef": {"title": "Agent Skills format"}}],
    }


def unreachable() -> dict:
    """A check that could read no definition at all (IAP-1 section 5.4)."""
    return {
        "iapVersion": "0.1-draft",
        "recordId": "urn:uuid:3c8a1d5e-7f42-4b06-9d13-6a0e2c4f8b75",
        "subject": {
            "ref": {"scheme": "url", "value": "https://orders.example.net/mcp"},
            "form": "mcp",
            "version": {"unknownReason": "The handshake was refused, so the server reported no version."},
            "definitions": [],
            "definitionsUnreadReason": "The endpoint answered 401 to the handshake; no tool list was read.",
        },
        "checker": CHECKER,
        "scope": {"covered": ["Transport and the first handshake request"],
                  "notCovered": ["Everything behind authentication", "No tool was called"],
                  "invokedCapabilities": False, "conditionsOfCheck": ["Unauthenticated"]},
        "time": {"startedAt": "2026-11-21T11:00:00Z", "finishedAt": "2026-11-21T11:00:03Z"},
        "findings": [
            {"checkId": "TRANSPORT-HTTPS", "source": "machine-checked", "method": "deterministic", "outcome": "pass"},
            {"checkId": "TOOL-NAMES-UNIQUE", "source": "machine-checked", "method": "deterministic",
             "outcome": "unknown", "reason": "Authentication required."},
        ],
    }


def withdrawn() -> dict:
    """A record its checker took back (IAP-2 section 8): the same record, with the withdrawal added."""
    r = full()
    r["relations"]["withdrawn"] = {"at": "2026-11-25T09:00:00Z",
                                   "reason": "The check ran against a staging endpoint by mistake."}
    return r


def mutations():
    """(file name, why it is invalid, which rule catches it, mutated record)"""
    def m(name, why, rule, fn, base=full):
        r = copy.deepcopy(base())
        fn(r)
        return name, why, rule, r

    def find(r, cid):
        return next(f for f in r["findings"] if f["checkId"] == cid)

    def cond(r, cid):
        return next(c for c in r["conditions"] if c["id"] == cid)

    yield m("score-field.json", "A record must not carry a score", "schema", lambda r: r.update(score=87))
    yield m("trust-level-extension.json", "A level smuggled in as an extension", "schema",
            lambda r: r["extensions"].update({"com.example.trustlevel": "high"}))
    yield m("no-definitions-no-reason.json", "An empty definitions list must say why nothing was read", "schema",
            lambda r: r["subject"].pop("definitionsUnreadReason"), base=unreachable)
    yield m("unread-reason-with-definitions.json", "definitionsUnreadReason only goes with an empty list", "schema",
            lambda r: r["subject"].update(definitionsUnreadReason="Not needed here."))
    yield m("requirement-as-grade.json", "requirement describes the cited text; it is not a severity", "schema",
            lambda r: find(r, "TOOL-NAMES-UNIQUE")["specRef"].update(requirement="critical"))
    yield m("relationship-as-praise.json", "relationship states a fact from a fixed list", "schema",
            lambda r: r["checker"].update(relationship="trusted-partner"))
    yield m("model-fail.json", "A language model flags candidates; it never yields fail", "schema",
            lambda r: find(r, "DESC-CONTRADICTS-ANNOTATIONS").update(outcome="fail"))
    yield m("disclosure-without-reason.json", "Withholding details must say why", "schema",
            lambda r: find(r, "AUTH-TOKEN-HANDLING")["disclosure"].pop("reason"))
    yield m("attestation-with-rating.json", "A certificate of someone else is referred to, never rated", "schema",
            lambda r: r["attestations"][0].update(rating="A"))
    yield m("language-not-a-tag.json", "language is a BCP 47 tag", "schema", lambda r: r.update(language="Chinese"))
    yield m("same-reviewer-twice.json", "One reviewer gives one result per check", "S5",
            lambda r: r["findings"].append(dict(next(f for f in r["findings"] if f.get("verifiedBy") == "Reviewer R-021"),
                                                outcome="fail", evidence=[{"summary": "Changed my mind."}])))
    yield m("heuristic-fail.json", "A heuristic screen never yields fail", "schema",
            lambda r: find(r, "DESC-SUSPICIOUS-INSTRUCTION").update(outcome="fail"))
    yield m("unknown-without-reason.json", "unknown must say why", "schema",
            lambda r: find(r, "AUTH-OAUTH-METADATA").pop("reason"))
    yield m("fail-without-evidence.json", "fail must carry evidence", "schema",
            lambda r: find(r, "DOC-MATCHES-TOOLS").pop("evidence"))
    yield m("met-without-basis.json", "met must point at findings", "schema",
            lambda r: cond(r, "tool-names-stable").pop("basis"))
    yield m("not-covered-empty.json", "notCovered is never empty", "schema",
            lambda r: r["scope"].update(notCovered=[]))
    yield m("self-declared-finding.json", "A finding cannot be self-declared", "schema",
            lambda r: find(r, "TOOL-NAMES-UNIQUE").update(source="self-declared"))
    yield m("declaration-as-observation.json", "A declaration is always self-declared", "schema",
            lambda r: r["declarations"][0].update(source="machine-checked"))
    yield m("bad-digest.json", "A digest is 64 lowercase hex characters", "schema",
            lambda r: r["subject"]["definitions"][0]["digest"].update(value="abc123"))
    yield m("unknown-form.json", "The form must be a registered code", "schema",
            lambda r: r["subject"].update(form="plugin"))
    yield m("version-guessed-empty.json", "A missing version is stated, not left empty", "schema",
            lambda r: r["subject"].update(version={"value": ""}))
    yield m("human-verified-anonymous.json", "A human-verified finding names who verified it", "schema",
            lambda r: find(r, "DOC-MATCHES-TOOLS").pop("verifiedBy"))
    yield m("finished-before-started.json", "The check cannot end before it starts", "S1",
            lambda r: r["time"].update(finishedAt="2026-11-20T07:59:00Z"))
    yield m("basis-points-nowhere.json", "basis must name findings of this record", "S2",
            lambda r: cond(r, "docs-current").update(basis=["NO-SUCH-CHECK"]))
    yield m("target-not-in-subject.json", "target must name a definition of the subject", "S3",
            lambda r: find(r, "TOOL-SCHEMA-VALID").update(target="delete_everything"))
    yield m("supersedes-itself.json", "A record cannot supersede itself", "S4",
            lambda r: r["relations"].update(supersedes=r["recordId"]))
    yield m("duplicate-finding.json", "One result per check and target", "S5",
            lambda r: r["findings"].append(copy.deepcopy(r["findings"][0])))
    yield m("met-on-unknown.json", "met cannot rest on a finding that is not pass", "S6",
            lambda r: cond(r, "tool-names-stable").update(basis=["AUTH-OAUTH-METADATA"]))
    yield m("declaration-about-nothing.json", "A declaration is about a definition of the subject or \"*\"", "S7",
            lambda r: r["declarations"][0].update(about="ghost_tool"))
    yield m("valid-until-in-past.json", "validUntil lies after finishedAt", "S8",
            lambda r: r["time"].update(validUntil="2026-11-01T00:00:00Z"))
    yield m("duplicate-definition-name.json", "Definition names are unique within a record", "S9",
            lambda r: r["subject"]["definitions"].append(copy.deepcopy(r["subject"]["definitions"][0])))


if __name__ == "__main__":
    for name, d in {**DEFS, "release-notes": SKILL}.items():
        dump(EX / "definitions" / f"{name}.json", d)
    dump(EX / "catalogue" / "example-rules-2026.11.json", catalogue())
    dump(EX / "valid" / "mcp-minimal.json", minimal())
    dump(EX / "valid" / "mcp-full.json", full())
    dump(EX / "valid" / "skill.json", skill())
    dump(EX / "valid" / "mcp-unreachable.json", unreachable())
    dump(EX / "valid" / "mcp-withdrawn.json", withdrawn())
    manifest = []
    for name, why, rule, rec in mutations():
        dump(EX / "invalid" / name, rec)
        manifest.append({"file": name, "why": why, "caughtBy": rule})
    dump(EX / "invalid" / "manifest.json", manifest)
    print(f"5 valid, {len(manifest)} invalid")
