"""RLT-NANODA-001: negative controls for projection typing, written from IndexedProj.ndjson.

  python3 make_negatives.py IndexedProj.ndjson OUT_DIR

Each control replaces only the value of `Idx.get` (`fun {n} (t : Idx n) => t.1`, i.e.
`Expr.proj Idx 0 t`) by an ill-typed projection, appending the new expression records just
before the `def` record (no existing record changes; no record is duplicated). Lean's kernel
rejects each one (src/kernel/type_checker.cpp `infer_proj`, Lean v4.37.0-rc1): Lean's
elaborator cannot produce them, so they are written by hand.

  N1-two-constructors   `Expr.proj Nat 0 n`  (Nat has two constructors)
  N2-field-out-of-range `Expr.proj Idx 2 t`  (Idx.mk has two fields, 0 and 1)
  N3-not-an-inductive   `Expr.proj Idx 0 Nat` (the projected value `Nat` has type `Type`)

A checker must reject all three; none may PASS.
"""
import hashlib
import json
import os
import sys


def main(src, out):
    lines = [json.loads(l) for l in open(src, encoding="utf-8")]
    names = {0: ()}
    for r in lines:
        if "in" in r:
            (k, v), = ((a, b) for a, b in r.items() if a != "in")
            names[r["in"]] = names[v["pre"]] + ((v["str"] if k == "str" else v["i"]),)
    nidx = {".".join(map(str, v)): k for k, v in names.items() if v}
    exprs = {r["ie"]: {k: v for k, v in r.items() if k != "ie"} for r in lines if "ie" in r}
    key_of = {json.dumps(v, sort_keys=True): k for k, v in exprs.items()}
    di = next(i for i, r in enumerate(lines) if "def" in r and r["def"]["name"] == nidx["Idx.get"])
    outer = exprs[lines[di]["def"]["value"]]["lam"]
    inner = exprs[outer["body"]]["lam"]
    proj = exprs[inner["body"]]["proj"]
    assert proj["idx"] == 0 and proj["typeName"] == nidx["Idx"], proj
    t = proj["struct"]                                              # bvar 0 (t)
    nat_const = key_of[json.dumps({"const": {"name": nidx["Nat"], "us": []}}, sort_keys=True)]
    controls = {
        "N1-two-constructors": ("bvar1", {"idx": 0, "typeName": nidx["Nat"]}),
        "N2-field-out-of-range": (t, {"idx": 2, "typeName": nidx["Idx"]}),
        "N3-not-an-inductive": (nat_const, {"idx": 0, "typeName": nidx["Idx"]}),
    }
    os.makedirs(out, exist_ok=True)
    record = {}
    for cid, (struct, p) in controls.items():
        new = []
        nxt = [max(exprs) + 1]

        def mk(payload):
            k = json.dumps(payload, sort_keys=True)
            if k in key_of:
                return key_of[k]
            i = nxt[0]
            nxt[0] += 1
            new.append({"ie": i, **payload})
            key_of_local[k] = i
            return i

        key_of_local = {}
        saved = dict(key_of)
        if struct == "bvar1":
            struct = key_of.get(json.dumps({"bvar": 1}, sort_keys=True)) or mk({"bvar": 1})
        pj = mk({"proj": {"idx": p["idx"], "struct": struct, "typeName": p["typeName"]}})
        il = mk({"lam": dict(inner, body=pj)})
        ol = mk({"lam": dict(outer, body=il)})
        key_of = saved
        doc = lines[:di] + new + [{"def": dict(lines[di]["def"], value=ol)}] + lines[di + 1:]
        path = os.path.join(out, f"IndexedProj-{cid}.ndjson")
        with open(path, "w", encoding="utf-8") as f:
            for r in doc:
                f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
        record[cid] = {"file": os.path.basename(path), "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest(),
                       "appended_records": new}
        print(cid, record[cid]["sha256"])
    json.dump(record, open(os.path.join(out, "negatives.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
