# IAP-2 — Intelligent Access Protocol: Signing and Attestation Envelope

| | |
| --- | --- |
| Version | 0.1-draft (first public draft) |
| Date | 2026-11-30 |
| Editor | Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司) |
| Licence | Text: CC BY 4.0. Schemas and test vectors: Apache-2.0 |
| Schemas | `schemas/statement.schema.json`, `schemas/envelope.schema.json`, `schemas/key.schema.json` |
| Language | Translation of the Chinese text. Where the two differ, the Chinese text governs for now (IAP-0, section 8) |

## Status of this document

This is the **first public draft**, published for comment on 15 December 2026. IAP is proposed by the CapaLens project. It is not a standard adopted by any standards body, and it is not part of MCP. Maturity stages and the change process are in IAP-0.

## Abstract

This document specifies how an evidence record (IAP-1) is signed: the record is placed in an in-toto statement, the statement in a DSSE envelope, and the envelope is signed with Ed25519. It also specifies how a verifier verifies.

A signature answers two questions: which key the record comes from, and whether the record was altered after signing. It does not answer whether the content of the record is true.

## 1. Conventions

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY in this document are to be interpreted as described in RFC 2119 and RFC 8174 when, and only when, they appear in capitals.

Sections 3 to 8 are normative. The appendices are informative.

## 2. Terms

This document uses the terms of IA-1 and IAP-1. In addition:

| Term | Meaning |
| --- | --- |
| Statement | An in-toto Statement v1: it says "these subjects have this predicate" |
| Envelope | A DSSE (Dead Simple Signing Envelope): a payload with one or more signatures |
| Signer | The party that holds a private key and signs; usually the checker |
| Verifier | A person or program that verifies an envelope |
| Key identifier | An identifier computed from a public key; section 5.2 |

## 3. The statement

### 3.1 Structure

A statement is a JSON object with four members:

| Member | Value |
| --- | --- |
| `_type` | Always `https://in-toto.io/Statement/v1` |
| `subject` | A list of subjects; section 3.2 |
| `predicateType` | Always `https://capalens.com/iap/predicate/evidence-record/0.1-draft` |
| `predicate` | One complete IAP-1 record |

`predicate` MUST be a record that passes IAP-1 validation. A signer MUST NOT sign a record that does not.

A statement MUST carry exactly one record.

### 3.2 The subject list

`subject` is generated from the record's `subject.definitions`, item by item, in the same order. Each item:

| Member | Value |
| --- | --- |
| `name` | The `name` of the definition |
| `digest` | `{"sha256": "…"}`, equal to the `value` of the definition's digest |
| `annotations` | `kind` and `canonicalization`, taken from that definition |

When the record's `subject.definitions` is empty (IAP-1 section 5.4), `subject` MUST have exactly one item: `name` is `subject.ref.value`, `digest.sha256` is the SHA-256 of the UTF-8 bytes of that string, and `annotations` is `{"kind": "reference"}`.

The `subject` of the statement and the definitions of the record MUST correspond one to one: same names, same digests, none more and none fewer.

When `canonicalization` is `RFC8785`, the `sha256` value here is the digest of the definition after canonicalization, not of the bytes of the definition file. A general in-toto tool that compares against file bytes will not find a match. A consumer SHOULD read `annotations.canonicalization`.

## 4. The envelope

### 4.1 Structure

An envelope is a JSON object:

| Member | Value |
| --- | --- |
| `payloadType` | Always `application/vnd.in-toto+json` |
| `payload` | The bytes of the statement, Base64-encoded (RFC 4648 section 4, with padding) |
| `signatures` | A list of signatures, at least one |

Each item of `signatures` has `keyid` (section 5.2) and `sig` (the Base64 of the signature bytes).

### 4.2 What is signed

The input of the signature is the pre-authentication encoding of DSSE:

```
PAE = "DSSEv1" SP LEN(type) SP type SP LEN(body) SP body
```

where `type` is the UTF-8 bytes of `payloadType`, `body` is the payload bytes after Base64 decoding, `LEN` is the number of bytes in decimal ASCII, and `SP` is one space.

### 4.3 The bytes of the payload

A signer SHOULD serialize the statement into the payload according to RFC 8785, so that different implementations signing the same record produce the same payload bytes.

A verifier MUST verify the payload bytes exactly as received, and MUST NOT parse and re-serialize them first.

## 5. Keys

### 5.1 Algorithm

This version specifies one signature algorithm: Ed25519 (RFC 8032). An implementation MUST support it.

