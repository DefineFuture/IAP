# IAP-0 — Governance and Process

| | |
| --- | --- |
| Version | 0.1-draft (first public draft) |
| Date | 2026-11-30 |
| Editor | Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司) |
| Nature | Procedural; it contains no technical requirement |
| Language | Translation of the Chinese text. Where the two differ, the Chinese text governs for now (section 8) |

## Status of this document

This is the **first public draft**, published for comment on 15 December 2026. It says how the IA and IAP specifications are numbered, how they mature, how they change, and who may say what about them. The principles of the whole set are in section 3 of the overview (IAP).

## 1. The documents

| Number | Name | Nature | State |
| --- | --- | --- | --- |
| IAP | Overview | Principles normative, the rest informative | Public draft |
| IA-1 | Intelligent Access: terms, classification and identification | Normative | Public draft |
| IAP-0 | Governance and process (this document) | Procedural | Public draft |
| IAP-1 | Evidence record data model | Normative | Public draft |
| IAP-2 | Signing and attestation envelope | Normative | Public draft |
| IAP-3 | Discovery and transport | Normative | Public draft |
| IAP-4 | Conformance and testing | Normative | Public draft |
| IAP-5 | Consumer processing model | Normative | Public draft |
| IAP-6 | Check catalogues | Normative | Public draft |
| IAP-7 | Responses, corrections and disclosure | Normative | Public draft |

All documents share one version number and are released together.

Each specification has three parts that are released together and take effect together: the text, the machine-readable files (schemas and registries), and examples with tests.

## 2. Maturity stages

| Stage | Mark | Entry condition | What may be said in public |
| --- | --- | --- | --- |
| Editor's draft | `0.x-draft` | Written; the self-check passes | Not public |
| Public draft | `0.x-draft`, public | The copyright holder approves publication | "A public draft proposed by the CapaLens project; not a standard" |
| Candidate | `0.x-candidate` | All three conditions of section 2.1 hold | "Candidate specification" |
| Stable | From `1.0` | The conditions of section 2.2 hold | "Stable version" |

### 2.1 Conditions for the candidate stage

All three MUST hold at once, each with a record that can be inspected in public:

1. **Real records.** At least 100 records produced by real checks conform to IAP-1. Demonstrations and fictional examples do not count.
2. **Independent implementations.** At least two mutually independent implementations pass the conformance tests of IAP-4. Two implementations maintained by one team count as one.
3. **Outside review.** The draft has been open for public comment for at least 60 days, and every comment received has a written answer.

### 2.2 Conditions for the stable stage

1. The candidate stage has lasted at least 90 days without a breaking change.
2. At least one adopter outside the editor's organisation has confirmed in writing that it uses the specifications.

### 2.3 Submission to outside bodies

Before the candidate stage, these specifications MUST NOT be submitted, in their name, to any standards body, to the specification process of any community, or as a proposal for an association standard.

## 3. Versioning

- The whole set shares one version number of the form `major.minor-stage`.
- During `0.x`, a minor version MAY contain breaking changes, which MUST be marked in the change log.
- From `1.0`, a breaking change MUST increase the major version.
- A released version MUST NOT be modified. Errata are released as a new version.
- `iapVersion` in a record names the version the record follows. Indexes, catalogues, responses, requirements and evaluations each have a member with the same purpose.
- A reader that meets a version it does not support MUST refuse the file and say why; it MUST NOT process it by guessing from a version it does support.

A breaking change is one that makes a formerly valid file invalid, or changes the meaning of an existing member or code.

## 4. Change process

### 4.1 Enhancement proposals

Changes to normative content, including new registry codes, are made through an **IAP Enhancement Proposal (IEP)**. A proposal MUST contain:

1. the problem to be solved, and why the existing content does not suffice;
2. the concrete changes to text and schemas;
3. at least one new valid example and one new invalid example;
4. whether it is a breaking change;
5. its effect on security and privacy.

### 4.2 Steps

1. Proposal: the proposal is submitted in public.
2. Discussion: public discussion for at least 14 days.
3. Decision: the editor accepts, accepts with changes, or rejects, in a public record, with reasons.
4. Merge: merged once the self-check passes, and entered in the change log.

Corrections that do not change meaning, such as typos and dead links, need no proposal.

Before the public draft stage these steps take place internally, and the decision lies with the copyright holder.

### 4.3 Changing a principle

The twelve principles in section 3 of the overview (IAP) are the premises of these specifications. Changing any one of them is not an ordinary enhancement proposal. It MUST:

1. say in public, on its own, which principle is to change, why, and which existing records and implementations would be affected;
2. be open for public comment for at least 60 days;
3. answer, in the decision, each objection received.

When an enhancement proposal conflicts with a principle, the editor MUST reject it, or first change the principle under this section.

