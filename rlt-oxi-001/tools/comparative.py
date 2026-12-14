#!/usr/bin/env python3
"""RLT-OXI-001 §C: the registered declaration-level comparison of OxiLean, Nanoda and Lean.

Usage: comparative.py --registry registry/outcomes.json --corpus CORPUS.json [--corpus …]
                      --root NAME=DIR … --oxilean EXE --nanoda EXE [--lean-native native.json] --out DIR

Applies the outcome vocabulary and rules registered in registry/outcomes.json (commit
f0a3e76f, before this run): every cell carries PASS / FAIL / UNSUPPORTED / TIMEOUT / ERROR /
NOT_RUN beside the engine's native verdict and diagnostic; rows are classed so that kernel
disagreements stand apart from coverage differences, export failures, execution errors and
resource limitations. Refuses to run if the registry differs from the registered digest.

Writes matrix.json (every cell), matrix.tsv, disagreements.json (every row outside agree_pass /
agree_fail, every file an engine or RLT's reader refused, every engine run that did not
complete), resources.json and summary.json. Findings are data: exit 0 unless an input digest
differs (2).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rlt_rv import outcomes as O
from rlt_rv.backends import engines as E
from rlt_rv.backends import lean_export
from rlt_rv.backends.oxilean import sha256_file

ENGINES = ("oxilean", "nanoda", "lean")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", required=True, help="the study registration (RLT-OXI-001 registry/outcomes.json)")
    ap.add_argument("--spec", help="RLT-RV spec/verification-outcomes.json (default: rlt_rv's published current version)")
    ap.add_argument("--corpus", action="append", required=True)
    ap.add_argument("--root", action="append", required=True, help="NAME=DIR roots for corpus paths")
    ap.add_argument("--oxilean", required=True)
    ap.add_argument("--nanoda")
    ap.add_argument("--lean-native")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if sha256_file(a.registry) != E.REGISTRY_SHA256:
        print(f"registry {a.registry} differs from the registered digest {E.REGISTRY_SHA256}", file=sys.stderr)
        return 2
    reg = json.loads(Path(a.registry).read_text())
    try:
        sp = O.load_spec(a.spec) if a.spec else O.load_spec()
    except O.SpecError as exc:
        print(f"outcome specification refused: {exc}", file=sys.stderr)
        return 2
    E.use_spec(sp)
    roots = dict(r.split("=", 1) for r in a.root)
    native = json.loads(Path(a.lean_native).read_text()) if a.lean_native else {}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    engines = {"oxilean": a.oxilean, **({"nanoda": a.nanoda} if a.nanoda else {})}
    matrix, register, resources = [], [], []
    hdr = ["entry", "record", "kind", "class"]
    for e in ENGINES:
        hdr += [f"{e}_outcome", f"{e}_closure", f"{e}_native"]
    tsv = ["\t".join(hdr)]
    entries = []
    for c in a.corpus:
        doc = json.loads(Path(c).read_text())
        entries += [(c, x) for x in doc["entries"]]
    for corpus_path, ent in entries:
        root, rel = ent["path"].split(":", 1)
        p = Path(roots[root]) / rel
        got = sha256_file(p)
        if got != ent["sha256"]:
            print(f"{ent['id']}: digest {got} differs from the registered {ent['sha256']}", file=sys.stderr)
            return 2
        try:
            m = E.compare_engines(str(p), engines, oxilean_args=tuple(ent.get("oxilean_args", [])), timeout_s=a.timeout,
                                  lean_native=native.get(ent["id"]), include_lean=True)
        except lean_export.ExportError as exc:
            register.append({"entry": ent["id"], "record": None, "class": "export_failure",
                             "detail": f"RLT's lean4export reader refuses the file (no record can be identified): {exc}"})
            matrix.append({"entry": ent["id"], "rlt_reader": f"refused: {exc}", "rows": []})
            tsv.append(f"{ent['id']}\t-\t-\texport_failure" + "\t-" * (3 * len(ENGINES)))
            print(f"{ent['id']:40} RLT reader refuses: {exc}")
            continue
        for row in m["rows"]:
            cells = []
            for e in ENGINES:
                c_ = row["cells"].get(e)
                cl = row["closure"].get(e)
                cells += [c_["outcome"] if c_ else "-", cl["outcome"] if cl else "-",
                          (c_.get("native_verdict") or "-") if c_ else "-"]
            tsv.append("\t".join([ent["id"], row["record"], row["kind"], row["class"]] + [str(x) for x in cells]))
            if row["class"] not in ("agree_pass", "agree_fail"):
                register.append({"entry": ent["id"], **row})
        for e in m["engines"]:
            resources.append({"entry": ent["id"], **e})
            if e["status"] not in ("completed", "not_run"):
                register.append({"entry": ent["id"], "record": None, "engine": e["engine"], "class": "engine_run",
                                 "detail": f"{e['engine']} {e['status']}: {e['detail'][:300]}"})
        matrix.append({"entry": ent["id"], "role": ent.get("role"), "corpus": Path(corpus_path).name, "export": m["export"],
                       "classes": m["classes"], "engines": m["engines"], "lean_native": native.get(ent["id"]), "rows": m["rows"]})
        print(f"{ent['id']:40} {m['classes']}")
    totals: dict = {}
    for ent in matrix:
        for k, v in ent.get("classes", {}).items():
            totals[k] = totals.get(k, 0) + v
    outcome_totals: dict = {e: {} for e in ENGINES}
    for ent in matrix:
        for row in ent["rows"]:
            for e, c in row["cells"].items():
                outcome_totals[e][c["outcome"]] = outcome_totals[e].get(c["outcome"], 0) + 1
    summary = {"format": "rlt-oxi-001/comparative/2", "status": "REGISTERED", "outcome_spec": sp.identity(),
               "registry": {"path": "rlt-oxi-001/registry/outcomes.json", "sha256": E.REGISTRY_SHA256,
                            "commit": E.REGISTRY_COMMIT, "format": reg["format"]},
               "corpora": {Path(c).name: sha256_file(c) for c in a.corpus},
               "engines": sorted(set(engines) | {"lean"}), "entries": len(entries),
               "records": sum(len(e["rows"]) for e in matrix), "row_classes": {k: totals.get(k, 0) for k in sp.row_classes},
               "cell_outcomes": outcome_totals, "register_entries": len(register)}
    (out / "matrix.json").write_text(json.dumps({**summary, "matrix": matrix}, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    (out / "matrix.tsv").write_text("\n".join(tsv) + "\n")
    (out / "disagreements.json").write_text(json.dumps({**summary, "register": register}, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    (out / "resources.json").write_text(json.dumps(resources, indent=1, sort_keys=True) + "\n")
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    print(json.dumps(summary["row_classes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
