"""Build the conformance vectors of IAP-4: canonicalization, signed envelopes, indexes, and the suite manifest.

Usage: python tools/make_examples.py; python tools/make_vectors.py
Everything is fictional. The signing keys are derived from public strings: they are test keys and protect nothing.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaplib as L  # noqa: E402
from make_examples import catalogue, dump, full, minimal, unreachable, withdrawn  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONF = ROOT / "conformance"


def seed(name: str) -> bytes:
    return hashlib.sha256(f"IAP-4 test key {name} - public, never use".encode()).digest()


SEEDS = {n: seed(n) for n in "ABCDE"}
PUB = {n: L.ed25519_public(s) for n, s in SEEDS.items()}
KEYS = {
    "A": L.key_object(PUB["A"], "2026-11-01T00:00:00Z"),
    "B": L.key_object(PUB["B"], "2026-11-01T00:00:00Z", notAfter="2027-11-01T00:00:00Z"),
    # C is deliberately not among the accepted keys.
    "D": L.key_object(PUB["D"], "2026-12-01T00:00:00Z"),
    "E": L.key_object(PUB["E"], "2026-11-01T00:00:00Z",
                      revoked={"at": "2026-11-21T00:00:00Z", "reason": "Test vector: the key is revoked."}),
}

# --------------------------------------------------------------------------- canonicalization
JCS_ACCEPT = [
    ("rfc8785-example", "The example of RFC 8785 section 3.2.3",
     '{"numbers":[333333333.33333329,1E30,4.50,2e-3,0.000000000000000000000000001],'
     '"string":"\\u20ac$\\u000F\\u000aA\'\\u0042\\u0022\\u005c\\\\\\"\\/","literals":[null,true,false]}'),
    ("rfc8785-key-order", "Member names sort by UTF-16 code units (RFC 8785 section 3.2.3)",
     '{"\\u20ac":"Euro Sign","\\r":"Carriage Return","\\ufb33":"Hebrew Letter Dalet With Dagesh",'
     '"1":"One","\\ud83d\\ude00":"Emoji: Grinning Face","\\u0080":"Control","\\u00f6":"Latin Small Letter O With Diaeresis"}'),
    ("numbers", "Number forms follow ECMAScript: exponents, integers written as floats, negative zero",
     "[1e21,1E-7,1.2345678901234568e20,1152921504606846976,0.000001,5e-324,1.7976931348623157e308,-0,100.0,1.5,9007199254740992,"
     "0.1,1e-6,1.0E+2,-1.50,333333333.33333329,4.50e0,0.000001234,1234567.0e3]"),
    ("whitespace", "Insignificant whitespace disappears", '{ "b" : [ 1 , 2 ] ,\n\t"a" : { } , "c":[ ] }'),
    ("escapes", "Only the escapes RFC 8785 lists; DEL, U+2028 and non-BMP characters stay literal",
     '{"s":"\\u0000\\u001f\\b\\f\\n\\r\\t\\"\\\\\\/\\u007f\\u2028\\ud83d\\ude00\\u00e9"}'),
    ("nested-order", "Sorting applies at every depth; array order is kept",
     '{"z":[{"b":1,"a":2},{"d":[3,2,1],"c":null}],"a":{"z":true,"y":false}}'),
    ("tool-definition", "A tool definition with non-ASCII text, as an MCP server might return it",
     '{"name":"query_stock","description":"查询某个仓库里一件商品的库存 — niveau de stock",'
     '"inputSchema":{"type":"object","required":["sku"],"properties":{"sku":{"type":"string","maxLength":64},'
     '"minimum":{"type":"number","default":0.0}}},"annotations":{"readOnlyHint":true}}'),
]
JCS_REJECT = [
    ("integer-not-exact", "2^53 + 1 is not exactly a double; rounding it would hide a change",
     '{"limit":9007199254740993}'),
    ("integer-overflow", "An integer too large for any double", '{"limit":1' + "0" * 400 + "}"),
    ("lone-surrogate", "A lone surrogate is not a Unicode scalar value", '{"s":"\\ud800"}'),
]


def jcs_vectors() -> dict:
    accept = []
    for vid, note, text in JCS_ACCEPT:
        canon = L.jcs(json.loads(text))
        accept.append({"id": vid, "note": note, "input": text, "canonical": canon.decode("utf-8"),
                       "sha256": L.sha256_hex(canon)})
    reject = []
    for vid, note, text in JCS_REJECT:
        try:
            L.jcs(json.loads(text))
        except L.CanonError:
            reject.append({"id": vid, "note": note, "input": text})
        else:
            raise SystemExit(f"{vid} was expected to be rejected")
    return {"note": "input is JSON text; canonical is the RFC 8785 form as a string; sha256 is over its UTF-8 bytes. "
                    "An implementation must refuse every reject vector instead of producing a digest.",
            "accept": accept, "reject": reject}


# --------------------------------------------------------------------------- envelopes
def sign(payload: bytes, names: str, payload_type: str = L.PAYLOAD_TYPE, as_keyid: dict[str, str] | None = None) -> dict:
    msg = L.pae(payload_type, payload)
    sigs = []
    for n in names:
        kid = L.keyid(PUB[(as_keyid or {}).get(n, n)])
        sigs.append({"keyid": kid, "sig": base64.b64encode(L.ed25519_sign(SEEDS[n], msg)).decode()})
    return {"payloadType": payload_type, "payload": base64.b64encode(payload).decode(), "signatures": sigs}


def envelopes():
    """(file, expect, rule or None, why, envelope)"""
    rec = full()
    stmt = L.statement(rec)
    payload = L.jcs(stmt)

    yield "valid-single.iap.dsse.json", "valid", None, "One signature by an accepted key", sign(payload, "A")
    yield ("valid-two-signatures.iap.dsse.json", "valid", None, "Two accepted keys sign the same statement",
           sign(payload, "AB"))
    yield ("valid-one-unknown-signer.iap.dsse.json", "valid", None,
           "One accepted key and one the verifier does not know: the unknown one does not spoil the other",
           sign(payload, "AC"))
    yield ("valid-no-definitions.iap.dsse.json", "valid", None,
           "A record that read no definition; the statement names the reference instead",
           sign(L.jcs(L.statement(unreachable())), "A"))
    yield ("valid-one-revoked-signer.iap.dsse.json", "valid", None,
           "A revoked key and a key in use both sign: the key in use is enough", sign(payload, "EA"))

    yield ("invalid-payload-type.json", "invalid", "V1", "payloadType is not the in-toto type",
           sign(payload, "A", payload_type="application/json"))
    bad = sign(payload, "A")
    bad["payload"] = bad["payload"][:-2] + "*="
    yield "invalid-payload-not-base64.json", "invalid", "V1", "payload is not Base64", bad
    bad = sign(payload, "A")
    bad["signatures"] = []
    yield "invalid-no-signature.json", "invalid", "V1", "signatures is empty", bad

    tampered = copy.deepcopy(rec)
    failing = next(f for f in tampered["findings"] if f.get("verifiedBy") == "Reviewer R-014")
    failing["outcome"] = "pass"
    del failing["evidence"]
    bad = sign(payload, "A")
    bad["payload"] = base64.b64encode(L.jcs(L.statement(tampered))).decode()
    yield ("invalid-payload-changed.json", "invalid", "V2",
           "A fail was turned into a pass after signing", bad)
    yield "invalid-unknown-signer.json", "invalid", "V2", "The only signature is by a key the verifier does not accept", \
        sign(payload, "C")
    yield ("invalid-keyid-of-another-key.json", "invalid", "V2",
           "The signature is by an unknown key but carries the keyid of an accepted one",
           sign(payload, "C", as_keyid={"C": "A"}))

    wrong = dict(stmt, predicateType="https://slsa.dev/provenance/v1")
    yield "invalid-predicate-type.json", "invalid", "V3", "A validly signed statement of another predicate type", \
        sign(L.jcs(wrong), "A")
    yield "invalid-payload-not-json.json", "invalid", "V3", "A validly signed payload that is not JSON", \
        sign(b"not json", "A")

    scored = copy.deepcopy(rec)
    scored["score"] = 87
    yield ("invalid-record-with-score.json", "invalid", "V4",
           "A validly signed statement whose record breaks IAP-1: a signature does not make a record valid",
           sign(L.jcs(L.statement(scored)), "A"))

    other = copy.deepcopy(stmt)
    other["subject"][0]["digest"]["sha256"] = "0" * 64
    yield "invalid-subject-digest.json", "invalid", "V5", "The statement names a digest the record does not have", \
        sign(L.jcs(other), "A")
    extra = copy.deepcopy(stmt)
    extra["subject"].append({"name": "delete_everything", "digest": {"sha256": "1" * 64},
                             "annotations": {"kind": "mcp-tool", "canonicalization": "RFC8785"}})
    yield "invalid-subject-extra.json", "invalid", "V5", "The statement names a definition the record does not have", \
        sign(L.jcs(extra), "A")

    yield ("invalid-key-not-yet-in-use.json", "invalid", "V6",
           "The key's notBefore lies after the record's finishedAt", sign(payload, "D"))
    yield "invalid-key-revoked.json", "invalid", "V6", "The only signature is by a revoked key", sign(payload, "E")
    late = copy.deepcopy(rec)
    late["time"] = {"startedAt": "2027-11-02T08:00:00Z", "finishedAt": "2027-11-02T08:00:21Z"}
    yield ("invalid-key-expired.json", "invalid", "V6", "The record was finished after the key's notAfter",
           sign(L.jcs(L.statement(late)), "B"))


# --------------------------------------------------------------------------- indexes
def file_entry(path: Path, base: Path) -> dict:
    rel = Path(*([".."] * len(base.relative_to(ROOT).parts)), *path.relative_to(ROOT).parts).as_posix()
    return {"url": rel, "sha256": L.sha256_hex(path.read_bytes())}


def indexes():
    """(file, expect, rule or None, why, index)"""
    base = CONF / "index"
    rec_full, rec_min = full(), minimal()
    env_file = CONF / "dsse" / "valid-single.iap.dsse.json"
    min_file = ROOT / "examples" / "valid" / "mcp-minimal.json"

    def entry(rec: dict, status: str, **files) -> dict:
        e = {"recordId": rec["recordId"], "subject": {"ref": rec["subject"]["ref"], "form": rec["subject"]["form"]},
             "finishedAt": rec["time"]["finishedAt"], "status": status}
        if "validUntil" in rec["time"]:
            e["validUntil"] = rec["time"]["validUntil"]
        return {**e, **files}

    cat_file = ROOT / "examples" / "catalogue" / "example-rules-2026.11.json"
    resp_file = CONF / "response" / "valid-dispute.json"
    resp = json.loads(resp_file.read_text(encoding="utf-8"))

    def checker() -> dict:
        return {
            "iapIndex": "0.1-draft",
            "publisher": {"name": "Example Checker Team", "url": "https://checker.example.org"},
            "contact": "https://checker.example.org/contact",
            "updatedAt": "2026-11-21T09:00:00Z",
            "keys": [KEYS["A"], KEYS["B"]],
            "catalogues": [{"ruleSet": {"id": "example-rules", "version": "2026.11"},
                            **file_entry(cat_file, base)}],
            "records": [
                dict(entry(rec_full, "current", envelope=file_entry(env_file, base)),
                     responses=[{"responseId": resp["responseId"], "from": resp["from"]["role"], "kind": resp["kind"],
                                 **file_entry(resp_file, base)}]),
                dict(entry(rec_min, "superseded", record=file_entry(min_file, base)),
                     supersededBy=rec_full["recordId"]),
            ],
        }

    pointer = {
        "iapIndex": "0.1-draft",
        "publisher": {"name": "Example Logistics Ltd."},
        "updatedAt": "2026-11-21T12:00:00Z",
        "pointers": [{"url": "https://checker.example.org/.well-known/iap.json", "publisher": "Example Checker Team",
                      "about": [rec_full["subject"]["ref"]]}],
    }

    def m(name, rule, why, fn, src=checker):
        idx = copy.deepcopy(src())
        fn(idx)
        return name, "invalid", rule, why, idx

    yield "valid-checker.json", "valid", None, "A checker's index: keys, one current and one superseded record", checker()
    yield "valid-pointer.json", "valid", None, "A publisher's pointer to a checker's index", pointer

    yield m("invalid-empty.json", "schema", "Neither records nor pointers", lambda i: i.pop("records"))
    yield m("invalid-summary.json", "schema", "An index carries no summary of any subject",
            lambda i: i.update(summary={"pass": 12, "fail": 1}))
    yield m("invalid-ranked-entry.json", "schema", "An entry carries no evaluation",
            lambda i: i["records"][0].update(rating="A"))
    yield m("invalid-no-file.json", "schema", "An entry must say where the record or envelope is",
            lambda i: i["records"][0].pop("envelope"))
    yield m("invalid-superseded-by-nothing.json", "schema", "superseded must name the record that replaces it",
            lambda i: i["records"][1].pop("supersededBy"))
    yield m("invalid-status.json", "schema", "status is current, superseded or withdrawn",
            lambda i: i["records"][0].update(status="trusted"))
    yield m("invalid-pointer-http.json", "schema", "A pointer must be an https URL",
            lambda i: i["pointers"][0].update(url="http://checker.example.org/.well-known/iap.json"), src=lambda: pointer)
    yield m("invalid-file-scheme.json", "schema", "A file location is https or relative, never another scheme",
            lambda i: i["records"][0]["envelope"].update(url="file:///etc/passwd"))
    yield m("invalid-sha256-mismatch.json", "X1", "The file does not have the digest the entry states",
            lambda i: i["records"][0]["envelope"].update(sha256="0" * 64))
    yield m("invalid-copied-time.json", "X2", "finishedAt in the entry differs from the record",
            lambda i: i["records"][0].update(finishedAt="2026-11-22T08:00:21Z"))
    yield m("invalid-copied-subject.json", "X2", "The entry names another subject than the record",
            lambda i: i["records"][1]["subject"]["ref"].update(value="https://other.example.com/mcp"))
    yield m("invalid-response-digest.json", "X1", "A listed response does not have the digest the entry states",
            lambda i: i["records"][0]["responses"][0].update(sha256="0" * 64))
    yield m("invalid-response-edited.json", "X3", "The entry says the response is an acknowledgement; the response is a dispute",
            lambda i: i["records"][0]["responses"][0].update(kind="acknowledge"))
    yield m("invalid-catalogue-digest.json", "X1", "The catalogue does not have the digest the index states",
            lambda i: i["catalogues"][0].update(sha256="0" * 64))


# --------------------------------------------------------------------------- catalogues (IAP-6)
def catalogues():
    """(file, expect, rule or None, why, catalogue, record to compare with or None)"""
    def m(name, rule, why, fn, record=None):
        cat = copy.deepcopy(catalogue())
        fn(cat)
        return name, "invalid", rule, why, cat, record

    def check(cat, cid):
        return next(c for c in cat["checks"] if c["id"] == cid)

    full_record = "examples/valid/mcp-full.json"
    yield m("invalid-duplicate-id.json", "C1", "Two checks share one id",
            lambda c: c["checks"].append(copy.deepcopy(c["checks"][0])))
    yield m("invalid-replaced-by-nothing.json", "C2", "A deprecated check names a replacement that is not in the catalogue",
            lambda c: check(c, "PROMPTS-LIST").update(deprecated={"in": "2026.11", "reason": "Merged.", "replacedBy": "NO-SUCH"}))
    yield m("invalid-same-as-itself.json", "C3", "A check is declared the same as itself",
            lambda c: check(c, "TOOL-NAMES-UNIQUE").update(sameAs=[{"ruleSet": "example-rules", "checkId": "TOOL-NAMES-UNIQUE"}]))
    yield m("invalid-heuristic-may-fail.json", "schema", "A heuristic check lists fail among its outcomes",
            lambda c: check(c, "DESC-SUSPICIOUS-INSTRUCTION").update(outcomes=["pass", "fail", "review"]))
    yield m("invalid-model-may-fail.json", "schema", "A language-model check lists fail among its outcomes",
            lambda c: check(c, "DESC-CONTRADICTS-ANNOTATIONS").update(outcomes=["pass", "fail"]))
    yield m("invalid-severity.json", "schema", "A catalogue describes checks; it does not grade them",
            lambda c: check(c, "TOOL-NAMES-UNIQUE").update(severity="high"))
    yield m("invalid-unknown-form.json", "schema", "appliesTo uses registered form codes",
            lambda c: check(c, "TOOL-NAMES-UNIQUE").update(appliesTo=["plugin"]))
    # a valid catalogue that the full example record does not follow
    yield m("use-other-version.json", "K1", "The record names another version of the rule set",
            lambda c: c["ruleSet"].update(version="2026.12"), full_record)
    yield m("use-unknown-check.json", "K2", "The record has a finding for a check the catalogue does not contain",
            lambda c: c["checks"].remove(check(c, "PROMPTS-LIST")), full_record)
    yield m("use-other-method.json", "K3", "The record calls a check deterministic that the catalogue calls heuristic",
            lambda c: check(c, "TOOL-SCHEMA-VALID").update(method="heuristic", outcomes=["pass", "review", "unknown", "skip"]),
            full_record)
    yield m("use-impossible-outcome.json", "K4", "The record gives an outcome the catalogue says the check cannot give",
            lambda c: check(c, "AUTH-OAUTH-METADATA").update(outcomes=["pass", "fail"]), full_record)
    yield m("use-wrong-form.json", "K5", "The record applies a check to a form the catalogue does not list for it",
            lambda c: check(c, "TOOL-NAMES-UNIQUE").update(appliesTo=["web_api"]), full_record)


# --------------------------------------------------------------------------- responses (IAP-7)
def responses():
    """(file, expect, rule or None, why, response)"""
    rec = full()

    def dispute() -> dict:
        return {
            "iapResponse": "0.1-draft",
            "responseId": "urn:uuid:c1d2e3f4-a5b6-4c7d-8e9f-0a1b2c3d4e5f",
            "respondsTo": rec["recordId"],
            "language": "en",
            "from": {"name": "Example Logistics Ltd.", "role": "publisher", "contact": "https://inventory.example.com/security"},
            "issuedAt": "2026-11-21T08:30:00Z",
            "kind": "dispute",
            "statement": "The third tool is announced as planned for version 2.4; the documentation says so on the same page.",
            "findings": ["DOC-MATCHES-TOOLS"],
            "requests": ["recheck"],
        }

    fixed = {**dispute(), "responseId": "urn:uuid:d2e3f4a5-b6c7-4d8e-9f0a-1b2c3d4e5f60", "kind": "fixed",
             "issuedAt": "2026-12-05T10:00:00Z", "findings": ["AUTH-TOKEN-HANDLING"],
             "statement": "Version 2.3.2 no longer returns the token.", "fixedIn": {"version": "2.3.2"}}

    def m(name, why, fn):
        r = dispute()
        fn(r)
        return name, "invalid", "schema", why, r

    yield "valid-dispute.json", "valid", None, "The publisher disputes one finding and asks for a re-check", dispute()
    yield "valid-fixed.json", "valid", None, "The publisher states which version fixes a finding", fixed
    yield m("invalid-fixed-without-version.json", "fixed names the version that carries the fix", lambda r: r.update(kind="fixed"))
    yield m("invalid-dispute-of-nothing.json", "A dispute says which findings it disputes", lambda r: r.pop("findings"))
    yield m("invalid-fixed-in-on-context.json", "Only a fixed response carries fixedIn",
            lambda r: r.update(kind="context", fixedIn={"version": "2.4"}))
    yield m("invalid-verdict.json", "A response is a statement; it carries no verdict about anyone",
            lambda r: r.update(verdict="record is wrong"))
    yield m("invalid-anonymous.json", "A response says who it is from", lambda r: r.pop("from"))


# --------------------------------------------------------------------------- evaluations (IAP-5)
def evaluations():
    """(file, why, case). A case holds everything a consumer has at hand, and the evaluation the draft requires."""
    rec, small, none_read, gone = full(), minimal(), unreachable(), withdrawn()
    same = {d["name"]: d["digest"]["value"] for d in rec["subject"]["definitions"]}

    def req(rid, statement, check, **more):
        return {"id": rid, "statement": statement, "ruleSet": "example-rules", "checkId": check, **more}

    profile = {
        "iapRequirements": "0.1-draft",
        "name": "Example consumer policy",
        "requirements": [
            req("names", "Tool names must be unique", "TOOL-NAMES-UNIQUE"),
            req("docs", "The public documentation must match the server", "DOC-MATCHES-TOOLS"),
            req("oauth", "OAuth metadata must be published", "AUTH-OAUTH-METADATA"),
            req("wording", "Descriptions must have been screened; a candidate for review is acceptable",
                "DESC-SUSPICIOUS-INSTRUCTION", accept=["pass", "review"]),
            req("rate-limit", "Rate limits must be documented", "RATE-LIMIT-DOCUMENTED"),
        ],
    }

    def case(name, why, record_file, record, **given):
        given = {"now": "2026-12-01T00:00:00Z", "current": same, "valid": True, "verified": False,
                 "superseded": False, "profile": profile, **given}
        expect = L.evaluate(record, given["profile"], now=given["now"], current=given["current"], valid=given["valid"],
                            verified=given["verified"], superseded=given["superseded"])
        return name, why, {"record": record_file, **given, "expect": expect}

    full_file, small_file = "examples/valid/mcp-full.json", "examples/valid/mcp-minimal.json"
    yield case("current.json", "Nothing changed: each requirement is answered by its findings", full_file, rec)
    yield case("stale-definition-changed.json", "One definition changed: every requirement is unknown, none is unsatisfied",
               full_file, rec, current={**same, "adjust_inventory": "f" * 64})
    yield case("stale-definition-added.json", "The server offers a tool the record never read", full_file, rec,
               current={**same, "delete_inventory": "e" * 64})
    yield case("stale-definition-removed.json", "A tool the record read is no longer offered", full_file, rec,
               current={"query_inventory": same["query_inventory"]})
    yield case("expired-by-checker.json", "The re-check date the checker gave has passed", full_file, rec,
               now="2027-03-01T00:00:00Z")
    yield case("expired-by-consumer.json", "The consumer allows 30 days; the check is older", small_file, small,
               profile={**profile, "maxAgeDays": 30}, now="2027-01-10T00:00:00Z")
    yield case("unverified.json", "The consumer requires a signature and has none it accepts", full_file, rec,
               profile={**profile, "requireSignature": True})
    yield case("verified.json", "The consumer requires a signature and an accepted key signed the record", full_file, rec,
               profile={**profile, "requireSignature": True}, verified=True)
    yield case("withdrawn.json", "The checker withdrew the record", "examples/valid/mcp-withdrawn.json", gone)
    yield case("superseded.json", "The consumer knows a newer record that replaces this one", small_file, small,
               superseded=True)
    yield case("unbound.json", "The record read no definition, so it is about no definition", 
               "examples/valid/mcp-unreachable.json", none_read, current={})
    yield case("other-rule-set.json", "The requirements name another rule set than the record uses", full_file, rec,
               profile={**profile, "requirements": [dict(r, ruleSet="other-rules") for r in profile["requirements"]]})
    scored = copy.deepcopy(rec)
    scored["score"] = 87
    yield case("invalid-record.json", "The record is not valid: nothing in it is used", "examples/invalid/score-field.json",
               scored, valid=False)


def main() -> None:
    manifest = []
    dump(CONF / "jcs" / "vectors.json", jcs_vectors())
    manifest.append({"group": "jcs", "file": "conformance/jcs/vectors.json", "expect": "see file"})

    for m in json.loads((ROOT / "examples" / "invalid" / "manifest.json").read_text(encoding="utf-8")):
        manifest.append({"group": "record", "file": f"examples/invalid/{m['file']}", "expect": "invalid",
                         "rule": m["caughtBy"], "why": m["why"]})
    for p in sorted((ROOT / "examples" / "valid").glob("*.json")):
        manifest.append({"group": "record", "file": f"examples/valid/{p.name}", "expect": "valid"})

    dump(CONF / "dsse" / "keys.json", {
        "note": "Test keys. The seeds are public, so these keys protect nothing: never accept them outside this suite. "
                "A verifier under test accepts exactly the keys in 'accepted'. Seeds let a signer under test "
                "reproduce the signatures: Ed25519 is deterministic.",
        "accepted": list(KEYS.values()),
        "testSeeds": {n: {"seedHex": s.hex(), "keyid": L.keyid(PUB[n]), "accepted": n in KEYS} for n, s in SEEDS.items()},
    })
    for name, expect, rule, why, env in envelopes():
        dump(CONF / "dsse" / name, env)
        manifest.append({"group": "dsse", "file": f"conformance/dsse/{name}", "expect": expect,
                         **({"rule": rule} if rule else {}), "why": why})
    manifest.append({"group": "catalogue", "file": "examples/catalogue/example-rules-2026.11.json", "expect": "valid",
                     "why": "The catalogue of the rule set the example records use"})
    for name, expect, rule, why, cat, record in catalogues():
        dump(CONF / "catalogue" / name, cat)
        manifest.append({"group": "catalogue", "file": f"conformance/catalogue/{name}", "expect": expect, "rule": rule,
                         **({"record": record} if record else {}), "why": why})
    for name, expect, rule, why, resp in responses():
        dump(CONF / "response" / name, resp)
        manifest.append({"group": "response", "file": f"conformance/response/{name}", "expect": expect,
                         **({"rule": rule} if rule else {}), "why": why})
    for name, why, body in evaluations():
        dump(CONF / "evaluate" / name, body)
        manifest.append({"group": "evaluate", "file": f"conformance/evaluate/{name}", "expect": body["expect"]["status"],
                         "why": why})
    for name, expect, rule, why, idx in indexes():
        dump(CONF / "index" / name, idx)
        manifest.append({"group": "index", "file": f"conformance/index/{name}", "expect": expect,
                         **({"rule": rule} if rule else {}), "why": why})

    files = sorted(p for d in ("examples", "conformance", "schemas", "registries") for p in (ROOT / d).rglob("*.json")
                   if p != CONF / "manifest.json")
    listing = [[p.relative_to(ROOT).as_posix(), L.sha256_hex(p.read_bytes())] for p in files]
    dump(CONF / "manifest.json", {
        "suite": "IAP-4 conformance vectors", "version": L.IAP_VERSION,
        "suiteDigest": L.sha256_hex(L.jcs(listing)),
        "suiteDigestNote": "SHA-256 over the RFC 8785 form of 'files'. Quote it when saying which vectors were passed.",
        "files": listing, "vectors": manifest,
    })
    print(f"{len(manifest)} vectors, {len(files)} files")


if __name__ == "__main__":
    main()
