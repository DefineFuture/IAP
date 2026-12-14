# Changelog

This file records changes to the repository as a whole. Each specification also carries its own change
log at its end. Two version numbers are in use and they are independent:

- the **specification version** (`0.1-draft`), which every IAP file carries;
- the **package version** of the reference implementation (`iap-protocol`), which follows
  [PEP 440](https://peps.python.org/pep-0440/).

## Unreleased

Nothing yet.

## Reference implementation 0.1.0a1 — specifications 0.1-draft

First public draft.

### Specifications

- Overview `IAP.md`, `IA-1` (terms, classification, identification) and `IAP-0` to `IAP-7`
  (governance; evidence record; signing; discovery and transport; conformance; consumer processing;
  check catalogue; responses, corrections and disclosure). Chinese text, with English translations under
  `specs/en/`.
- Nine JSON Schema (2020-12) files and two registries.
- Identifiers are https addresses under `https://capalens.com/iap/` (schema `$id` values and predicate types).
  They are compared as strings; nothing needs to be served at those addresses.
- IAP-0 section 7 carries a royalty-free patent commitment for the specifications. Its wording has not yet
  been confirmed by a lawyer.
- The 90-day disclosure period suggested in IAP-7 section 6.3 has not had legal review.
- 5 valid and 31 invalid example records, one example catalogue.
- Conformance test vectors, 105 manifest entries. Suite digest
  `5b704f3894721eb101fc5a8e97ed7d42e9e9d554377e61ed3b5410916c1a0be4`.

### Reference implementation

- Python package `iap` (distribution `iap-protocol`) and the `iap` command line, covering the seven roles
  of IAP-4: producer, validator, signer, verifier, index reader, evaluator, catalogue reader.
- Commands: `validate`, `inspect`, `digest`, `canon`, `keygen`, `key-object`, `sign`, `verify`,
  `index check`, `index build`, `evaluate`, `catalogue check`, `conformance`.
- Passes all vectors of all seven roles in the IAP-4 `0.1-draft` test vectors.
- The generators and the repository self-check under `tools/` use the same code as the package.

### Known limits

- Reading an index over HTTPS has unit tests for its policy but has not been run against a real
  published index.
- Pointers between indexes are reported, not followed.
- No independent security review.
- Not published on PyPI.
