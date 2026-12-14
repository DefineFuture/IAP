# IAP-3 — Intelligent Access Protocol: Discovery and Transport

| | |
| --- | --- |
| Version | 0.1-draft (first public draft) |
| Date | 2026-11-30 |
| Editor | Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司) |
| Licence | Text: CC BY 4.0. Schemas and test vectors: Apache-2.0 |
| Schema | `schemas/index.schema.json` |
| Language | Translation of the Chinese text. Where the two differ, the Chinese text governs for now (IAP-0, section 8) |

## Status of this document

This is the **first public draft**, published for comment on 15 December 2026. IAP is proposed by the CapaLens project. It is not a standard adopted by any standards body, and it is not part of MCP. Maturity stages and the change process are in IAP-0.

## Abstract

This document specifies how evidence records are stored, published and found: file names, the format of an index file, agreed locations on websites and in code repositories, and the steps and limits for a consumer fetching records.

It uses only static files and HTTPS. It requires no party to run a dedicated service, and no record to pass through any intermediary.

## 1. Conventions

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY in this document are to be interpreted as described in RFC 2119 and RFC 8174 when, and only when, they appear in capitals.

Sections 3 to 8 are normative.

## 2. Terms

This document uses the terms of IA-1, IAP-1 and IAP-2. In addition:

| Term | Meaning |
| --- | --- |
| Index | A JSON file that lists a set of records and where they are |
| Index publisher | The party that puts records and an index somewhere for others to fetch |
| Pointer | An entry in an index that points to another index |

The index publisher is usually the checker. The publisher of an access can also be an index publisher: it can publish pointers to the indexes of the checkers that checked it.

## 3. Files

### 3.1 Names

| Content | File name |
| --- | --- |
| Record (IAP-1) | Ends in `.iap.json` |
| Envelope (IAP-2) | Ends in `.iap.dsse.json` |
| Index | `iap-index.json`, or the agreed location of section 5 |
| Check catalogue (IAP-6) | Contains the rule set identifier and version, for example `example-rules-2026.11.json` |
| Response (IAP-7) | Ends in `.iap.response.json` |

The rest of the file name SHOULD be the UUID of the record identifier, for example `9a4e7c20-3b1d-4f58-8a6c-2e5d0b9f1c34.iap.json`.

All files are encoded in UTF-8 without a byte order mark.

### 3.2 Recognition

This version registers no media type. A server SHOULD serve these files as `application/json`.

A consumer MUST NOT rely on `Content-Type` or on the file name to tell what a file is; it MUST recognise it by content:

- a file with `iapVersion` and `recordId` is a record;
- a file with `payloadType` and `signatures` is an envelope;
- a file with `iapIndex` is an index;
- a file with `iapCatalogue` is a check catalogue;
- a file with `iapResponse` is a response.

### 3.3 Immutability

Once a record or an envelope is published, the content at its address MUST NOT change. Corrections and withdrawals are issued as new files, as IAP-2 section 8 says.

Superseded and withdrawn records MUST stay at their address. Deleting them erases what was the case then.

## 4. The index

### 4.1 Structure

| Member | Required | Content |
| --- | --- | --- |
| `iapIndex` | Yes | The version of this document, currently `"0.1-draft"` |
| `publisher` | Yes | The index publisher: `name`, and optionally `url` |
| `updatedAt` | Yes | When the index was last updated |
| `contact` | No | How to reach the index publisher, so that a checked party can respond (IAP-7) |
| `keys` | No | A list of key objects (IAP-2 section 5.3) |
| `catalogues` | No | A list of check catalogues (IAP-6): the identifier and version of the rule set, `url`, `sha256` |
| `records` | No | A list of record entries; section 4.2 |
| `pointers` | No | A list of pointers; section 4.3 |
| `next` | No | The address of the next page of the index |

At least one of `records` and `pointers` MUST be present.

### 4.2 Record entries

| Member | Required | Content |
| --- | --- | --- |
| `recordId` | Yes | The record identifier |
| `subject` | Yes | `subject.ref` and `subject.form` of the record, copied as they are |
| `finishedAt` | Yes | The record's `time.finishedAt` |
| `validUntil` | No | The record's `time.validUntil` |
| `status` | Yes | `current`, `superseded`, `withdrawn` |
| `supersededBy` | Conditional | When `status` is `superseded`, the identifier of the record that replaces it |
| `record` | Conditional | The record file: `url` and `sha256` |
| `envelope` | Conditional | The envelope file: `url` and `sha256` |
| `responses` | No | Responses about this record (IAP-7): `responseId`, `from`, `kind`, `url`, `sha256` |

Rules:

