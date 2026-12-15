"""RLT-OXI-002 D: compare a registered matrix with RLT-OXI-001's R- rows, row by row.

  python3 matrix_rows.py HISTORICAL_MATRIX.tsv NEW_MATRIX.tsv

Rows are joined on (module, record), where module is the entry id without its R-/R2- prefix.
Every outcome, closure and native cell is compared. This compares verification outcomes only:
the exports behind the two matrices are different files, so equal rows are agreement of
outcomes, not correspondence of the exports (that is level C's question).
"""
import csv
import json
import sys


def rows(path, prefixes):
    out = {}
    for r in csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"):
        pre, _, mod = r["entry"].partition("-")
        if pre in prefixes:
            k = (mod, r["record"])
            if k in out:
                raise SystemExit(f"duplicate row {k}")
            out[k] = r
    return out


def main(hist, new):
    h, n = rows(hist, {"R"}), rows(new, {"R2"})
    cols = [c for c in next(iter(n.values())) if c != "entry"]
    common = sorted(set(h) & set(n))
    diff = [{"module": k[0], "record": k[1], "column": c, "historical": h[k][c], "new": n[k][c]}
            for k in common for c in cols if h[k][c] != n[k][c]]
    doc = {"rows_historical": len(h), "rows_new": len(n), "rows_compared": len(common),
           "only_historical": len(set(h) - set(n)), "only_new": len(set(n) - set(h)),
           "differing_cells": len(diff), "differences": diff[:200],
           "scope": "verification outcomes per (module, record); not export correspondence"}
    print(json.dumps(doc, indent=1))
    return 0 if not diff and not doc["only_historical"] and not doc["only_new"] else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
