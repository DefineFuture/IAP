# IAP-7 — Intelligent Access Protocol: Responses, Corrections and Disclosure

| | |
| --- | --- |
| Version | 0.1-draft (first public draft) |
| Date | 2026-11-30 |
| Editor | Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司) |
| Licence | Text: CC BY 4.0. Schemas and test vectors: Apache-2.0 |
| Schema | `schemas/response.schema.json` |
| Language | Translation of the Chinese text. Where the two differ, the Chinese text governs for now (IAP-0, section 8) |

## Status of this document

This is the **first public draft**, published for comment on 15 December 2026. IAP is proposed by the CapaLens project. It is not a standard adopted by any standards body, and it is not part of MCP. Maturity stages and the change process are in IAP-0.

## Abstract

An evidence record is something one party says about another party's thing. The speaker may be wrong, the party spoken about may disagree, and what is said may concern a security weakness that is not yet fixed.

This document specifies three things: how the checked party responds to a record; how a checker corrects and withdraws a record it finds to be wrong; and what a record may and may not say when an unfixed security weakness is involved.

It establishes no arbiter. Nobody rules on who is right. It only makes sure that what both sides say stays beside the record, where a reader can see it.

## 1. Conventions

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY in this document are to be interpreted as described in RFC 2119 and RFC 8174 when, and only when, they appear in capitals.

Sections 3 to 7 are normative.

## 2. Terms

This document uses the terms of IA-1, IAP-1, IAP-2 and IAP-3. In addition:

| Term | Meaning |
| --- | --- |
| Response | What a party says about one record; section 3 |
| Correction | A checker issuing a new record that replaces an erroneous one |
| Withholding | A finding is recorded as usual, but its details are kept out of the record for a time |

## 3. Responses

### 3.1 Who may respond

Any party MAY write a response to a record. Most often it is the publisher of the checked access. The checker itself may write one too, for example to say why it keeps a finding.

### 3.2 Structure

| Member | Required | Content |
| --- | --- | --- |
| `iapResponse` | Yes | The version of this document, currently `"0.1-draft"` |
| `responseId` | Yes | The identifier of the response, of the form `urn:uuid:…` |
| `respondsTo` | Yes | The `recordId` of the record it responds to |
| `language` | No | The language of the text (BCP 47) |
| `from` | Yes | The responding party: `name`, `role`, and optionally `contact` |
| `issuedAt` | Yes | When it was issued |
| `kind` | Yes | The kind of response; section 3.3 |
| `statement` | Yes | What the response says |
| `findings` | Conditional | The identifiers of the checks it concerns; absent when it concerns the whole record |
| `fixedIn` | Conditional | For a statement that something is fixed, the version that carries the fix |
| `requests` | No | What it asks of the checker: `recheck`, `correction`, `withdrawal` |

`from.role` is `publisher` (the publisher of the checked access), `checker` (the checker that issued the record) or `other`.

### 3.3 Four kinds of response

| Kind | Meaning | Further requirement |
| --- | --- | --- |
| `acknowledge` | Confirms what the record says | |
| `dispute` | Disagrees with certain findings, and says why | MUST give `findings` |
| `fixed` | States that a version fixes it | MUST give `fixedIn` |
| `context` | Adds background without agreeing or disagreeing | |

### 3.4 A response is a statement

A response is a statement by a party. It is not a finding.

- A response MUST NOT change anything in a record, and MUST NOT change the evidence status (IAP-5). A record its publisher disputes keeps the status it had.
- "Fixed" is a declaration. Until the checker checks again and issues a new record, it does not mean the problem is confirmed to be fixed.
- A response MUST NOT contain a rating of, or a ruling on, any party. The schema accepts no such member.

A consumer SHOULD present a response together with the record (IAP-5 section 7.1) and say who made it.

### 3.5 Signing

A response MAY be signed in the manner of IAP-2: the response is the `predicate` of a statement whose `predicateType` is `https://capalens.com/iap/predicate/response/0.1-draft` and whose `subject` has exactly one item, with `name` the value of `respondsTo` and `digest.sha256` the SHA-256 of the UTF-8 bytes of that string.

