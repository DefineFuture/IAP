"""Canonicalization, strict parsing, the validator and the producer helpers."""
from __future__ import annotations

import copy
import json
from typing import Any

import pytest

from iap import CanonError, check_record, definition_entry, finalize, is_valid_record, jcs, loads_strict
from iap.produce import ProducerError, to_text

from .conftest import load


def test_jcs_sorts_by_utf16_code_units_and_formats_numbers() -> None:
    assert jcs({"b": 1, "a": [1.0, 1e21, 0.000001, -0.0]}) == b'{"a":[1,1e+21,0.000001,0],"b":1}'
    assert jcs({"\U0001f600": 1, "דּ": 2}) == '{"\U0001f600":1,"דּ":2}'.encode()


@pytest.mark.parametrize("value", [2**53 + 1, float("nan"), float("inf"), {1: "a"}, object()])
def test_jcs_refuses_what_has_no_canonical_form(value: Any) -> None:
    with pytest.raises(CanonError):
        jcs(value)


def test_strict_parsing_refuses_duplicate_member_names() -> None:
    with pytest.raises(CanonError, match="duplicate member name"):
        loads_strict('{"description": "reads", "description": "deletes"}')
    assert json.loads('{"a": 1, "a": 2}') == {"a": 2}  # what an ordinary parser silently does


@pytest.mark.parametrize("text", ["9007199254740993", "NaN", "Infinity", "{", b"\xef\xbb\xbf{}", b"\xff"])
def test_strict_parsing_refuses_inexact_numbers_and_bad_text(text: str | bytes) -> None:
    with pytest.raises(CanonError):
        loads_strict(text)


def test_valid_examples_are_valid() -> None:
    for name in ("mcp-full", "mcp-minimal", "mcp-unreachable", "mcp-withdrawn", "skill"):
        assert check_record(load(f"examples/valid/{name}.json")) == []


def test_unknown_extension_members_are_ignored(full_record: dict[str, Any]) -> None:
    full_record["extensions"] = {"org.example.future": {"anything": [1, 2, 3]}}
    assert is_valid_record(full_record)


def test_a_score_makes_a_record_invalid_wherever_it_is_put(full_record: dict[str, Any]) -> None:
    for place in (full_record, full_record["checker"], full_record["findings"][0]):
        changed = copy.deepcopy(full_record)
        target = changed if place is full_record else (
            changed["checker"] if place is full_record["checker"] else changed["findings"][0])
        target["score"] = 87
        assert [p.rule for p in check_record(changed)] == ["schema"]


def test_semantic_rules_are_reported_by_number(full_record: dict[str, Any]) -> None:
    full_record["time"]["finishedAt"] = "2020-01-01T00:00:00Z"
    assert [p.rule for p in check_record(full_record)] == ["S1"]


def test_is_valid_record_never_raises_on_junk() -> None:
    for junk in (None, [], "text", 3, {}, {"iapVersion": "0.1-draft"}):
        assert is_valid_record(junk) is False


def test_definition_entry_reproduces_the_digest_in_the_examples(full_record: dict[str, Any]) -> None:
    listed = {d["name"]: d for d in full_record["subject"]["definitions"]}
    value = load("examples/definitions/query_inventory.json")
    assert definition_entry("query_inventory", listed["query_inventory"]["kind"], value) == listed["query_inventory"]
    raw = definition_entry("SKILL.md", listed["query_inventory"]["kind"], b"# skill\n")
    assert raw["digest"]["canonicalization"] == "raw-bytes"
    with pytest.raises(ValueError, match="unknown definition kind"):
        definition_entry("x", "not-a-kind", {})


def test_a_producer_outputs_nothing_that_fails(full_record: dict[str, Any]) -> None:
    assert finalize(full_record) is full_record
    assert to_text(full_record).endswith("}\n")
    del full_record["scope"]
    with pytest.raises(ProducerError) as err:
        finalize(full_record)
    assert err.value.problems[0].rule == "schema"
