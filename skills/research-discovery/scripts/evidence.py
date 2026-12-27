"""Resolve public identifiers and audit local text anchors. Only registry lookups use the network."""
import argparse
from datetime import date
import hashlib
import html
import json
from pathlib import Path
import re
import time
import unicodedata
from urllib.error import HTTPError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import xml.etree.ElementTree as ET

ARXIV = r"(?:[0-9]{4}\.[0-9]{4,5}|[a-z][a-z0-9.\-]*/[0-9]{7})(?:v[1-9][0-9]*)?"
DOI = r"10\.[0-9]{4,9}/[^\s?#]+"


def identifier(value):
    """Parse only identifier forms. Never request a supplied URL directly."""
    value = value.strip()
    if "://" in value:
        u = urlsplit(value)
        if u.scheme != "https" or u.query or u.fragment:
            raise ValueError("use the canonical identifier")
        if u.netloc in ("doi.org", "dx.doi.org"):
            value = unquote(u.path[1:])
        elif u.netloc == "arxiv.org" and u.path.startswith("/abs/"):
            value = u.path[5:]
        else:
            raise ValueError("expected a DOI or arXiv ID")
    value = re.sub(r"^(?:doi|arxiv):\s*", "", value, flags=re.I)
    if re.fullmatch(DOI, value) and not any(p in (".", "..") for p in value.split("/")):
        return "doi", value.lower()
    if re.fullmatch(ARXIV, value):
        return "arxiv", value
    raise ValueError("invalid identifier")


def endpoint(kind, key):
    if kind == "doi":
        return "https://api.crossref.org/works/" + quote(key, safe="/")
    return "https://export.arxiv.org/api/query?id_list=" + quote(key, safe="/")


def norm(text):
    text = unicodedata.normalize("NFKC", html.unescape(text)).casefold()
    return "".join(c for c in text if c.isalnum())


def parse(kind, key, raw):
    if kind == "doi":
        work = json.loads(raw)["message"]
        return work["DOI"].lower(), work["title"][0]
    feed = ET.fromstring(raw)
    entries = feed.findall("{*}entry")
    if not entries:
        return None, None
    if len(entries) != 1 or entries[0].findtext("{*}title") == "Error":
        raise ValueError("unexpected arXiv response")
    entry = entries[0]
    actual = entry.findtext("{*}id").split("/abs/")[1]
    if not re.search(r"v\d+$", key):
        actual = re.sub(r"v\d+$", "", actual)
    return actual, entry.findtext("{*}title")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url):
    request = Request(url, headers={"User-Agent": "ResearchDiscovery/2.0 (metadata check)"})
    with build_opener(NoRedirect()).open(request, timeout=20) as response:
        return response.read(2_000_000)


def verify(identifier_text, expected, lookup=fetch):
    result = {"checked": date.today().isoformat(), "status": "invalid"}
    try:
        kind, key = identifier(identifier_text)
    except (ValueError, AttributeError, TypeError):
        return result
    if not isinstance(expected, str) or not norm(expected):
        return result
    url = endpoint(kind, key)
    result.update(source=url, identifier=key)
    try:
        actual, title = parse(kind, key, lookup(url))
        if actual is None:
            result.update(status="not_found")
        elif actual != key or norm(title) != norm(expected):
            result.update(status="mismatch", title=title)
        else:
            result.update(status="verified", title=title)
    except HTTPError as err:
        result.update(status="not_found" if err.code == 404 else "unavailable", http=err.code)
    except (OSError, ET.ParseError, TypeError, KeyError, AttributeError, ValueError, IndexError):
        result.update(status="unavailable")
    return result


def evidence_file(root, relative):
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise ValueError("use a relative path")
    path = (root / relative).resolve()
    if root.resolve() not in path.parents or not path.is_file() or path.stat().st_size > 20_000_000:
        raise ValueError("missing or out-of-scope artifact")
    return path


def substantive(value):
    if not isinstance(value, str):
        return False
    s = norm(value)
    return len(set(s)) >= 5 and len(s) >= 10 and s not in {
        "placeholder", "notavailable", "tobedetermined", "notapplicable"}


