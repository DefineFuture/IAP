# IAP-4 — Intelligent Access Protocol: Conformance and Testing

| | |
| --- | --- |
| Version | 0.1-draft (first public draft) |
| Date | 2026-11-30 |
| Editor | Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司) |
| Licence | Text: CC BY 4.0. Test vectors and tools: Apache-2.0 |
| Test vectors | `conformance/manifest.json` and the files it lists |
| Language | Translation of the Chinese text. Where the two differ, the Chinese text governs for now (IAP-0, section 8) |

## Status of this document

This is the **first public draft**, published for comment on 15 December 2026. IAP is proposed by the CapaLens project. It is not a standard adopted by any standards body, and it is not part of MCP. Maturity stages and the change process are in IAP-0.

## Abstract

This document specifies when an implementation conforms to IAP-1 to IAP-3 and IAP-5 to IAP-7. Implementations are divided into seven roles by what they do; each role has a set of requirements and a set of test vectors.

There is no certification, no certificate and no badge. Passing the test vectors is a fact the implementer can check for itself, and says only that the implementation handles these vectors as the specifications require.

## 1. Conventions

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY in this document are to be interpreted as described in RFC 2119 and RFC 8174 when, and only when, they appear in capitals.

Sections 3 to 6 are normative.

## 2. Terms

| Term | Meaning |
| --- | --- |
| Implementation | A program that produces, reads, signs, verifies or publishes IAP files |
| Role | One kind of thing an implementation does; section 3 |
| Test vector | An input file together with the result the specifications require |
| Suite | All test vectors of one version |
| Suite digest | The SHA-256 value that identifies a suite; section 5.2 |

## 3. Roles

An implementation MAY take one or several roles. It needs to meet only the requirements of the roles it takes.

| Role | What it does | Basis |
| --- | --- | --- |
| Producer | Produces records | IAP-1 |
| Validator | Decides whether a file is a valid record | IAP-1 |
| Signer | Puts a record in an envelope and signs it | IAP-2 |
| Verifier | Verifies envelopes | IAP-2 |
| Index reader | Reads an index and fetches the files it lists | IAP-3 |
| Evaluator | Decides the status of evidence and evaluates it against a consumer's requirements | IAP-5 |
| Catalogue reader | Reads check catalogues and checks records against them; reads responses | IAP-6, IAP-7 |

A party that publishes an index is not a separate role: the index it publishes MUST pass the checks of an index reader.

## 4. Requirements by role

### 4.1 Producer

1. Every record produced MUST pass the schema and the semantic rules of IAP-1 section 8. A producer MUST validate before output and output nothing that fails.
2. Digests MUST be computed as in IAP-1 section 5.2. Canonicalization MUST reproduce every result under `accept` in `conformance/jcs/vectors.json` and refuse every item under `reject`.
3. A check the producer did not run MUST NOT appear among the findings (IAP-1 section 6.3, rule 6).
4. A producer MUST NOT write a score, a grade or a summary conclusion anywhere in a record.
5. When the subject reports no version, a producer MUST write `unknownReason`.

Items 3 and 5 cannot be tested with vectors. A producer SHOULD cover them in its own tests.

### 4.2 Validator

1. A validator MUST accept every record in the suite whose `expect` is `valid`.
2. A validator MUST refuse every record whose `expect` is `invalid`.
3. For a vector whose `rule` is `S1` to `S9`, a validator MUST report that the rule of that number is broken.
4. For a vector whose `rule` is `schema`, a validator MUST refuse; the wording of its report is not prescribed.
5. A validator that meets a member of `extensions` it does not know MUST ignore it and MUST NOT refuse the record for it.

A validator MUST NOT give any conclusion about the checked subject beyond "valid". A valid record is one that is written as the specifications require, and nothing more.

### 4.3 Signer

1. A signer MUST first validate the record as in section 4.2 and sign nothing that fails.
2. Statement and envelope MUST conform to IAP-2 sections 3 and 4.
3. Signing the payloads of the valid envelopes in the suite with the test seeds in `conformance/dsse/keys.json` MUST give signatures identical, byte for byte, to those in the vectors. Ed25519 signatures are deterministic, so they can be compared in this way.
4. A signer MUST NOT use the test seeds for real signatures.

