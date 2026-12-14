"""Reference implementation of the Intelligent Access Protocol (IAP), draft 0.1.

IAP is an early proposal by the CapaLens project for a shared data language of evidence about
Intelligent Access (IA): the MCP servers, APIs, agents and skills that AI systems connect to. It is a
Draft, not a standard adopted by any standards body, and it is not part of MCP.

The package covers the seven roles of IAP-4:

=================  =====================================  ==========================
Role               Module                                 Specification
=================  =====================================  ==========================
Producer           :mod:`iap.produce`                     IAP-1
Validator          :mod:`iap.record`                      IAP-1
Signer             :mod:`iap.envelope`, :mod:`iap.keys`   IAP-2
Verifier           :mod:`iap.envelope`                    IAP-2
Index reader       :mod:`iap.index`                       IAP-3
Evaluator          :mod:`iap.evaluate`                    IAP-5
Catalogue reader   :mod:`iap.catalogue`, :mod:`iap.response`  IAP-6, IAP-7
=================  =====================================  ==========================

A record that is *valid* is written as the specifications require, and nothing more. Nothing in this
package produces a score, a grade, a trust level or an overall verdict, by design.
"""
from __future__ import annotations

from .canon import CanonError, digest_bytes, digest_json, jcs, loads_strict, sha256_hex
from .catalogue import check_catalogue, check_record_against_catalogue
from .envelope import VerifyResult, sign_record, verify
from .evaluate import evaluate, evidence_status
from .index import IndexResult, check_index
from .problems import Problem
from .produce import ProducerError, definition_entry, finalize
from .record import check_record, is_valid_record
from .response import check_response

__version__ = "0.1.0a1"
IAP_VERSION = "0.1-draft"

__all__ = [
    "IAP_VERSION",
    "CanonError",
    "IndexResult",
    "Problem",
    "ProducerError",
    "VerifyResult",
    "__version__",
    "check_catalogue",
    "check_index",
    "check_record",
    "check_record_against_catalogue",
    "check_response",
    "definition_entry",
    "digest_bytes",
    "digest_json",
    "evaluate",
    "evidence_status",
    "finalize",
    "is_valid_record",
    "jcs",
    "loads_strict",
    "sha256_hex",
    "sign_record",
    "verify",
]
