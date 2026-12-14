# IAP-6 — Intelligent Access Protocol: Check Catalogues

| | |
| --- | --- |
| Version | 0.1-draft (first public draft) |
| Date | 2026-11-30 |
| Editor | Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司) |
| Licence | Text: CC BY 4.0. Schemas and test vectors: Apache-2.0 |
| Schema | `schemas/catalogue.schema.json` |
| Language | Translation of the Chinese text. Where the two differ, the Chinese text governs for now (IAP-0, section 8) |

## Status of this document

This is the **first public draft**, published for comment on 15 December 2026. IAP is proposed by the CapaLens project. It is not a standard adopted by any standards body, and it is not part of MCP. Maturity stages and the change process are in IAP-0.

## Abstract

A record says "check TOOL-NAMES-UNIQUE: pass". Whether that sentence means anything depends on whether the reader can find out what the check actually looked at.

This document specifies how a checker publishes its rule set as a data file, called a **check catalogue**: which checks it contains, which property each one looks at, by which method, and which outcomes it can give. With a catalogue a record can be re-checked, and records from different times and different checkers can be compared.

A catalogue describes checks, not checked subjects. It contains no judgement of any access.

## 1. Conventions

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY in this document are to be interpreted as described in RFC 2119 and RFC 8174 when, and only when, they appear in capitals.

Sections 3 to 8 are normative.

## 2. Terms

This document uses the terms of IA-1 and IAP-1. In addition:

| Term | Meaning |
| --- | --- |
| Rule set | The set of checks one checker uses, with an identifier and a version |
| Check catalogue | One version of one rule set, written as a data file; below, "catalogue" |
| Word list | A list of words, or similar data, that a heuristic check reads |

## 3. The catalogue

### 3.1 Structure

| Member | Required | Content |
| --- | --- | --- |
| `iapCatalogue` | Yes | The version of this document, currently `"0.1-draft"` |
| `ruleSet` | Yes | The `id` and `version` of the rule set |
| `publisher` | Yes | The party that publishes this catalogue: `name`, and optionally `url` |
| `updatedAt` | Yes | The date of the catalogue |
| `language` | No | The language of the text in the catalogue (BCP 47) |
| `checks` | Yes | The list of checks, at least one; section 4 |
| `wordLists` | No | The list of word lists; section 5 |

One catalogue corresponds to **one** version of a rule set. A new version of the rule set gets a new catalogue; the old catalogue is kept.

### 3.2 Immutability

Once a catalogue is published, its content MUST NOT change. Records refer to a catalogue by a digest (section 7); a changed catalogue no longer matches.

## 4. Checks

### 4.1 Members

| Member | Required | Content |
| --- | --- | --- |
| `id` | Yes | The identifier of the check, unique within a catalogue |
| `title` | Yes | A short name |
| `statement` | Yes | One sentence: which property a "pass" of this check means was observed |
| `appliesTo` | Yes | The form codes it applies to (IA-1 section 4) |
| `method` | Yes | The method: `deterministic`, `heuristic`, `model`, `manual` |
| `outcomes` | Yes | The outcomes this check can give |
| `invokes` | No | Whether running the check calls a tool, operation or command of the access |
| `specRef` | No | The specification it rests on, and how strongly that text requires the property |
| `since` | Yes | The version of the rule set that introduced the check |
| `deprecated` | No | Deprecated: from which version, why, and which check replaces it |
| `sameAs` | No | Checks of other rule sets that the publisher declares equivalent |

### 4.2 How to write `statement`

`statement` MUST be something that can be observed to hold or not to hold, such as "no two tools in the list share a name". It MUST NOT be an evaluative phrase such as "the tools are well designed".

From `statement` alone, a reader should know what a "pass" shows and what it does not.

### 4.3 The method decides the outcomes

| Method | Can give | Remark |
| --- | --- | --- |
| `deterministic` | All five outcomes | The same input gives the same result |
| `heuristic` | Not `fail` | A screen by features of text; it gives false alarms |
| `model` | Not `fail` | The judgement of a language model; the same input may give different results |
| `manual` | All five outcomes | Checked by a person, who signs |

A heuristic screen and a language model MUST NOT give `fail`. What they find is a candidate, written `review`, for a person to look at. A catalogue that lists `fail` among the `outcomes` of either method is invalid.

This rule is not a technical limit but a division of labour: letting a method that errs conclude "fail" on its own is unfair to the checked party and leads readers to overrate its certainty. Reaching "fail" takes a deterministic check, or a person who signs.

### 4.4 Stable identifiers

- The identifier of a check, once published, MUST NOT be put to another use.
- When the property a check looks at changes, a new identifier MUST be used and the old one marked as deprecated.
- A change of wording that does not change the property looked at MAY keep the identifier.

