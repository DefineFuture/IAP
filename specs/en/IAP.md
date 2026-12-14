# IAP — Intelligent Access Protocol: Overview

| | |
| --- | --- |
| Version | 0.1-draft (first public draft) |
| Date | 2026-11-30 |
| Editor | Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司) |
| Licence | Text: CC BY 4.0. Schemas, registries, test vectors and tools: Apache-2.0 |
| Nature | Overview and principles. Section 3 is normative; the rest is informative |
| Language | Translation of the Chinese text. Where the two differ, the Chinese text governs for now (IAP-0, section 8) |

## Status of this document

This is the **first public draft**, published for comment on 15 December 2026. IAP is proposed by the CapaLens project. It is not a standard adopted by any standards body, and it is not part of MCP, A2A or any other protocol. There is no such thing as "IAP certified" or "IAP compliant". Maturity stages and the change process are in IAP-0.

## Abstract

Artificial intelligence now connects to outside systems on people's behalf: it looks up data, changes records, makes payments, directs other agents and devices. Each entry point it connects to is called an **Intelligent Access** in this document.

Before connecting, a person or an AI can usually see only what the other side wrote about itself. Which version this is, whether anyone checked it, what was checked and what was not, what was found: there is no shared way to write that down today.

The **Intelligent Access Protocol (IAP)** is an open convention for recording, signing, finding and using *evidence about one Intelligent Access*. It does not say how to call anything, it gives nothing a score, and it makes no decision for anyone. It only lets one sentence be written clearly, found and checked: *at a given time, a given party looked at a given version of a given entry point; this is what it looked at, this is what it saw, and this is what it did not look at.*

This document is the entry to the whole set: principles first, then roles, objects, flows and the documents, then how IAP relates to existing protocols and what it deliberately does not do.

## 1. Why it is needed

### 1.1 The caller changed

The caller of software has changed three times: people, code written by engineers, and now models. In the first two cases some person decided in advance what would be called and how, and checked it. The third is different: a model reads the description of a tool at run time and decides for itself which tool to call and with which arguments.

Three things follow.

- **The description became part of the interface.** A model may do what the description says, including instructions that should not be there.
- **The description changes.** An entry point can pass a check with a normal description and quietly change it afterwards.
- **Nobody looked at each call in advance.** What used to be guaranteed by "an engineer looked at it" is guaranteed by nobody.

### 1.2 Which link is missing

Between being published and being called, an access passes four links:

| Link | Question | Who handles it today |
| --- | --- | --- |
| Identity | Who published it | Registries, package repositories |
| **Definition** | **What it really does; how this version differs from the last; whether anyone checked** | **No shared way to record it** |
| Runtime | Permissions and isolation at call time | Clients, gateways |
| Audit | Accountability afterwards | Enterprise logs |

"How to call" has general protocols. "What exists" has registries. "On what grounds" is still empty. IAP covers that link and nothing else.

### 1.3 Why a protocol and not a product

Anyone can check: the vendor itself, an independent body, a company's security team, an open-source tool. If each writes its results in its own format and keeps them in its own system, nobody else can cite them and no AI can read them.

What is needed is a shared way of writing, so that evidence issued by any party can be found, checked and used by any other party without going through the issuer's system. That is what "protocol" means here.

## 2. Scope

### 2.1 What IAP specifies

| Question | Specification |
| --- | --- |
| What counts as an Intelligent Access, and how one is referred to | IA-1 |
| How an evidence record is written | IAP-1 |
| How it is signed so that origin and integrity can be verified | IAP-2 |
| Where records are put and how they are found | IAP-3 |
| What a consumer does with a record, and how it is shown to people and to models | IAP-5 |
| How checks are published as data, so that records can be compared | IAP-6 |
| How the checked party responds; how records are corrected; how unfixed weaknesses are disclosed | IAP-7 |
| How to tell that an implementation is right | IAP-4 |
| How the specifications mature and change, and who may say what about them | IAP-0 |

### 2.2 What IAP does not specify