Envelopes of this version MUST NOT use another algorithm. New algorithms are added by the process of IAP-0.

### 5.2 Key identifier

`keyid` is the SHA-256 of the 32-byte public key, written as 64 lowercase hexadecimal characters.

A verifier MUST compute `keyid` from the public key itself and compare it with the value in the envelope; it MUST NOT choose a key only by the `keyid` the envelope gives.

### 5.3 The key object

A public key and its period of use are published as a key object:

| Member | Required | Content |
| --- | --- | --- |
| `keyid` | Yes | The key identifier of section 5.2 |
| `alg` | Yes | Always `ed25519` |
| `publicKey` | Yes | The Base64 of the 32-byte public key |
| `notBefore` | Yes | When use begins |
| `notAfter` | No | When use ends |
| `revoked` | No | Revocation: the time `at` and a `reason` |

Times are in the format of IAP-1 section 6.5. Where key objects are placed and how they are obtained is specified in IAP-3.

### 5.4 Use of keys

- A signer MUST generate keys for signing only, and MUST NOT reuse TLS, code-signing or account-login keys.
- A private key MUST NOT appear in a record, an envelope, a repository or a log.
- A signer that finds a private key may have leaked MUST publish a revocation. A published revocation MUST NOT be undone.
- When a new key replaces an old one, the old key object MUST be kept, with `notAfter` set. Deleting an old key makes earlier envelopes impossible to verify.

## 6. Verification

### 6.1 Steps

A verifier MUST carry out the following steps in order. If any step fails, the conclusion is "not verified", with the number of that step.

| Number | Check |
| --- | --- |
| V1 | The envelope is well formed: `payloadType` is the specified value, `payload` and each `sig` are valid Base64, and `signatures` has at least one item |
| V2 | At least one signature verifies, over the input of section 4.2, with a public key the verifier **has accepted**, and the key identifier computed from that key equals `keyid` |
| V3 | The decoded payload is a JSON object whose `_type` and `predicateType` are the specified values |
| V4 | `predicate` is a record that passes IAP-1 validation, including the semantic rules |
| V5 | The `subject` of the statement corresponds one to one with the definitions of the record (section 3.2) |
| V6 | When the verifier holds the key object of that public key: the record's `time.finishedAt` is not earlier than `notBefore`, is earlier than `notAfter` (if present), and the key is not revoked |

In V6, a signature by a revoked key MUST be treated as not verified. The only exception is a verifier whose own records show that it obtained and verified the envelope before the time of revocation.

### 6.2 "Accepted public keys"

Which public keys are acceptable is decided by the verifier. This document does not say where trust comes from.

A public key obtained from the same place as the envelope shows only that envelope and key belong together; it does not show that they belong to the checker they claim. A verifier SHOULD confirm a public key through an independent channel, such as the checker's official website, an existing business relationship, or an exchange in person.

### 6.3 Wording of the conclusion

Verification has two conclusions: "verified", and "not verified" with a reason.

An implementation MUST NOT present "verified" as "trusted", "secure", "certified" or "passed". Verified means only that the record comes from a certain key and that its content was not altered.

## 7. Several signatures

An envelope MAY carry several signatures. Each signature means that the holder of that key issued the same statement.

- A verifier MUST verify each signature separately and report each result separately.
- One signature that fails does not invalidate the others.
- Which signatures are needed before the record is relied on is a matter of the verifier's policy.

A reviewer MAY add a signature with their own key, to answer for the findings in the record that carry their name.

## 8. Replacement and withdrawal

A signed record MUST NOT be altered. To correct one, the signer issues a new record whose `relations.supersedes` points at the old one.

When to correct and when to withdraw is in IAP-7 section 5. To withdraw, the signer issues a new record: the same `recordId` as the withdrawn record, the same content, with `relations.withdrawn` added, and signs it again. A verifier that sees two envelopes with the same `recordId` MUST go by the one that carries `withdrawn`.

A withdrawal can only be made with the key of the original signer. A "withdrawal" signed by another key MUST be ignored.

## 9. Security considerations

**A signature does not prove the content true.** A dishonest checker can sign an untrue record. How much weight a consumer gives a record depends on who the checker is, not on whether it is signed.

**There is no trusted time.** The time in a record is written by the signer. This document specifies no timestamp service. After a key is revoked, a verifier cannot tell from the envelope alone whether it was signed before or after the revocation, which is why section 6.1 requires all of them to be treated as not verified.

**Replay.** An old envelope verifies for ever. Passing verification does not mean the record still applies. A consumer MUST recompute the digests of the current definitions and compare, as IAP-1 section 10 says, and watch `time.validUntil`.

