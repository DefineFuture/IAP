# IAP — Intelligent Access Protocol (Draft)

[简体中文](README.zh-CN.md) · Project page: <https://capalens.com/en/iap/>

> **Status: Draft `0.1-draft`.** IAP is an early proposal by the CapaLens project. It is **not** a standard
> adopted by any standards body, and it is **not** part of MCP. Everything here may change. Nobody should
> describe a product as "IAP certified" or "IAP compliant": no such thing exists.

AI systems connect to the outside world through MCP servers, APIs, agents and skills. We call each of these
an *Intelligent Access* (IA). Before one is connected, someone usually checks it: are its tools described, do
the definitions match what is served, was anything left unchecked? Today every checker writes down its
results in its own format, so a result cannot be carried from one tool to another, and a reader cannot tell
whether a result is still about the thing in front of them.

IAP is a data language for those results. It defines:

- an **evidence record**: what was checked, by whom, with which rule set, when, what was observed, and
  what was **not** covered;
- how to **bind** a record to the exact definitions that were read (SHA-256 over RFC 8785 canonical JSON);
- how to **sign** a record (in-toto Statement in a DSSE envelope, Ed25519) and how to verify it;
- how to **publish and find** records (an index file at a well-known location);
- how a consumer decides whether evidence is **still usable** (eight evidence statuses);
- how a checker publishes its **rule set as data** (a check catalogue), and how a checked party **responds**.

IAP deliberately defines **no score, no grade, no trust level and no overall verdict**. A record is evidence
about what one checker observed at one time. It is not a guarantee about the subject, and the decision
stays with whoever uses the evidence.

## What is in this repository

| Path | Content |
| --- | --- |
| [`specs/`](specs/) | The specifications: overview `IAP.md`, `IA-1`, `IAP-0` … `IAP-7`. Chinese text governs for now; English translations are in [`specs/en/`](specs/en/). |
| [`schemas/`](schemas/) | Nine JSON Schema (2020-12) files: record, statement, envelope, key, index, requirements, evaluation, catalogue, response. |
| [`registries/`](registries/) | Form codes and vocabularies (actions, outcomes, methods, evidence statuses). |
| [`examples/`](examples/) | 5 valid and 31 invalid records, a catalogue, and the definitions the examples digest. All fictional. |
| [`conformance/`](conformance/) | Test vectors (105 manifest entries) for canonicalization, envelopes, indexes, catalogues, responses and evaluation. |
| [`src/iap/`](src/iap/) | The reference implementation: a Python library and the `iap` command line, covering the seven roles of IAP-4. |
| [`tests/`](tests/) | Tests of the implementation; they run the vectors in this repository. |
| [`tools/`](tools/) | Generators for the examples and vectors, and the repository self-check. |

Start reading with the overview: [`specs/en/IAP.md`](specs/en/IAP.md) (English) or [`specs/IAP.md`](specs/IAP.md) (Chinese).

## Reference implementation

Requires Python 3.11 or later. The package is not on PyPI yet; install it from a checkout:

```bash
pip install -e ".[sign]"
```

The `sign` extra adds the `cryptography` package, which is needed to create keys and to sign. Validation,
verification, index reading and evaluation work without it.

### Command line

```bash
# Is this file a valid record, catalogue or response?
iap validate examples/valid/mcp-full.json

# What is in a record? (counts per outcome, never a score)
iap inspect examples/valid/mcp-full.json

# The digest of a definition, as IAP-1 section 5.2 computes it
iap digest examples/definitions/query_inventory.json

# Create a signing key, sign a record, verify the envelope with the keys you accept
# (the example record was finished on 2026-11-20, so the key must already be in use then: rule V6)
iap keygen --out my-signing-key.json --not-before 2026-11-01T00:00:00Z --json > my-public-key.json
iap sign examples/valid/mcp-full.json --key my-signing-key.json -o record.iap.dsse.json
iap verify record.iap.dsse.json --keys my-public-key.json

# Build an index for a directory of records, then check an index and every file it lists
iap index build ./records --publisher "Example Checker Team"
iap index check ./records/iap-index.json

# The status of evidence for your own requirements (no overall verdict)
iap evaluate record.iap.dsse.json --requirements my-requirements.json \
    --keys my-public-key.json --definition query_inventory=./now/query_inventory.json

# Check a catalogue, and a record against it
iap catalogue check examples/catalogue/example-rules-2026.11.json --record examples/valid/mcp-full.json

# Run the IAP-4 test vectors against this implementation
iap conformance
```

