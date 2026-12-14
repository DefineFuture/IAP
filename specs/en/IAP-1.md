# IAP-1 — Intelligent Access Protocol: Evidence Record Data Model

| | |
| --- | --- |
| Version | 0.1-draft (first public draft) |
| Date | 2026-11-30 |
| Editor | Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司) |
| Licence | Text: CC BY 4.0. Registries and schemas: Apache-2.0 |
| Schema | `schemas/evidence-record.schema.json` (JSON Schema 2020-12) |
| Language | Translation of the Chinese text. Where the two differ, the Chinese text governs for now (IAP-0, section 8) |

## Status of this document

This is the **first public draft**, published for comment on 15 December 2026. IAP is proposed by the CapaLens project. It is not a standard adopted by any standards body, and it is not part of MCP. There is no such thing as "IAP certified" or "meets the IAP standard". Maturity stages and the change process are in IAP-0.

## Abstract

This document specifies the structure of an **evidence record**: which version of which subject a check was about; who made it, by which method, at what time; what was observed; and what was not looked at.

It does not specify the signing envelope (IAP-2), discovery and transport (IAP-3), what a consumer does with a record (IAP-5), check catalogues (IAP-6), or responses and disclosure (IAP-7). It specifies no way of calling anything and no method of scoring. The principles of the whole set are in the overview (IAP).

## 1. Conventions

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY in this document are to be interpreted as described in RFC 2119 and RFC 8174 when, and only when, they appear in capitals.

Sections 3 to 9 are normative. Examples, and everything from section 10 on, are informative.

Where the schema and this text differ, the schema governs and the text is in error.

## 2. Terms

This document uses the terms of IA-1. In addition:

| Term | Meaning |
| --- | --- |
| Evidence record | The complete record of one check; below, "record" |
| Checker | The party that checks and issues the record |
| Consumer | A person or program that reads a record and makes its own decision |
| Check | One examination against one requirement, identified by a `checkId` |
| Finding | The result of one check for one subject |
| Condition | A requirement a consumer cares about, whose state rests on findings |
| Supplementary declaration | A publisher's statement about an access that existing description formats do not carry |

## 3. The record

### 3.1 Format

A record is a JSON object encoded in UTF-8. It MUST pass the schema and satisfy the semantic rules of section 8.

### 3.2 Members

| Member | Required | Content |
| --- | --- | --- |
| `iapVersion` | Yes | The version of this document, currently `"0.1-draft"` |
| `recordId` | Yes | The record identifier, a UUID of the form `urn:uuid:…` |
| `language` | No | The language of the free text in the record, a BCP 47 tag such as `zh-CN` or `en` |
| `subject` | Yes | The subject that was checked; section 4 |
| `checker` | Yes | The checker, its tool and its rule version; section 4.1 |
| `scope` | Yes | The scope of the check; section 6.4 |
| `time` | Yes | When the check started and ended, and optionally until when it holds |
| `findings` | Yes | Findings, at least one; section 6 |
| `conditions` | No | Conditions; section 7.1 |
| `declarations` | No | Supplementary declarations; section 7.2 |
| `relations` | No | Relations to other records; section 7.3 |
| `attestations` | No | Attestations by others; section 7.4 |
| `extensions` | No | Extensions; section 9 |

A record MUST NOT have top-level members other than these.

### 3.3 No score and no grade

A record MUST NOT contain any member that merges several findings into one conclusion, including a score, grade, rating, star count, badge, or a "trusted" or "certified" mark. Such content MUST NOT be placed in `extensions` either.

A consumer MAY judge the findings by its own policy; that judgement is not part of the record and MUST NOT be presented in the name of this specification.

## 4. The subject and the checker

`subject` says who was checked.

| Member | Required | Content |
| --- | --- | --- |
| `ref` | Yes | A reference object as in IA-1 section 7.2 |
| `form` | Yes | A form code as in IA-1 section 4 |
| `name` | No | A name for people to read |
| `version` | Yes | The version that was checked, or why it is unknown |
| `publisher` | No | The publisher's name, and whether it published officially: `yes`, `no`, `unknown` |
| `definitions` | Yes | Digests of the definitions that were read; section 5 |
| `definitionsUnreadReason` | Conditional | Why no definition was read; section 5.4 |

`version` MUST be one of:

- `{"value": "…"}`: the version the subject itself reports;
- `{"unknownReason": "…"}`: the subject reports no version; the reason is stated.