1. At least one of `record` and `envelope` MUST be present.
2. `url` MAY be a relative reference, resolved against the address of the index file itself.
3. `sha256` is the SHA-256 of the bytes of the file, as 64 lowercase hexadecimal characters. A consumer MUST check it after fetching.
4. `status` is copied for convenience of lookup. Where it disagrees with the record itself, the record and the envelope govern (IAP-1 section 7.3, IAP-2 section 8).
5. When the `subject`, `finishedAt` or `validUntil` copied into an entry disagrees with the record, a consumer MUST discard the entry.
6. The `responseId`, `from` and `kind` copied into `responses` MUST agree with the response file, and the `respondsTo` of the response file MUST be the `recordId` of this entry. An index publisher MUST NOT alter a response it lists (IAP-7 section 3.6).

In the test vectors of IAP-4, rules 3, 5 and 6 are called X1, X2 and X3. X1 applies equally to the files listed in `catalogues` and `responses`.

An index MUST NOT contain any evaluation of an access, any basis for ranking, or any summary conclusion. The order of entries in an index has no meaning.

### 4.3 Pointers

A pointer points to another index:

| Member | Required | Content |
| --- | --- | --- |
| `url` | Yes | The address of the other index; it MUST be `https` |
| `publisher` | No | The name of the publisher of that index |
| `about` | No | A list of reference objects: which accesses that index concerns |

A pointer is a statement of its publisher. It says only "there are related records over there"; it does not vouch for the content of those records.

A publisher of an access may well point only to checkers that are favourable to it. A consumer SHOULD NOT read "the publisher gives no pointer" as "nobody checked it", and SHOULD NOT take the pointers for the whole picture.

### 4.4 Paging

An index file MUST NOT exceed 2 MiB, and MUST NOT contain more than 1000 record entries. Beyond that, `next` is used for paging. The `keys` of the first page govern for all pages.

## 5. Agreed locations

### 5.1 Websites

An index publisher MAY place an index at:

```
https://{host}/.well-known/iap.json
```

The path follows the form of RFC 8615. The suffix `iap.json` is **not** registered with IANA at present; it is provisional (IAP-0 section 8).

An index at this location speaks for the owner of the host name:

- a checker uses it to publish the records it issued and its own public keys;
- a publisher of an access uses it to publish pointers.

### 5.2 Code repositories

An index publisher MAY place, at the root of a repository:

```
.iap/index.json
.iap/records/{UUID}.iap.json
.iap/records/{UUID}.iap.dsse.json
.iap/responses/{UUID}.iap.response.json
.iap/catalogues/{rule set}-{version}.json
```

In an index inside a repository, addresses SHOULD be relative, so that the index still works after the repository is copied or mirrored.

### 5.3 Delivered with files

Records and envelopes MAY also travel as ordinary files, for example attached to a release, as a product of continuous integration, or by e-mail. There is then no index, and the recipient validates directly by IAP-1 and IAP-2.

## 6. Lookup

A consumer that wants to know whether there is evidence about an access:

1. **Starts from the checkers it has chosen.** It fetches their indexes. This is the preferred source, because the consumer itself decided to rely on these checkers.
2. **May also look at the publisher's pointers.** When the reference of the access is in the `url` scheme, it fetches `https://{host of that address}/.well-known/iap.json` and reads its `pointers`. Whether to follow a pointer is the consumer's decision.
3. **Matches.** In the `records` of an index it looks for entries whose `subject.ref` equals the target. In the comparison, `scheme` and `value` MUST be the same character for character. This version specifies no normalization of addresses.
4. **Fetches and checks.** It fetches the record or envelope, checks `sha256`, validates by IAP-1, and verifies by IAP-2 when there is an envelope.
5. **Compares with the present.** It recomputes the digests of the access's current definitions and compares them with those in the record (IAP-1 section 5.3). If they differ, earlier findings need another look.

How to decide the status of the evidence after fetching, and how to evaluate it against the consumer's own requirements, is in IAP-5.

The weight of a record found through a pointer depends on the checker that issued it, not on who pointed.

Finding no record means only "none was found at these locations". A consumer MUST NOT present that as "failed" or "unsafe", and MUST NOT present it as "nothing wrong".

## 7. Transport

### 7.1 Requirements

- Indexes, records, envelopes and keys fetched over a network MUST be fetched over HTTPS, with the certificate verified.
- A consumer MUST NOT send credentials, cookies or anything that identifies a user in these requests.
- An index publisher MUST allow the index it publishes, and the files it lists, to be read without logging in. Records that need a login to read are not published in the sense of this document; they travel with files as in section 5.3.
- An index publisher SHOULD provide `ETag` or `Last-Modified`, and a consumer SHOULD use conditional requests.

### 7.2 Limits

A consumer MUST set limits and give up beyond them. Suggested defaults:

| Item | Limit |
| --- | --- |
| One index file | 2 MiB |
| One record or envelope | 1 MiB |
| Index pages followed in one lookup | 20 |
| Levels of pointers followed in one lookup | 1 |
| Redirects | 3 |
| Time for one request | 15 seconds |

Pointers MUST NOT be followed recursively: having reached an index through a publisher's pointer, a consumer MUST NOT follow the pointers in that index.