## 5. Roles

| Role | Duties |
| --- | --- |
| Copyright holder | Nanjing Define Future Technology Co., Ltd. Approves publication; decides licences |
| Editor | Maintains text, schemas and tests; handles proposals; makes and publicly records decisions |
| Contributor | Anyone who submits a proposal, a comment or a test |
| Implementer | Any party that produces, reads or verifies files according to the specifications |

### 5.1 The specifications and CapaLens

CapaLens proposes these specifications and is also one of their implementers. To avoid being both referee and player:

- The specification text, schemas and tests are stored and released apart from CapaLens products and services.
- The CapaLens implementation MUST NOT have a standing in the specifications that other implementations lack. Where the implementation and the specifications differ, the specifications govern.
- The specifications MUST NOT require the use of any CapaLens service.
- The candidate stage needs a second implementation independent of the editor.
- When CapaLens issues records as a checker, the same rules apply to it as to any other checker, including stating its relationship, publishing its rules and accepting responses (IAP-7).

How independent governance is arranged, for example by handing the specifications to a neutral organisation, is decided before the candidate stage.

## 6. Name and wording

- At its first use, "IAP" SHOULD be written out as "Intelligent Access Protocol".
- A party MUST NOT use wording such as "IAP certified", "certified under IAP", "meets the IAP standard" or "IAP compliant".
- An implementer MAY say "produces records according to IAP-1 0.1-draft" or "passed the conformance tests of IAP-4, version …", and SHOULD give the version with it.
- Before the stable stage, a mention of these specifications SHOULD carry the stage, for example "the IAP-1 draft".

## 7. Licences and intellectual property

- The specification text is licensed under CC BY 4.0.
- Schemas, registries, examples and tools are licensed under Apache-2.0.
- Normative provisions SHOULD NOT include a method known to need a patent licence to implement.
- **Patent commitment.** For any patent claim owned or controlled by the copyright holder that is necessary for anyone to implement the normative provisions of these specifications, the copyright holder grants a royalty-free, non-exclusive, worldwide licence to make, use, sell, offer for sale, import and distribute implementations that follow the specifications. The commitment covers only claims necessary to implement the normative provisions; it does not cover parts of an implementation that go beyond the specifications. If a party brings a patent infringement action against anyone over an implementation of these specifications, the licence above ends for that party on the day the action is brought. The wording of this paragraph has not yet been confirmed by a lawyer; it will be confirmed or revised before the candidate stage.
- Contributions are provided under the licences above.

## 8. Not yet decided

The channel for public comment is the issue tracker of `github.com/DefineFuture/iap`. The names used as identifiers are addresses under `https://capalens.com/iap/`: `…/schema/<name>/<version>` for schemas and `…/predicate/<name>/<version>` for predicate types. The items in the table below stay as they are during the public draft stage; comments on them are welcome during the comment period.

| Subject | To be decided |
| --- | --- |
| Confirmation by a lawyer of the wording of the patent commitment in section 7 | Before the candidate stage |
| The form of independent governance (section 5.1) | Before the candidate stage |
| Whether the 60 days of section 2.1, the 90 days of section 2.2 and the 14 days of section 4.2 are right | Before the candidate stage |
| Registering the agreed path `/.well-known/iap.json` (IAP-3 section 5.1) with IANA | Before the candidate stage |
| Whether the file name suffixes `.iap.json` and `.iap.dsse.json` collide with anyone else's | Before the candidate stage |
| Who keeps the keys with which the reference implementation and CapaLens itself sign, and how they are published | Before the first real signature |
| Whether the limits of IAP-3 section 7.2 are right | Before the candidate stage |
| Whether the 90-day disclosure period suggested in IAP-7 section 6.3 is right and lawful where it applies | Before the candidate stage, after legal review |
| Whether the suffix `.iap.response.json` for responses collides with anyone else's | Before the candidate stage |
| Which language's text governs. For now the Chinese text does | Before the candidate stage |

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1-draft | 2026-11-22 | First editor's draft |
| 0.1-draft | 2026-11-22 | Document table and open items updated after IAP-2, IAP-3 and IAP-4 were drafted |
| 0.1-draft | 2026-11-30 | First public draft: the overview and IAP-5 to IAP-7 join the set, which now shares one version number; the "design baseline" becomes a reference to the twelve principles of the overview, with a procedure for changing a principle; open items extended |
| 0.1-draft | 2026-12-15 | Decisions before publication: the patent commitment is written into section 7 (wording still to be confirmed by a lawyer); identifiers change from `urn:iap:…` to `https://capalens.com/iap/…`; the comment channel is the issue tracker of the public repository; the remaining open items are now to be decided before the candidate stage |