An unsigned response cannot show whom it comes from. A consumer SHOULD treat it accordingly.

### 3.6 Publication

A publisher MAY publish responses in its own index.

When a checker receives a response to one of its records:

- if the response comes from the publisher of the checked access, the checker SHOULD list it under `responses` of the matching record in its own index (IAP-3);
- the checker MUST NOT alter, abridge or rewrite a response it lists. The kind and sender copied into the index entry MUST agree with the response file;
- the checker MAY decline to list a response that is plainly unrelated to the record, unlawful in content, or made in someone else's name, but SHOULD be able to say why.

A checker that lists only favourable responses raises the same problem as a checker that publishes only favourable records. This specification cannot forbid it; it can only let it be seen: the publisher can publish the same response at its own location.

## 4. Duties of a checker

### 4.1 Being reachable

A checker SHOULD give a way of contact in `checker.contact` of a record and in `contact` of its index. A checked party cannot respond to a record whose issuer cannot be reached.

### 4.2 Before publication

When a record contains a `fail` and is going to be published, the checker SHOULD notify the publisher of the checked access beforehand and let it see what will be published.

This specification does not say how long to wait after the notice. Where a security weakness is involved, section 6 applies.

Failing to reach the publisher (no public contact, or no answer) does not prevent publication. The checker SHOULD note which channels it tried.

### 4.3 After a request

When a response contains `requests`, the checker SHOULD answer. This specification does not require the checker to comply, only not to ignore the request:

| Request | What the checker can do |
| --- | --- |
| `recheck` | Check again and issue a new record; or write a response saying why it does not |
| `correction` | Correct as in section 5 when there is an error; otherwise explain in a response |
| `withdrawal` | Withdraw as in section 5.2 when withdrawal is due; otherwise explain in a response |

### 4.4 Stating the relationship

A checker SHOULD state, in `checker.relationship` of a record, its relationship to the publisher of the checked access:

| Value | Meaning |
| --- | --- |
| `independent` | No commission from, and no common ownership with, the publisher |
| `commissioned` | Asked or paid by the publisher |
| `self` | The publisher checking its own access |

All three relationships are allowed. A record of a self-check is useful too, provided the reader knows it is one. Concealing the relationship is a greater problem than the relationship itself.

`relationship` states a fact; it is not a grade. A consumer MUST NOT use it to rank the quality of records.

## 5. Correction and withdrawal

### 5.1 Correction

An issued record MUST NOT be altered. A checker that finds a record to be wrong:

1. issues a new record with the correct content;
2. gives the identifier of the old record in `relations.supersedes` of the new one;
3. keeps the old record where it is, marked `superseded` in the index.

A correction need not wait for someone to ask. A checker that finds an error itself SHOULD correct it of its own accord.

### 5.2 Withdrawal

When a record should no longer be relied on and there is no new record to replace it, the checker withdraws it (IAP-2 section 8): it issues a record with the same content plus `relations.withdrawn`, stating the time and the reason.

Cases that call for withdrawal include: the wrong subject was checked; the method of the check was defective and the results are unreliable; the check was made without permission.

The reason for withdrawal MUST be stated truthfully. A withdrawn record is kept.

### 5.3 What may not be done

- A checker MUST NOT "withdraw" a record by deleting the file.
- A checker MUST NOT quietly put a new record in place of an old one without stating the replacement.
- A publisher MUST NOT demand that a checker delete a record. It may ask for correction or withdrawal, and it may respond.

## 6. Unfixed security weaknesses

### 6.1 Principle

A check sometimes finds a security weakness in an access. Writing the details into a public record tells everyone how to attack, while those who use the access have had no time to protect themselves.

**Details of a security weakness that is not yet fixed are not made public before the fix.**

### 6.2 Withholding

When a finding concerns an unfixed security weakness:

1. The checker MUST first notify the publisher, with details sufficient for it to locate and fix the weakness.
2. The record MAY state the check and its outcome as usual. It is a true observation, and a consumer is entitled to know that "this item did not pass".
3. `evidence` and `reason` in the record MUST NOT contain details that could be used to exploit the weakness.
4. The finding MUST carry a `disclosure` member: `detail` is `withheld`, `reason` gives the reason, and `until` gives the time at which details are expected to be made public.

