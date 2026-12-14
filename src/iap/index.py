"""Index reader role (IAP-3): read an index, fetch the files it lists, and cross-check them.

An index only says where records are. It carries no evaluation, and finding no record means only
"none was found at these locations".

Fetching over a network follows IAP-3 section 7: HTTPS only with the certificate verified, no
credentials or cookies, limits on size, pages, redirects and time, and no requests to internal,
loopback or link-local addresses. The address is checked after the name is resolved, and the
connection is then made to that same address.
"""
from __future__ import annotations

import http.client
import ipaddress
import json
import socket
import ssl
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

from .canon import sha256_hex
from .envelope import record_of
from .problems import Problem
from .record import check_record
from .schemas import schema_problems

MAX_INDEX_BYTES = 2 * 1024 * 1024
MAX_FILE_BYTES = 1024 * 1024
MAX_ENTRIES = 1000
MAX_PAGES = 20
MAX_REDIRECTS = 3
TIMEOUT_SECONDS = 15.0

_X_TEXT = {
    "X1": "the SHA-256 of the file differs from the entry",
    "X2": "what the entry copies (subject, finishedAt, validUntil) disagrees with the record",
    "X3": "what the entry copies about a response disagrees with the response file",
}


class FetchError(Exception):
    """A file could not be fetched within the rules of IAP-3 section 7."""


Fetch = Callable[[str, int], bytes]
"""``fetch(url, limit)`` returns the bytes at ``url`` (already resolved against the index), at most ``limit``."""


# ----------------------------------------------------------------------------- local files
def local_fetcher(index_path: Path) -> tuple[Fetch, str]:
    """A fetcher for an index on disk: relative addresses are files next to the index.

    Returns ``(fetch, base)`` where ``base`` is what relative addresses are resolved against. Absolute
    ``https`` addresses are refused here; use :func:`https_fetcher` to read from a network.
    """
    base_dir = Path(index_path).resolve().parent

    def fetch(url: str, limit: int) -> bytes:
        if urlsplit(url).scheme:
            raise FetchError(f"{url}: not fetched, this reader only reads local files")
        path = (base_dir / url).resolve()
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise FetchError(f"{url}: cannot be read") from exc
        if len(data) > limit:
            raise FetchError(f"{url}: larger than the limit of {limit} bytes")
        return data

    return fetch, ""


