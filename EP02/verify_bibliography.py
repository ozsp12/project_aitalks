#!/usr/bin/env python3
"""Verify every URL in the LaTeX thebibliography environment.

Uses HTTPS GET requests with standard TLS verification and follows redirects.
DOIs are independently checked against Crossref (DataCite fallback), including
DOI identity and a normalized comparison of the registered and cited titles.
For arXiv and NUMDAM links, citation_title metadata is also checked against
the cited title. HTTP availability is reported separately from bibliographic identity.

Python 3.9+, standard library only. No API credentials are needed.
"""
import argparse
import csv
import datetime as dt
import difflib
import html
from html.parser import HTMLParser
import json
import re
import sys
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
DEFAULT_TEX = ROOT / "AI_Talks_EP02_Technical_Note.tex"
DEFAULT_CSV = ROOT / "bibliography_verification.csv"
DEFAULT_EVIDENCE = ROOT / "bibliography_evidence.csv"
USER_AGENT = "AI-Talks-Bibliography-Verification/1.0 (academic reference check)"
FIELDS = [
    "citation_key", "cited_title", "url", "doi", "registry", "registry_http",
    "registered_title", "title_match", "http_status", "final_url", "content_type",
    "link_status", "result", "detail", "checked_at_utc",
    "reference_validity", "evidence_url", "evidence_note", "evidence_date",
]


def normalize(text):
    text = re.sub(r"<[^>]*>", " ", html.unescape(text))
    text = unicodedata.normalize("NFKD", text).casefold()
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", text))


def title_matches(expected, actual):
    a, b = normalize(expected), normalize(actual)
    if not a or not b:
        return False
    # Permit a registered subtitle after the complete cited main title.
    return (
        a == b
        or b.startswith(a + " ")
        or a.startswith(b + " ")
        or difflib.SequenceMatcher(None, a, b).ratio() >= 0.93
    )


def extract(tex):
    match = re.search(r"\\begin\{thebibliography\}\{[^}]*\}(.*?)\\end\{thebibliography\}", tex, re.S)
    if not match:
        raise ValueError("No thebibliography environment found")
    parts = re.split(r"\\bibitem(?:\[[^]]*\])?\{([^}]+)\}", match.group(1))
    if len(parts) < 3:
        raise ValueError("No bibliography entries found")
    for key, entry in zip(parts[1::2], parts[2::2]):
        title = re.search(r"\\textit\{([^}]*)\}", entry)
        # In EP02, titles are plain text and the journal/book name is italicized.
        if title:
            cited_title = title.group(1)
        else:
            prefix = entry.split(r"\emph{", 1)[0].strip().rstrip(",. ")
            cited_title = prefix.removesuffix(", in").rsplit(", ", 1)[-1].strip()
        urls = re.findall(r"\\(?:url|href)\{(https?://[^}]+)\}", entry)
        # A missing link is a reportable failure, not a silently skipped entry.
        for url in urls or [""]:
            yield key, cited_title, url


def get(url, timeout, accept="*/*", max_bytes=1024 * 1024):
    """Return (status, final_url, content_type, body, error)."""
    for attempt in range(2):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
            with urlopen(req, timeout=timeout) as r:
                return r.status, r.url, r.headers.get("Content-Type", ""), r.read(max_bytes), ""
        except HTTPError as exc:
            result = (exc.code, exc.url, exc.headers.get("Content-Type", ""), b"", str(exc))
            if exc.code not in {408, 429, 500, 502, 503, 504} or attempt:
                return result
        except (URLError, TimeoutError, OSError) as exc:
            result = ("", url, "", b"", str(exc))
            if attempt:
                return result
        time.sleep(1)
    return result


def registry_lookup(doi, timeout):
    encoded = quote(doi, safe="/")
    endpoints = (
        ("Crossref", f"https://api.crossref.org/works/{encoded}"),
        ("DataCite", f"https://api.datacite.org/dois/{encoded}"),
    )
    errors = []
    for name, url in endpoints:
        status, _, _, body, error = get(url, timeout, "application/json")
        if status == 200:
            try:
                data = json.loads(body)
                if name == "Crossref":
                    msg = data["message"]
                    returned_doi = msg["DOI"]
                    title = msg.get("title", [""])[0]
                else:
                    msg = data["data"]["attributes"]
                    returned_doi = msg["doi"]
                    title = msg.get("titles", [{}])[0].get("title", "")
                if returned_doi.casefold() != doi.casefold():
                    return name, status, title, "MISMATCH", "Registry returned a different DOI"
                return name, status, title, "FOUND", ""
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                errors.append(f"{name}: unreadable metadata ({exc})")
        else:
            errors.append(f"{name}: {status or 'network error'} {error}")
    state = "NOT_FOUND" if all(": 404 " in e for e in errors) else "INCONCLUSIVE"
    return "", "", "", state, "; ".join(errors)


class CitationMetadata(HTMLParser):
    """Collect citation_title metadata without executing page scripts."""
    def __init__(self):
        super().__init__()
        self.title = ""

    def handle_starttag(self, tag, attrs):
        if tag.casefold() == "meta":
            attrs = dict(attrs)
            if attrs.get("name", "").casefold() == "citation_title":
                self.title = attrs.get("content", "")