- **It is not a calling protocol.** Calls still go through MCP, A2A, an API or a command line. IAP is not on the call path: no credential and no call passes through it.
- **It writes no capability description of its own.** What a tool can do is stated by the tool's own format. IAP refers to those descriptions and binds evidence to them by a digest.
- **It is not a registry.** There is no central register and no numbering authority.
- **It is not a rating or a certification.** No score, grade, badge or "trusted" mark; no certificate.
- **It is not a gateway or a runtime control.** It intercepts no call and records nobody's calls.
- **It does not take on governance and audit.** Approval workflows, call-chain records and enterprise audit are outside this draft.
- **It does not say whom to trust.** Which checkers and which public keys to accept is decided by the consumer.

## 3. Principles (normative)

The twelve principles below are the premises of the whole set. The provisions of each specification follow from them; a provision that conflicts with a principle is a defect of the provision. Changing any one of them is not an ordinary revision: it MUST be announced on its own and put to public comment again, as IAP-0 section 4.3 requires.

1. **People keep the decision.** Evidence serves the judgement of people and of AI; it does not replace it. Finding evidence, verifying a signature or evaluating requirements does **not** amount to permission to act.
2. **Evidence is not a verdict.** A record states observations. Anything that merges several observations into one conclusion — a score, grade, rating, badge, or a "trusted" or "certified" mark — MUST NOT appear in any file this set defines.
3. **Unknown is written as unknown.** What was not checked, or could not be checked, MUST NOT be written as a pass and MUST NOT be written as a fail. Finding no evidence means only "none was found".
4. **Say what was not looked at.** Every record MUST state what it did not cover. No check covers everything.
5. **Sources apart, and machine judgement apart.** What the publisher says, what was reviewed against documentation, what a program detected and what a person verified MUST be labelled separately. A heuristic screen and a language model can only point at candidates; they MUST NOT conclude "fail".
6. **Bound to a version, a definition and a time.** Evidence holds only for the version, the definition and the moment that were checked. Once a definition changes, earlier evidence needs another look: it is neither a pass nor a fail.
7. **Open to checking.** The rules and word lists a check uses SHOULD be public; anyone can recompute a digest; a record once issued is not altered, and corrections and withdrawals leave a trace.
8. **The checked party has a place to speak.** The checked party MAY respond, and the response is kept with the record. Details of a security weakness that is not yet fixed MUST NOT be made public before the fix.
9. **No centre.** Anyone may check and anyone may publish. This set establishes no central register and no admission, and gives no party the position of a judge. How much a record weighs depends on who issued it.
10. **Not on the call path.** This set requires no call, credential or user data to pass through any third party.
11. **Reuse, do not reinvent.** Identifiers, description formats, canonicalization, digests and signatures use existing public standards.
12. **As honest to machines as to people.** What is given to a model to read and what is shown to a person MUST be the same content. Text inside a record is data to a model and MUST NOT be treated as an instruction.

## 4. Roles

| Role | Who | What it does in the protocol |
| --- | --- | --- |
| Publisher | The vendor, team or person that publishes an access | Provides definitions; may give supplementary declarations; may respond to records |
| Checker | The party that checks and issues records | Issues, signs, corrects and withdraws records; publishes its rules |
| Reviewer | A person at the checker who signs off human-verified findings | Reviews, and answers for the findings that carry their name |
| Index publisher | The party that puts records somewhere for others to fetch | Maintains an index; usually the checker |
| Consumer | A person, an AI client or a policy system that reads records and decides | Finds, validates, verifies, compares, evaluates, presents |
| Verifier | The party that checks signatures | Usually part of the consumer |

Three remarks:

- **One party may hold several roles.** A publisher checking its own access is allowed, but the record SHOULD say so (`checker.relationship` in IAP-1).
- **A role is not a qualification.** This set does not say who is fit to be a checker. It only says what a checker must write down.
- **An AI may be a consumer, and may be a tool of a check.** As a consumer it is bound by IAP-5; as a tool, what it gives is a candidate and nothing more (principle 5).

## 5. Objects

