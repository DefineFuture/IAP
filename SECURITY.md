# Security policy

## Scope

This policy covers:

- the reference implementation in `src/iap/` and the tools in `tools/`;
- weaknesses in the **design** of the specifications that would let a record, envelope, index, catalogue
  or response mislead a consumer who follows the specifications, or make a consumer do something unsafe
  (for example, fetch an internal address).

It does not cover the services, products or checkers that produce or consume IAP records. Report those to
their own maintainers.

## Supported versions

IAP is a draft and the implementation is alpha software. Only the latest commit on the default branch is
supported. There are no security back-ports.

## Reporting

Please do **not** open a public issue for a vulnerability.

- Use GitHub's "Report a vulnerability" (private security advisory) on this repository, or
- write to **Capalens@deffuture.com** with the subject line `IAP security`.

Please include what you found, how to reproduce it (a file or a few lines are best), and which version or
commit you used. English or Chinese.

We aim to acknowledge a report within 5 working days and to tell you within 15 working days whether we
consider it a vulnerability and what we plan to do. These are intentions of a small team, not a
service-level commitment. We will credit you in the fix unless you ask us not to.

## Things that are known and intended

- **The test keys are public.** `conformance/dsse/keys.json` contains the seeds of the test keys. A
  signature by one of them protects nothing. The tools refuse these keys unless told otherwise; a report
  that "the test private keys are in the repository" is expected behaviour.
- **The pure-Python Ed25519 code is not constant-time.** It is used for the test vectors and for
  verification, which handles no secret. Signing with a real key goes through the `cryptography` package.
- **A valid signature is not a statement that the findings are true.** It shows who issued the bytes.
- **An index is not trusted.** Keys an index publishes are returned to the caller, not accepted.

## What we would especially like to hear about

- a way to make two different definitions give the same digest through the canonicalization or the parser;
- a way to make verification report success for an envelope that should fail any of rules V1 to V6;
- a way around the fetch limits of IAP-3 section 7 (address checks, redirects, sizes, time);
- input that makes the tools hang, exhaust memory or crash instead of reporting a problem;
- a way to make the evaluator report `current`, or a requirement `satisfied`, when it should not.

This implementation has not had an independent security review.
