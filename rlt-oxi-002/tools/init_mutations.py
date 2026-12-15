"""RLT-OXI-002 obligation E: bounded negative controls on a full Init export.

  python3 init_mutations.py EXPORT.ndjson OUT_DIR

Writes four mutated copies, each differing from EXPORT in exactly one declaration record (every
other line byte-identical), of the four kinds upstream's replay gate plants
(crates/oxilean-verify/tests/replay_gate.rs, CHANGELOG 0.1.7): a theorem's value, a theorem's
type, a constructor type inside its inductive record, a recursor rule. Targets are registered
here, not chosen after seeing results:

  M1 value  Nat.add_comm gets the proof term of Nat.mul_comm
  M2 type   Nat.add_comm gets the statement of Nat.mul_comm (keeping its own proof)
  M3 ctor   in the inductive record of Nat, Nat.succ gets the type of Nat.zero
  M4 rule   in the inductive record of Nat, the two rules of Nat.rec exchange right-hand sides
  M1b, M2b  amendment: Nat.mul_comm gets the proof (statement) of Nat.add_comm (see MUTATIONS)

OUT_DIR/mutations.json records each file's SHA-256, the edited line and the expected rejected
declaration. These are bounded controls, not upstream's 59,710-comparison benchmark and not the
asserting gate (whose expected-replay inputs are upstream's and are not available here).
"""
import hashlib
import json
import os
import sys

MUTATIONS = [
    ("M1-theorem-value", "thm", ("Nat", "add_comm"), "value", ("Nat", "mul_comm")),
    ("M2-theorem-type", "thm", ("Nat", "add_comm"), "type", ("Nat", "mul_comm")),
    ("M3-constructor-type", "ctor", ("Nat", "succ"), "type", ("Nat", "zero")),
    ("M4-recursor-rule", "rule", ("Nat", "rec"), None, None),
    # Amendment (registered after M1/M2 were observed to be refused as broken files: the donor
    # Nat.mul_comm is written after Nat.add_comm, so the edit made a forward reference; OxiLean
    # reported "broken export file ... not a rejected proof", exit 2, which tests the reader, not
    # the kernel). Roles reversed so the donor's expressions precede the target:
    ("M1b-theorem-value", "thm", ("Nat", "mul_comm"), "value", ("Nat", "add_comm")),
    ("M2b-theorem-type", "thm", ("Nat", "mul_comm"), "type", ("Nat", "add_comm")),
]


def scan(path):
    names = {0: ()}
    decl_line, thm = {}, {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f):
            if line.startswith('{"in"'):
                r = json.loads(line)
                (k, v), = ((a, b) for a, b in r.items() if a != "in")
                names[r["in"]] = names[v["pre"]] + ((v["str"] if k == "str" else v["i"]),)
            elif line.startswith('{"thm"') or line.startswith('{"inductive"'):
                r = json.loads(line)
                if "thm" in r:
                    nm = names[r["thm"]["name"]]
                    thm[nm] = r["thm"]
                    decl_line[nm] = n
                else:
                    for grp in ("types", "ctors", "recs"):
                        for x in r["inductive"][grp]:
                            decl_line[names[x["name"]]] = n
    return names, decl_line, thm


def main(src, out):
    os.makedirs(out, exist_ok=True)
    names, decl_line, thm = scan(src)
    lines_needed = {decl_line[t] for _, _, t, _, _ in MUTATIONS}
    originals = {}
    with open(src, encoding="utf-8") as f:
        for n, line in enumerate(f):
            if n in lines_needed:
                originals[n] = line
    idx = {v: k for k, v in names.items()}
    record = []
    for mid, kind, target, field, donor in MUTATIONS:
        n = decl_line[target]
        r = json.loads(originals[n])
        if kind == "thm":
            r["thm"][field] = thm[donor][field]
        elif kind == "ctor":
            ctors = {names[c["name"]]: c for c in r["inductive"]["ctors"]}
            ctors[target]["type"] = ctors[donor]["type"]
        else:
            rec = next(x for x in r["inductive"]["recs"] if names[x["name"]] == target)
            a, b = rec["rules"]
            a["rhs"], b["rhs"] = b["rhs"], a["rhs"]
        new = json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n"
        assert new != originals[n], mid
        dst = os.path.join(out, f"{mid}.ndjson")
        h = hashlib.sha256()
        with open(src, encoding="utf-8") as f, open(dst, "w", encoding="utf-8") as o:
            for k, line in enumerate(f):
                line = new if k == n else line
                o.write(line)
                h.update(line.encode())
        record.append({"id": mid, "file": f"{mid}.ndjson", "sha256": h.hexdigest(), "edited_line": n + 1,
                       "target": ".".join(target), "expected": "rejected under the target (or its inductive record)"})
    json.dump({"source_sha256": hashlib.sha256(open(src, "rb").read()).hexdigest(), "mutations": record},
              open(os.path.join(out, "mutations.json"), "w"), indent=1)
    print(json.dumps(record, indent=1))
    _ = idx


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