### 4.4 Verifier

1. A verifier takes the key objects listed under `accepted` in `conformance/dsse/keys.json` as its "accepted public keys".
2. A verifier MUST give "verified" for every envelope whose `expect` is `valid`.
3. A verifier MUST give "not verified" for every envelope whose `expect` is `invalid`, and report the number in the vector's `rule` (V1 to V6).
4. A verifier MUST check in the order of IAP-2 section 6.1. When an envelope breaks several rules, it reports the first that fails.
5. A verifier MUST NOT accept keys beyond `accepted`, including the one marked as not accepted under `testSeeds`.

### 4.5 Index reader

1. A reader MUST accept every index whose `expect` is `valid` and refuse every index whose `expect` is `invalid`.
2. Vectors whose `rule` is `X1`: the SHA-256 of a file an entry points to differs from the entry (IAP-3 section 4.2, rule 3).
3. Vectors whose `rule` is `X2`: what an entry copies disagrees with the record (IAP-3 section 4.2, rule 5).
4. Vectors whose `rule` is `X3`: the kind or sender of a response copied into an entry disagrees with the response file (IAP-3 section 4.2, rule 6).
5. A reader MUST enforce the limits of IAP-3 section 7.2 and refuse addresses that are neither `https` nor relative.

The requirements on limits and redirects cannot be tested with static files. A reader SHOULD cover them in its own tests.

### 4.6 Evaluator

Each file under `conformance/evaluate/` is a case that gives everything a consumer has at hand: the record, the consumer's requirements, the current time, the digests of the current definitions, whether the record is valid, whether it passed signature verification, and whether it is known to be superseded. `expect` is the evaluation that must result.

1. An evaluator MUST reach, for each case, the same evidence status as `expect`.
2. An evaluator MUST reach, for each requirement, the same state as `expect`. The wording of reasons is not prescribed.
3. When the evidence status is not `current`, an evaluator MUST leave every requirement `unknown`.
4. An evaluation an evaluator outputs MUST pass `schemas/evaluation.schema.json` and MUST carry the record's `notCovered`.
5. An evaluator MUST NOT output an overall verdict.

The requirements on presentation (IAP-5 section 7) cannot be tested with vectors. An implementation SHOULD cover them in its own interface review.

### 4.7 Catalogue reader

1. A reader MUST accept the catalogue under `examples/catalogue/` and refuse the catalogues under `conformance/catalogue/` whose `rule` is `schema` or `C1` to `C3`.
2. When a vector has a `record` member, the catalogue itself is valid but the record it names does not follow it. A reader MUST report the number in `rule` (K1 to K5).
3. A reader MUST accept the responses under `conformance/response/` whose `expect` is `valid` and refuse those whose `expect` is `invalid`.

## 5. Test vectors

### 5.1 Composition

`vectors` in `conformance/manifest.json` lists all vectors. Each has:

| Member | Content |
| --- | --- |
| `group` | `record`, `jcs`, `dsse`, `index`, `catalogue`, `response`, `evaluate` |
| `file` | The vector file, relative to the root of the repository |
| `expect` | `valid` or `invalid`; for evaluation vectors, the evidence status that must result |
| `rule` | When `expect` is `invalid`, the rule that is broken |
| `why` | One sentence of explanation |

| Group | Location | In this version |
| --- | --- | --- |
| Records | `examples/valid/`, `examples/invalid/` | 5 valid, 31 invalid |
| Canonicalization | `conformance/jcs/vectors.json` | 7 to reproduce, 3 to refuse |
| Envelopes | `conformance/dsse/` | 5 to verify, 14 to refuse |
| Indexes | `conformance/index/` | 2 valid, 14 invalid |
| Catalogues | `examples/catalogue/`, `conformance/catalogue/` | 1 valid, 7 invalid, 5 that a record does not follow |
| Responses | `conformance/response/` | 2 valid, 5 invalid |
| Evaluations | `conformance/evaluate/` | 13 cases covering the eight evidence statuses |

