"""The command line end to end: every command, its exit code and what it refuses to say."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from iap.cli import EXIT_OK, EXIT_PROBLEMS, EXIT_USAGE, kind_of, main

from .conftest import ROOT, load

pytest.importorskip("cryptography")
EX = ROOT / "examples"
CONF = ROOT / "conformance"


def run(capsys: pytest.CaptureFixture[str], *argv: str | Path) -> tuple[int, str, str]:
    code = main([str(a) for a in argv])
    out = capsys.readouterr()
    return code, out.out, out.err


def test_validate_accepts_refuses_and_explains(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "validate", EX / "valid" / "mcp-full.json",
                       EX / "catalogue" / "example-rules-2026.11.json",
                       CONF / "response" / "valid-fixed.json", CONF / "dsse" / "valid-single.iap.dsse.json")
    assert code == EXIT_OK and out.count(": valid") == 4 and "says nothing about the subject" in out
    code, out, _ = run(capsys, "validate", "--json", EX / "invalid" / "finished-before-started.json")
    assert code == EXIT_PROBLEMS
    assert json.loads(out)["results"][0]["problems"][0]["rule"] == "S1"
    code, out, _ = run(capsys, "validate", CONF / "manifest.json")
    assert code == EXIT_PROBLEMS and "unrecognised" in out


def test_input_errors_exit_2_with_a_message(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, _, err = run(capsys, "validate", tmp_path / "missing.json")
    assert code == EXIT_USAGE and "cannot be read" in err
    dup = tmp_path / "dup.json"
    dup.write_text('{"a": 1, "a": 2}', encoding="utf-8")
    code, _, err = run(capsys, "validate", dup)
    assert code == EXIT_USAGE and "duplicate member name" in err


def test_files_are_recognised_by_content_not_by_name() -> None:
    assert kind_of(load("examples/valid/skill.json")) == "record"
    assert kind_of(load("conformance/dsse/valid-single.iap.dsse.json")) == "envelope"
    assert kind_of(load("conformance/index/valid-pointer.json")) == "index"
    assert kind_of(load("examples/catalogue/example-rules-2026.11.json")) == "catalogue"
    assert kind_of(load("conformance/response/valid-fixed.json")) == "response"
    assert kind_of([]) == "unknown" and kind_of({"name": "x"}) == "unknown"


def test_inspect_summarises_without_a_verdict(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "inspect", EX / "valid" / "mcp-full.json")
    assert code == EXIT_OK and "not a score" in out and "not covered" in out
    code, out, _ = run(capsys, "inspect", "--json", CONF / "dsse" / "valid-single.iap.dsse.json")
    info = json.loads(out)
    assert info["kind"] == "envelope" and "findingsByOutcome" in info and "score" not in info


def test_digest_and_canon(capsys: pytest.CaptureFixture[str]) -> None:
    record = load("examples/valid/mcp-full.json")
    want = {d["name"]: d["digest"]["value"] for d in record["subject"]["definitions"]}["query_inventory"]
    code, out, _ = run(capsys, "digest", "--json", EX / "definitions" / "query_inventory.json")
    assert code == EXIT_OK and json.loads(out) == {"alg": "sha-256", "value": want, "canonicalization": "RFC8785"}
    code, out, _ = run(capsys, "digest", "--raw", EX / "definitions" / "query_inventory.json")
    assert code == EXIT_OK and "raw-bytes" in out and want not in out


def test_keygen_sign_verify_round_trip(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    key, env, pub = tmp_path / "key.json", tmp_path / "r.iap.dsse.json", tmp_path / "accepted.json"
    code, out, _ = run(capsys, "keygen", "--json", "--out", key, "--not-before", "2026-01-01T00:00:00Z")
    assert code == EXIT_OK
    pub.write_text(out, encoding="utf-8")
    assert "seedHex" not in out
    code, _, err = run(capsys, "keygen", "--out", key)
    assert code == EXIT_USAGE and "never overwritten" in err
    assert run(capsys, "sign", EX / "valid" / "mcp-full.json", "--key", key, "-o", env)[0] == EXIT_OK
    code, out, _ = run(capsys, "verify", env, "--keys", pub)
    assert code == EXIT_OK and "verified" in out and "not that the findings are right" in out
    code, _, err = run(capsys, "sign", EX / "invalid" / "score-field.json", "--key", key)
    assert code == EXIT_USAGE and "not valid" in err
    code, out, _ = run(capsys, "key-object", key, "--not-before", "2026-01-01T00:00:00Z")
    assert code == EXIT_OK and json.loads(out) == json.loads(pub.read_text(encoding="utf-8"))


def test_verify_treats_the_published_test_keys_as_untrusted(capsys: pytest.CaptureFixture[str]) -> None:
    env, keys = CONF / "dsse" / "valid-single.iap.dsse.json", CONF / "dsse" / "keys.json"
    code, out, _ = run(capsys, "verify", env, "--keys", keys)
    assert code == EXIT_PROBLEMS and "NOT verified" in out and "published test key" in out
    code, out, _ = run(capsys, "verify", "--json", env, "--keys", keys, "--allow-test-keys")
    assert code == EXIT_OK and json.loads(out)["verified"] is True
    code, out, _ = run(capsys, "verify", "--json", CONF / "dsse" / "invalid-payload-changed.json", "--keys", keys,
                       "--allow-test-keys")
    assert code == EXIT_PROBLEMS and json.loads(out)["rule"] == "V2"


def test_sign_with_a_test_seed_reproduces_the_vector(
        capsys: pytest.CaptureFixture[str], test_keys: dict[str, Any]) -> None:
    seed = test_keys["testSeeds"]["A"]["seedHex"]
    code, out, _ = run(capsys, "sign", EX / "valid" / "mcp-full.json", "--test-seed", seed)
    assert code == EXIT_OK and json.loads(out) == load("conformance/dsse/valid-single.iap.dsse.json")


def test_index_build_and_check(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    (tmp_path / "a.iap.json").write_text((EX / "valid" / "mcp-full.json").read_text(encoding="utf-8"), encoding="utf-8")
    assert run(capsys, "index", "build", tmp_path, "--publisher", "Example Checker Team")[0] == EXIT_OK
    code, out, _ = run(capsys, "index", "check", tmp_path / "iap-index.json")
    assert code == EXIT_OK and "1 usable" in out and "not accepted automatically" in out
    code, out, _ = run(capsys, "index", "check", "--json", CONF / "index" / "invalid-sha256-mismatch.json")
    assert code == EXIT_PROBLEMS and json.loads(out)["problems"][0]["rule"] == "X1"
    code, _, err = run(capsys, "index", "check", "http://checker.example.org/iap.json")
    assert code == EXIT_USAGE and "only https" in err
    code, _, err = run(capsys, "index", "build", tmp_path / "empty-nowhere", "--publisher", "T")
    assert code == EXIT_USAGE


def test_evaluate_gives_a_status_and_no_verdict(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    case = load("conformance/evaluate/current.json")
    (tmp_path / "req.json").write_text(json.dumps(case["profile"]), encoding="utf-8")
    (tmp_path / "cur.json").write_text(json.dumps(case["current"]), encoding="utf-8")
    args = ["evaluate", EX / "valid" / "mcp-full.json", "--requirements", tmp_path / "req.json", "--now", case["now"]]
    code, out, _ = run(capsys, *args, "--json", "--current", tmp_path / "cur.json")
    got = json.loads(out)
    assert code == EXIT_PROBLEMS  # one requirement is unsatisfied, one unknown: not everything is satisfied
    assert got == case["expect"]
    code, out, _ = run(capsys, *args, "--definition", f"query_inventory={EX / 'definitions' / 'query_inventory.json'}",
                       "--definition", f"adjust_inventory={EX / 'definitions' / 'adjust_inventory.json'}")
    assert "evidence status: current" in out and "no overall verdict" in out
    code, out, _ = run(capsys, *args)  # the consumer read no current definition: the record cannot be matched
    assert "evidence status: stale" in out and code == EXIT_PROBLEMS
    code, _, err = run(capsys, "evaluate", EX / "valid" / "mcp-full.json",
                       "--requirements", EX / "valid" / "skill.json")
    assert code == EXIT_USAGE and "not a valid requirements file" in err


def test_catalogue_check(capsys: pytest.CaptureFixture[str]) -> None:
    cat = EX / "catalogue" / "example-rules-2026.11.json"
    code, out, _ = run(capsys, "catalogue", "check", cat, "--record", EX / "valid" / "mcp-full.json")
    assert code == EXIT_OK and "follows the catalogue" in out
    code, out, _ = run(capsys, "catalogue", "check", "--json", CONF / "catalogue" / "use-other-method.json",
                       "--record", EX / "valid" / "mcp-full.json")
    assert code == EXIT_PROBLEMS and json.loads(out)["recordProblems"][0]["rule"] == "K3"
    code, out, _ = run(capsys, "catalogue", "check", CONF / "catalogue" / "invalid-duplicate-id.json")
    assert code == EXIT_PROBLEMS and "C1" in out


def test_conformance_command(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "conformance", "--role", "validator", "--role", "evaluator")
    assert code == EXIT_OK and "36/36" in out and "not a certification" in out
    code, out, _ = run(capsys, "conformance", "--json")
    payload = json.loads(out)
    assert code == EXIT_OK and len(payload["roles"]) == 7 and payload["digestMatchesManifest"] is True


def test_version_and_help(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        main(["--version"])
    assert stop.value.code == 0 and "0.1-draft" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main(["--help"])
    assert "not a standard" in capsys.readouterr().out