### 7.3 Redirects

When the index that holds keys is fetched, a redirect MUST NOT leave the original host name. If it does, the consumer MUST give up. Only then is "this public key is published under this host name" a true statement.

## 8. Publishing public keys

A checker places key objects in the `keys` of its own index.

- A public key a consumer obtains from an index shows only "this key is published under this host name". Whether to accept it is the consumer's decision (IAP-2 section 6.2).
- A consumer SHOULD remember the public key it first accepted. When a key it has not seen before appears for the same checker, it SHOULD alert rather than accept automatically.
- When a record and a public key come from the same repository or the same bundle of files, the key offers no independent assurance.

## 9. Security considerations

**Server-side request forgery.** Pointers and `url` values are given by others. A consumer that runs on a server MUST refuse requests to internal, loopback and link-local addresses, checking the actual address after the name is resolved and before the connection is made.

**Resource exhaustion.** Paging and pointers without limits let a consumer fetch files without end. The limits of section 7.2 are required.

**Selected evidence.** An index publisher decides which records to publish. An index full of passing records does not mean there are no failing ones. A consumer SHOULD prefer the checkers it chose itself.

**Tampered mirrors.** A record copied elsewhere may have been altered. Without an envelope, `sha256` means something only when the index itself is trustworthy. Use the envelope of IAP-2 against tampering.

**Stale indexes.** A cache or mirror may serve an old index in which a withdrawn record is still marked `current`. A consumer SHOULD look at `updatedAt`, and fetch again before an important decision.

**Index content is untrusted data.** Names and addresses may contain text meant to mislead a person or a model. Index content SHOULD be handled as untrusted data before it is shown to a person or given to a model.

## 10. Privacy considerations

- Fetching the record of one access tells the index publisher "someone is interested in this access". A consumer MAY fetch the whole index and match locally instead of fetching one item. That is one reason this document specifies no query-by-access interface.
- A public index reveals which accesses a checker checked. A checker SHOULD NOT put non-public checks done for a client into a public index.
- Repository paths and internal host names may appear in references. They SHOULD be confirmed before publication.

## 11. Registry considerations

The names this document uses and that are not yet registered are all listed in IAP-0 section 8:

- the suffix `iap.json` of the agreed path (RFC 8615 requires registration);
- the file name suffixes `.iap.json`, `.iap.dsse.json` and `.iap.response.json` (they need no registration, but may collide with someone else's).

This document registers no media type and no link relation.

## 12. Examples (informative)

Complete index examples, and indexes that must be refused, are in `conformance/index/`. All examples are fictional.

A checker's index:

```json
{
  "iapIndex": "0.1-draft",
  "publisher": {"name": "Example Checker Team", "url": "https://checker.example.org"},
  "updatedAt": "2026-11-21T09:00:00Z",
  "keys": [
    {"keyid": "(64 hexadecimal characters)", "alg": "ed25519", "publicKey": "(Base64)",
     "notBefore": "2026-11-01T00:00:00Z"}
  ],
  "records": [
    {
      "recordId": "urn:uuid:9a4e7c20-3b1d-4f58-8a6c-2e5d0b9f1c34",
      "subject": {"ref": {"scheme": "url", "value": "https://inventory.example.com/mcp"}, "form": "mcp"},
      "finishedAt": "2026-11-20T08:00:21Z",
      "validUntil": "2027-02-18T08:00:21Z",
      "status": "current",
      "envelope": {"url": "records/9a4e7c20-3b1d-4f58-8a6c-2e5d0b9f1c34.iap.dsse.json",
                   "sha256": "(64 hexadecimal characters)"}
    }
  ]
}
```

A pointer published by the publisher of an access:

```json
{
  "iapIndex": "0.1-draft",
  "publisher": {"name": "Example Logistics Ltd."},
  "updatedAt": "2026-11-21T12:00:00Z",
  "pointers": [
    {"url": "https://checker.example.org/.well-known/iap.json",
     "publisher": "Example Checker Team",
     "about": [{"scheme": "url", "value": "https://inventory.example.com/mcp"}]}
  ]
}
```

## Appendix A. What is not specified, and why (informative)

- **No query interface.** Static files can sit on any website or in any repository without a running service. A query-by-access interface would tell the index publisher what the consumer is interested in, and would raise the bar for publishing.
- **No central register.** Each checker publishes its own records. This document neither requires nor assumes a place that gathers all records.
- **Nothing written into existing protocols.** This document adds no member to MCP's handshake or tool list, nor to an Agent Card. IAP runs beside those protocols and does not change them.
- **No push.** How consumers are told that a record was updated is not specified in this version. A consumer fetches the index again on its own schedule.

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1-draft | 2026-11-22 | First editor's draft |
| 0.1-draft | 2026-11-30 | First public draft: the index gains `contact`, `catalogues` and `responses` on entries; the cross-check rules are numbered X1 to X3 |
