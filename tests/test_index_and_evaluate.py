"""Index reader (local files and the HTTPS policy, with no network), index builder and evaluator."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from iap import evaluate, evidence_status
from iap.envelope import envelope
from iap.index import (
    FetchError,
    address_allowed,
    build_index,
    check_index,
    check_url,
    find,
    https_fetcher,
    local_fetcher,
    read_index_file,
)
from iap.schemas import schema_ok

from .conftest import load


def _site(tmp_path: Path, record: dict[str, Any], seed: bytes) -> Path:
    uuid = record["recordId"].removeprefix("urn:uuid:")
    (tmp_path / "records").mkdir()
    (tmp_path / "records" / f"{uuid}.iap.json").write_text(json.dumps(record), encoding="utf-8")
    (tmp_path / "records" / f"{uuid}.iap.dsse.json").write_text(json.dumps(envelope(record, [seed])), encoding="utf-8")
    response = load("conformance/response/valid-dispute.json")
    assert response["respondsTo"] == record["recordId"]
    (tmp_path / "records" / "dispute.iap.response.json").write_text(json.dumps(response), encoding="utf-8")
    (tmp_path / "records" / "notes.iap.json").write_text("{not json", encoding="utf-8")
    index = build_index(tmp_path, "Example Checker Team", "2026-12-01T00:00:00Z", contact="https://checker.example.org/contact")
    path = tmp_path / "iap-index.json"
    path.write_text(json.dumps(index), encoding="utf-8")
    return path


def test_a_built_index_is_valid_relative_and_passes_its_own_reader(
        tmp_path: Path, full_record: dict[str, Any], seed_a: bytes) -> None:
    path = _site(tmp_path, full_record, seed_a)
    index = json.loads(path.read_text(encoding="utf-8"))
    assert schema_ok("index", index)
    entry = index["records"][0]
    assert not entry["record"]["url"].startswith(("/", "http")) and entry["status"] == "current"
    assert [r["kind"] for r in entry["responses"]] == ["dispute"]
    result = read_index_file(path)
    assert result.ok and len(result.entries) == 1 and result.entries[0].usable
    assert result.entries[0].record == full_record and len(result.entries[0].responses) == 1
    ref = full_record["subject"]["ref"]
    assert find([result], ref["scheme"], ref["value"]) == result.entries
    assert find([result], ref["scheme"], ref["value"] + "/") == []  # character for character, no normalization


def test_a_file_changed_after_listing_is_caught_and_the_entry_discarded(
        tmp_path: Path, full_record: dict[str, Any], seed_a: bytes) -> None:
    path = _site(tmp_path, full_record, seed_a)
    record_file = next((tmp_path / "records").glob("*-*.iap.json"))
    record_file.write_text(record_file.read_text(encoding="utf-8") + " ", encoding="utf-8")
    result = read_index_file(path)
    assert result.first_rule == "X1" and not result.entries[0].usable


def test_an_entry_that_copies_wrongly_is_caught(tmp_path: Path, full_record: dict[str, Any], seed_a: bytes) -> None:
    path = _site(tmp_path, full_record, seed_a)
    index = json.loads(path.read_text(encoding="utf-8"))
    index["records"][0]["finishedAt"] = "2026-11-20T08:00:22Z"
    path.write_text(json.dumps(index), encoding="utf-8")
    assert read_index_file(path).first_rule == "X2"


def test_supersession_and_withdrawal_show_in_a_built_index(tmp_path: Path, full_record: dict[str, Any]) -> None:
    newer = json.loads(json.dumps(full_record))
    newer["recordId"] = "urn:uuid:11111111-2222-4333-8444-555555555555"
    newer.setdefault("relations", {})["supersedes"] = full_record["recordId"]
    newer["time"].update(startedAt="2026-11-25T08:00:00Z", finishedAt="2026-11-25T08:00:21Z",
                         validUntil="2027-02-23T08:00:21Z")
    for name, rec in (("old", full_record), ("new", newer)):
        (tmp_path / f"{name}.iap.json").write_text(json.dumps(rec), encoding="utf-8")
    index = build_index(tmp_path, "T", "2026-12-01T00:00:00Z")
    assert schema_ok("index", index)
    by_id = {e["recordId"]: e for e in index["records"]}
    assert by_id[full_record["recordId"]]["status"] == "superseded"
    assert by_id[full_record["recordId"]]["supersededBy"] == newer["recordId"]
    assert by_id[newer["recordId"]]["status"] == "current"
    # a withdrawn record keeps its entry and says so: withdrawal is never done by deleting the file
    gone = tmp_path / "gone"
    gone.mkdir()
    (gone / "w.iap.json").write_text(json.dumps(load("examples/valid/mcp-withdrawn.json")), encoding="utf-8")
    withdrawn = build_index(gone, "T", "2026-12-01T00:00:00Z")
    assert schema_ok("index", withdrawn) and [e["status"] for e in withdrawn["records"]] == ["withdrawn"]


def test_local_reading_never_reaches_the_network(tmp_path: Path) -> None:
    fetch, _ = local_fetcher(tmp_path / "iap-index.json")
    with pytest.raises(FetchError, match="only reads local files"):
        fetch("https://checker.example.org/x.iap.json", 100)
    (tmp_path / "big.json").write_bytes(b"x" * 11)
    with pytest.raises(FetchError, match="larger than the limit"):
        fetch("big.json", 10)


@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.5", "192.168.1.1", "172.16.0.1", "169.254.169.254",
                                     "100.64.0.1", "0.0.0.0", "::1", "fe80::1", "fc00::1", "::ffff:10.0.0.1",
                                     "224.0.0.1", "not-an-address"])
def test_internal_addresses_are_refused(address: str) -> None:
    assert address_allowed(address) is False


@pytest.mark.parametrize("address", ["93.184.216.34", "2606:2800:220:1:248:1893:25c8:1946"])
def test_public_addresses_are_allowed(address: str) -> None:
    assert address_allowed(address) is True


@pytest.mark.parametrize("url", ["http://checker.example.org/iap.json", "file:///etc/passwd", "ftp://x/y",
                                 "https://user:secret@checker.example.org/iap.json", "https:///nohost"])
def test_only_plain_https_addresses_are_fetched(url: str) -> None:
    with pytest.raises(FetchError):
        check_url(url)


def test_a_name_that_resolves_inside_is_refused_before_any_connection() -> None:
    fetch = https_fetcher(resolve=lambda host, port: ["10.1.2.3"])
    with pytest.raises(FetchError, match="internal, loopback or link-local"):
        fetch("https://checker.example.org/.well-known/iap.json", 1000)
    mixed = https_fetcher(resolve=lambda host, port: ["93.184.216.34", "127.0.0.1"])
    with pytest.raises(FetchError, match="internal, loopback or link-local"):
        mixed("https://checker.example.org/.well-known/iap.json", 1000)


def test_an_index_with_too_many_entries_is_refused(root: Path) -> None:
    index = load("conformance/index/valid-checker.json")
    index["records"] = index["records"][:1] * 1001
    fetch, base = local_fetcher(root / "conformance" / "index" / "valid-checker.json")
    result = check_index(index, fetch, base)
    assert result.first_rule in ("schema", "limit") and result.entries == []  # refused before anything is fetched


# ----------------------------------------------------------------------------- evaluator
def _case(name: str) -> dict[str, Any]:
    case: dict[str, Any] = load(f"conformance/evaluate/{name}.json")
    return case


def test_the_order_of_the_status_tests_is_fixed(full_record: dict[str, Any]) -> None:
    case = _case("current")
    profile = dict(case["profile"], requireSignature=True)
    withdrawn = load("examples/valid/mcp-withdrawn.json")
    kw: dict[str, Any] = {"now": case["now"], "current": {}}
    assert evidence_status(withdrawn, profile, valid=False, **kw)[0] == "invalid"
    assert evidence_status(withdrawn, profile, **kw)[0] == "unverified"
    assert evidence_status(withdrawn, profile, verified=True, superseded=True, **kw)[0] == "withdrawn"
    assert evidence_status(full_record, profile, verified=True, superseded=True, **kw)[0] == "superseded"
    assert evidence_status(full_record, profile, verified=True, **kw)[0] == "stale"


def test_evidence_that_is_not_current_answers_nothing(full_record: dict[str, Any]) -> None:
    case = _case("current")
    changed = dict(case["current"], query_inventory="0" * 64)
    got = evaluate(full_record, case["profile"], now=case["now"], current=changed)
    assert got["status"] == "stale" and "query_inventory" in got["statusReason"]
    assert {r["state"] for r in got["requirements"]} == {"unknown"}
    assert got["notCovered"] == full_record["scope"]["notCovered"]


def test_an_evaluation_has_no_verdict_and_fits_its_schema(full_record: dict[str, Any]) -> None:
    case = _case("current")
    got = evaluate(full_record, case["profile"], now=case["now"], current=case["current"])
    assert schema_ok("evaluation", got)
    assert set(got) == {"iapEvaluation", "recordId", "evaluatedAt", "status", "statusReason", "requirements",
                        "notCovered"}
    assert not {"verdict", "score", "level", "passed", "trusted", "result"} & set(got)
    states = {r["id"]: r["state"] for r in got["requirements"]}
    assert states["names"] == "satisfied" and states["docs"] == "unsatisfied" and states["oauth"] == "unknown"