def anchor(paper, root):
    """Bind a short excerpt and locator to the local extraction checked by the researcher."""
    if paper.get("access") != "full_text" or not substantive(paper.get("claim")):
        return False
    locator = paper.get("locator")
    if not isinstance(locator, str) or not locator.strip():
        return False
    excerpt = paper.get("excerpt")
    if not substantive(excerpt):
        return False
    try:
        text = evidence_file(root, paper["text"]).read_text(encoding="utf-8")
    except (ValueError, KeyError, OSError):
        return False
    if not norm(paper["title"]) or norm(paper["title"]) not in norm(text[:8000]):
        return False
    fragment = " ".join(excerpt.split())
    page = re.fullmatch(r"PDF page ([1-9]\d{0,4})", locator, re.I)
    if page:
        pages = text.split("\f")
        index = int(page[1]) - 1
        return index < len(pages) and fragment in " ".join(pages[index].split())
    # Use the label as printed, so Fig. 3 cannot silently become Fig. 2 or Fig. 30.
    label = " ".join(locator.split())
    if len(label) < 4 or label.casefold() in {"abstract", "page", "section", "table", "figure"}:
        return False
    clean = " ".join(text.split())
    for match in re.finditer(r"(?<!\w)" + re.escape(label) + r"(?!\w)", clean, re.I):
        if fragment in clean[max(0, match.start()-1200):match.end()+1200]:
            return True
    return False


def check_papers(papers, root):
    """Create a new registry receipt for each identifier and bind its text snapshot."""
    cache = {}
    last_arxiv = None
    for paper in papers:
        key = paper["id"], paper["title"]
        if key not in cache:
            try:
                arxiv = identifier(key[0])[0] == "arxiv"
            except (ValueError, TypeError, AttributeError):
                arxiv = False
            if arxiv and last_arxiv is not None:
                time.sleep(max(0, 4 - (time.monotonic() - last_arxiv)))
            cache[key] = verify(*key)
            if arxiv:
                last_arxiv = time.monotonic()
        receipt = dict(cache[key])
        if anchor(paper, root):
            receipt["text_digest"] = hashlib.sha256(evidence_file(root, paper["text"]).read_bytes()).hexdigest()
        paper["registry"] = receipt
        print(receipt["status"], receipt.get("identifier", "(invalid)"),
              "text anchored" if "text_digest" in receipt else "no text anchor")


def issues(papers, root):
    if not isinstance(papers, list) or not papers:
        return ["missing closest papers"]
    gaps = []
    decisive = False
    seen = set()
    for p in papers:
        if not isinstance(p, dict):
            gaps.append("unverified legacy citation")
            continue
        try:
            if type(p["decisive"]) is not bool or p["access"] not in ("full_text", "abstract", "metadata"):
                raise ValueError("invalid scope")
            kind, key = identifier(p["id"])
            key_base = re.sub(r"v\d+$", "", key) if kind == "arxiv" else key
            if key_base in seen:
                raise ValueError("duplicate")
            seen.add(key_base)
            r = p["registry"]
            if (r["status"] != "verified" or r["identifier"] != key or
                r["source"] != endpoint(kind, key) or date.fromisoformat(r["checked"]) > date.today()
                or not norm(p["title"]) or norm(p["title"]) != norm(r["title"])):
                raise ValueError("unverified")
            if p["decisive"]:
                decisive = True
                if (not anchor(p, root) or
                    hashlib.sha256(evidence_file(root, p["text"]).read_bytes()).hexdigest() != r.get("text_digest")):
                    gaps.append("missing or changed full-text support")
        except (ValueError, KeyError, OSError, AttributeError, TypeError):
            gaps.append("unverified or duplicate citation")
    if not decisive:
        gaps.append("no decisive comparison")
    return sorted(set(gaps))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        path = args.record.resolve()
        data = json.loads(path.read_text(encoding="utf-8"))
        papers = [p for candidate in data["candidates"] for p in candidate["papers"]]
        if not papers or not all(isinstance(p, dict) and isinstance(p.get("id"), str) and isinstance(p.get("title"), str) for p in papers):
            raise ValueError("supply citation objects with id and title")
        check_papers(papers, path.parent)
        temp = path.with_name(path.name + ".new")
        with temp.open("x", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        temp.replace(path)
    except (ValueError, TypeError, AttributeError, KeyError, OSError) as err:
        parser.error(str(err))