In this way, findings with the same rule set and the same identifier in two records look at the same property.

### 4.5 `sameAs`

Different checkers may each have a check that looks at the same property. `sameAs` lets the publisher of a catalogue declare that equivalence.

`sameAs` is a statement of the publisher. A consumer MAY treat the two checks as one on its strength, and MAY decline to. This version does not say how such an equivalence is verified.

## 5. Word lists

A heuristic check often reads a list of words, for example "common ways of telling a model to ignore its instructions". A catalogue MAY list such data under `wordLists`: an identifier, a name, an address, and the SHA-256 of the file.

A checker SHOULD publish its word lists, for two reasons: others can reproduce its screens, and a flagged party can learn which word triggered the flag and respond accordingly.

Some will worry that a public word list makes evasion easier. It does. But a secret word list makes every "review" impossible to contest, and that costs more. A heuristic screen only gives candidates in any case.

A checker that chooses not to publish a word list MUST still list its identifier and name in the catalogue, and MUST NOT present, in a record, results that depend on it as open to independent re-checking.

## 6. Semantic rules

A schema cannot express the following rules. A catalogue MUST satisfy all of them.

| Number | Rule |
| --- | --- |
| C1 | The `id` values of the checks in one catalogue are all different |
| C2 | `deprecated.replacedBy` is the `id` of another check of this catalogue |
| C3 | `sameAs` does not point at the same check of this rule set |

## 7. How a record refers to a catalogue

The `checker.ruleSet` of a record holds the `id` and `version` of the rule set, and SHOULD hold:

- `url`: the address of the catalogue;
- `digest`: the digest of the bytes of the catalogue file.

A record that gives `digest` is said to be bound to its catalogue. A consumer that obtains the catalogue MUST check the digest.

A record and the catalogue it uses MUST agree:

| Number | Rule |
| --- | --- |
| K1 | The `id` and `version` of the record's rule set equal those of the catalogue |
| K2 | The `checkId` of every finding of the record is in the catalogue |
| K3 | For a machine-checked finding, `method` equals that of the check in the catalogue |
| K4 | For a machine-checked finding, `outcome` is among the outcomes the catalogue lists for the check |
| K5 | The form of the record is among the `appliesTo` of the check, unless the outcome is `skip` |

K3 and K4 bind only machine-checked findings. A human-verified finding can concern any check: a person may review a candidate flagged by a heuristic check and, signing for it, give "pass" or "fail".

A checker MUST NOT use, in a record, a check that is not in the catalogue. A catalogue is the checker's public commitment to "this is what I check"; a record cannot go beyond it.

## 8. Publication

A catalogue is published as a static file. A checker SHOULD list each of its catalogues under `catalogues` in its own index (IAP-3), with address and SHA-256.

The file name SHOULD contain the identifier and version of the rule set, for example `example-rules-2026.11.json`.

## 9. There is no common list of checks

This specification defines no list of checks that every checker must use.

The reason: what should be checked depends on the form, on the version of the protocol and on what each party cares about, and it changes quickly. A list written into a specification would soon be out of date, and would become an admission standard in practice. This specification only says **how a check is described**, so that anyone's checks can be read, compared and cited by others.

Once several checkers have, in practice, come to agree on certain checks, they can point at each other with `sameAs`, or propose a shared catalogue by the process of IAP-0.

## 10. Security considerations

**A catalogue can be written to look good.** `statement` is written by the checker. It says "what was looked at"; it does not guarantee that the implementation of the check does so. What can be re-checked is this: the rules are public, the input is public (definitions have digests), and others can do it again.

**Changing rules quietly.** If rules change while the version does not, one identifier looks at different things before and after. Sections 3.2 and 4.4 forbid that; a record binds its catalogue by a digest, so a change can be detected.

**A model's judgement cannot be reproduced.** A check whose method is `model` may give different results for the same input. The method is stated in the catalogue precisely so that readers know.

**Checks that call.** A check whose `invokes` is true actually calls a capability of the access and may have consequences. A checker MUST obtain the corresponding authorisation before running such a check. This specification does not say how authorisation is given.

## 11. Examples (informative)

A complete catalogue is in `examples/catalogue/`; invalid catalogues, and catalogues a record does not follow, are in `conformance/catalogue/`. All examples are fictional.

One check:

```json
{
  "id": "DESC-SUSPICIOUS-INSTRUCTION",
  "title": "No instruction-like wording in descriptions",
  "statement": "The description holds no wording from the public word list of instruction overrides.",
  "appliesTo": ["mcp"],
  "method": "heuristic",
  "outcomes": ["pass", "review", "unknown", "skip"],
  "since": "2026.09"
}
```

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1-draft | 2026-11-30 | First written |