A checker MUST NOT guess a version, and MUST NOT put a check date, a commit identifier or the like in place of a version the subject does not report.

The value of `publisher.official` is the checker's record, not a warrant of the publisher's identity. When it cannot be confirmed it MUST be `unknown`.

### 4.1 The checker

`checker` says who checked.

| Member | Required | Content |
| --- | --- | --- |
| `name` | Yes | The checker's name |
| `tool` | Yes | The `name` and `version` of the tool used |
| `ruleSet` | Yes | The `id` and `version` of the rule set; it SHOULD also give the `url` and `digest` of its catalogue (IAP-6 section 7) |
| `contact` | No | How to reach the checker, so that the checked party can respond (IAP-7) |
| `relationship` | No | Its relationship to the publisher of the checked access: `independent`, `commissioned`, `self` |

A checker SHOULD give `contact` and `relationship`. `relationship` states a fact; it is not a grade, and all three relationships are allowed (IAP-7 section 4.4).

## 5. Definition digests

### 5.1 Purpose

A definition digest binds evidence to "the description as it was read at the time". Any change to a definition changes its digest, which tells a consumer whether earlier evidence is still about the current definition.

### 5.2 Computation

Each item of `definitions` has three members:

| Member | Content |
| --- | --- |
| `kind` | The kind of definition, such as `mcp-tool`, `openapi-document`, `agent-card`, `skill-definition` |
| `name` | The name of the definition, unique within a record |
| `digest` | A digest object |

A digest object has `alg`, `value` and `canonicalization`:

- `alg` can currently only be `sha-256`.
- `value` is a string of 64 lowercase hexadecimal characters.
- `canonicalization` says what the digest was computed over:
  - `RFC8785`: the bytes of the definition, taken as a JSON value and canonicalized according to RFC 8785;
  - `raw-bytes`: the bytes of the definition file as they are, for definitions that are not JSON.

For `mcp-tool`, the JSON value that is canonicalized MUST be the complete object of that tool as the server returns it in its tool list, including name, description, input and output schema and annotations. A checker MUST NOT remove any member before computing.

RFC 8785 treats every number as an IEEE 754 double. When a definition contains an integer that a double cannot represent exactly (for example 2^53 + 1), a checker MUST NOT round it and compute, because two different integers would then give one digest. It MUST issue no digest for that definition and say so in `scope.notCovered`. Test vectors for canonicalization are in IAP-4.

### 5.3 Comparison

When two records give different digests for a definition of the same name, the definition has changed. A consumer SHOULD treat findings about the old digest as needing another look, not as a pass or a fail.

A change of definition does not in itself mean anything is wrong.

### 5.4 When no definition was read

Sometimes a check can read no definition at all, for example because the endpoint does not answer or asks for a login first. Such a check is still a true observation and MAY be issued as a record. In that case:

- `definitions` MUST be an empty array;
- `definitionsUnreadReason` MUST be given, with the reason;
- a finding MUST NOT carry a `target`.

When `definitions` is not empty, `definitionsUnreadReason` MUST NOT appear.

Such a record binds to no definition. A consumer MUST NOT treat it as evidence about any particular definition.

## 6. Findings

### 6.1 Members

Each item of `findings`:

| Member | Required | Content |
| --- | --- | --- |
| `checkId` | Yes | The identifier of the check |
| `title` | No | A short description of the check |
| `target` | No | The name of the definition it concerns; absent when it concerns the whole subject |
| `source` | Yes | The source of the evidence; section 6.2 |
| `method` | Yes | The method: `deterministic`, `heuristic`, `model`, `manual` |
| `outcome` | Yes | The outcome; section 6.3 |
| `reason` | Conditional | The reason for the outcome |
| `specRef` | No | The specification it rests on: title, address, section, and how strongly that text requires the property, as `requirement` (`must`, `should`, `informative`) |
| `evidence` | Conditional | Evidence items, each with a `summary` and optionally a `digest` or `url` |
| `verifiedBy` | Conditional | The name or identifier of the person who verified |
| `disclosure` | Conditional | A note that details are withheld for the time being; IAP-7 section 6 |

### 6.2 Sources of evidence

| Code | Meaning |
| --- | --- |
| `documentation-reviewed` | Reviewed item by item against official documentation |
| `machine-checked` | Detected by a program |
| `human-verified` | Verified by a person, who signs for it |

A publisher's own statement is not a finding and MUST NOT appear in `findings`. It belongs to the supplementary declarations (section 7.2).

