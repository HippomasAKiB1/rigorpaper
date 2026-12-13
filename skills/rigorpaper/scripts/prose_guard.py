"""Check that a prose rewrite (e.g. a humanizer pass) changed only wording, not content.

Usage:
    python prose_guard.py before.tex after.tex        # or two folders of .tex files with the same names
    python prose_guard.py --selftest

Compares, as multisets: numbers in the text, \\cite / \\ref / \\label / \\eqref keys, inline and display math,
\\includegraphics files, and the LaTeX environments. Any difference is printed; exit code 1 if there is one.
A changed number or citation after a style edit is an error until a human confirms it was intended.
"""
import collections
import os
import re
import sys

MATH = re.compile(r"\$\$.*?\$\$|\$[^$]+\$|\\\[.*?\\\]|\\begin\{(equation|align|gather|multline)\*?\}.*?\\end\{\1\*?\}", re.S)


def strip_comments(t):
    return re.sub(r"(?<!\\)%.*", "", t)


def features(text):
    t = strip_comments(text)
    f = {
        "math": [" ".join(m.group(0).split()) for m in MATH.finditer(t)],
        "cite": [k.strip() for g in re.findall(r"\\cite[tp]?\*?(?:\[[^\]]*\])*\{([^}]*)\}", t) for k in g.split(",")],
        "ref": re.findall(r"\\(?:eq|auto|c|C)?ref\{([^}]*)\}", t),
        "label": re.findall(r"\\label(?:\[[^\]]*\])?\{([^}]*)\}", t),
        "graphics": re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}", t),
        "env": re.findall(r"\\begin\{([^}]*)\}", t),
    }
    prose = MATH.sub(" ", t)
    prose = re.sub(r"\\(?:label|ref|eqref|cite[tp]?|includegraphics|input|include|url|href)\*?(?:\[[^\]]*\])*\{[^}]*\}", " ", prose)
    f["number"] = [n.replace(",", "") for n in re.findall(r"(?<![\w.])[-\u2212]?\d[\d,]*(?:\.\d+)?", prose)]
    return {k: collections.Counter(v) for k, v in f.items()}


def compare(a, b):
    fa, fb = features(a), features(b)
    diffs = []
    for k in fa:
        lost, added = fa[k] - fb[k], fb[k] - fa[k]
        if lost:
            diffs.append(f"{k} removed: {dict(lost)}")
        if added:
            diffs.append(f"{k} added: {dict(added)}")
    return diffs


def main(a, b):
    pairs = [(a, b)] if os.path.isfile(a) else [
        (os.path.join(a, n), os.path.join(b, n)) for n in sorted(os.listdir(a)) if n.endswith(".tex")]
    bad = 0
    for x, y in pairs:
        if not os.path.exists(y):
            print(f"MISSING {y}")
            bad += 1
            continue
        d = compare(open(x, encoding="utf-8").read(), open(y, encoding="utf-8").read())
        print(("OK   " if not d else "DIFF ") + os.path.basename(y))
        for line in d:
            print("     " + line)
        bad += bool(d)
    return 1 if bad else 0


def selftest():
    before = r"We train for 30 epochs on 5,458 images \cite{he2016,lin2017} (Fig.~\ref{fig:a}). Loss $L=\sum_i x_i$. % 99"
    good = r"Each model trains for 30 epochs on 5,458 images (Fig.~\ref{fig:a}) \cite{he2016,lin2017}. Loss $L=\sum_i x_i$."
    bad = r"Each model trains for 25 epochs on 5,458 images \cite{he2016}. Loss $L=\sum x_i$."
    assert compare(before, good) == [], compare(before, good)
    d = compare(before, bad)
    assert any("number" in x for x in d) and any("cite removed" in x for x in d) and any("math" in x for x in d)
    assert any("ref removed" in x for x in d)
    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if len(a) != 2:
        print(__doc__)
        sys.exit(0)
    sys.exit(main(*a))
