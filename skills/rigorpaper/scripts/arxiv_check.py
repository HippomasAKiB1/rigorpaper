"""Compile an arXiv source tarball alone, the way arXiv does, and check the rules that bite most often.

Usage:
    python arxiv_check.py build/arxiv.tar.gz manuscript [--abstract abstract.txt] [--keep]

Checks:
  - archive has no absolute paths or '..' entries;
  - <main>.tex is at the top level; if it uses \\bibliography, <main>.bbl is included (arXiv does not run BibTeX);
  - pdflatex (run 3 times, no bibtex) finishes and makes a PDF; reports errors, undefined references/citations,
    overfull boxes and missing files from the log;
  - abstract (if given): ASCII only, no LaTeX commands, at most 1920 characters.
arXiv's rules change: read the current help pages (arxiv.org/help/submit) before uploading.
"""
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

ABSTRACT_MAX = 1920


def safe_extract(tar_path, dest):
    with tarfile.open(tar_path) as t:
        for m in t.getmembers():
            if m.name.startswith(("/", "\\")) or ".." in m.name.replace("\\", "/").split("/") or m.issym() or m.islnk():
                raise ValueError(f"unsafe archive member: {m.name}")
        t.extractall(dest)


def check_abstract(text):
    probs = []
    if any(ord(c) > 127 for c in text):
        probs.append("non-ASCII characters: " + "".join(sorted({c for c in text if ord(c) > 127})))
    if re.search(r"\\[a-zA-Z]+|[{}]|\$", text):
        probs.append("LaTeX left in abstract")
    n = len(text.strip())
    if n > ABSTRACT_MAX:
        probs.append(f"{n} characters > {ABSTRACT_MAX}")
    return probs, n


def scan_log(log):
    probs = []
    errors = re.findall(r"^! .*$", log, re.M)
    if errors:
        probs.append(f"{len(errors)} LaTeX error(s), first: {errors[0]}")
    for pat, what in [(r"Reference `[^']+' on page \d+ undefined", "undefined reference"),
                      (r"Citation `[^']+' on page \d+ undefined", "undefined citation"),
                      (r"Overfull \\hbox", "overfull box"),
                      (r"File `[^']+' not found", "missing file")]:
        hits = re.findall(pat, log)
        if hits:
            probs.append(f"{len(hits)} {what}(s), e.g. {hits[0]}")
    return probs


def main(argv):
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    tar_path, main_name = argv[0], argv[1].removesuffix(".tex")
    problems = []
    if "--abstract" in argv:
        p, n = check_abstract(open(argv[argv.index("--abstract") + 1], encoding="utf-8").read())
        problems += [f"abstract: {x}" for x in p]
        print(f"abstract: {n} characters")
    work = tempfile.mkdtemp(prefix="arxiv_check_")
    try:
        safe_extract(tar_path, work)
        tex = os.path.join(work, main_name + ".tex")
        if not os.path.exists(tex):
            problems.append(f"{main_name}.tex not at top level")
        else:
            src = open(tex, encoding="utf-8", errors="replace").read()
            if re.search(r"^[^%]*\\bibliography\{", src, re.M) and not os.path.exists(os.path.join(work, main_name + ".bbl")):
                problems.append(f"{main_name}.bbl missing (arXiv does not run BibTeX)")
            if shutil.which("pdflatex") is None:
                problems.append("pdflatex not found: compile not checked")
            else:
                for _ in range(3):
                    subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", main_name + ".tex"],
                                   cwd=work, capture_output=True, timeout=600)
                log_path = os.path.join(work, main_name + ".log")
                log = open(log_path, encoding="latin-1").read() if os.path.exists(log_path) else ""
                problems += scan_log(log)
                pdf = os.path.join(work, main_name + ".pdf")
                if not os.path.exists(pdf):
                    problems.append("no PDF produced")
                else:
                    pages = re.search(r"Output written on .*?\((\d+) pages?", log)
                    print(f"PDF: {pages.group(1) if pages else '?'} pages")
    finally:
        if "--keep" in argv:
            print("kept:", work)
        else:
            shutil.rmtree(work, ignore_errors=True)
    for p in problems:
        print("PROBLEM:", p)
    print("arxiv_check:", "OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def selftest():
    assert check_abstract("Plain text abstract.")[0] == []
    assert check_abstract("Uses \\emph{x} and caf\u00e9")[0] and len(check_abstract("Uses \\emph{x} and caf\u00e9")[0]) == 2
    assert check_abstract("a" * 1921)[0] == ["1921 characters > 1920"]
    log = "! Undefined control sequence.\nLaTeX Warning: Reference `fig:x' on page 3 undefined on input line 9.\nOverfull \\hbox (2.0pt too wide)"
    assert len(scan_log(log)) == 3 and scan_log("Output written on m.pdf (17 pages).") == []
    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
