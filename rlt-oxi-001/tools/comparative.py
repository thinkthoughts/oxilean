#!/usr/bin/env python3
"""RLT-OXI-001 §C: declaration-level comparison of OxiLean, Nanoda and (where present) Lean.

Usage: comparative.py --corpus corpus.json --root DIR --oxilean EXE --nanoda EXE [--lean-native native.json] --out DIR

The corpus registry lists lean4export files by path (relative to --root) and SHA-256. Each
is replayed by every engine; rows are joined per declaration record with closure verdicts
computed by RLT (rlt_rv.backends.engines). Lean's native source check (a different thing:
elaboration plus kernel checking of a .lean file, not replay of an export) is joined where
the corpus entry has a source and native.json holds its result.

Writes matrix.json (every row), matrix.tsv, disagreements.json (every row outside
agree_verified / agree_rejected, every engine refusal, and every native/replay mismatch)
and resources.json. Exits 0 (findings are data, not failures) unless an input digest differs.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rlt_rv.backends import lean_export
from rlt_rv.backends.engines import compare_engines
from rlt_rv.backends.oxilean import sha256_file

AGREE = ("agree_verified", "agree_rejected")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--root", action="append", required=True, help="NAME=DIR roots for corpus paths")
    ap.add_argument("--oxilean", required=True)
    ap.add_argument("--nanoda")
    ap.add_argument("--lean-native")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    roots = dict(r.split("=", 1) for r in a.root)
    corpus = json.loads(Path(a.corpus).read_text())
    native = json.loads(Path(a.lean_native).read_text()) if a.lean_native else {}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    engines = {"oxilean": a.oxilean, **({"nanoda": a.nanoda} if a.nanoda else {})}
    matrix, register, resources = [], [], []
    tsv = ["entry\trecord\tkind\tclass\t" + "\t".join(f"{e}_local\t{e}_closure" for e in engines) + "\tlean_native"]
    for ent in corpus["entries"]:
        root, rel = ent["path"].split(":", 1)
        p = Path(roots[root]) / rel
        got = sha256_file(p)
        if got != ent["sha256"]:
            print(f"{ent['id']}: digest {got} differs from the registered {ent['sha256']}", file=sys.stderr)
            return 2
        try:
            m = compare_engines(str(p), engines, oxilean_args=tuple(ent.get("oxilean_args", [])), timeout_s=a.timeout)
        except lean_export.ExportError as exc:
            register.append({"entry": ent["id"], "record": None, "class": "export_compatibility",
                             "detail": f"RLT's reader refuses the file: {exc}", "engines": {}})
            matrix.append({"entry": ent["id"], "rlt_reader": f"refused: {exc}", "rows": []})
            continue
        nat = native.get(ent["id"])
        for row in m["rows"]:
            row["lean_native"] = None
            if nat is not None and nat.get("module_prefix") and row["record"].startswith(nat["module_prefix"]):
                row["lean_native"] = "accepted" if nat["exit_code"] == 0 else "file_rejected"
                closures = {e: row["engines"][e]["closure"] for e in row["engines"]}
                if nat["exit_code"] == 0 and any(c == "rejected" for c in closures.values()):
                    row["class"] = "possible_kernel_disagreement"
                    row["note"] = "Lean's native check accepted the source; an engine rejects the exported record"
            cells = "\t".join(f"{row['engines'].get(e, {}).get('local', '-')}\t{row['engines'].get(e, {}).get('closure', '-')}" for e in engines)
            tsv.append(f"{ent['id']}\t{row['record']}\t{row['kind']}\t{row['class']}\t{cells}\t{row['lean_native'] or '-'}")
            if row["class"] not in AGREE:
                register.append({"entry": ent["id"], **row})
        for e in m["engines"]:
            resources.append({"entry": ent["id"], **e})
            if e["status"] != "ok":
                register.append({"entry": ent["id"], "record": None, "class": {"refused": "export_compatibility", "timeout": "resource_limit",
                                                                                    "resource_limit": "resource_limit"}.get(e["status"], "execution_error"),
                                 "detail": f"{e['engine']} {e['status']}: {e['detail'][:300]}", "engines": {}})
        matrix.append({"entry": ent["id"], "role": ent.get("role"), "export": m["export"], "classes": m["classes"],
                       "engines": m["engines"], "lean_native": nat, "rows": m["rows"]})
        print(f"{ent['id']:40} {m['classes']}")
    totals: dict = {}
    for ent in matrix:
        for k, v in ent.get("classes", {}).items():
            totals[k] = totals.get(k, 0) + v
    summary = {"format": "rlt-oxi-001/comparative/1", "corpus_sha256": sha256_file(a.corpus),
               "engines": sorted(engines), "entries": len(corpus["entries"]), "records": sum(len(e["rows"]) for e in matrix),
               "classes": dict(sorted(totals.items())), "register_entries": len(register)}
    (out / "matrix.json").write_text(json.dumps({**summary, "matrix": matrix}, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    (out / "matrix.tsv").write_text("\n".join(tsv) + "\n")
    (out / "disagreements.json").write_text(json.dumps({**summary, "register": register}, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    (out / "resources.json").write_text(json.dumps(resources, indent=1, sort_keys=True) + "\n")
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
