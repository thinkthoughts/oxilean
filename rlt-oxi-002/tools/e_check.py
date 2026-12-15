"""RLT-OXI-002 E: check a replay's Init results against the committed evidence.

  python3 e_check.py EVIDENCE_E_DIR WORK_DIR                 # selections (init_selection.py outputs)
  python3 e_check.py --mutations EVIDENCE_E_DIR MUT_DIR      # the six mutation runs

Selections: the counts that settle the 61,002 / 67,292 difference must equal the committed ones
(environment constants, upstream-rule counts by kind and exclusions, each export's constants and
declaration records, the checks, the size and reasons of the difference). Export digests are not
compared here (B records them). Mutations: each mutated file's SHA-256 equals the committed one;
M1 and M2 (first attempt) are refused as broken files (exit 2, no report); M3, M4, M1b, M2b exit 1
with the mutated declaration (or its inductive record) rejected first and totals as committed.
"""
import json
import os
import sys

SEL_KEYS = [("environment_constants",), ("U_upstream_rule",), ("L_roots",), ("checks",),
            ("X_export", "constants"), ("X_export", "by_kind"), ("X_export", "declaration_records"),
            ("X_export", "declaration_records_total"), ("U_minus_X", "count"), ("U_minus_X", "by_kind"),
            ("U_minus_X", "by_reason"), ("X_minus_U", "count")]


def pick(d, path):
    for k in path:
        d = d[k]
    return d


def selections(ev, work):
    bad, summary = [], {}
    for name in ("selection-leanexport.json", "selection-upstream.json"):
        want = json.load(open(os.path.join(ev, name)))
        got = json.load(open(os.path.join(work, name)))
        for p in SEL_KEYS:
            if pick(want, p) != pick(got, p):
                bad.append({"file": name, "field": ".".join(p), "want": pick(want, p), "got": pick(got, p)})
        summary[name] = [got["X_export"]["constants"], got["X_export"]["declaration_records_total"]]
    text = (f"environment {json.load(open(os.path.join(work, 'selection-upstream.json')))['environment_constants']}; "
            f"leanexport {summary['selection-leanexport.json']}, upstream rule {summary['selection-upstream.json']} "
            "(constants, declaration records)")
    print(json.dumps({"selection": text, "differences": bad, "ok": not bad}, indent=1))
    return 0 if not bad else 1


TARGET = {"M1-theorem-value": None, "M2-theorem-type": None, "M3-constructor-type": "Nat",
          "M4-recursor-rule": "Nat", "M1b-theorem-value": "Nat.mul_comm", "M2b-theorem-type": "Nat.mul_comm"}


def mutations(ev, mut):
    want = json.load(open(os.path.join(ev, "mutations-results.json")))
    reg = {m["id"]: m["sha256"] for m in json.load(open(os.path.join(mut, "mutations.json")))["mutations"]}
    exits = dict(l.split() for l in open(os.path.join(mut, "exits.txt")) if l.strip())
    rows, bad = {}, []
    for m, target in TARGET.items():
        row = {"sha256_equal": reg.get(m) == want[m]["sha256"], "exit": int(exits[m])}
        rp = os.path.join(mut, f"{m}.replay.json")
        if target is None:
            out = open(os.path.join(mut, f"{m}.out")).read()
            row["refused_as_broken_file"] = "broken export file" in out and not os.path.exists(rp)
            ok = row["exit"] == 2 and row["refused_as_broken_file"]
        else:
            r = json.load(open(rp))
            t = r["totals"]
            row["totals"] = [t["verified"], t["unsupported"], t["rejected"]]
            row["first_rejected"] = ".".join(map(str, r["rejected"][0]["name"])) if isinstance(r["rejected"][0]["name"], list) \
                else r["rejected"][0]["name"]
            ok = row["exit"] == 1 and row["first_rejected"] == target and row["totals"] == want[m]["totals"]
        ok = ok and row["sha256_equal"]
        row["ok"] = ok
        rows[m] = row
        if not ok:
            bad.append(m)
    s = f"{len(TARGET) - len(bad)}/{len(TARGET)} as committed: M1, M2 refused as broken files; M3, M4, M1b, M2b rejected under the target"
    print(json.dumps({"summary": s, "rows": rows, "ok": not bad}, indent=1))
    return 0 if not bad else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(mutations(a[1], a[2]) if a and a[0] == "--mutations" else selections(a[0], a[1]))