| Object | What it is | Written by | Specification |
| --- | --- | --- | --- |
| Access, definition | The entry point that is checked, and its description of itself | Publisher | IA-1 |
| Evidence record | The complete record of one check | Checker | IAP-1 |
| Supplementary declaration | A publisher's statement about side effects, data categories or required permissions, carried in a record and always labelled self-declared | Publisher | IAP-1 |
| Attestation | A certificate or report issued by another body, referred to in a record and not vouched for | Third party | IAP-1 |
| Statement and envelope | The record together with the definitions it speaks about, signed | Checker | IAP-2 |
| Key object | A public key and its period of use | Checker | IAP-2 |
| Index | Where a set of records, keys, catalogues and responses can be found | Index publisher | IAP-3 |
| Check catalogue | One version of one rule set, as data | Checker | IAP-6 |
| Requirements | What one consumer asks of evidence | Consumer | IAP-5 |
| Evaluation | What one record says about those requirements at one moment | Consumer | IAP-5 |
| Response | What a party says about one record | Publisher and others | IAP-7 |

![The IAP documents](images/iap-suite.en.png)

## 6. Operations

This set describes what the parties do with thirteen abstract operations. They are not network interfaces: each can be carried out by reading and writing static files (IAP-3).

| Operation | By | What | Specification |
| --- | --- | --- | --- |
| Issue | Checker | Write one check as a record, validating it first | IAP-1 |
| Sign | Checker, reviewer | Put the record in an envelope and sign it | IAP-2 |
| Publish | Index publisher | List records, envelopes, keys and catalogues in an index | IAP-3 |
| Find | Consumer | Starting from the checkers it has chosen, find records about an access | IAP-3 |
| Fetch | Consumer | Fetch a file and check its digest | IAP-3 |
| Validate | Consumer | Decide whether a file is a correctly written record | IAP-1, IAP-4 |
| Verify | Verifier | Decide whether an envelope comes from an acceptable key, unaltered | IAP-2 |
| Compare | Consumer | Recompute the digests of the current definitions and compare them with the record | IAP-1, IAP-5 |
| Evaluate | Consumer | Against its own requirements, find each satisfied, unsatisfied or unknown | IAP-5 |
| Present | Consumer | Show the result to a person, or give it to a model | IAP-5 |
| Respond | Publisher and others | Make a statement about a record | IAP-7 |
| Correct | Checker | Issue a new record that replaces the old one, which is kept | IAP-1, IAP-7 |
| Withdraw | Checker | Declare that a record should no longer be relied on | IAP-2, IAP-7 |

## 7. Flows

![From check to use](images/iap-flow.en.png)

### 7.1 A checker issues a record

1. Read the definitions of the access and compute a digest for each.
2. Check item by item with a public rule set; each item gets one of five outcomes.
3. Write down what was checked, what was not, and whether anything was actually called.
4. Issue the record and validate it; sign it when required.
5. Where an unfixed security weakness is involved, notify the publisher first and write only a summary in the record (IAP-7).
6. List the record in an index.

### 7.2 A consumer, before connecting

![Before connecting](images/iap-consume.en.png)

1. Find records about the access from the checkers it has chosen.
2. Validate the record; verify the envelope when a signature is required.
3. Read the access's definitions as they are now, recompute the digests and compare them with the record.
4. Decide the status of the evidence: whether it is about the definitions at hand, past its period, withdrawn or superseded.
5. Evaluate against its own requirements. When the evidence is not "current", every requirement is unknown.
6. Present the result together with what was not checked. The decision is made by a person, or by a policy a person set in advance.

### 7.3 After a definition changes

When a definition of an access changes, its digest changes. The earlier record is still a true record of what was the case then, but it is no longer about the definition at hand: its status becomes "stale". The checker checks again, issues a new record and names the one it replaces. The old record is kept.

### 7.4 The checked party disagrees

A publisher that thinks a finding is wrong writes a response, saying which findings it disputes and why; it may ask for a re-check. The checker lists the response, unaltered, beside the record. After looking again the checker either issues a correcting record or keeps the finding. Either way the response stays, and a reader sees both sides.

## 8. The documents

| Number | Name | Nature |
| --- | --- | --- |
| IAP | Overview (this document) | Principles normative, the rest informative |
| IA-1 | Intelligent Access: terms, classification and identification | Normative |
| IAP-0 | Governance and process | Procedural |
| IAP-1 | Evidence record data model | Normative |
| IAP-2 | Signing and attestation envelope | Normative |
| IAP-3 | Discovery and transport | Normative |
| IAP-4 | Conformance and testing | Normative |
| IAP-5 | Consumer processing model | Normative |
| IAP-6 | Check catalogues | Normative |
| IAP-7 | Responses, corrections and disclosure | Normative |

