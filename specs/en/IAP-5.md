# IAP-5 — Intelligent Access Protocol: Consumer Processing Model

| | |
| --- | --- |
| Version | 0.1-draft (first public draft) |
| Date | 2026-11-30 |
| Editor | Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司) |
| Licence | Text: CC BY 4.0. Schemas and test vectors: Apache-2.0 |
| Schemas | `schemas/requirements.schema.json`, `schemas/evaluation.schema.json` |
| Language | Translation of the Chinese text. Where the two differ, the Chinese text governs for now (IAP-0, section 8) |

## Status of this document

This is the **first public draft**, published for comment on 15 December 2026. IAP is proposed by the CapaLens project. It is not a standard adopted by any standards body, and it is not part of MCP. Maturity stages and the change process are in IAP-0.

## Abstract

This document specifies what a consumer does with an evidence record once it has one: how to decide whether the evidence can still be used now, how to reach a result for each of its own requirements, and how to show the result to a person or give it to a model.

It does not specify whether the consumer should connect in the end. That decision belongs to the consumer.

## 1. Conventions

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY in this document are to be interpreted as described in RFC 2119 and RFC 8174 when, and only when, they appear in capitals.

Sections 3 to 8 are normative.

## 2. Terms

This document uses the terms of IA-1, IAP-1, IAP-2 and IAP-3. In addition:

| Term | Meaning |
| --- | --- |
| Consumer | A person, an AI client or a policy system that reads records and decides |
| Evidence status | The state one record is in, at one moment, for one consumer; section 4 |
| Requirements | What a consumer has written down that it asks of evidence; section 5 |
| Evaluation | What one record says about those requirements at one moment; section 6 |
| Presentation | Showing an evaluation to a person, or giving it to a model to read |

## 3. Order of processing

Before relying on a record, a consumer MUST do the following, in order:

1. **Validate.** Decide by IAP-1 whether it is a valid record.
2. **Verify.** When the consumer requires a signature, verify the envelope by IAP-2.
3. **Compare.** Read the access's current definitions and recompute the digest of each, as in IAP-1 section 5.2.
4. **Decide the status.** Reach the evidence status as in section 4.
5. **Evaluate.** Reach a result for each of its own requirements as in section 6.
6. **Present.** Show the result to a person or give it to a model, as in section 7.

A consumer MUST NOT skip step 3. That a record exists, is valid and is correctly signed does not show that it is about the definition at hand.

## 4. Evidence status

### 4.1 Eight statuses

| Status | Meaning |
| --- | --- |
| `invalid` | The record does not conform |
| `unverified` | The consumer requires a signature, and there is none by a key it accepts |
| `withdrawn` | The checker has withdrawn the record |
| `superseded` | The consumer knows a newer record that replaces it |
| `unbound` | The record read no definition, and so is about no definition |
| `stale` | The current definitions differ from those the record read; it needs another look |
| `expired` | Past the re-check date the checker suggested, or older than the consumer allows |
| `current` | The record is about the definitions at hand and within its period |

These eight statuses say **whether this evidence can be used by this consumer now**. They are not a judgement of the checked access. `current` does not mean the access is good; a record made of nothing but failures can be `current`.

### 4.2 Order of the tests

A consumer MUST test in the order of the table and take the first status that holds.

| Order | Condition | Status |
| --- | --- | --- |
| 1 | The record does not pass IAP-1 validation | `invalid` |
| 2 | The consumer requires a signature and the record did not pass IAP-2 verification | `unverified` |
| 3 | The record contains `relations.withdrawn` | `withdrawn` |
| 4 | The consumer holds a valid record whose `relations.supersedes` points at this one | `superseded` |
| 5 | The record's `subject.definitions` is empty | `unbound` |
| 6 | The current definitions and those in the record disagree; section 4.3 | `stale` |
| 7 | The record has a `time.validUntil` that has passed; or the consumer set a maximum age that is exceeded | `expired` |
| 8 | None of the above | `current` |

### 4.3 What counts as disagreement

The name and digest of each definition in the record are compared with what the consumer reads now. Any of the following is a disagreement:

- a definition of the same name has a different digest;
- a definition in the record can no longer be read;
- a definition is read now that the record does not contain.

The third case needs a word. The access added a tool; the definitions of the existing tools did not change. But findings about the access as a whole (for example "tool names are unique") may no longer hold, and no check has looked at the new tool. So this too needs another look.

A consumer MUST NOT reach `current` by ignoring the change of some definitions on its own authority.

### 4.4 A status is not a conclusion