Findings from different sources MUST be listed separately. A checker MUST NOT merge them into one.

`specRef.requirement` says how strong the wording of the cited text is. It is not a judgement of the subject and MUST NOT be used to rank findings.

### 6.3 Outcomes

| Code | Meaning |
| --- | --- |
| `pass` | The property was observed this time |
| `fail` | The opposite was observed this time |
| `review` | A candidate found by screening, for a person to look at |
| `unknown` | It could not be determined |
| `skip` | The check does not apply to this subject |

Rules:

1. When `method` is `heuristic` (a screen) or `model` (the judgement of a language model), `outcome` MUST NOT be `fail`. A candidate they find is written `review`; when they could not run, `unknown`; when they do not apply, `skip`. To reach `fail` takes a deterministic check, or a person who signs.
2. When `outcome` is `unknown` or `skip`, a `reason` MUST be given.
3. When `outcome` is `fail` or `review`, at least one item of `evidence` MUST be given.
4. When `source` is `human-verified`, `method` MUST be `manual` and `verifiedBy` MUST be given.
5. When `source` is `machine-checked`, `method` MUST NOT be `manual`. A check that used a language model MUST state `model` as its method and MUST NOT state `deterministic` or `heuristic`.
6. A check the checker did not run MUST NOT be written as `pass`, `fail` or `skip`. It either does not appear, or is listed in `scope.notCovered`.

A `pass` speaks only of this observation of this item. It does not extend to other checks, other versions, or later times.

### 6.4 Scope

`scope` says what this check looked at and what it did not.

| Member | Required | Content |
| --- | --- | --- |
| `covered` | Yes | What the check covered, at least one item |
| `notCovered` | Yes | What the check did not cover, at least one item |
| `invokedCapabilities` | Yes | Whether the check actually called a tool, operation or command of the subject |
| `conditionsOfCheck` | No | The account, environment, region and similar conditions of the check |

`notCovered` MUST NOT be empty. No check covers everything.

When `invokedCapabilities` is `false`, the record MUST NOT be presented as the result of functional testing.

### 6.5 Time

`time.startedAt` and `time.finishedAt` are the start and end of the check, in RFC 3339 format, in UTC, to the second, for example `2026-11-20T08:00:21Z`.

`time.validUntil` is optional: the date by which the checker suggests checking again. Passing that date does not turn results into failures; it only means the subject SHOULD be checked again.

## 7. Conditions, declarations, relations and attestations

### 7.1 Conditions

A condition translates findings into a question a consumer cares about. Each item of `conditions`:

| Member | Required | Content |
| --- | --- | --- |
| `id` | Yes | The identifier of the condition |
| `statement` | Yes | The condition in words, such as "supports OAuth" |
| `state` | Yes | `met`, `unmet`, `unknown` |
| `basis` | Conditional | The `checkId` values that support the state |
| `reason` | Conditional | Why the state is unknown |

Rules:

1. When `state` is `met` or `unmet`, a non-empty `basis` MUST be given.
2. When `state` is `unknown`, a `reason` MUST be given.
3. When `state` is `met`, every finding the `basis` points to MUST be `pass`.
4. A condition that no finding supports MUST be `unknown`. A supplementary declaration MUST NOT serve as `basis`.

### 7.2 Supplementary declarations

Existing description formats do not carry some information that is needed before connecting, such as side effects, data categories and required permissions. A record MAY carry, in `declarations`, what the publisher states about them.

| Member | Required | Content |
| --- | --- | --- |
| `about` | Yes | The name of the definition it concerns; `"*"` for the whole subject |
| `source` | Yes | Always `self-declared` |
| `declaredBy` | Yes | The party that makes the declaration |
| `actions` | No | Action codes as in IA-1 section 5 |
| `sideEffects` | No | Side effects |
| `dataCategories` | No | The categories of data involved |
| `requiredPermissions` | No | The permissions required |
| `requiresConfirmation` | No | Whether it declares that user confirmation is needed |
| `returnsExternalContent` | No | Whether it declares that results may contain outside content the publisher does not control |
| `sendsDataExternally` | No | Whether it declares that data given to it may leave the publisher's systems |

Each declaration MUST have at least one of the optional members.

A declaration is a statement, not an observation. A consumer MUST NOT treat a declaration as a finding. A checker that has checked a declaration SHOULD write that check as a finding.

### 7.3 Relations

