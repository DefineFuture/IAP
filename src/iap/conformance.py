"""Run the IAP-4 test vectors against this implementation, role by role.

Passing the vectors says that the implementation handles these vectors as the specifications require.
It is not a certification, and it says nothing about any access that the implementation later checks
(IAP-4 section 6).
"""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import ed25519
from .canon import CanonError, jcs, sha256_hex
from .catalogue import check_catalogue, check_record_against_catalogue
from .envelope import PAYLOAD_TYPE, pae, statement, verify_envelope
from .evaluate import evaluate
from .index import check_index, local_fetcher
from .record import check_record, is_valid_record
from .response import check_response
from .schemas import schema_ok

ROLES = ("producer", "validator", "signer", "verifier", "index-reader", "evaluator", "catalogue-reader")
VERSION = "0.1-draft"


@dataclass
class RoleResult:
    role: str
    total: int = 0
    failures: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.total > 0 and not self.failures

    def check(self, ok: bool, what: str) -> None:
        self.total += 1
        if not ok:
            self.failures.append(what)


@dataclass
class SuiteResult:
    suite_digest: str
    digest_ok: bool
    roles: list[RoleResult]
    problems: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.digest_ok and not self.problems and all(r.passed for r in self.roles)

    def statement(self) -> str | None:
        """The sentence IAP-4 section 6.1 allows, or None when a role taken did not pass every vector."""
        if not self.passed:
            return None
        names = ", ".join(f'"{r.role}"' for r in self.roles)
        return (f"This implementation passes all vectors of the roles {names} in the IAP-4 {VERSION} test vectors. "
                f"Suite digest: {self.suite_digest}.")


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def suite_digest(root: Path) -> tuple[str, list[list[str]]]:
    """Recompute the suite digest of IAP-4 section 5.2 from the files on disk."""
    manifest = root / "conformance" / "manifest.json"
    files = sorted(p for sub in ("examples", "conformance", "schemas", "registries")
                   for p in (root / sub).rglob("*.json") if p != manifest)
    listing = [[p.relative_to(root).as_posix(), sha256_hex(p.read_bytes())] for p in files]
    return sha256_hex(jcs(listing)), listing


def _first_rule(problems: list[Any]) -> str | None:
    return problems[0].rule if problems else None