# ----------------------------------------------------------------------------- HTTPS
def address_allowed(address: str) -> bool:
    """False for addresses a server-side consumer must not reach (IAP-3 section 9)."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    # is_global is False for private, loopback, link-local, shared, reserved and unspecified ranges
    return bool(ip.is_global) and not ip.is_multicast


def check_url(url: str) -> tuple[str, int, str]:
    """Split an address that may be fetched: https, a host name, no user information. Returns host, port, path."""
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise FetchError(f"{url}: only https addresses are fetched")
    if not parts.hostname or parts.username or parts.password:
        raise FetchError(f"{url}: an address needs a host name and must not carry user information")
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    return parts.hostname, parts.port or 443, path


class _PinnedConnection(http.client.HTTPSConnection):
    """Connects to one vetted address while verifying the certificate for the host name."""

    def __init__(self, host: str, port: int, address: str, context: ssl.SSLContext, timeout: float) -> None:
        super().__init__(host, port, timeout=timeout, context=context)
        self._address = address
        self._context = context

    def connect(self) -> None:
        raw = socket.create_connection((self._address, self.port), self.timeout)
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


def https_fetcher(*, same_host_redirects_only: bool = True, timeout: float = TIMEOUT_SECONDS,
                  resolve: Callable[[str, int], list[str]] | None = None) -> Fetch:
    """A fetcher for ``https`` addresses within the limits of IAP-3 section 7.

    No credentials, cookies or identifying headers are sent. A redirect that leaves the host name is
    refused by default, so that "this key is published under this host name" stays true (section 7.3).
    """
    context = ssl.create_default_context()

    def addresses(host: str, port: int) -> list[str]:
        if resolve is not None:
            return resolve(host, port)
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise FetchError(f"{host}: the name does not resolve") from exc
        return [str(info[4][0]) for info in infos]

    def fetch(url: str, limit: int) -> bytes:
        origin = urlsplit(url).hostname
        for _ in range(MAX_REDIRECTS + 1):
            host, port, path = check_url(url)
            found = addresses(host, port)
            if not found or not all(address_allowed(a) for a in found):
                raise FetchError(f"{host}: resolves to an internal, loopback or link-local address; not fetched")
            conn = _PinnedConnection(host, port, found[0], context, timeout)
            try:
                conn.request("GET", path, headers={"Accept": "application/json", "User-Agent": "iap-reference"})
                resp = conn.getresponse()
                if resp.status in (301, 302, 303, 307, 308):
                    target = urljoin(url, resp.getheader("Location") or "")
                    if same_host_redirects_only and urlsplit(target).hostname != origin:
                        raise FetchError(f"{url}: redirected to another host name; given up")
                    url = target
                    continue
                if resp.status != 200:
                    raise FetchError(f"{url}: HTTP {resp.status}")
                data = resp.read(limit + 1)
            except (OSError, http.client.HTTPException) as exc:
                raise FetchError(f"{url}: {type(exc).__name__}") from exc
            finally:
                conn.close()
            if len(data) > limit:
                raise FetchError(f"{url}: larger than the limit of {limit} bytes")
            return data
        raise FetchError(f"{url}: more than {MAX_REDIRECTS} redirects")

    return fetch


# ----------------------------------------------------------------------------- reading
@dataclass
class EntryResult:
    """One record entry of an index after fetching and cross-checking."""

    record_id: str
    status: str
    record: dict[str, Any] | None = None
    envelope: dict[str, Any] | None = None
    responses: list[dict[str, Any]] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)

    @property
    def usable(self) -> bool:
        """False when the entry must be discarded (IAP-3 section 4.2)."""
        return not self.problems and (self.record is not None)


@dataclass
class IndexResult:
    problems: list[Problem] = field(default_factory=list)
    entries: list[EntryResult] = field(default_factory=list)
    keys: list[dict[str, Any]] = field(default_factory=list)
    pointers: list[dict[str, Any]] = field(default_factory=list)
    next_url: str | None = None

    @property
    def ok(self) -> bool:
        return not self.problems

    @property
    def first_rule(self) -> str | None:
        return self.problems[0].rule if self.problems else None


def _resolve(base: str, url: str) -> str:
    if urlsplit(url).scheme:
        return url
    return urljoin(base, url) if base else url


def check_index(doc: Any, fetch: Fetch, base: str = "") -> IndexResult:
    """Check one index page: the schema, then for every entry the files it lists (rules X1, X2, X3).

    ``fetch`` reads the listed files; ``base`` is the address of the index, against which relative
    addresses are resolved. The keys the index publishes are returned, not accepted: accepting a key is
    the consumer's decision.
    """
    result = IndexResult(schema_problems("index", doc))
    if result.problems:
        return result
    if len(doc.get("records", [])) > MAX_ENTRIES:
        result.problems.append(Problem("limit", f"more than {MAX_ENTRIES} record entries in one index file"))
        return result
    result.keys = list(doc.get("keys", []))
    result.pointers = list(doc.get("pointers", []))
    result.next_url = _resolve(base, doc["next"]) if "next" in doc else None

    for i, e in enumerate(doc.get("records", [])):
        entry = EntryResult(e["recordId"], e["status"])
        where = f"/records/{i}"
        for kind in ("record", "envelope"):
            if kind not in e:
                continue
            try:
                data = fetch(_resolve(base, e[kind]["url"]), MAX_FILE_BYTES)
            except FetchError as exc:
                entry.problems.append(Problem("fetch", str(exc), f"{where}/{kind}"))
                continue
            if sha256_hex(data) != e[kind]["sha256"]:
                entry.problems.append(Problem("X1", _X_TEXT["X1"], f"{where}/{kind}"))
                continue
            try:
                parsed = json.loads(data)
            except ValueError:
                entry.problems.append(Problem("not-json", "the listed file is not JSON", f"{where}/{kind}"))
                continue
            rec = record_of(parsed)
            if rec is None or check_record(rec):
                entry.problems.append(Problem("record-invalid", "the listed file does not carry a valid record",
                                              f"{where}/{kind}"))
                continue
            copied = (rec["recordId"], {"ref": rec["subject"]["ref"], "form": rec["subject"]["form"]},
                      rec["time"]["finishedAt"], rec["time"].get("validUntil"))
            if copied != (e["recordId"], e["subject"], e["finishedAt"], e.get("validUntil")):
                entry.problems.append(Problem("X2", _X_TEXT["X2"], f"{where}/{kind}"))
                continue
            entry.record = rec
            if kind == "envelope":
                entry.envelope = parsed
        for j, r in enumerate(e.get("responses", [])):
            rwhere = f"{where}/responses/{j}"
            try:
                data = fetch(_resolve(base, r["url"]), MAX_FILE_BYTES)
            except FetchError as exc:
                entry.problems.append(Problem("fetch", str(exc), rwhere))
                continue
            if sha256_hex(data) != r["sha256"]:
                entry.problems.append(Problem("X1", _X_TEXT["X1"], rwhere))
                continue
            try:
                response = json.loads(data)
                same = (response["responseId"], response["from"]["role"], response["kind"],
                        response["respondsTo"]) == (r["responseId"], r["from"], r["kind"], e["recordId"])
            except (ValueError, KeyError, TypeError):
                same = False
            if not same:
                entry.problems.append(Problem("X3", _X_TEXT["X3"], rwhere))
                continue
            entry.responses.append(response)
        result.entries.append(entry)
        result.problems.extend(entry.problems)

    for j, c in enumerate(doc.get("catalogues", [])):
        cwhere = f"/catalogues/{j}"
        try:
            data = fetch(_resolve(base, c["url"]), MAX_FILE_BYTES)
        except FetchError as exc:
            result.problems.append(Problem("fetch", str(exc), cwhere))
            continue
        if sha256_hex(data) != c["sha256"]:
            # a catalogue that cannot be trusted undermines every record that names it: report it first
            result.problems.insert(0, Problem("X1", _X_TEXT["X1"], cwhere))
    return result


def read_index_file(path: Path) -> IndexResult:
    """Check an index on disk together with the local files it lists."""
    data = Path(path).read_bytes()
    if len(data) > MAX_INDEX_BYTES:
        return IndexResult([Problem("limit", f"the index is larger than {MAX_INDEX_BYTES} bytes")])
    try:
        doc = json.loads(data)
    except ValueError:
        return IndexResult([Problem("not-json", "the index is not JSON")])
    fetch, base = local_fetcher(Path(path))
    return check_index(doc, fetch, base)


def read_index_url(url: str, *, fetch: Fetch | None = None, pages: int = MAX_PAGES) -> list[IndexResult]:
    """Fetch an index over HTTPS and follow ``next`` for at most ``pages`` pages. Pointers are not followed."""
    fetch = fetch or https_fetcher()
    out: list[IndexResult] = []
    seen: set[str] = set()
    current: str | None = url
    while current and len(out) < min(pages, MAX_PAGES):
        if current in seen:
            out.append(IndexResult([Problem("limit", "the index pages form a loop")]))
            break
        seen.add(current)
        try:
            doc = json.loads(fetch(current, MAX_INDEX_BYTES))
        except FetchError as exc:
            out.append(IndexResult([Problem("fetch", str(exc))]))
            break
        except ValueError:
            out.append(IndexResult([Problem("not-json", "the index is not JSON")]))
            break
        page = check_index(doc, fetch, current)
        out.append(page)
        current = page.next_url
    return out


def find(results: list[IndexResult], scheme: str, value: str) -> list[EntryResult]:
    """IAP-3 section 6, step 3: usable entries whose subject reference equals the target, character for character."""
    return [e for page in results for e in page.entries
            if e.usable and e.record is not None and e.record["subject"]["ref"] == {"scheme": scheme, "value": value}]


def build_index(directory: Path, publisher: str, updated_at: str, *, publisher_url: str | None = None,
                contact: str | None = None, keys: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Build an index for the ``.iap.json`` and ``.iap.dsse.json`` files in a directory (IAP-3 section 5.2).

    Addresses are relative, so the index still works after the directory is copied. Files that do not
    carry a valid record are left out, and every record is listed as ``current`` unless it says it was
    withdrawn or another record in the directory supersedes it.
    """
    directory = Path(directory)
    found: dict[str, dict[str, Any]] = {}
    for path in sorted(directory.rglob("*.iap*.json")):
        if path.name.endswith(".iap.response.json"):
            continue
        data = path.read_bytes()
        try:
            rec = record_of(json.loads(data))
        except ValueError:
            continue
        if rec is None or check_record(rec):
            continue
        kind = "envelope" if path.name.endswith(".iap.dsse.json") else "record"
        entry = found.setdefault(rec["recordId"], {
            "recordId": rec["recordId"],
            "subject": {"ref": rec["subject"]["ref"], "form": rec["subject"]["form"]},
            "finishedAt": rec["time"]["finishedAt"],
            "status": "withdrawn" if "withdrawn" in rec.get("relations", {}) else "current",
            "_supersedes": rec.get("relations", {}).get("supersedes"),
        })
        if "validUntil" in rec["time"]:
            entry["validUntil"] = rec["time"]["validUntil"]
        entry[kind] = {"url": path.relative_to(directory).as_posix(), "sha256": sha256_hex(data)}
    for entry in found.values():
        old = found.get(entry["_supersedes"] or "")
        if old is not None and old["status"] == "current":
            old["status"], old["supersededBy"] = "superseded", entry["recordId"]
    for path in sorted(directory.rglob("*.iap.response.json")):
        data = path.read_bytes()
        try:
            resp = json.loads(data)
            target = found.get(resp["respondsTo"])
            listed = {"responseId": resp["responseId"], "from": resp["from"]["role"], "kind": resp["kind"],
                      "url": path.relative_to(directory).as_posix(), "sha256": sha256_hex(data)}
        except (ValueError, KeyError, TypeError):
            continue
        if target is not None and not schema_problems("response", resp):
            target.setdefault("responses", []).append(listed)
    records = [{k: v for k, v in e.items() if not k.startswith("_")} for e in found.values()]
    index: dict[str, Any] = {"iapIndex": "0.1-draft", "publisher": {"name": publisher}, "updatedAt": updated_at}
    if publisher_url:
        index["publisher"]["url"] = publisher_url
    if contact:
        index["contact"] = contact
    if keys:
        index["keys"] = keys
    index["records"] = sorted(records, key=lambda e: (e["finishedAt"], e["recordId"]))
    return index