Every command takes `--json` for machine-readable output. Exit codes: `0` the file is as the
specifications require; `1` a rule is broken or the evidence is not verified; `2` the command could not run.

A private key file written by `iap keygen` is a secret. Keep it out of version control. How keys are kept
is the signer's responsibility and outside the protocol.

### Library

```python
import json
from iap import check_record, verify, evaluate

record = json.load(open("examples/valid/mcp-full.json", encoding="utf-8"))
for problem in check_record(record):      # [] means valid
    print(problem.rule, problem.message)  # e.g. "S1", "schema"

result = verify(envelope, accepted_keys)  # accepting a key is your decision
if result.verified:
    evaluation = evaluate(result.record, my_requirements, now="2026-12-01T00:00:00Z",
                          current=digests_i_computed_now, verified=True)
    print(evaluation["status"])           # one of eight statuses; there is no verdict
```

| Role (IAP-4) | Module | Specification |
| --- | --- | --- |
| Producer | `iap.produce` | IAP-1 |
| Validator | `iap.record` | IAP-1 |
| Signer | `iap.envelope`, `iap.keys` | IAP-2 |
| Verifier | `iap.envelope` | IAP-2 |
| Index reader | `iap.index` | IAP-3 |
| Evaluator | `iap.evaluate` | IAP-5 |
| Catalogue reader | `iap.catalogue`, `iap.response` | IAP-6, IAP-7 |

### What the implementation does and does not do

- It passes every vector of all seven roles in the IAP-4 `0.1-draft` test vectors
  (suite digest `5b704f3894721eb101fc5a8e97ed7d42e9e9d554377e61ed3b5410916c1a0be4`). This is our own
  statement about a tool, in the wording IAP-4 section 6 allows. It is not a certification.
- It does **not** check an access. It contains no checker and no rule set: it reads, writes, signs,
  verifies and evaluates records that some checker produced.
- Reading an index over HTTPS follows the limits of IAP-3 section 7 (HTTPS only, no credentials, size,
  page, redirect and time limits, no internal addresses). This path is covered by unit tests of its
  policy; it has **not** been exercised against a real published index, because none exists yet.
- Pointers between indexes are reported but not followed.
- The test keys in `conformance/dsse/keys.json` are public, seeds included. The tools refuse them unless
  `--allow-test-keys` or `--test-seed` is given, and they must never be used for a real signature.
- The pure-Python Ed25519 code is for the test vectors and for verification. Signing with a real key
  always goes through the `cryptography` package.
- This is alpha software for a draft specification. It has not had an independent security review.

## Development

```bash
pip install -e ".[dev]"
ruff check src tests
mypy
pytest
python tools/check.py        # repository self-check: schemas, examples, vectors, suite digest
iap conformance
```

To change an example or a vector, change the generator (`tools/make_examples.py`,
`tools/make_vectors.py`) and regenerate; do not edit generated files by hand.

## Contributing and feedback

This is a draft published for comment. Corrections, objections and reports of ambiguity are the most
useful contributions at this stage. See [CONTRIBUTING.md](CONTRIBUTING.md) and, for anything that could be
a vulnerability, [SECURITY.md](SECURITY.md). How the specifications change is described in
[`specs/en/IAP-0.md`](specs/en/IAP-0.md); its section 8 lists what is still undecided.

## Licence

- Code, schemas, registries, examples, test vectors and tools: [Apache License 2.0](LICENSE).
- Specification text and figures under `specs/`: Creative Commons Attribution 4.0 International
  (CC BY 4.0), see [LICENSE-docs.md](LICENSE-docs.md).

The patent commitment for the specifications is in `specs/en/IAP-0.md`, section 7. Its wording has not yet
been confirmed by a lawyer.

Copyright 2026 Nanjing Define Future Technology Co., Ltd. (南京定义未来科技有限公司)