def run(root: Path, roles: tuple[str, ...] | list[str] = ROLES) -> SuiteResult:
    """Run the vectors under ``root`` (a checkout of the specification repository) for the roles given."""
    root = Path(root)
    manifest = _load(root / "conformance" / "manifest.json")
    digest, listing = suite_digest(root)
    result = SuiteResult(digest, digest == manifest["suiteDigest"] and listing == manifest["files"], [])
    if not result.digest_ok:
        result.problems.append("the files on disk are not the suite the manifest describes (suite digest differs)")
    unknown = [r for r in roles if r not in ROLES]
    if unknown:
        raise ValueError(f"unknown role(s): {', '.join(unknown)}; known: {', '.join(ROLES)}")
    vectors = manifest["vectors"]
    by_group: dict[str, list[dict[str, Any]]] = {}
    for v in vectors:
        by_group.setdefault(v["group"], []).append(v)
    keys = _load(root / "conformance" / "dsse" / "keys.json")

    for role in roles:
        res = RoleResult(role)
        if role == "producer":
            jcs_vectors = _load(root / "conformance" / "jcs" / "vectors.json")
            for vec in jcs_vectors["accept"]:
                canon = jcs(json.loads(vec["input"]))
                res.check(canon.decode("utf-8") == vec["canonical"] and sha256_hex(canon) == vec["sha256"],
                          f"jcs {vec['id']}: not reproduced")
            for vec in jcs_vectors["reject"]:
                try:
                    jcs(json.loads(vec["input"]))
                    res.check(False, f"jcs {vec['id']}: accepted")
                except CanonError:
                    res.check(True, "")
            definitions = {p.stem: _load(p) for p in (root / "examples" / "definitions").glob("*.json")}
            for v in by_group.get("record", []):
                if v["expect"] != "valid":
                    continue
                rec = _load(root / v["file"])
                for item in rec["subject"]["definitions"]:
                    if item["name"] in definitions:
                        res.check(sha256_hex(jcs(definitions[item["name"]])) == item["digest"]["value"],
                                  f"{v['file']}: digest of {item['name']} not reproduced")
        elif role == "validator":
            for v in by_group.get("record", []):
                problems = check_record(_load(root / v["file"]))
                if v["expect"] == "valid":
                    res.check(not problems, f"{v['file']}: refused ({_first_rule(problems)})")
                elif v["rule"] == "schema":
                    res.check(_first_rule(problems) == "schema", f"{v['file']}: expected a schema error")
                else:
                    res.check([p.rule for p in problems] == [v["rule"]],
                              f"{v['file']}: gave {[p.rule for p in problems]}, expected {v['rule']}")
        elif role == "signer":
            seeds = {t["keyid"]: bytes.fromhex(t["seedHex"]) for t in keys["testSeeds"].values()}
            for v in by_group.get("dsse", []):
                if v["expect"] != "valid":
                    continue
                env = _load(root / v["file"])
                payload = base64.b64decode(env["payload"])
                record = json.loads(payload)["predicate"]
                res.check(jcs(statement(record)) == payload, f"{v['file']}: the payload is not reproduced")
                for s in env["signatures"]:
                    seed = seeds.get(s["keyid"])
                    if seed is None:
                        res.check(False, f"{v['file']}: no test seed for key {s['keyid'][:12]}")
                        continue
                    sig = ed25519.sign_reference(seed, pae(PAYLOAD_TYPE, payload))
                    res.check(base64.b64encode(sig).decode() == s["sig"],
                              f"{v['file']}: signature by {s['keyid'][:12]} not reproduced")
        elif role == "verifier":
            for v in by_group.get("dsse", []):
                rule, _ = verify_envelope(_load(root / v["file"]), keys["accepted"], is_valid_record)
                want = None if v["expect"] == "valid" else v["rule"]
                res.check(rule == want, f"{v['file']}: gave {rule}, expected {want}")
        elif role == "index-reader":
            for v in by_group.get("index", []):
                path = root / v["file"]
                fetch, base = local_fetcher(path)
                got = check_index(_load(path), fetch, base).first_rule
                want = None if v["expect"] == "valid" else v["rule"]
                res.check(got == want, f"{v['file']}: gave {got}, expected {want}")
        elif role == "evaluator":
            for v in by_group.get("evaluate", []):
                case = _load(root / v["file"])
                rec = _load(root / case["record"])
                ev = evaluate(rec, case["profile"], now=case["now"], current=case["current"],
                              valid=is_valid_record(rec), verified=case["verified"], superseded=case["superseded"])
                expected = case["expect"]
                same = (ev["status"] == expected["status"] == v["expect"]
                        and [(r["id"], r["state"]) for r in ev["requirements"]]
                        == [(r["id"], r["state"]) for r in expected["requirements"]]
                        and ev["notCovered"] == expected["notCovered"])
                res.check(same and schema_ok("evaluation", ev), f"{v['file']}: the evaluation is not reproduced")
                if ev["status"] != "current":
                    res.check({r["state"] for r in ev["requirements"]} <= {"unknown"},
                              f"{v['file']}: evidence that is not current must leave every requirement unknown")
        elif role == "catalogue-reader":
            for v in by_group.get("catalogue", []):
                cat = _load(root / v["file"])
                got = _first_rule(check_catalogue(cat))
                if got is None and "record" in v:
                    got = _first_rule(check_record_against_catalogue(_load(root / v["record"]), cat))
                want = None if v["expect"] == "valid" else v["rule"]
                res.check(got == want, f"{v['file']}: gave {got}, expected {want}")
            for v in by_group.get("response", []):
                ok = not check_response(_load(root / v["file"]))
                res.check(ok == (v["expect"] == "valid"),
                          f"{v['file']}: the response check disagrees with the manifest")
        result.roles.append(res)
    return result
