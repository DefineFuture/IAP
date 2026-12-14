# IA-1 — Intelligent Access: Terms, Classification and Identification

| | |
| --- | --- |
| Version | 0.1-draft (first public draft) |
| Date | 2026-11-30 |
| Editor | Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司) |
| Licence | Text: CC BY 4.0. Registries and schemas: Apache-2.0 |
| Language | Translation of the Chinese text. Where the two differ, the Chinese text governs for now (IAP-0, section 8) |

## Status of this document

This is the **first public draft**, published for comment on 15 December 2026. It is proposed by the CapaLens project. It is not a standard adopted by any standards body, and it is not part of MCP. The principles and structure of the whole set are in the overview (IAP). Maturity stages and the change process are in IAP-0.

## Abstract

This document defines "Intelligent Access (IA)" and gives the criteria, the code tables for forms and actions, the entity model, and the way to refer to one Intelligent Access. The IAP specifications use these terms and codes to say whom a piece of evidence is about.

## 1. Conventions

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY in this document are to be interpreted as described in RFC 2119 and RFC 8174 when, and only when, they appear in capitals.

Sections 3 to 7 are normative. Sections 2, 8 and 9 and all examples are informative.

## 2. Terms

| Term | Meaning |
| --- | --- |
| Intelligent Access (IA) | See section 3. In running text also "an access" |
| Contract | A written agreement: which input is accepted, which output is returned, which commands exist, how arguments are structured |
| Form | The way an access is offered, for example an MCP server or a command-line tool |
| Action | The kind of thing that can be done through an access: read, write, execute, orchestrate |
| Definition | An access's description of itself, for example the name, description, input and output schema and annotations of an MCP tool |
| Publisher | The party that publishes an access |
| Software | The product or service an access belongs to |
| Vendor | The organisation or person that provides the software |
| Reference | The data structure that names an access; see section 7 |

## 3. Definition and criteria

### 3.1 Definition

> **Intelligent Access:** an interface, or a tool wrapping one, that offers programs a stable calling contract and through which an AI can connect to outside systems to read or write data, execute operations, or orchestrate other systems.

"Intelligent" describes the relation of the entry point to AI workflows. The service itself need not contain a model.

### 3.2 Criteria

An object is an Intelligent Access only when all three hold:

1. It MUST have a stable contract meant for programs.
2. An AI MUST be able to call it, directly or through a wrapper.
3. It MUST be able to perform at least one of the actions of section 5.

### 3.3 What is not an Intelligent Access

The following are not Intelligent Accesses and MUST NOT be registered as one on their own:

- software that has only a graphical interface and no contract for programs;
- abilities of the AI itself, such as built-in web search, screenshots and clicking;
- static data sets and plain tutorials;
- description files as such, for example an OpenAPI document, llms.txt or an Agent Card. They SHOULD be attached to the access they describe, as its definition or as a way to discover it.

### 3.4 Neutrality

"Intelligent Access" is a neutral umbrella term. A system that uses this specification MUST NOT present "is an Intelligent Access" as proof of quality, security or reliability, and MUST NOT present "registered" as "checked".

## 4. Forms

### 4.1 Form codes

Form codes are registered in `registries/forms.json`. An access MUST have exactly one form code. Six classes and fifteen codes are registered:

| Class | Code | Description |
| --- | --- | --- |
| A. AI-native | `mcp` | MCP server, remote or local |
| | `a2a` | Agent-to-agent protocol |
| | `skill` | Agent skill |
| | `ai_plugin` | Plugin or app of an AI platform |
| B. General program interfaces | `web_api` | REST, GraphQL, gRPC, WebSocket |
| | `sdk` | SDK or library |
| | `cli` | Command-line tool |
| C. Events and messaging | `event_webhook` | Webhook, event subscription, push stream |
| | `message_protocol` | Message broker protocol |
| D. Direct data access | `database` | Database protocol or query interface |
| | `file_storage` | File or object storage |
| E. Interface automation (edge) | `browser_automation` | Browser automation |
| | `desktop_rpa` | Desktop automation and RPA |
| F. Orchestration and the physical world (edge) | `gateway` | Aggregating gateway |
| | `device_control` | Device and robot control |

