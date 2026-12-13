"""Check every BibTeX entry against a primary source (Crossref by DOI or title, arXiv by eprint id).

Usage:
    python verify_bib.py refs.bib [--out report.md] [--delay 1.0]
    python verify_bib.py --selftest

Status per entry:
    OK         title, year and first-author surname match the source
    CHECK      found, but something differs (see notes): open the source and fix by hand
    MISMATCH   best match is a different paper: the entry is probably wrong or invented
    NOT_FOUND  nothing matched: find a primary source or drop the entry
    ERROR      the lookup failed (network, rate limit): rerun later, do not trust the entry yet
Only the standard library is used. Title searches fall back to Semantic Scholar, whose keyless pool is often
rate-limited: set S2_API_KEY (free key) for large bibliographies, or rerun the ERROR entries later.
"""
import difflib
import json
import re
import sys
import os
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

UA = "rigorpaper-verify-bib/1.0"  # generic on purpose: no personal contact details are sent


def parse_bib(text):
    """Return [{'type', 'key', fields...}] from BibTeX text (brace-balanced, handles {..} and ".." values)."""
    entries, i = [], 0
    while True:
        m = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.S).search(text, i)
        if not m:
            return entries
        typ, key, i = m.group(1).lower(), m.group(2), m.end()
        if typ in ("comment", "preamble", "string"):
            continue
        entry, depth = {"type": typ, "key": key}, 1
        while i < len(text) and depth > 0:
            fm = re.compile(r"\s*(\w[\w-]*)\s*=\s*", re.S).match(text, i)
            if not fm:
                if text[i] == "}":
                    depth -= 1
                i += 1
                continue
            name, i = fm.group(1).lower(), fm.end()
            if text[i] == "{":
                d, j = 0, i
                while j < len(text):
                    d += {"{": 1, "}": -1}.get(text[j], 0)
                    if d == 0:
                        break
                    j += 1
                value, i = text[i + 1:j], j + 1
            elif text[i] == '"':
                j = text.index('"', i + 1)
                value, i = text[i + 1:j], j + 1
            else:
                vm = re.compile(r"[^,}\s]+").match(text, i)
                value, i = vm.group(0), vm.end()
            entry[name] = " ".join(value.split())
        entries.append(entry)


def norm(s):
    s = re.sub(r"\\[`'^\"~=.]|\\[uvHtcdbkr](?![a-zA-Z])\s*", "", s or "")  # LaTeX accents: Dem{\v{s}}ar -> Demsar
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))  # Demšar -> Demsar
    s = re.sub(r"\\[a-zA-Z]+\s*", " ", s)
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s.replace("{", "").replace("}", "").lower()).split())


