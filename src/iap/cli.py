"""The ``iap`` command line.

Exit codes: 0 the file is as the specifications require (or the command succeeded); 1 a rule is
broken (or the evidence could not be verified); 2 the command could not run (usage, a file that
cannot be read).

No command prints a score, a grade or an overall verdict about an access.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import IAP_VERSION, __version__, conformance, keys
from .canon import CanonError, jcs, loads_strict, sha256_hex
from .catalogue import check_catalogue, check_record_against_catalogue
from .ed25519 import SigningUnavailable
from .envelope import SigningRefused, record_of, sign_record, verify
from .evaluate import evaluate, now_utc
from .index import build_index, read_index_file, read_index_url
from .problems import Problem
from .record import check_record
from .response import check_response
from .schemas import repository_root

EXIT_OK, EXIT_PROBLEMS, EXIT_USAGE = 0, 1, 2


class InputError(Exception):
    """A file or an argument the command cannot work with."""


def _read(path: str) -> Any:
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        raise InputError(f"{path}: cannot be read ({exc.strerror})") from exc
    try:
        return loads_strict(data)
    except CanonError as exc:
        raise InputError(f"{path}: {exc}") from exc


def _emit(args: argparse.Namespace, payload: dict[str, Any], lines: list[str]) -> None:
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("\n".join(lines))


def _problem_lines(problems: list[Problem]) -> list[str]:
    return [f"  {p}" for p in problems]


def kind_of(doc: Any) -> str:
    """IAP-3 section 3.2: recognise a file by its content, never by its name."""
    if not isinstance(doc, dict):
        return "unknown"
    for member, kind in (("iapIndex", "index"), ("iapCatalogue", "catalogue"), ("iapResponse", "response"),
                         ("iapRequirements", "requirements"), ("iapEvaluation", "evaluation")):
        if member in doc:
            return kind
    if "payloadType" in doc and "signatures" in doc:
        return "envelope"
    if "iapVersion" in doc and "recordId" in doc:
        return "record"
    return "unknown"


# ----------------------------------------------------------------------------- commands
def cmd_validate(args: argparse.Namespace) -> int:
    results, code = [], EXIT_OK
    lines: list[str] = []
    for path in args.files:
        doc = _read(path)
        kind = kind_of(doc)
        if kind == "record":
            problems = check_record(doc)
        elif kind == "catalogue":
            problems = check_catalogue(doc)
        elif kind == "response":
            problems = check_response(doc)
        elif kind == "envelope":
            inner = record_of(doc)
            problems = check_record(inner) if inner is not None else [Problem("V3", "the payload carries no record")]
        else:
            problems = [Problem("unrecognised", "not a record, envelope, catalogue or response (IAP-3 section 3.2)")]
        if problems:
            code = EXIT_PROBLEMS
        results.append({"file": path, "kind": kind, "valid": not problems, "problems": [p.as_dict() for p in problems]})
        note = " (signatures not checked; use 'iap verify')" if kind == "envelope" and not problems else ""
        lines.append(f"{path}: {kind}: " + ("valid" + note if not problems else "NOT valid"))
        lines += _problem_lines(problems)
    lines.append("'valid' means written as the specifications require. It says nothing about the subject.")
    _emit(args, {"results": results}, lines)
    return code


def cmd_inspect(args: argparse.Namespace) -> int:
    doc = _read(args.file)
    kind = kind_of(doc)
    rec = record_of(doc) if kind in ("record", "envelope") else None
    info: dict[str, Any] = {"file": args.file, "kind": kind}
    lines = [f"{args.file}: {kind}"]
    if rec is not None and not check_record(rec):
        counts: dict[str, int] = {}
        for f in rec["findings"]:
            counts[f["outcome"]] = counts.get(f["outcome"], 0) + 1
        info.update(recordId=rec["recordId"], subject=rec["subject"]["ref"], form=rec["subject"]["form"],
                    checker=rec["checker"]["name"], ruleSet=rec["checker"]["ruleSet"],
                    finishedAt=rec["time"]["finishedAt"], validUntil=rec["time"].get("validUntil"),
                    definitions=len(rec["subject"]["definitions"]), findingsByOutcome=counts,
                    notCovered=rec["scope"]["notCovered"])
        lines += [f"  record      {rec['recordId']}",
                  f"  subject     {rec['subject']['ref']['scheme']}: {rec['subject']['ref']['value']} "
                  f"({rec['subject']['form']})",
                  f"  checker     {rec['checker']['name']}; rule set {rec['checker']['ruleSet']['id']} "
                  f"{rec['checker']['ruleSet']['version']}",
                  f"  finished    {rec['time']['finishedAt']}" + (f"; re-check by {rec['time']['validUntil']}"
                                                                  if "validUntil" in rec["time"] else ""),
                  f"  definitions {len(rec['subject']['definitions'])}",
                  "  findings    " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())),
                  f"  not covered {len(rec['scope']['notCovered'])} item(s); read them before relying on the record"]
        lines.append("Counts per outcome are not a score. There is no overall verdict in a record.")
    _emit(args, info, lines)
    return EXIT_OK if kind != "unknown" else EXIT_PROBLEMS


def cmd_digest(args: argparse.Namespace) -> int:
    try:
        data = Path(args.file).read_bytes()
    except OSError as exc:
        raise InputError(f"{args.file}: cannot be read ({exc.strerror})") from exc
    if args.raw:
        value, canonicalization = sha256_hex(data), "raw-bytes"
    else:
        try:
            value, canonicalization = sha256_hex(jcs(loads_strict(data))), "RFC8785"
        except CanonError as exc:
            raise InputError(f"{args.file}: {exc}") from exc
    payload = {"alg": "sha-256", "value": value, "canonicalization": canonicalization}
    _emit(args, payload, [f"sha-256 {value}  ({canonicalization})"])
    return EXIT_OK


def cmd_canon(args: argparse.Namespace) -> int:
    try:
        sys.stdout.buffer.write(jcs(_read(args.file)))
    except CanonError as exc:
        raise InputError(f"{args.file}: {exc}") from exc
    return EXIT_OK


def cmd_keygen(args: argparse.Namespace) -> int:
    out = Path(args.out)
    if out.exists():
        raise InputError(f"{out}: exists; a key file is never overwritten")
    seed = keys.generate()
    keys.write_private(out, seed)
    public = keys.public_object(seed, args.not_before or now_utc(), args.not_after)
    _emit(args, public, [f"private key written to {out}  (keep it out of version control)",
                         "public key object to publish in your index:", json.dumps(public, indent=2)])
    return EXIT_OK


def cmd_key_object(args: argparse.Namespace) -> int:
    seed = keys.read_private(Path(args.key))
    print(json.dumps(keys.public_object(seed, args.not_before or now_utc(), args.not_after), indent=2))
    return EXIT_OK


def cmd_sign(args: argparse.Namespace) -> int:
    record = _read(args.record)
    if kind_of(record) != "record":
        raise InputError(f"{args.record}: not a record")
    if args.test_seed:
        seeds, test = [bytes.fromhex(s) for s in args.test_seed], True
    elif args.key:
        seeds, test = [keys.read_private(Path(k)) for k in args.key], False
    else:
        raise InputError("give --key (a private key file); --test-seed is for the published test seeds only")
    env = sign_record(record, seeds, test_keys=test)
    text = json.dumps(env, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"envelope written to {args.out} ({len(env['signatures'])} signature(s))")
    else:
        sys.stdout.write(text)
    return EXIT_OK


def _load_keys(paths: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for path in paths:
        doc = _read(path)
        if isinstance(doc, list):
            out += doc
        elif isinstance(doc, dict) and isinstance(doc.get("accepted"), list):
            out += doc["accepted"]
        elif isinstance(doc, dict) and isinstance(doc.get("keys"), list):
            out += doc["keys"]
        elif isinstance(doc, dict) and "keyid" in doc:
            out.append(doc)
        else:
            raise InputError(f"{path}: no key objects found (a key object, a list, or an object with 'keys')")
    return out


def cmd_verify(args: argparse.Namespace) -> int:
    env = _read(args.envelope)
    result = verify(env, _load_keys(args.keys), allow_test_keys=args.allow_test_keys)
    payload = {"file": args.envelope, "verified": result.verified, "rule": result.rule,
               "signatures": result.signatures, "ignoredTestKeys": result.ignored_test_keys,
               "recordId": result.record["recordId"] if result.record else None}
    lines = [f"{args.envelope}: " + ("verified" if result.verified else "NOT verified")]
    lines += _problem_lines(result.problems)
    lines += [f"  signature by {s['keyid'][:16] if s['keyid'] else '(no keyid)'}…: {s['status']}"
              + ("" if s.get("inUse", True) else " (key not in use at finishedAt)") for s in result.signatures]
    if result.ignored_test_keys:
        lines.append(f"  {len(result.ignored_test_keys)} published test key(s) were ignored; "
                     "--allow-test-keys accepts them, for testing only")
    lines.append("A verified signature shows who issued these bytes, not that the findings are right.")
    _emit(args, payload, lines)
    return EXIT_OK if result.verified else EXIT_PROBLEMS


def cmd_index_check(args: argparse.Namespace) -> int:
    if args.index.startswith("https://"):
        pages = read_index_url(args.index)
    elif "://" in args.index:
        raise InputError("only https addresses and local files are read")
    else:
        try:
            pages = [read_index_file(Path(args.index))]
        except OSError as exc:
            raise InputError(f"{args.index}: cannot be read ({exc.strerror})") from exc
    problems = [p for page in pages for p in page.problems]
    entries = [e for page in pages for e in page.entries]
    payload = {"index": args.index, "pages": len(pages), "ok": not problems,
               "problems": [p.as_dict() for p in problems],
               "entries": [{"recordId": e.record_id, "status": e.status, "usable": e.usable,
                            "responses": len(e.responses)} for e in entries],
               "keys": [k["keyid"] for page in pages for k in page.keys],
               "pointers": [p["url"] for page in pages for p in page.pointers]}
    lines = [f"{args.index}: " + ("ok" if not problems else "problems found"),
             f"  {len(entries)} record entr{'y' if len(entries) == 1 else 'ies'}, "
             f"{sum(e.usable for e in entries)} usable; {len(payload['keys'])} key(s) published; "
             f"{len(payload['pointers'])} pointer(s), not followed"]
    lines += _problem_lines(problems)
    lines.append("Keys an index publishes are not accepted automatically. No record found means only that.")
    _emit(args, payload, lines)
    return EXIT_OK if not problems else EXIT_PROBLEMS


def cmd_index_build(args: argparse.Namespace) -> int:
    directory = Path(args.directory)
    if not directory.is_dir():
        raise InputError(f"{directory}: not a directory")
    published = _load_keys(args.keys) if args.keys else None
    index = build_index(directory, args.publisher, args.updated_at or now_utc(), publisher_url=args.publisher_url,
                        contact=args.contact, keys=published)
    if not index["records"]:
        raise InputError(f"{directory}: no valid record found (*.iap.json, *.iap.dsse.json)")
    out = Path(args.out) if args.out else directory / "iap-index.json"
    out.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"index with {len(index['records'])} record(s) written to {out}")
    return EXIT_OK


def _current_digests(args: argparse.Namespace) -> dict[str, str]:
    current: dict[str, str] = {}
    if args.current:
        doc = _read(args.current)
        if not isinstance(doc, dict) or not all(isinstance(v, str) for v in doc.values()):
            raise InputError(f"{args.current}: expected an object of definition name to SHA-256")
        current.update(doc)
    for item in args.definition or []:
        name, sep, path = item.partition("=")
        if not sep:
            raise InputError(f"--definition {item!r}: expected NAME=PATH")
        raw = name.startswith("raw:")
        try:
            data = Path(path).read_bytes()
            current[name.removeprefix("raw:")] = sha256_hex(data) if raw else sha256_hex(jcs(loads_strict(data)))
        except OSError as exc:
            raise InputError(f"{path}: cannot be read ({exc.strerror})") from exc
        except CanonError as exc:
            raise InputError(f"{path}: {exc}") from exc
    return current


def cmd_evaluate(args: argparse.Namespace) -> int:
    doc, profile = _read(args.evidence), _read(args.requirements)
    from .schemas import schema_problems
    bad_profile = schema_problems("requirements", profile)
    if bad_profile:
        raise InputError(f"{args.requirements}: not a valid requirements file: {bad_profile[0]}")
    verified = False
    rec = record_of(doc)
    if kind_of(doc) == "envelope" and args.keys:
        result = verify(doc, _load_keys(args.keys), allow_test_keys=args.allow_test_keys)
        verified = result.verified
    valid = rec is not None and not check_record(rec)
    evaluation = evaluate(rec or {}, profile, now=args.now or now_utc(), current=_current_digests(args),
                          valid=valid, verified=verified, superseded=args.superseded)
    lines = [f"evidence status: {evaluation['status']}", f"  {evaluation['statusReason']}"]
    lines += [f"  requirement {r['id']}: {r['state']}  ({r['reason']})" for r in evaluation["requirements"]]
    lines.append(f"  not covered by the record: {len(evaluation['notCovered'])} item(s)")
    lines.append("There is no overall verdict: the decision is the consumer's.")
    _emit(args, evaluation, lines)
    states = {r["state"] for r in evaluation["requirements"]}
    return EXIT_OK if evaluation["status"] == "current" and states <= {"satisfied"} else EXIT_PROBLEMS


def cmd_catalogue_check(args: argparse.Namespace) -> int:
    cat = _read(args.catalogue)
    problems = check_catalogue(cat)
    lines = [f"{args.catalogue}: " + ("valid catalogue" if not problems else "NOT a valid catalogue")]
    lines += _problem_lines(problems)
    used: list[Problem] = []
    if not problems and args.record:
        rec = record_of(_read(args.record))
        if rec is None or check_record(rec):
            raise InputError(f"{args.record}: does not carry a valid record")
        used = check_record_against_catalogue(rec, cat)
        lines.append(f"{args.record}: " + ("follows the catalogue" if not used else "does NOT follow the catalogue"))
        lines += _problem_lines(used)
    _emit(args, {"catalogue": args.catalogue, "valid": not problems, "problems": [p.as_dict() for p in problems],
                 "record": args.record, "recordProblems": [p.as_dict() for p in used]}, lines)
    return EXIT_OK if not problems and not used else EXIT_PROBLEMS


def cmd_conformance(args: argparse.Namespace) -> int:
    root = Path(args.suite) if args.suite else repository_root()
    if root is None or not (root / "conformance" / "manifest.json").is_file():
        raise InputError("the test vectors were not found; give --suite PATH "
                         "(a checkout of the specification repository)")
    roles = tuple(args.role) if args.role else conformance.ROLES
    result = conformance.run(root, roles)
    lines = [f"IAP-4 {conformance.VERSION} test vectors; suite digest {result.suite_digest}"
             + ("" if result.digest_ok else "  (DIFFERS from the manifest)")]
    for r in result.roles:
        lines.append(f"  {r.role:17s} {r.total - len(r.failures)}/{r.total}" + ("" if r.passed else "  FAILED"))
        lines += [f"      {f}" for f in r.failures[:10]]
    lines += [f"  {p}" for p in result.problems]
    statement = result.statement()
    lines.append(statement or "Not every vector passed: the wording of IAP-4 section 6.1 must not be used.")
    lines.append("This is the implementer's own statement about a tool. It is not a certification.")
    _emit(args, {"suiteDigest": result.suite_digest, "digestMatchesManifest": result.digest_ok,
                 "roles": [{"role": r.role, "total": r.total, "failures": r.failures} for r in result.roles],
                 "statement": statement}, lines)
    return EXIT_OK if result.passed else EXIT_PROBLEMS


# ----------------------------------------------------------------------------- parser
def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="print JSON instead of text")
    p = argparse.ArgumentParser(
        prog="iap",
        description=f"Reference tools for the Intelligent Access Protocol (IAP) {IAP_VERSION}. "
                    "IAP is a Draft proposed by the CapaLens project: not a standard, and not part of MCP.",
        epilog="Exit codes: 0 as required; 1 a rule is broken or evidence is not verified; "
               "2 the command could not run.")
    p.add_argument("--version", action="version", version=f"iap {__version__} (IAP {IAP_VERSION})")
    sub = p.add_subparsers(dest="command", required=True, metavar="command")

    s = sub.add_parser("validate", parents=[common],
                       help="is this a valid record, catalogue or response? (IAP-1, 6, 7)")
    s.add_argument("files", nargs="+")
    s.set_defaults(func=cmd_validate)

    s = sub.add_parser("inspect", parents=[common], help="say what a file is and summarise a record, without a verdict")
    s.add_argument("file")
    s.set_defaults(func=cmd_inspect)

    s = sub.add_parser("digest", parents=[common], help="the SHA-256 of a definition as IAP-1 section 5.2 computes it")
    s.add_argument("file")
    s.add_argument("--raw", action="store_true", help="digest the bytes as they are (for a file such as SKILL.md)")
    s.set_defaults(func=cmd_digest)

    s = sub.add_parser("canon", help="print the RFC 8785 canonical form of a JSON file")
    s.add_argument("file")
    s.set_defaults(func=cmd_canon)

    s = sub.add_parser("keygen", parents=[common], help="create a signing key file and print its public key object")
    s.add_argument("--out", required=True, help="where to write the private key file (never overwritten)")
    s.add_argument("--not-before", help="timestamp from which the key is in use (default: now)")
    s.add_argument("--not-after", help="timestamp at which the key stops being in use")
    s.set_defaults(func=cmd_keygen)

    s = sub.add_parser("key-object", help="print the public key object of a private key file")
    s.add_argument("key")
    s.add_argument("--not-before")
    s.add_argument("--not-after")
    s.set_defaults(func=cmd_key_object)

    s = sub.add_parser("sign", help="validate a record and put it in a signed envelope (IAP-2)")
    s.add_argument("record")
    s.add_argument("--key", action="append", help="private key file; repeat for several signatures")
    s.add_argument("--test-seed", action="append", metavar="HEX",
                   help="sign with a published test seed (for reproducing the vectors only)")
    s.add_argument("-o", "--out", help="write the envelope here (suggested ending: .iap.dsse.json)")
    s.set_defaults(func=cmd_sign)

    s = sub.add_parser("verify", parents=[common], help="verify an envelope with the keys you accept (IAP-2)")
    s.add_argument("envelope")
    s.add_argument("--keys", action="append", required=True,
                   help="file with the key objects you have decided to accept; repeatable")
    s.add_argument("--allow-test-keys", action="store_true", help="accept the published test keys (testing only)")
    s.set_defaults(func=cmd_verify)

    idx = sub.add_parser("index", help="read or build an index (IAP-3)").add_subparsers(dest="index_command",
                                                                                         required=True)
    s = idx.add_parser("check", parents=[common], help="check an index and the files it lists")
    s.add_argument("index", help="a local index file, or an https address")
    s.set_defaults(func=cmd_index_check)
    s = idx.add_parser("build", help="build an index for the records in a directory")
    s.add_argument("directory")
    s.add_argument("--publisher", required=True, help="name of the index publisher")
    s.add_argument("--publisher-url")
    s.add_argument("--contact", help="how a checked party can reach you (IAP-7)")
    s.add_argument("--keys", action="append", help="file with the public key objects to publish; repeatable")
    s.add_argument("--updated-at")
    s.add_argument("-o", "--out")
    s.set_defaults(func=cmd_index_build)

    s = sub.add_parser("evaluate", parents=[common],
                       help="the status of evidence for your requirements, with no verdict (IAP-5)")
    s.add_argument("evidence", help="a record or an envelope")
    s.add_argument("--requirements", required=True, help="your requirements file (schemas/requirements.schema.json)")
    s.add_argument("--current", help="JSON object: definition name -> SHA-256 you computed from the access now")
    s.add_argument("--definition", action="append", metavar="NAME=PATH",
                   help="a current definition file to digest; prefix the name with raw: for raw bytes; repeatable")
    s.add_argument("--keys", action="append", help="key objects you accept, to verify an envelope; repeatable")
    s.add_argument("--allow-test-keys", action="store_true")
    s.add_argument("--superseded", action="store_true", help="you know a newer record replaces this one")
    s.add_argument("--now", help="evaluate as of this timestamp (default: now)")
    s.set_defaults(func=cmd_evaluate)

    cat = sub.add_parser("catalogue", help="read a check catalogue (IAP-6)").add_subparsers(dest="catalogue_command",
                                                                                           required=True)
    s = cat.add_parser("check", parents=[common], help="check a catalogue, and optionally a record against it")
    s.add_argument("catalogue")
    s.add_argument("--record", help="a record or envelope that names this rule set")
    s.set_defaults(func=cmd_catalogue_check)

    s = sub.add_parser("conformance", parents=[common], help="run the IAP-4 test vectors against this implementation")
    s.add_argument("--suite", help="root of a checkout of the specification repository")
    s.add_argument("--role", action="append", choices=conformance.ROLES, help="only this role; repeatable")
    s.set_defaults(func=cmd_conformance)
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    if not hasattr(args, "json"):
        args.json = False
    try:
        return int(args.func(args))
    except (InputError, SigningRefused, SigningUnavailable, keys.KeyFileError) as exc:
        print(f"iap: {exc}", file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