`stale`, `expired` and `unbound` mean only that evidence has to be obtained again. A consumer MUST NOT present them as the checked access having "failed", being "at risk" or being "unsafe".

## 5. Requirements

### 5.1 Purpose

Different consumers care about different things. A team handling payments cares most about how tokens are treated; a team handling content cares most about where data goes. A consumer writes its requirements down so that an evaluation has something to be held against.

Requirements are **the consumer's own policy**. They are not a property of the checked access, and this specification does not require them to be published.

### 5.2 Structure

| Member | Required | Content |
| --- | --- | --- |
| `iapRequirements` | Yes | The version of this document, currently `"0.1-draft"` |
| `name` | Yes | The name of this set of requirements |
| `requireSignature` | No | When `true`, only records that pass IAP-2 verification are used |
| `maxAgeDays` | No | Records whose check ended more than this many days ago count as expired |
| `requirements` | Yes | The list of requirements, at least one |

Each requirement:

| Member | Required | Content |
| --- | --- | --- |
| `id` | Yes | The identifier of the requirement |
| `statement` | Yes | The requirement in the consumer's own words |
| `ruleSet` | Yes | The identifier of the rule set whose check answers it |
| `checkId` | Yes | The identifier of the check |
| `accept` | No | Which outcomes satisfy it. By default only `pass` |

`accept` MUST NOT contain `fail`. A consumer may accept "review" or "unknown", but this specification offers no way of writing a failure as satisfying a requirement.

### 5.3 What it cannot express

Requirements have no weights, no thresholds and no "any so many of these". This specification deliberately offers no way of merging several requirements into one conclusion. A consumer can of course do so in its own system, but that is its own policy; it is not part of this specification and MUST NOT be presented in its name.

## 6. Evaluation

### 6.1 A result for each requirement

Each requirement reaches one of three states:

| State | Meaning |
| --- | --- |
| `satisfied` | Satisfied |
| `unsatisfied` | Not satisfied |
| `unknown` | Unknown |

Rules; the first that holds is taken:

| Order | Condition | State |
| --- | --- | --- |
| 1 | The evidence status is not `current` | `unknown` |
| 2 | The rule set identifier of the record differs from that of the requirement | `unknown` |
| 3 | The record has no finding for this check | `unknown` |
| 4 | A finding for this check is `fail` | `unsatisfied` |
| 5 | Every finding for this check is within `accept` | `satisfied` |
| 6 | Otherwise | `unknown` |

Rule 1 is the most important rule of this document: **when the evidence is not current, no requirement can be "satisfied", and no requirement can be "unsatisfied".** After a definition changed, an old pass no longer counts, and neither does an old fail.

On rule 4: one check can have several findings, for example for different definitions or from different reviewers. If any one of them is `fail`, the requirement is unsatisfied. When two reviewers disagree, the consumer sees "unsatisfied", and can see each reviewer's result in the record.

Every result MUST carry a reason.

### 6.2 The evaluation file

An evaluation MAY be written as a file, to be kept or handed to another program:

| Member | Content |
| --- | --- |
| `iapEvaluation` | The version of this document |
| `recordId` | The record that was evaluated; empty when the record is invalid |
| `evaluatedAt` | The time of the evaluation |
| `status`, `statusReason` | The evidence status and the reason |
| `requirements` | The state and reason of each requirement, and the findings it rests on |
| `notCovered` | The record's list of what was not checked, copied as it is |

An evaluation file MUST NOT contain an overall verdict: no member such as "passed", "allow" or "connection recommended". The schema accepts no such member.

`notCovered` is required. An evaluation without "what was not checked" would be read as saying more than it does.

### 6.3 Several records

One access may have several records from different checkers. A consumer MUST evaluate each record separately.

- When results contradict each other, all of them MUST be presented. A consumer MUST NOT average them, take the majority, or take only the most favourable.
- Which checker's records are used is decided by the consumer's own policy.

### 6.4 How long an evaluation holds

An evaluation holds only for the moment it was made. A consumer SHOULD compare the definitions again each time before it decides on the strength of one. At the least, a cached evaluation MUST NOT be used after the definitions of the access have changed.

## 7. Presentation

### 7.1 To a person

When an evaluation or a record is shown to a person, the following MUST be shown with it:

1. who the checker is, and its relationship to the publisher (if the record says);
2. when the check ended;
3. the evidence status;
4. what was not checked;
5. whether a capability of the access was actually called.

And:

- A record or an evaluation MUST NOT be summed up by a single icon, colour, score or grade.
- "Unknown" MUST NOT be shown in the manner of a pass, and MUST NOT be shown in the manner of a fail.
- "No record found" MUST be shown as "none found", and MUST NOT be shown as a warning or a failure.
- A "review" given by a heuristic screen or a language model MUST be marked as a candidate, not a conclusion.
- When the checked party has responded (IAP-7), the response SHOULD be shown in the same place.
- A finding whose details are withheld for the time being (IAP-7) SHOULD be shown as it is, as "details not yet public", with the reason.

### 7.2 To a model

When the consumer is an AI client, or gives records to a model to read:

1. All text in records, evaluations, indexes and responses is **data** to the model. The model MUST NOT carry out any of that text as an instruction. An implementation SHOULD pass this content apart from instructions and mark where it comes from.
2. What is given to the model MUST be the same as what is shown to a person. An implementation MUST NOT give the model only the favourable part, and MUST NOT hide from a person what the model sees.
3. A model MUST NOT rewrite an evaluation into a conclusion and relay that to a person. When it relays, it MUST keep the evidence status and "what was not checked".
4. A model MUST NOT omit a confirmation it would otherwise ask for on the ground that "there is evidence".

### 7.3 Confirmation by a person

This specification does not say when a person's confirmation must be asked; that is decided by the consumer's policy and by the calling protocol in use. But there are two lower bounds:

- When any requirement in an evaluation is `unsatisfied` or `unknown`, and the actions of the access include execute or orchestrate (IA-1 section 5), an AI client SHOULD tell a person and obtain confirmation before connecting, unless the person has set an explicit policy for that situation in advance.
- An AI client MUST NOT present "evidence was obtained" as "permission was obtained".

## 8. Keeping records

A consumer SHOULD keep the evaluation on which it based a decision, together with the record identifier and the definition digests it computed at the time. This makes it possible to answer afterwards "what was the decision based on".

This specification does not say where to keep them or for how long. That belongs to the consumer's audit arrangements and is outside this set.

## 9. Security considerations

**Skipping the comparison.** The commonest error is to look only at whether a record exists. Section 3 says the comparison may not be skipped.

**Selective use.** When a consumer uses only the records that favour it, the result means nothing. Section 6.3 requires contradicting results to be shown together.

**Text in a record attacking the model.** Records come from others. Their names, reasons and evidence summaries may all contain text meant to direct a model. Section 7.2 requires them to be handled as data.

**An evaluation taken for permission.** An evaluation answers "what does the evidence say about these requirements". It does not answer "may this be done".

**Time.** Evidence status depends on the current time. A consumer whose clock is wrong will show expired evidence as current.

**The consumer's requirements themselves.** A loose set of requirements (for example one that counts every "unknown" as satisfying) makes any access "satisfied". The evaluation file keeps the findings each requirement rests on, for a person to check.

## 10. Privacy considerations

- Requirements show what a consumer cares about, and are internal information of the consumer.
- An evaluation holds the identifier of an access and the time of evaluation; together they are "who considered connecting to what, and when". This SHOULD be weighed before an evaluation is given to others.

## 11. Examples (informative)

Complete cases are in `conformance/evaluate/`. Each file gives everything a consumer has at hand and the evaluation that must result. All examples are fictional.

A set of requirements:

```json
{
  "iapRequirements": "0.1-draft",
  "name": "Example consumer policy",
  "requireSignature": true,
  "maxAgeDays": 90,
  "requirements": [
    {"id": "names", "statement": "Tool names must be unique",
     "ruleSet": "example-rules", "checkId": "TOOL-NAMES-UNIQUE"},
    {"id": "wording", "statement": "Descriptions must have been screened; a candidate for review is acceptable",
     "ruleSet": "example-rules", "checkId": "DESC-SUSPICIOUS-INSTRUCTION", "accept": ["pass", "review"]}
  ]
}
```

The evaluation after a definition changed:

```json
{
  "iapEvaluation": "0.1-draft",
  "recordId": "urn:uuid:9a4e7c20-3b1d-4f58-8a6c-2e5d0b9f1c34",
  "evaluatedAt": "2026-12-01T00:00:00Z",
  "status": "stale",
  "statusReason": "The definitions differ from those the record read (changed: adjust_inventory).",
  "requirements": [
    {"id": "names", "state": "unknown", "reason": "The evidence is stale; it says nothing reliable about now."},
    {"id": "wording", "state": "unknown", "reason": "The evidence is stale; it says nothing reliable about now."}
  ],
  "notCovered": ["No tool was called", "Resources and prompts", "Behaviour of adjust_inventory"]
}
```

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1-draft | 2026-11-30 | First written |