def sim(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def surname(s):
    """Last word only, so 'van Laarhoven' and 'Laarhoven' compare equal."""
    w = norm(s).split()
    return w[-1] if w else ""


def first_surname(authors):
    if not authors:
        return ""
    a = authors.split(" and ")[0].strip()
    return surname(a.split(",")[0] if "," in a else a.split()[-1])


def get(url, delay, tries=4):
    for k in range(tries):
        try:
            headers = {"User-Agent": UA}
            if "semanticscholar" in url and os.environ.get("S2_API_KEY"):
                headers["x-api-key"] = os.environ["S2_API_KEY"]
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read().decode("utf-8")
            time.sleep(delay)
            return body
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (429, 500, 502, 503, 504) and k < tries - 1:
                time.sleep(max(delay, 5) * 2 ** k)  # Semantic Scholar's keyless pool needs seconds, not ms
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if k < tries - 1:
                time.sleep(delay * 2 ** (k + 1))
                continue
            raise


def crossref_record(item):
    year = None
    for k in ("published-print", "published-online", "issued", "created"):
        parts = (item.get(k) or {}).get("date-parts") or [[None]]
        if parts[0] and parts[0][0]:
            year = parts[0][0]
            break
    auth = item.get("author") or []
    return {"title": (item.get("title") or [""])[0], "year": year,
            "surname": surname(auth[0].get("family", "")) if auth else "",
            "doi": item.get("DOI", ""), "source": "crossref"}


def datacite_record(doi, delay):
    body = get("https://api.datacite.org/dois/" + urllib.parse.quote(doi), delay)
    if not body:
        return None
    a = json.loads(body)["data"]["attributes"]
    creators = a.get("creators") or []
    fam = creators[0].get("familyName") or creators[0].get("name", "").split(",")[0] if creators else ""
    return {"title": (a.get("titles") or [{}])[0].get("title", ""), "year": a.get("publicationYear"),
            "surname": surname(fam), "doi": a.get("doi", ""), "source": "datacite"}


def title_candidates(e, delay):
    """Crossref top 5, then Semantic Scholar top 5 if Crossref has no close match (JMLR, PMLR, NeurIPS often lack DOIs)."""
    q = norm(e["title"]) + " " + first_surname(e.get("author", ""))
    body = get("https://api.crossref.org/works?" + urllib.parse.urlencode({"query.bibliographic": q, "rows": 5}), delay)
    cands = [crossref_record(it) for it in (json.loads(body)["message"]["items"] if body else [])]
    if not cands or max(sim(e["title"], c["title"]) for c in cands) < 0.93:
        body = get("https://api.semanticscholar.org/graph/v1/paper/search?" + urllib.parse.urlencode(
            {"query": norm(e["title"]), "fields": "title,year,authors,externalIds", "limit": 5}), delay)
        for p in (json.loads(body).get("data") or []) if body else []:
            names = [x.get("name", "") for x in p.get("authors") or []]
            cands.append({"title": p.get("title", ""), "year": p.get("year"),
                          "surname": surname(names[0].split()[-1]) if names else "",
                          "doi": (p.get("externalIds") or {}).get("DOI", ""), "source": "semanticscholar"})
    return cands


def lookup(e, delay):
    """Return (record or None, 'id' | 'title'): how the record was found matters for how a difference is judged."""
    doi = e.get("doi", "").replace("https://doi.org/", "").strip()
    eprint = e.get("eprint") or (re.search(r"arXiv[:\s]*([\d.]+\d)", e.get("note", "") + e.get("journal", "")) or [None, None])[1]
    if doi:
        body = get("https://api.crossref.org/works/" + urllib.parse.quote(doi), delay)
        if body:
            return crossref_record(json.loads(body)["message"]), "id"
        if not doi.startswith("10.48550"):
            return datacite_record(doi, delay), "id"
        eprint = eprint or doi.split("arXiv.")[-1]
    if eprint:
        body = get("http://export.arxiv.org/api/query?id_list=" + urllib.parse.quote(eprint.strip()), delay)
        ns = {"a": "http://www.w3.org/2005/Atom"}
        ent = ET.fromstring(body).find("a:entry", ns) if body else None
        if ent is not None and ent.find("a:title", ns) is not None:
            names = [n.text for n in ent.findall("a:author/a:name", ns)]
            return {"title": ent.find("a:title", ns).text, "year": int(ent.find("a:published", ns).text[:4]),
                    "surname": surname(names[0].split()[-1]) if names else "", "doi": "", "source": "arxiv"}, "id"
    if e.get("title"):
        cands = title_candidates(e, delay)
        if cands:
            return max(cands, key=lambda c: sim(e["title"], c["title"])), "title"
    return None, "title"


def judge(e, rec, by="id"):
    """Return (status, notes) for a bib entry e against a looked-up record rec (or None).

    A different title behind the entry's own DOI/eprint is a MISMATCH (the identifier is wrong); a poor title-search
    hit only means no indexed record was found (NOT_FOUND), since many proceedings have no DOI."""
    if rec is None:
        return "NOT_FOUND", "no record"
    s = sim(e.get("title", ""), rec["title"])
    if s < 0.75:
        if by == "title":
            return "NOT_FOUND", f"no indexed match (closest: {rec['title']}); check url/proceedings page by hand"
        return "MISMATCH", f"its DOI/eprint points to another title: {rec['title']}"
    notes = []
    if s < 0.93:
        notes.append(f"title differs (similarity {s:.2f}): {rec['title']}")
    y = re.search(r"\d{4}", e.get("year", ""))
    if rec["year"] and (not y or abs(int(y.group(0)) - rec["year"]) > 1):
        notes.append(f"year {e.get('year', '?')} vs {rec['year']}")
    if rec["surname"] and first_surname(e.get("author", "")) != rec["surname"]:
        notes.append(f"first author {first_surname(e.get('author', ''))!r} vs {rec['surname']!r}")
    if rec["doi"] and not e.get("doi"):
        notes.append(f"DOI available: {rec['doi']}")
    return ("CHECK" if notes else "OK"), "; ".join(notes)


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return selftest()
    bib, out = argv[0], None
    delay = 1.0
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    if "--delay" in argv:
        delay = float(argv[argv.index("--delay") + 1])
    entries = parse_bib(open(bib, encoding="utf-8").read())
    rows, counts = [], {}
    for e in entries:
        try:
            status, notes = judge(e, *lookup(e, delay))
        except Exception as ex:  # report and continue; one failure must not hide the rest
            status, notes = "ERROR", f"{type(ex).__name__}: {ex}"
        counts[status] = counts.get(status, 0) + 1
        rows.append(f"| {e['key']} | {status} | {notes.replace('|', '/')} |")
        print(f"{status:9s} {e['key']}  {notes}", flush=True)
    report = "| key | status | notes |\n|---|---|---|\n" + "\n".join(rows) + "\n\n" + \
             ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) + "\n"
    if out:
        open(out, "w", encoding="utf-8", newline="\n").write(report)
    print(", ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    return 0 if set(counts) <= {"OK"} else 1


def selftest():
    sample = r'''@comment{x}
@article{he2016deep, title={Deep Residual Learning for Image Recognition}, author="He, Kaiming and Zhang, Xiangyu",
  year=2016, pages = {770--778}}
@inproceedings{fake, title = {A {Totally} Invented Paper on {CNNs}}, author = {Nobody, A.}, year = {2031}}'''
    es = parse_bib(sample)
    assert [e["key"] for e in es] == ["he2016deep", "fake"], es
    assert es[0]["author"] == "He, Kaiming and Zhang, Xiangyu" and es[0]["year"] == "2016"
    assert es[1]["title"] == "A {Totally} Invented Paper on {CNNs}"
    assert first_surname("Kaiming He and X. Zhang") == "he" and first_surname("He, Kaiming") == "he"
    rec = {"title": "Deep residual learning for image recognition", "year": 2016, "surname": "he", "doi": "", "source": "x"}
    assert judge(es[0], rec) == ("OK", "")
    assert judge(es[1], rec)[0] == "MISMATCH" and judge(es[1], rec, "title")[0] == "NOT_FOUND"
    assert first_surname("van Laarhoven, Twan") == surname("Laarhoven") == "laarhoven"
    assert first_surname(r"Dem{\v{s}}ar, Janez") == surname("Demšar") == "demsar"
    assert first_surname(r"Dembczy{\'n}ski, K.") == surname("Dembczyński") == "dembczynski"
    assert judge(es[0], dict(rec, year=2019))[0] == "CHECK"
    assert judge(es[0], None)[0] == "NOT_FOUND"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
    sys.exit(main(sys.argv[1:]))
