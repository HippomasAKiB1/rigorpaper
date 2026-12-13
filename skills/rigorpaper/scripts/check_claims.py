"""Check that every number claimed in the paper equals the value in its source file.

Usage:
    python check_claims.py paper/CLAIMS.tsv [--root .]
    python check_claims.py --selftest

CLAIMS.tsv: tab-separated, header line, then one claim per line:
    id      value   source                              key                                   scale   tol
    abs-1   93.84   results/final/tables/main.json      MobileNetV3-L/macro_f1/mean           100
    res-4   0.015   results/final/tables/hypotheses.json H3/0.02/holm_p
    tab-2   92.50   results/final/tables/main.csv       model=mobilenet_v3_small@macro_f1     100     0.01

- value: the number as printed in the paper (%, pp, commas and a leading +/- sign are fine).
- source: path relative to --root (default: current folder). JSON or CSV.
- key, JSON: path with "/" between levels; list items by index (results/3/f1). Keys may contain dots.
- key, CSV: "col=val&col2=val2@column": the single row matching all filters, then that column.
- scale (optional, default 1): the paper value equals source value * scale (e.g. 100 for percent).
- tol (optional): allowed |paper - source*scale|; default is half a unit of the paper value's last printed digit,
  i.e. the paper value must be the correctly rounded source value.
Exit code 0 only if every claim passes.
"""
import csv
import json
import os
import re
import sys


def parse_num(s):
    t = s.strip().replace(",", "").replace("−", "-")
    m = re.search(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", t)
    if not m:
        raise ValueError(f"no number in {s!r}")
    num = m.group(0)
    decimals = len(num.split("e")[0].split("E")[0].split(".")[1]) if "." in num.split("e")[0].split("E")[0] else 0
    return float(num), decimals


def lookup(root, source, key):
    path = os.path.join(root, source)
    if source.lower().endswith(".json"):
        node = json.load(open(path, encoding="utf-8"))
        for part in key.split("/"):
            node = node[int(part)] if isinstance(node, list) else node[part]
        return float(node)
    if source.lower().endswith((".csv", ".tsv")):
        filt, col = key.rsplit("@", 1)
        conds = [c.split("=", 1) for c in filt.split("&") if c]
        delim = "\t" if source.lower().endswith(".tsv") else ","
        rows = [r for r in csv.DictReader(open(path, encoding="utf-8", newline=""), delimiter=delim)
                if all(r.get(k) == v for k, v in conds)]
        if len(rows) != 1:
            raise KeyError(f"{len(rows)} rows match {filt!r}")
        return float(rows[0][col])
    raise ValueError(f"unsupported source type: {source}")


def check(ledger, root="."):
    rows = list(csv.reader(open(ledger, encoding="utf-8", newline=""), delimiter="\t"))
    header = [h.strip().lower() for h in rows[0]]
    bad = 0
    for r in rows[1:]:
        if not r or not "".join(r).strip() or r[0].startswith("#"):
            continue
        d = dict(zip(header, [c.strip() for c in r]))
        try:
            val, dec = parse_num(d["value"])
            src = lookup(root, d["source"], d["key"]) * float(d.get("scale") or 1)
            tol = float(d["tol"]) if d.get("tol") else 0.5 * 10 ** -dec + 1e-12
            ok = abs(val - src) <= tol
            msg = f"paper {d['value']} vs source {src:.6g} (tol {tol:g})"
        except Exception as ex:
            ok, msg = False, f"{type(ex).__name__}: {ex}"
        bad += not ok
        print(f"{'OK  ' if ok else 'FAIL'} {d.get('id', '?')}: {msg}")
    print(f"{bad} failing claim(s)")
    return bad


def selftest():
    import tempfile
    d = tempfile.mkdtemp()
    json.dump({"H3": {"0.02": {"holm_p": 0.0149}, "delta": -0.0116}, "runs": [{"f1": 0.9384}]},
              open(os.path.join(d, "h.json"), "w", encoding="utf-8"))
    open(os.path.join(d, "t.csv"), "w", encoding="utf-8", newline="").write("model,f,macro_f1\nmnv3s,0.1,0.9250\nmnv3s,0.2,0.93\n")
    open(os.path.join(d, "c.tsv"), "w", encoding="utf-8", newline="").write(
        "id\tvalue\tsource\tkey\tscale\ttol\n"
        "a\t0.015\th.json\tH3/0.02/holm_p\t\t\n"
        "n\t−1.16 pp\th.json\tH3/delta\t100\t\n"   # unicode minus must stay negative
        "m\t-1.16\th.json\tH3/delta\t100\t\n"
        "b\t93.84%\th.json\truns/0/f1\t100\t\n"
        "c\t92.50\tt.csv\tmodel=mnv3s&f=0.1@macro_f1\t100\t\n"
        "d\t93.9\th.json\truns/0/f1\t100\t\n"          # wrong rounding -> fail
        "e\t1\tt.csv\tmodel=mnv3s@macro_f1\t\t\n")       # two rows match -> fail
    assert check(os.path.join(d, "c.tsv"), d) == 2
    assert parse_num("−1.16 pp") == (-1.16, 2) and parse_num("5,458") == (5458.0, 0)
    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    if a[0] == "--selftest":
        sys.exit(selftest())
    root = a[a.index("--root") + 1] if "--root" in a else "."
    sys.exit(1 if check(a[0], root) else 0)
