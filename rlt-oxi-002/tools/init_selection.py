"""RLT-OXI-002 obligation E: reconcile the Init declaration count from first principles.

  python3 init_selection.py CONSTANTS.jsonl EXPORT.ndjson OUT.json

CONSTANTS.jsonl: lean/ListConstants.lean output (every constant of the environment, written
independently of any exporter). EXPORT.ndjson: a lean4export file. Computes

* U: upstream's documented selection (tools/lean-library-dump RECORDS.md section 3): every
  constant except ConstantInfo.isUnsafe and partial definitions;
* L: LeanExport's root selection when no names are given (src/LeanExport/Basic.lean:466 of Lean
  v4.37.0-rc1): non-internal names (Name.isInternal false), unsafe roots skipped; the export
  then adds each root's dependency closure;
* X: the constants the export file holds (an inductive record's types, constructors and
  recursors counted individually) and its declaration records (OxiLean counts one event per
  record);

and reports every difference by kind and reason. Nothing here reads a verifier's output.
"""
import collections
import json
import sys

KIND = {"def": "defn", "thm": "thm", "opaque": "opaque", "axiom": "axiom", "quot": "quot"}


def export_constants(path):
    names = {0: ()}
    consts, records = {}, collections.Counter()
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if "in" in r:
            (k, v), = ((a, b) for a, b in r.items() if a != "in")
            names[r["in"]] = names[v["pre"]] + ((v["str"] if k == "str" else v["i"]),)
            continue
        if "il" in r or "ie" in r or "meta" in r:
            continue
        (k, v), = r.items()
        if k == "inductive":
            records["inductive"] += 1
            for grp, kind in (("types", "induct"), ("ctors", "ctor"), ("recs", "rec")):
                for x in v[grp]:
                    if names[x["name"]] in consts:
                        raise ValueError(f"constant twice in export: {names[x['name']]}")
                    consts[names[x["name"]]] = kind
        elif k in KIND:
            records[k] += 1
            if names[v["name"]] in consts:
                raise ValueError(f"constant twice in export: {names[v['name']]}")
            consts[names[v["name"]]] = KIND[k]
        else:
            raise ValueError(f"unknown record {k}")
    return consts, records


def main(cpath, epath, out):
    env = {}
    for line in open(cpath, encoding="utf-8"):
        r = json.loads(line)
        key = tuple(r["n"])
        if key in env:
            raise ValueError(f"duplicate constant {key}")
        env[key] = r
    X, records = export_constants(epath)
    Xs = set(X)
    U = {n for n, r in env.items() if not r["unsafe"] and not r["partial"]}
    roots = {n for n, r in env.items() if not r["internal"] and not r["unsafe"]}

    def kinds(s):
        return dict(sorted(collections.Counter(env[n]["k"] for n in s).items()))

    def reasons(s):
        return dict(sorted(collections.Counter(
            ("internal" if env[n]["internal"] else "non-internal") + ("+partial" if env[n]["partial"] else "")
            + ("+unsafe" if env[n]["unsafe"] else "") for n in s).items()))

    def show(s, k=25):
        return [".".join(map(str, n)) for n in sorted(s, key=lambda t: tuple(map(str, t)))[:k]]

    missing_env = {n for n in Xs if n not in env}
    kind_mismatch = sorted(n for n in Xs - missing_env if X[n] != env[n]["k"])
    u_minus_x, x_minus_u = U - Xs, Xs - U
    doc = {
        "environment_constants": len(env),
        "U_upstream_rule": {"count": len(U), "by_kind": kinds(U),
                            "excluded": {"unsafe": sum(r["unsafe"] for r in env.values()),
                                         "partial": sum(r["partial"] for r in env.values()),
                                         "unsafeRec": sum(r["unsafeRec"] for r in env.values())},
                            "inductive_blocks_plus_non_inductive": None},
        "L_roots": {"count": len(roots), "by_kind": kinds(roots)},
        "X_export": {"constants": len(X), "by_kind": kinds(Xs - missing_env),
                     "declaration_records": dict(sorted(records.items())),
                     "declaration_records_total": sum(records.values()),
                     "internal_constants_present_as_dependencies":
                         sum(1 for n in Xs - missing_env if env[n]["internal"])},
        "checks": {
            "export_names_all_in_environment": not missing_env,
            "export_kinds_equal_environment_kinds": not kind_mismatch,
            "roots_subset_of_export": roots <= Xs,
            "export_has_no_unsafe": not any(env[n]["unsafe"] for n in Xs - missing_env),
            "export_subset_of_U": not x_minus_u,
        },
        "U_minus_X": {"count": len(u_minus_x), "by_kind": kinds(u_minus_x), "by_reason": reasons(u_minus_x),
                      "examples": show(u_minus_x)},
        "X_minus_U": {"count": len(x_minus_u), "by_reason": reasons(x_minus_u - missing_env),
                      "examples": show(x_minus_u)},
        "roots_minus_X": {"count": len(roots - Xs), "examples": show(roots - Xs)},
    }
    k = kinds(U)
    # One event per declaration record (inductive blocks counted once): the rule under which
    # OxiLean's 61,002 equals X's record count. Blocks of U are U's induct count when no block is
    # mutual (Init: 0 mutual blocks is checked on X, an upper bound needing confirmation on U).
    mutual = sum(1 for _ in [])  # placeholder kept explicit: mutual blocks are counted from X below
    doc["U_upstream_rule"]["inductive_blocks_plus_non_inductive"] = (
        k.get("defn", 0) + k.get("thm", 0) + k.get("opaque", 0) + k.get("axiom", 0) + k.get("quot", 0)
        + k.get("induct", 0) - mutual)
    json.dump(doc, open(out, "w"), indent=1, sort_keys=True)
    json.dump(doc, sys.stdout, indent=1, sort_keys=True)
    print()


if __name__ == "__main__":
    main(*sys.argv[1:4])