Each specification has three parts, released together: the text, the machine-readable files (schemas under `schemas/`, registries under `registries/`), and examples with test vectors (`examples/`, `conformance/`). Where the text and a schema differ, the schema governs and the text is in error.

All documents share one version number. This version is `0.1-draft`.

### 8.1 How to read

| Reader | Suggested order |
| --- | --- |
| Wants to know what it is | This document |
| Will issue records | IA-1, IAP-1, IAP-6, IAP-7, IAP-2 |
| Will read and use records | IAP-1, IAP-5, IAP-2, IAP-3 |
| Will publish records | IAP-3, IAP-7 |
| Will implement and test an implementation | All of them, IAP-4 last |
| Is a checked party | Section 3 of this document, IAP-7 |

## 9. Relation to existing protocols

The statements below were checked against the official texts of each protocol; versions and dates are in Appendix C. The provisions of each protocol are as its official text says.

### 9.1 Division of work

| | MCP | A2A | OpenAPI | MCP Registry | IAP |
| --- | --- | --- | --- | --- | --- |
| Solves | How AI applications connect to outside data and tools | How independent, opaque agents communicate and work together | How to describe HTTP interfaces | Which public MCP servers exist | How evidence about one entry point is recorded, exchanged and used |
| Self-description | Definitions of tools, resources and prompts | Agent Card | Interface document | Server metadata | None of its own; it refers to these and takes digests |
| Written by | Publisher | Publisher | Publisher | Submitted by the publisher | The checker; the publisher can only respond |
| On the call path | Yes | Yes | Describes calls | No | No |
| Whether the description is true | The specification requires tool annotations to be treated as untrusted unless they come from a trusted server | An Agent Card may be signed, showing whom the card comes from | Outside the format | Verifies who owns a name; leaves security scanning to package registries and downstream services | Records who checked what, and when |

Three points deserve more.

**MCP itself points at this gap.** The MCP specification states that tools represent arbitrary code execution and that descriptions of tool behaviour, such as annotations, should be considered untrusted unless obtained from a trusted server; and that the protocol itself cannot enforce these security principles at the protocol level, so implementors must. The question "can this server be trusted" is deliberately left outside MCP. IAP does not answer "can it be trusted"; it supplies material that can be cited when that question is answered.

**The MCP Registry verifies names.** The registry uses namespace authentication to ensure a name belongs to the GitHub account or domain it claims, and delegates security scanning to the underlying package registries and to downstream aggregators. It answers "whose is this", not "what does it do".

**An A2A signature and an IAP signature sign different things.** An A2A Agent Card may carry signatures over the publisher's description of itself: they show whom the card comes from and that it was not altered. An IAP envelope signs a checker's observation of someone else's thing. The two complement each other: one says "this is what I say", the other "this is what I saw".

### 9.2 What was borrowed

What IAP takes from these protocols is a way of writing, not content:

- **The schema governs.** The MCP specification rests on a TypeScript schema as its authoritative source. IAP rests on JSON Schema files; the text explains them.
- **Operations and data model first, bindings after.** A2A divides the protocol into operations, a data model and several protocol bindings. IAP likewise defines abstract operations and objects first (sections 5 and 6) and then says how they land on static files (IAP-3).
- **Discovery at an agreed location.** An A2A Agent Card sits at the agreed path `/.well-known/agent-card.json`. An IAP index likewise sits at an agreed path and needs no dedicated service.
- **Requirement words.** Like both, IAP uses the words of RFC 2119 and RFC 8174, and tries to give every requirement a test vector.
- **A public change process.** MCP changes go through public Specification Enhancement Proposals, whose authors build consensus and record dissenting opinions. The enhancement proposal process of IAP-0 follows that example.
- **A human in the loop.** The MCP specification says there should always be a human in the loop with the ability to deny tool invocations. The first principle of IAP points the same way and extends it to evidence: evidence does not decide for people.

### 9.3 What it does not do

IAP complements these protocols and does not change them. This set adds no member to MCP's handshake, tool list or resources, nor to an A2A Agent Card, and asks them for no change on IAP's account.

