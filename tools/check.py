"""Check the drafts against themselves.

Usage: python tools/check.py            (needs the `jsonschema` package; uses `cryptography` when present)
1. Every schema is a valid JSON Schema 2020-12 document; enums equal the registries; shared definitions agree.
2. Every valid record passes the schema and the semantic rules S1-S9, and its digests can be recomputed.
3. Every invalid record fails, and for the reason its manifest entry names.
   Catalogues (IAP-6), responses (IAP-7) and evaluations (IAP-5) are checked the same way.
4. Canonicalization: the RFC 8785 examples give the published results; every vector is reproduced or refused.
5. Signatures: the RFC 8032 test vector; every envelope vector verifies or fails at the rule the manifest names.
6. Indexes: every index vector passes or fails at the rule the manifest names.
7. The suite manifest lists exactly the files on disk and its digest can be recomputed.
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaplib as L  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONF = ROOT / "conformance"
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731

RFC8785_EXPECTED = {
    "rfc8785-example": '{"literals":[null,true,false],"numbers":[333333333.3333333,1e+30,4.5,0.002,1e-27],'
                       '"string":"€$\\u000f\\nA\'B\\"\\\\\\\\\\"/"}',
    "rfc8785-key-order": '{"\\r":"Carriage Return","1":"One","\u0080":"Control",'
                         '"ö":"Latin Small Letter O With Diaeresis","€":"Euro Sign",'
                         '"\U0001f600":"Emoji: Grinning Face","דּ":"Hebrew Letter Dalet With Dagesh"}',
}
EVALUATIONS = {  # written by hand, so that the generator and the reference code cannot share a mistake unnoticed
    "current.json": {"status": "current", "states": {"names": "satisfied", "docs": "unsatisfied", "oauth": "unknown",
                                                     "wording": "satisfied", "rate-limit": "unknown"}},
    "stale-definition-changed.json": {"status": "stale"},
    "stale-definition-added.json": {"status": "stale"},
    "stale-definition-removed.json": {"status": "stale"},
    "expired-by-checker.json": {"status": "expired"},
    "expired-by-consumer.json": {"status": "expired"},
    "unverified.json": {"status": "unverified"},
    "verified.json": {"status": "current", "states": {"names": "satisfied", "docs": "unsatisfied"}},
    "withdrawn.json": {"status": "withdrawn"},
    "superseded.json": {"status": "superseded"},
    "unbound.json": {"status": "unbound"},
    "other-rule-set.json": {"status": "current", "states": {"names": "unknown", "docs": "unknown"}},
    "invalid-record.json": {"status": "invalid"},
}
RFC8032_TEST1 = (
    "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
    "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
    "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46b"
    "d25bf5f0595bbe24655141438e7a100b",
)


def main() -> int:
    errors: list[str] = []
    schemas = {p.name.removesuffix(".schema.json"): load(p) for p in (ROOT / "schemas").glob("*.schema.json")}
    for s in schemas.values():
        Draft202012Validator.check_schema(s)
    v = {name: Draft202012Validator(s) for name, s in schemas.items()}
    ok = lambda name, doc: not list(v[name].iter_errors(doc))  # noqa: E731
    record_ok = lambda rec: ok("evidence-record", rec) and not L.semantic(rec)  # noqa: E731

    # ---- 1. registries and shared definitions
    d = schemas["evidence-record"]["$defs"]
    forms, vocab = load(ROOT / "registries" / "forms.json"), load(ROOT / "registries" / "vocabulary.json")
    codes = lambda key: [x["code"] for x in vocab[key]]  # noqa: E731
    finding = d["finding"]["properties"]
    pairs = {
        "form": (d["form"]["enum"], [f["code"] for f in forms["forms"]]),
        "action": (d["action"]["enum"], codes("actions")),
        "outcome": (finding["outcome"]["enum"], codes("outcomes")),
        "condition state": (d["condition"]["properties"]["state"]["enum"], codes("conditionStates")),
        "method": (finding["method"]["enum"], codes("methods")),
        "requirement": (finding["specRef"]["properties"]["requirement"]["enum"], codes("requirements")),
        "identifier scheme": (d["reference"]["properties"]["scheme"]["enum"], codes("identifierSchemes")),
        "definition kind": (d["subject"]["properties"]["definitions"]["items"]["properties"]["kind"]["enum"],
                            vocab["definitionKinds"]),
        "finding source": (finding["source"]["enum"], [c for c in codes("evidenceSources") if c != "self-declared"]),
    }
    for name, (in_schema, in_registry) in pairs.items():
        if in_schema != in_registry:
            errors.append(f"schema and registry differ for {name}")
    if len({f["class"] for f in forms["forms"]} ^ {c["id"] for c in forms["classes"]}):
        errors.append("forms use a class that is not registered")
    idx_defs = schemas["index"]["$defs"]
    strip = lambda x: {k: val for k, val in x.items() if k != "description"}  # noqa: E731
    for name in ("reference", "form", "recordId", "timestamp"):
        if strip(idx_defs[name]) != strip(d[name]):
            errors.append(f"index schema and record schema differ for {name}")
    ev, cat_check = schemas["evaluation"]["properties"], schemas["catalogue"]["$defs"]["check"]["properties"]
    more = {
        "evidence status": (ev["status"]["enum"], codes("evidenceStatuses")),
        "requirement state": (ev["requirements"]["items"]["properties"]["state"]["enum"], codes("requirementStates")),
        "response kind": (schemas["response"]["properties"]["kind"]["enum"], codes("responseKinds")),
        "response kind in the index": (idx_defs["responseEntry"]["properties"]["kind"]["enum"], codes("responseKinds")),
        "catalogue method": (cat_check["method"]["enum"], codes("methods")),
        "catalogue outcome": (cat_check["outcomes"]["items"]["enum"], codes("outcomes")),
        "catalogue form": (schemas["catalogue"]["$defs"]["form"]["enum"], d["form"]["enum"]),
        "checker relationship": (d["checker"]["properties"]["relationship"]["enum"], codes("checkerRelationships")),
    }
    for name, (a, b) in more.items():
        if a != b:
            errors.append(f"schemas and registry differ for {name}")
    pairs.update(more)
    if set(idx_defs["key"]["properties"]) != set(schemas["key"]["properties"]) or \
            idx_defs["key"]["required"] != schemas["key"]["required"]:
        errors.append("index schema and key schema differ for the key object")

    # ---- 2 and 3. records
    definitions = {p.stem: load(p) for p in (ROOT / "examples" / "definitions").glob("*.json")}
    example_catalogue_file = ROOT / "examples" / "catalogue" / "example-rules-2026.11.json"
    valid = sorted((ROOT / "examples" / "valid").glob("*.json"))
    for p in valid:
        rec = load(p)
        problems = [e.message for e in v["evidence-record"].iter_errors(rec)] or L.semantic(rec)
        if problems:
            errors.append(f"valid example {p.name} fails: {problems[:2]}")
            continue
        for item in rec["subject"]["definitions"]:
            if L.sha256_hex(L.jcs(definitions[item["name"]])) != item["digest"]["value"]:
                errors.append(f"{p.name}: digest of {item['name']} cannot be recomputed")
        bound = rec["checker"]["ruleSet"].get("digest")
        if bound and bound["value"] != L.sha256_hex(example_catalogue_file.read_bytes()):
            errors.append(f"{p.name}: the digest of the rule set catalogue cannot be recomputed")
    rec_manifest = load(ROOT / "examples" / "invalid" / "manifest.json")
    on_disk = {p.name for p in (ROOT / "examples" / "invalid").glob("*.json")} - {"manifest.json"}
    if {m["file"] for m in rec_manifest} != on_disk:
        errors.append("examples/invalid: manifest and folder differ")
    for m in rec_manifest:
        rec = load(ROOT / "examples" / "invalid" / m["file"])
        schema_bad = not ok("evidence-record", rec)
        if m["caughtBy"] == "schema":
            if not schema_bad:
                errors.append(f"{m['file']}: the schema accepts it")
        elif schema_bad:
            errors.append(f"{m['file']}: expected to pass the schema and break {m['caughtBy']}")
        elif L.semantic(rec) != [m["caughtBy"]]:
            errors.append(f"{m['file']}: broke {L.semantic(rec)}, expected only {m['caughtBy']}")

    # ---- 4. canonicalization
    vectors = load(CONF / "jcs" / "vectors.json")
    for vec in vectors["accept"]:
        canon = L.jcs(json.loads(vec["input"]))
        if canon.decode("utf-8") != vec["canonical"] or L.sha256_hex(canon) != vec["sha256"]:
            errors.append(f"jcs {vec['id']}: not reproduced")
        if vec["id"] in RFC8785_EXPECTED and vec["canonical"] != RFC8785_EXPECTED[vec["id"]]:
            errors.append(f"jcs {vec['id']}: differs from the result published in RFC 8785")
    if not set(RFC8785_EXPECTED) <= {vec["id"] for vec in vectors["accept"]}:
        errors.append("jcs: an RFC 8785 example is missing")
    for vec in vectors["reject"]:
        try:
            L.jcs(json.loads(vec["input"]))
            errors.append(f"jcs {vec['id']}: accepted")
        except L.CanonError:
            pass

    # ---- 5. signatures
    seed, pub, sig = (bytes.fromhex(x) for x in RFC8032_TEST1)
    if L.ed25519_public(seed) != pub or L.ed25519_sign(seed, b"") != sig or not L.ed25519_verify(pub, b"", sig):
        errors.append("Ed25519: RFC 8032 test vector 1 fails")
    keys = load(CONF / "dsse" / "keys.json")
    for k in keys["accepted"]:
        if not ok("key", k) or L.keyid(base64.b64decode(k["publicKey"])) != k["keyid"]:
            errors.append(f"key {k['keyid'][:12]}: invalid key object")
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        for name, t in keys["testSeeds"].items():
            other = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(t["seedHex"]))
            if other.sign(b"IAP") != L.ed25519_sign(bytes.fromhex(t["seedHex"]), b"IAP"):
                errors.append(f"Ed25519: test key {name} signs differently from the cryptography package")
        crosschecked = "cross-checked with cryptography"
    except ImportError:
        crosschecked = "cryptography not installed, no cross-check"

    manifest = load(CONF / "manifest.json")
    counts: dict[str, int] = {}
    for m in manifest["vectors"]:
        counts[m["group"]] = counts.get(m["group"], 0) + 1
        path = ROOT / m["file"]
        if not path.is_file():
            errors.append(f"{m['file']}: listed but missing")
            continue
        if m["group"] == "dsse":
            env = load(path)
            rule, rec = L.verify_envelope(env, keys["accepted"], record_ok)
            want = None if m["expect"] == "valid" else m["rule"]
            if rule != want:
                errors.append(f"{m['file']}: verification gave {rule}, expected {want}")
            if ok("envelope", env) == (want == "V1"):
                errors.append(f"{m['file']}: the envelope schema disagrees with rule V1")
            if want is None and not ok("statement", json.loads(base64.b64decode(env["payload"]))):
                errors.append(f"{m['file']}: the statement schema rejects the payload")
        elif m["group"] == "catalogue":
            cat = load(path)
            got = "schema" if not ok("catalogue", cat) else (L.catalogue_rules(cat) or [None])[0]
            if got is None and "record" in m:
                got = (L.record_against_catalogue(load(ROOT / m["record"]), cat) or [None])[0]
            if got is None and m["expect"] == "valid":  # the example records follow the valid catalogue
                for rp in valid:
                    used = L.record_against_catalogue(load(rp), cat)
                    if used:
                        errors.append(f"{rp.name} does not follow the example catalogue: {used}")
            want = None if m["expect"] == "valid" else m["rule"]
            if got != want:
                errors.append(f"{m['file']}: catalogue check gave {got}, expected {want}")
        elif m["group"] == "response":
            if ok("response", load(path)) != (m["expect"] == "valid"):
                errors.append(f"{m['file']}: the response schema disagrees with the manifest")
        elif m["group"] == "evaluate":
            case = load(path)
            rec = load(ROOT / case["record"])
            if case["valid"] != record_ok(rec) or not ok("requirements", case["profile"]):
                errors.append(f"{m['file']}: the case is not what it says it is")
            got = L.evaluate(rec, case["profile"], now=case["now"], current=case["current"], valid=case["valid"],
                             verified=case["verified"], superseded=case["superseded"])
            if got != case["expect"] or not ok("evaluation", got):
                errors.append(f"{m['file']}: the evaluation is not reproduced, or is not a valid evaluation")
            name = path.name
            if EVALUATIONS.get(name, {}).get("status") != got["status"]:
                errors.append(f"{name}: status {got['status']} differs from the table in this script")
            states = {r["id"]: r["state"] for r in got["requirements"]}
            if got["status"] != "current" and set(states.values()) != {"unknown"}:
                errors.append(f"{name}: evidence that is not current must leave every requirement unknown")
            if any(states.get(k) != val for k, val in EVALUATIONS.get(name, {}).get("states", {}).items()):
                errors.append(f"{name}: requirement states {states} differ from the table in this script")
        elif m["group"] == "index":
            # ---- 6. indexes
            idx = load(path)
            got = None if ok("index", idx) else "schema"
            for e in idx.get("records", []) if got is None else []:
                for kind in ("record", "envelope"):
                    if kind not in e:
                        continue
                    data = (path.parent / e[kind]["url"]).read_bytes()
                    if L.sha256_hex(data) != e[kind]["sha256"]:
                        got = got or "X1"
                        continue
                    doc = json.loads(data)
                    rec = doc if kind == "record" else json.loads(base64.b64decode(doc["payload"]))["predicate"]
                    copied = (rec["recordId"], {"ref": rec["subject"]["ref"], "form": rec["subject"]["form"]},
                              rec["time"]["finishedAt"], rec["time"].get("validUntil"))
                    if copied != (e["recordId"], e["subject"], e["finishedAt"], e.get("validUntil")):
                        got = got or "X2"
                for r in e.get("responses", []):
                    data = (path.parent / r["url"]).read_bytes()
                    if L.sha256_hex(data) != r["sha256"]:
                        got = got or "X1"
                        continue
                    doc = json.loads(data)
                    if (doc["responseId"], doc["from"]["role"], doc["kind"], doc["respondsTo"]) != \
                            (r["responseId"], r["from"], r["kind"], e["recordId"]):
                        got = got or "X3"
            for c in idx.get("catalogues", []) if got is None else []:
                if L.sha256_hex((path.parent / c["url"]).read_bytes()) != c["sha256"]:
                    got = "X1"
            want = None if m["expect"] == "valid" else m["rule"]
            if got != want:
                errors.append(f"{m['file']}: index check gave {got}, expected {want}")

    # ---- 7. the suite manifest
    files = sorted(p for sub in ("examples", "conformance", "schemas", "registries") for p in (ROOT / sub).rglob("*.json")
                   if p != CONF / "manifest.json")
    listing = [[p.relative_to(ROOT).as_posix(), L.sha256_hex(p.read_bytes())] for p in files]
    if listing != manifest["files"]:
        errors.append("suite manifest: 'files' differs from the files on disk; run tools/make_vectors.py")
    if L.sha256_hex(L.jcs(listing)) != manifest["suiteDigest"]:
        errors.append("suite manifest: suiteDigest cannot be recomputed")
    in_vectors = {m["file"] for m in manifest["vectors"]}
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        loose = rel.startswith(("conformance/dsse/", "conformance/index/", "conformance/catalogue/",
                                "conformance/response/", "conformance/evaluate/")) and not rel.endswith("keys.json")
        if loose and rel not in in_vectors:
            errors.append(f"{rel}: on disk but not a listed vector")

    for e in errors:
        print("FAIL", e)
    print(f"{len(schemas)} schemas; {len(pairs)} registry pairs; records {len(valid)} valid, {len(rec_manifest)} invalid; "
          f"jcs {len(vectors['accept'])} accept, {len(vectors['reject'])} reject; "
          f"envelopes {counts.get('dsse', 0)}; indexes {counts.get('index', 0)}; "
          f"catalogues {counts.get('catalogue', 0)}; responses {counts.get('response', 0)}; "
          f"evaluations {counts.get('evaluate', 0)}; Ed25519 {crosschecked}")
    print(f"suite digest {manifest['suiteDigest']}")
    print("OK" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