`relations.supersedes` gives the identifier of the older record this one replaces. The replaced record MUST NOT be deleted or altered; it still says what was the case then.

`relations.withdrawn` means the checker withdraws this record; it holds the time `at` and a `reason`. A withdrawn record SHOULD NOT be relied on any more. How to correct and withdraw is in IAP-7 section 5.

### 7.4 Attestations

The checked access or its publisher may hold certificates, audit reports or test reports issued by other bodies. A record MAY refer to them in `attestations`.

| Member | Required | Content |
| --- | --- | --- |
| `title` | Yes | The name of the attestation |
| `issuer` | Yes | The body that issued it |
| `scope` | Yes | What it covers, in the issuer's own words |
| `standard` | No | The standard it rests on |
| `validFrom`, `validUntil` | No | Its period of validity |
| `url` | No | Where it can be looked up |

A reference is not a verification. The record merely states "such an attestation exists"; the checker has not checked that it is genuine or current, unless a finding says so.

- An attestation MUST NOT serve as the `basis` of a condition.
- The scope of an attestation often differs from the scope of this record's check. A consumer MUST NOT take the two for the same thing.
- A reference MUST NOT carry this record's opinion of the attestation.

## 8. Semantic rules

A schema cannot express the following rules. A record MUST satisfy all of them.

| Number | Rule |
| --- | --- |
| S1 | `time.finishedAt` is not earlier than `time.startedAt` |
| S2 | Every value in the `basis` of a condition is the `checkId` of a finding of this record |
| S3 | The `target` of a finding is the `name` of an item of `subject.definitions` |
| S4 | `relations.supersedes` is not this record's own `recordId` |
| S5 | The combination of `checkId`, `target`, `source` and `verifiedBy` is unique within a record. When two reviewers each have a result for one item, both results are kept |
| S6 | For a condition whose state is `met`, every finding its `basis` points to is `pass` |
| S7 | The `about` of a supplementary declaration is `"*"` or the `name` of an item of `subject.definitions` |
| S8 | When `time.validUntil` is present, it is later than `time.finishedAt` |
| S9 | The `name` values in `subject.definitions` are all different |

## 9. Extensions

`extensions` is an object whose member names MUST be namespaces in reverse-domain form, such as `com.example.runner`.

- A consumer that meets an extension it does not know MUST ignore it, and MUST keep it unchanged when it passes the record on.
- An extension MUST NOT change the meaning of a member this document specifies.
- An extension MUST NOT carry anything section 3.3 forbids.

Apart from `extensions`, the objects of a record in 0.x versions accept no members that are not specified.

## 10. Security considerations

**A record is not a warrant.** A record says what the checker saw at some time. It does not guarantee that the subject is safe, nor that the subject will not change.

**A record can be false.** An unsigned record cannot show whom it comes from. Even a signed one (IAP-2) shows only origin and integrity, not that its content is true. A consumer SHOULD decide how much a record weighs by who the checker is.

**The checked subject may aim at the checker.** Text in a definition may have been written to mislead a checking program or a reviewer. A checker SHOULD treat what it reads as untrusted data.

**Passing a screen does not mean nothing is wrong.** A heuristic screen reads features of text. Text written to evade it may pass, and harmless text may be flagged.

**A language model's judgement cannot be reproduced.** For the same input a model may give different results, and it may be misled by the text it reads. So it can only raise candidates, and its method must be marked `model`.

**Evidence items may contain sensitive content.** A checker MUST NOT put keys, tokens, personal information or restricted business data into a record. Being open to re-checking is no reason to leak such content.

**Digests can be replayed.** A record about an old definition is still a valid record. A consumer MUST recompute the digests of the current definitions and compare; it cannot only look at whether a record exists.

## 11. Privacy considerations

- `verifiedBy` MAY be an identifier instead of a name.
- `scope.conditionsOfCheck` should not contain an account that identifies a person.
- An identifier may contain an internal host name or path. Before a record is made public it SHOULD be confirmed that it reveals nothing unpublished.

## 12. Registry considerations

This document uses the codes registered for IA-1: forms, actions, outcomes, condition states, evidence sources, methods, identifier schemes, definition kinds and checker relationships. New codes are added by the process of IAP-0.

Agreed paths are specified in IAP-3.

## 13. Examples (informative)

Complete examples are in `examples/valid/`; invalid examples, and why each is refused, are in `examples/invalid/manifest.json`. All examples are fictional.

A minimal record:

```json
{
  "iapVersion": "0.1-draft",
  "recordId": "urn:uuid:5b0c2a1e-6d7f-4c3a-9e2b-1f0a8d4c7b61",
  "subject": {
    "ref": {"scheme": "url", "value": "https://inventory.example.com/mcp"},
    "form": "mcp",
    "version": {"value": "2.3.1"},
    "definitions": [
      {"kind": "mcp-tool", "name": "query_inventory",
       "digest": {"alg": "sha-256", "value": "(64 hexadecimal characters)", "canonicalization": "RFC8785"}}
    ]
  },
  "checker": {
    "name": "Example Checker Team",
    "tool": {"name": "example-ia-checker", "version": "0.3.0"},
    "ruleSet": {"id": "example-rules", "version": "2026.11"}
  },
  "scope": {
    "covered": ["Handshake and tool list"],
    "notCovered": ["No tool was called"],
    "invokedCapabilities": false
  },
  "time": {"startedAt": "2026-11-20T08:00:00Z", "finishedAt": "2026-11-20T08:00:21Z"},
  "findings": [
    {"checkId": "TOOL-NAMES-UNIQUE", "source": "machine-checked", "method": "deterministic", "outcome": "pass"}
  ]
}
```

## Appendix A. Correspondence with capalens-ia-check reports (informative)

The JSON report of capalens-ia-check (`capalens-ia-check.report/1`) is not an IAP record. The tool has a separate export that writes one check as a record of this document. The table was checked item by item against the tool's report schema and its export code (22 November 2026; on a local branch, not released).

| IAP-1 | Source in the tool | Remark |
| --- | --- | --- |
| `subject.ref` | The target address; for a local file, given by the user | A local path has no global identifier. Without one from the user the tool issues no record |
| `subject.form` | The kind of target | mcp→`mcp`, openapi→`web_api`, agent-card→`a2a`, skill→`skill` |
| `subject.version` | The version the subject itself reports | The reason when none is reported; the Agent Skills format has no version field |
| `subject.definitions` | The definitions read during the check | Tools, prompts and resources of MCP by RFC 8785; OpenAPI documents, Agent Cards and `SKILL.md` by their bytes |
| `definitionsUnreadReason` | The endpoint does not answer, asks for a login, and the like | Section 5.4 |
| `checker.name` | Given by the user | The tool does not guess who is checking |
| `checker.ruleSet` | The check catalogue, versioned with the tool | |
| `findings[].outcome` | Five outcomes | The same values |
| `findings[].method` | The level of the check | `heuristic` for checks of level heuristic, otherwise `deterministic` |
| `findings[].source` | — | Always `machine-checked` |
| `findings[].specRef` | The specification each check cites, and its level | must and should as they are; heuristic and info as `informative` |
| `findings[].evidence` | The message and evidence of the result | Always present for `fail` and `review` |
| `scope.notCovered` | Given per kind of target, plus definitions that could not be digested | |
| `scope.invokedCapabilities` | — | Always `false`: the tool calls no capability |
| `scope.conditionsOfCheck` | Whether requests carried credentials, or the target was a local file | |
| `time.validUntil` | None | The tool suggests no re-check date |
| `conditions`, `declarations` | None | The tool observes; it draws no conclusion and carries no publisher statement |
| Signature (IAP-2) | None | The tool does not sign; it only verifies |

Three things found and corrected during that check:

1. The digest of tool definitions in the tool's own report is not strict RFC 8785 (member names sorted by code point, numbers written the Python way). The two give the same result for common definitions and differ for member names with characters outside the basic plane and for floating-point numbers. An exported record recomputes by RFC 8785 and does not reuse the report's value.
2. This document first said a heuristic check could give only `pass` or `review`. A real heuristic check can also "not apply" or "not run", so the rule became "must not give `fail`" (section 6.3, rule 1).
3. This document first required at least one definition digest. When an endpoint does not answer none can be read, yet the check is still a true observation, so section 5.4 was added.

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1-draft | 2026-11-22 | First editor's draft |
| 0.1-draft | 2026-11-22 | Revised against the implementation: a heuristic check "must not give `fail`"; section 5.4 added; `requirement` added to `specRef`; integers that cannot be represented exactly; Appendix A became a checked table |
| 0.1-draft | 2026-11-30 | First public draft: `language`; the checker's contact and relationship; binding to a rule set catalogue; the `model` method; withheld details; two more declarations; attestations; S5 now keeps the results of two reviewers |