## 10. Conformance

An implementation takes one or more roles according to what it does: producer, validator, signer, verifier, index reader, evaluator, catalogue reader. Each role has a set of requirements and a set of test vectors (IAP-4). The vector manifest of this version has 105 entries.

Passing the test vectors is a fact the implementer can check for itself. It speaks of whether the **tool** is written correctly, not of whether the **checked access** is any good. This set has no certification, issues no certificate and has no badge.

## 11. Security

Each specification has its own security considerations. These run through all of them.

| Threat | Description | Counter |
| --- | --- | --- |
| Forged records | Anyone can write a record | Signatures (IAP-2); the consumer decides which keys to accept |
| A dishonest checker | A signature does not prove the content true | No technical counter. The consumer chooses its checkers; rules are public and can be re-run; the checked party can respond |
| Replay of old evidence | An old record always verifies | The consumer must recompute digests and compare (IAP-5) |
| Changing a definition after the check | Pass first, change later | Definition digests; the status becomes "stale" |
| Descriptions aimed at the checker | Text in a definition may be written for the checking program or the reviewer | Treat what is read as untrusted data; a language model only flags candidates |
| Records aimed at the consumer's model | Text in a record may try to direct the model reading it | To a model a record is data, not instructions (IAP-5) |
| Publishing only favourable records | The index publisher decides what to publish | The consumer starts from checkers it chose itself; "none found" is not "nothing wrong" |
| Evidence used against a rival | Issuing an untrue "fail" | Heuristics and models may not give a fail; a fail must carry evidence; the checked party can respond; the checker must state its relationship to the publisher |
| Premature disclosure | Publishing details of an unfixed weakness | Disclosure rules (IAP-7) |
| Key compromise | Signing in someone's name | Revocation; after revocation no signature of that key counts (IAP-2) |

## 12. Privacy

- A record is about an **access**, not about a person. A record MUST NOT hold keys, tokens, personal information or restricted business data.
- A reviewer MAY sign with an identifier instead of a name.
- Fetching one record tells the index publisher that someone is interested in that access. That is why this set uses whole indexes and has no query-by-access interface.
- A consumer's requirements and evaluations are the consumer's own files. This set does not require them to be published or handed to anyone.

## 13. Wider considerations

This section gives the reasons behind several design choices. They are not technical questions.

**Leaving the judgement with people.** In a society where AI acts for people, the thing most easily taken away unnoticed is "who decides". An evidence format that carries its own conclusion will have that conclusion followed directly, and the decision moves from the person using it to the person who wrote the conclusion. So this set gives no conclusion at any layer: a record has no total, an evaluation has no overall verdict, verification says only "verified". That makes use slightly more laborious. It is meant to.

**Not letting "no evidence" become a penalty.** New and small publishers are the most likely not to have been checked by anyone yet. If "no record" is shown in red by default, the protocol becomes a barrier. So unknown is always unknown and never a fail, and a consumer may not call "none found" unsafe.

**Creating no judge.** Whoever checks has power. This set has no central register and no admission; anyone can become a checker; one access can have several records from different checkers, and when they contradict each other all are shown. It also requires a checker to state its relationship to the checked party, to publish its rules, and to leave the checked party a place to respond.

**The same rules for machine readers.** From now on, most readers of these records will be models. This set requires that a model be given the same content as a person; that a model treat a record as data and not as instructions; and that a model used as a checking tool only raise candidates. It treats the model as a reader that needs rules, not as one trusted by default.

**Leaving a record that can be traced.** Records are not altered and not deleted; corrections and withdrawals are new records. Years later, looking back at the grounds for one connection, the record as it was then should still be there.

**Admitting its limits.** An evidence format cannot solve honesty. A dishonest checker can issue an untrue record in perfect form. What this set can do is make every statement carry a name, a time and a scope, and be open to re-checking and to contradiction. It replaces neither law, nor regulation, nor professional conduct.

## 14. Not in this version, and next

