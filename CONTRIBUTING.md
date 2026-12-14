# Contributing

Thank you for reading a draft. IAP is at stage `0.1-draft`: it is published so that people can find what is
wrong with it. Issues and pull requests may be written in English or Chinese.

## What helps most right now

1. **Ambiguity.** Two careful readers would implement a sentence differently. Say which sentence and
   the two readings.
2. **Disagreement between files.** A specification, a schema, a registry and a vector say different
   things. The self-check catches many of these, not all.
3. **A case the model cannot express.** A real checking result that does not fit a record, or fits only
   by misusing a field. Please describe the case without naming a real product or service.
4. **Security and abuse.** A way a record, index or envelope could mislead a consumer, or make a consumer
   fetch something it should not. For anything exploitable in the reference implementation, see
   [SECURITY.md](SECURITY.md) and do not open a public issue.
5. **Translation.** The Chinese text governs for now. Report places where the English says something else.

## What we will not accept

These follow from the principles in `specs/en/IAP.md`. Changing a principle has its own, heavier process
(`specs/en/IAP-0.md`, section 4.3).

- A score, grade, level, badge, ranking or overall verdict, in a record, an evaluation or the tools.
- Wording that turns evidence into a guarantee ("safe", "trusted", "certified", "compliant").
- Examples or vectors that name a real product, service, company or person. Everything is fictional and
  uses reserved names such as `example.com`.
- Comparisons of effectiveness between checkers or platforms.

## How a change to the specifications happens

Small corrections (typos, broken links, a wrong example) go straight to a pull request. Anything that
changes what an implementation must do starts as an issue using the "Specification change" template, so
that it can be discussed before text is written. The steps are in `specs/en/IAP-0.md`, section 4.

A change to a specification usually touches several files. Before you open a pull request:

- change the Chinese text and the English translation together (`python tools/check_translation.py`
  compares their structure);
- change the schema and the registry if the data shape changes;
- change the **generators** (`tools/make_examples.py`, `tools/make_vectors.py`) and regenerate; do not
  edit generated examples or vectors by hand;
- add a vector for every new rule, and an invalid example that only that rule refuses;
- update the reference implementation and its tests.

## Development setup

Python 3.11 or later.

```bash
pip install -e ".[dev]"
ruff check src tests
mypy
pytest
python tools/check.py
iap conformance
```

All five must pass. `python tools/check.py` must end with `OK`; if you changed examples or vectors, the
suite digest changes, and the new digest must be the one in `conformance/manifest.json` and in the README.

## Code style

- Keep the dependency list short: the library depends on `jsonschema` only, with `cryptography` optional.
- Every rule the implementation reports carries the number the specification gives it (`S1`, `V4`, `X2`…).
- No network access in tests.
- Never commit a private key. The only keys in the repository are the published test keys.

## Licence of contributions

By submitting a contribution you agree that it is licensed under the licence of the files it changes:
Apache License 2.0 for code, schemas, registries, examples, vectors and tools; CC BY 4.0 for the text and
figures under `specs/`. Whether a contributor agreement or a sign-off will be required is not yet decided
(`specs/en/IAP-0.md`, section 8); until it is, please contribute only what you have the right to license.

## Conduct

See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