def check(item, timeout):
    key, title, url = item
    row = dict.fromkeys(FIELDS, "")
    row.update(citation_key=key, cited_title=title, url=url,
               checked_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    if not url:
        row.update(result="FAIL", detail="Bibliography entry has no URL")
        return row
    parsed = urlparse(url)
    doi = unquote(parsed.path.lstrip("/")) if parsed.hostname in {"doi.org", "dx.doi.org"} else ""
    row["doi"] = doi
    status, final, ctype, body, err = get(url, timeout)
    row.update(http_status=status, final_url=final, content_type=ctype)
    if status in {200, 206}:
        # Detect obvious soft-404 HTML and proxy-denial pages instead of
        # treating every 200 response as successful.
        heading = normalize(" ".join(re.findall(
            r"<(?:title|h1)[^>]*>(.*?)</(?:title|h1)>",
            body.decode("utf-8", "replace"), re.I | re.S)))
        soft_fail = any(s in heading for s in ("page not found", "access denied", "just a moment", "403 forbidden", "404 not found"))
        if soft_fail or (url.lower().endswith(".pdf") and not body.startswith(b"%PDF-")):
            link = "INCONCLUSIVE"
            err = "Response resembles denial/error or is not a PDF"
        else:
            link = "PASS"
    elif status in {404, 410}:
        link = "NOT_FOUND"
    else:
        link = "INCONCLUSIVE"
    row["link_status"] = link

    if doi:
        name, reg_status, reg_title, reg_state, reg_err = registry_lookup(doi, timeout)
        row.update(registry=name, registry_http=reg_status, registered_title=reg_title)
        if reg_state == "FOUND":
            match = title_matches(title, reg_title)
            row["title_match"] = "PASS" if match else "FAIL"
            if not match:
                row["result"] = "FAIL"
            elif link == "PASS":
                row["result"] = "PASS"
            else:
                # The DOI and publication are verified, but the full URL
                # destination could not be retrieved from this environment.
                row["result"] = "PASS_DOI_ACCESS_LIMITED"
        elif reg_state in {"NOT_FOUND", "MISMATCH"}:
            row["result"] = "FAIL"
        else:
            row["result"] = "INCONCLUSIVE"
        row["detail"] = "; ".join(x for x in (err, reg_err) if x)
    else:
        row["result"] = "FAIL" if link == "NOT_FOUND" else "INCONCLUSIVE"
        row["detail"] = err
        # The EP02 archive URLs also require a title match, not just HTTP 200.
        if link == "PASS":
            parser = CitationMetadata()
            parser.feed(body.decode("utf-8", "replace"))
            archive = {"arxiv.org": "arXiv", "www.numdam.org": "NUMDAM", "numdam.org": "NUMDAM"}.get(parsed.hostname)
            if archive and parser.title:
                same = title_matches(title, parser.title)
                row.update(registry=archive, registry_http=status,
                           registered_title=parser.title,
                           title_match="PASS" if same else "FAIL",
                           result="PASS" if same else "FAIL")
            else:
                row["detail"] = "HTTP access confirmed, but citation title metadata not available; independent evidence required"
    return row


def add_independent_evidence(rows, evidence_path):
    """Retain the automated status; separately annotate dated human-reviewed evidence."""
    evidence = {}
    if evidence_path.is_file():
        with evidence_path.open(encoding="utf-8", newline="") as handle:
            evidence = {(r["citation_key"], r["url"]): r for r in csv.DictReader(handle)}
    for row in rows:
        record = evidence.get((row["citation_key"], row["url"]))
        if record:
            for field in ("evidence_url", "evidence_note", "evidence_date"):
                row[field] = record[field]
        if row["result"] in {"PASS", "PASS_DOI_ACCESS_LIMITED"}:
            row["reference_validity"] = "VERIFIED"
        elif record and row["result"] == "INCONCLUSIVE":
            row["reference_validity"] = "VERIFIED_INDEPENDENT_EVIDENCE"
        else:
            row["reference_validity"] = row["result"]
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tex", type=Path, default=DEFAULT_TEX)
    parser.add_argument("--output", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE, help="Optional dated independent evidence CSV")
    parser.add_argument("--timeout", type=float, default=20)
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--strict-http", action="store_true", help="Require every publisher URL to be reachable as well as DOI metadata")
    args = parser.parse_args()
    entries = list(extract(args.tex.read_text(encoding="utf-8")))
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        rows = list(pool.map(lambda item: check(item, args.timeout), entries))
    rows = add_independent_evidence(rows, args.evidence)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(f"{row['citation_key']:16s} {row['result']:25s} HTTP={row['http_status']} registry={row['registry']} title={row['title_match']} validity={row['reference_validity']}")
    print(f"{len(rows)} links: {dict(Counter(r['result'] for r in rows))}")
    print(f"CSV: {args.output}")
    print(f"Reference validity: {dict(Counter(r['reference_validity'] for r in rows))}")
    valid = {"VERIFIED", "VERIFIED_INDEPENDENT_EVIDENCE"}
    return 0 if all(r["reference_validity"] in valid and (not args.strict_http or r["link_status"] == "PASS") for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