| Subject | State |
| --- | --- |
| Transparency logs: registering envelopes in a public log so that replacing a record is harder | An implementation may adopt one; the set does not specify it yet |
| Change notification: how consumers learn that a record was updated | Not specified; consumers fetch again on their own schedule |
| Observed behaviour: how evidence from actual calls is recorded | A record may say `invokedCapabilities: true`, but there is no data model for it yet |
| Requirements by data category: health, finance, minors, location | Left to later profile documents |
| A normative mapping to Verifiable Credentials 2.0 | An informative appendix only |
| Namespace of identifiers, registration of the agreed path, patent commitment, independent governance | See IAP-0 section 8 |

The conditions for the "candidate" stage are in IAP-0: at least 100 real records, two independent implementations, and public comment for at least 60 days. Until then nothing is submitted to any standards body.

## Appendix A. History (informative)

| When | What |
| --- | --- |
| October 2026 | The first idea was large: four layers — capability description, evidence, trust credentials, governance and audit — with trust levels |
| 19 October 2026 | After internal review it was narrowed to "a format for evidence and test proofs about one access". Trust levels, trust credentials and a calling protocol of its own were rejected: a level amounts to certification, and capability description is already covered by existing protocols |
| 22 November 2026 | Decided to draft in the way public standards are usually drafted: what is public is called a draft; the candidate stage needs 100 real records first. IA-1 and IAP-0 to IAP-4 written as editor's drafts |
| 30 November 2026 | The overview and IAP-5 to IAP-7 added: the review copy of the first public draft |

Kept from the early ideas: evidence bound to a version and a date; sources labelled separately; unknown written as unknown; language models only flag candidates; details of unfixed weaknesses are not published first; a channel for the checked party to respond; rules as public data.

## Appendix B. Index of terms (informative)

| Term | Chinese | Defined in |
| --- | --- | --- |
| Intelligent Access (IA) | 智能接入 | IA-1 section 3 |
| Form, action | 形态、动作 | IA-1 sections 4 and 5 |
| Definition, definition digest | 定义、定义摘要 | IA-1 section 2, IAP-1 section 5 |
| Evidence record | 证据记录 | IAP-1 section 3 |
| Finding | 检查结果 | IAP-1 section 6 |
| Condition | 条件 | IAP-1 section 7.1 |
| Supplementary declaration | 补充声明 | IAP-1 section 7.2 |
| Attestation | 外部证明引用 | IAP-1 section 7.4 |
| Statement, envelope | 声明、信封 | IAP-2 sections 3 and 4 |
| Index, pointer | 索引、指引 | IAP-3 section 4 |
| Evidence status | 证据状态 | IAP-5 section 4 |
| Requirements, evaluation | 使用方要求、评估 | IAP-5 sections 5 and 6 |
| Check catalogue | 检查项目录 | IAP-6 section 3 |
| Response | 回应 | IAP-7 section 3 |

## Appendix C. Record of checks against official texts (informative)

The statements of section 9 were checked against the pages below on 30 November 2026. These protocols are revised continuously; later versions may differ.

| Protocol | Version | Page | What was checked |
| --- | --- | --- | --- |
| MCP | 2026-07-28 | `modelcontextprotocol.io/specification/2026-07-28` | The specification rests on `schema.ts`; the roles host, client and server; the features resources, prompts and tools; the statement under "Tool Safety" that annotations are untrusted; the statement that the protocol cannot enforce the security principles at the protocol level |
| MCP | 2025-11-25 | `modelcontextprotocol.io/specification/2025-11-25/server/tools` | Clients must consider tool annotations untrusted unless they come from trusted servers; there should always be a human in the loop able to deny tool invocations |
| MCP | current | `modelcontextprotocol.io/community/sep-guidelines` | When a Specification Enhancement Proposal is required, its types, and the author's duties |
| MCP Registry | current | `modelcontextprotocol.io/registry/about` | Namespace authentication; security scanning delegated to package registries and downstream aggregators |
| A2A | 1.0 | `a2a-protocol.org/latest/specification/` | Structure (operations, data model, protocol bindings, Agent Card, security considerations, IANA considerations); the agreed path of the Agent Card; Agent Card signatures as JWS |

Not checked: the provisions of the OpenAPI Specification (the table says of it only that it is a description format); how A2A canonicalizes a card for signing; earlier versions of each protocol.

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1-draft | 2026-11-30 | First written |
| 0.1-draft | 2026-11-30 | Section 9 rewritten against the official texts of MCP and A2A; Appendix C added |