### 6.3 Period

`until` is decided by the checker. The default this specification suggests is 90 days after the publisher is notified. This period is a suggestion and has not yet had legal review; where the applicable law provides otherwise, the law prevails. Once the publisher has fixed the weakness, or the period has ended, the checker MAY issue a new record that contains the details and replaces the old one.

When the period ends and the weakness is still not fixed, whether to publish details is the checker's judgement. This specification does not decide it. The checker SHOULD weigh the risk to users and the applicable law.

### 6.4 What a consumer sees

A consumer that sees a finding with `disclosure` knows three things: the outcome of the item; that details are withheld; and when they are expected to be public. It MUST NOT infer the nature or the severity of the weakness from that.

### 6.5 Law

Jurisdictions have their own laws and rules on the disclosure of vulnerabilities. This section is a lower bound of this specification and MUST NOT be read as replacing applicable law. Before publishing anything security-related, a checker SHOULD confirm that it complies with the rules where it operates.

## 7. Reviewers who disagree

When two reviewers see one check differently, the record MUST state both results, each signed (IAP-1 section 8, rule S5). The checker MUST NOT keep only the later one, and MUST NOT merge them into one.

When a consumer evaluates, the requirement concerned is unsatisfied as soon as one of them is "fail" (IAP-5 section 6.1), and the consumer can see each reviewer's result and reason.

How a checker settles the disagreement internally is not specified. The conclusion, once settled, is issued as a new, signed finding or as a new record.

## 8. Security considerations

**Drowning a record in responses.** Anyone can write a response. A checker need only list responses from the publisher (section 3.6).

**Responses in someone else's name.** An unsigned response does not show its origin. Before listing a response as "from the publisher", a checker SHOULD confirm it through a known channel.

**Using the disclosure rule to hide a problem.** A checker might keep details back for a long time. `until` is written in the record, and a date that has passed without publication can be seen.

**Using the notice to delay publication.** Section 4.2 sets no waiting period, and failing to reach the publisher does not prevent publication.

**Demanding deletion under threat of law.** This specification requires that records not be deleted. A checker facing a legal demand acts as the law requires; it SHOULD do so by withdrawing with a stated reason, not by letting the record vanish without a word.

## 9. Privacy considerations

- `contact` in a response SHOULD be the contact of an organisation, not of a person.
- The details exchanged when a publisher is notified are not part of the record and should not be made public.

## 10. Examples (informative)

Complete examples are in `conformance/response/`. All examples are fictional.

A publisher disputes one finding and asks for a re-check:

```json
{
  "iapResponse": "0.1-draft",
  "responseId": "urn:uuid:c1d2e3f4-a5b6-4c7d-8e9f-0a1b2c3d4e5f",
  "respondsTo": "urn:uuid:9a4e7c20-3b1d-4f58-8a6c-2e5d0b9f1c34",
  "from": {"name": "Example Logistics Ltd.", "role": "publisher"},
  "issuedAt": "2026-11-21T08:30:00Z",
  "kind": "dispute",
  "statement": "The third tool is announced as planned for version 2.4; the documentation says so on the same page.",
  "findings": ["DOC-MATCHES-TOOLS"],
  "requests": ["recheck"]
}
```

A finding whose details are withheld (part of a record):

```json
{
  "checkId": "AUTH-TOKEN-HANDLING",
  "source": "machine-checked", "method": "deterministic", "outcome": "fail",
  "evidence": [{"summary": "A weakness in how tokens are handled was observed and reported to the publisher."}],
  "disclosure": {
    "detail": "withheld",
    "until": "2027-02-18T00:00:00Z",
    "reason": "Reported to the publisher on 2026-11-20; details follow once it is fixed or the date passes."
  }
}
```

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1-draft | 2026-11-30 | First written |
| 0.1-draft | 2026-12-15 | Section 6.3 notes that the 90-day period has not had legal review; the `predicateType` of a response becomes an https address |