### 4.2 Edge classes

Classes E and F are edge classes. An access of an edge class MAY be registered, but a system that shows it SHOULD mark it separately, because its contract does not lie with the party being operated, or because the consequences of its actions are heavier.

### 4.3 New forms

A form that the registry does not list SHOULD be put under the closest code first, and a new code requested through an enhancement proposal as IAP-0 describes. An implementation MUST NOT invent codes.

## 5. Actions

### 5.1 Action codes

Action codes are registered in `registries/vocabulary.json`:

| Code | Meaning | Examples |
| --- | --- | --- |
| `read` | Read | Look up records, search documents |
| `write` | Write | Create tickets, change data |
| `execute` | Execute | Pay, deploy, delete, send messages |
| `orchestrate` | Orchestrate | Direct other agents, devices or workflows |

The consequences of the four actions grow in that order. An access may support several actions; when one value has to stand for them, it MUST be the heaviest.

### 5.2 Actions and forms are independent

Action and form are two independent dimensions; one MUST NOT be inferred from the other. One action can be done through different forms, and one form can carry different actions.

## 6. Entity model

There are three layers: **vendor → software → access.**

- An access is one form of one software.
- Each form of the same software MUST count as its own access. For example, the REST API, the GraphQL API, the official MCP server, the command-line tool and the SDK of one code-hosting platform are five accesses.
- A version is an attribute of an access; a version MUST NOT be counted as another access.
- A third-party wrapper MAY be registered as an access, but MUST be marked as not officially published, through `publisher.official`.

## 7. Identification and reference

### 7.1 Existing identifiers are reused

This specification issues no new numbers. A reference to an access MUST use one of these identifier schemes:

| Scheme code | Identifier | Used for |
| --- | --- | --- |
| `mcp-registry-name` | The server name in an MCP registry | MCP servers registered in a registry |
| `url` | The URL of an endpoint, a description document or an Agent Card | Remote endpoints, OpenAPI documents, Agent Cards |
| `purl` | A Package URL | SDKs, command-line tools, packages of local MCP servers |
| `repo-path` | A repository URL plus a path | Skills, and tools not published as packages |

When an access has several usable identifiers, the one its publisher announces SHOULD be preferred.

### 7.2 The reference object

A reference is a JSON object with the members `scheme` and `value`. Example:

```json
{"scheme": "url", "value": "https://inventory.example.com/mcp"}
```

### 7.3 Definition digests

An identifier alone does not say which version of the description was seen. When an access is referred to for evidence, the digests of the definitions that were read MUST be given as well. How a digest is computed is in IAP-1 section 5.

## 8. Borderline cases (informative)

| Object | Counts | Reason |
| --- | --- | --- |
| An order-lookup interface with an OpenAPI document | Yes | It has a contract and can read |
| An MCP server published by a vendor | Yes | An AI-native entry point |
| A web back office that can only be operated by clicking in a browser | No | No contract for programs |
| A browser automation tool | Edge | The contract lies with the automation tool |
| An AI's built-in web search | No | An ability of the AI itself |
| An OpenAPI file | Not counted on its own | It is a definition, attached to its access |

## 9. Security and privacy considerations (informative)

- An identifier may contain an internal host name or path. Before a reference is made public, it SHOULD be confirmed that it reveals nothing unpublished.
- Form and action codes say only "what it is and what it can do". They do not say whether the risk is under control. A reader should not infer security from a code.

## 10. Registry considerations

`registries/forms.json` and `registries/vocabulary.json` are the machine-readable part of this specification. Adding or changing a code MUST go through an enhancement proposal as IAP-0 describes. A published code MUST NOT change its meaning; a retired code stays in the registry, marked as deprecated.

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1-draft | 2026-11-22 | First editor's draft |
| 0.1-draft | 2026-11-30 | Part of the first public draft; content unchanged |