**Collision and confusion of key identifiers.** A verifier must compute the key identifier itself (section 5.2), so that an envelope cannot lead it to the wrong public key by carrying someone else's `keyid`.

**Parsing the payload.** A payload comes from an untrusted party. A verifier SHOULD verify the signature before parsing the payload, and limit the size of the payload (IAP-3 gives limits).

**Differences between canonicalization implementations.** When two implementations of RFC 8785 disagree, the same definition gets different digests. IAP-4 provides test vectors for canonicalization; an implementation MUST pass them.

**This document specifies no transparency log.** Registering envelopes in a public log makes it hard for a signer to replace a record quietly. That is a useful addition, but outside this document; an implementation MAY adopt one.

## 10. Privacy considerations

- Once envelopes are public, a signer's key identifier links all the records it issued. A reviewer who does not want to be linked in that way MAY add no personal signature and sign findings in the record with an identifier only.
- An envelope is not encrypted. What should not be public must be removed from a record before it is signed.

## 11. Registry considerations

- The `predicateType` value is `https://capalens.com/iap/predicate/evidence-record/0.1-draft`. It is an identifier: implementations compare it character by character and have no need to fetch the address, nor should they. The value changes when the version changes.
- This document registers no new media type. `application/vnd.in-toto+json` is defined by the in-toto project.

## 12. Examples (informative)

Complete envelopes, the matching test public keys, and envelopes that must be refused are in `conformance/dsse/`. The keys in the examples are public test keys and MUST NOT be used for any real signature.

What a statement looks like (`predicate` abridged):

```json
{
  "_type": "https://in-toto.io/Statement/v1",
  "subject": [
    {
      "name": "query_inventory",
      "digest": {"sha256": "(64 hexadecimal characters)"},
      "annotations": {"kind": "mcp-tool", "canonicalization": "RFC8785"}
    }
  ],
  "predicateType": "https://capalens.com/iap/predicate/evidence-record/0.1-draft",
  "predicate": {"iapVersion": "0.1-draft", "recordId": "urn:uuid:…"}
}
```

What an envelope looks like:

```json
{
  "payloadType": "application/vnd.in-toto+json",
  "payload": "(Base64 of the statement bytes)",
  "signatures": [
    {"keyid": "(64 hexadecimal characters)", "sig": "(Base64 of the 64-byte signature)"}
  ]
}
```

## Appendix A. Correspondence with W3C Verifiable Credentials 2.0 (informative)

This document makes in-toto with DSSE the only normative envelope. A party that needs to connect with digital identity systems can wrap the same record as a verifiable credential (Verifiable Credentials Data Model 2.0) as well. The table is a correspondence of ideas, not a normative requirement; this version provides no test vectors for such a wrapping.

| IAP | Verifiable Credentials 2.0 | Remark |
| --- | --- | --- |
| Signer (checker) | `issuer` | |
| `subject.ref` | `credentialSubject.id` | A reference that is not a URI needs an agreed way of writing |
| The rest of the record | A member under `credentialSubject` | Needs a JSON-LD context, which this version does not provide |
| `time.finishedAt` | `validFrom` | |
| `time.validUntil` | `validUntil` | The meaning differs slightly: in IAP it is a suggested re-check date |
| `relations.withdrawn` | `credentialStatus` (Bitstring Status List) | |
| DSSE signature | A data integrity proof, or a JOSE or COSE envelope | |

Where both wrappings exist, the DSSE envelope governs.

## Appendix B. Why this choice (informative)

- **in-toto with DSSE.** Software supply-chain practice already uses it to carry "this subject has this predicate"; SLSA provenance is done that way. It needs no JSON-LD, what is signed is bytes, it does not depend on canonicalizing JSON, it is short to implement and offers few places to go wrong.
- **Not JWS directly over the record.** JWS could do the same, but lacks the subject list. With a subject list, a general tool can answer "which definitions does this envelope speak about" without understanding IAP.
- **One algorithm only.** Negotiable algorithms are where downgrade attacks come from. When one algorithm no longer suffices, another is added by an enhancement proposal.

## Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1-draft | 2026-11-22 | First editor's draft |
| 0.1-draft | 2026-11-30 | Part of the first public draft; how a response is signed is in IAP-7 section 3.5 |
| 0.1-draft | 2026-12-15 | `predicateType` changes from `urn:iap:predicate:evidence-record:0.1-draft` to an https address; the test vectors are regenerated |