The manifest has 105 entries. The 10 canonicalization vectors sit in one file and count as one entry.

Every invalid record, envelope, index, catalogue and response is derived from a valid one by a single change. An implementation can therefore refuse it for that one reason only.

All vectors are fictional. The names, addresses and keys in them correspond to no real access or organisation.

### 5.2 Suite digest

`files` in `manifest.json` lists the path and SHA-256 of every file of the suite, sorted by path. The suite digest is the SHA-256 of that `files` array after canonicalization by RFC 8785.

The suite digest identifies "exactly which set of vectors". Any change to a vector changes the digest.

### 5.3 Self-check

`tools/check.py` runs all vectors with the reference implementation and checks the schemas, the registries and the suite digest. Any change to the specifications MUST pass it before it is merged (IAP-0 section 4.2).

The reference implementation `tools/iaplib.py` is written only to generate and check vectors. Its Ed25519 code follows the reference code of RFC 8032: it is slow and not hardened against side channels, and MUST NOT be used to sign with a real key.

## 6. Wording

### 6.1 What may be said

After passing all vectors of the roles it takes, an implementer MAY say the following, and MUST give the version, the roles and the suite digest with it:

> This implementation passes all vectors of the roles "validator", "verifier" and "evaluator" in the IAP-4 0.1-draft test vectors. Suite digest: (the full 64-character value in `manifest.json`).

That sentence is the implementer's own statement. Anyone can check it with the same vectors.

### 6.2 What may not be said

A party MUST NOT use the following wording, and MUST NOT use an icon or badge with the same meaning:

- "IAP certified", "certified under IAP";
- "meets the IAP standard", "IAP compliant";
- "passed the IAP conformance tests" without the version and the suite digest;
- presenting an implementation's passing of the vectors as the accesses it checked having "passed IAP".

The last one especially must be kept apart: conformance speaks of whether the **checking tool** is written correctly, not of whether the **checked access** is any good.

### 6.3 Partial passes

An implementer that has not passed all vectors of a role it takes MUST NOT use the wording of section 6.1. It MAY state truthfully which it passed and which it did not.

## 7. Not covered in this version

The following requirements have no test vectors at present. An implementation MUST still meet the text of the specifications.

| Subject | Reason |
| --- | --- |
| Duplicate member names in input | Most JSON parsers have dropped duplicates before handing the value to a program, so it cannot be tested at the canonicalization layer |
| Recognising integers that cannot be represented exactly | The vectors give examples to refuse, but an environment that parses only into doubles never sees the original text; it must be handled at parse time |
| `raw-bytes` digests | They are the SHA-256 of file bytes, with nothing in canonicalization to disagree about |
| Transport limits, redirects, refusing internal addresses | They need a running server and cannot be expressed in static files |
| Handling of withdrawal (IAP-2 section 8) | It needs two envelopes with one identifier; left to the next version |
| Reporting each of several signatures separately | The vectors test only the overall conclusion |
| The correspondence with Verifiable Credentials 2.0 | It is informative |
| Signing of responses (IAP-7 section 3.5) | Left to the next version |
| Presentation (IAP-5 section 7), and the practice of notification and disclosure (IAP-7 sections 4 and 6) | They are requirements on people and processes and cannot be tested with files |
| One consumer facing several records (IAP-5 section 6.3) | Each case holds one record |

## 8. Security considerations

**Passing the vectors does not make an implementation secure.** Vectors test the behaviour the specifications prescribe. Memory safety, robustness of the parser and custody of keys are not among them.

**The test keys are public.** `conformance/dsse/keys.json` holds their seeds. Any deployment that treats these keys as acceptable accepts anyone's signature. An implementation SHOULD refuse these key identifiers explicitly outside testing.

**Vectors can be altered.** Vectors obtained from an unofficial place may have been changed so that a defective implementation passes. Check the suite digest.

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1-draft | 2026-11-22 | First editor's draft |
| 0.1-draft | 2026-11-30 | First public draft: the roles evaluator and catalogue reader added; the vectors grew from 62 to 105 entries, with the new groups catalogue, response and evaluate |
