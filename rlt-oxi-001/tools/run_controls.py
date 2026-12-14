#!/usr/bin/env python3
"""Run the RLT-OXI-001 control registry at two levels and compare with the registered expectations.

Usage: run_controls.py --controls DIR --oxilean-root DIR --verify EXE --provenance JSON --out DIR

Level 1 (CLI):     oxilean-verify on each control file, exit status and named verdicts.
Level 2 (adapter): rlt_rv.backends.oxilean.verify on each control's request.
Also: the upstream fixtures with documented splits (existing negative controls, section B0),
and the forged-report family (fake_backend.py) for malformed or incomplete results.

Writes <out>/controls-results.json and exits 1 if any expectation is not met.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

from rlt_rv.backends import oxilean as ox

HERE = Path(__file__).resolve().parent
STD = ["propext", "Classical.choice", "Quot.sound"]

# Documented splits of the upstream fixtures (tests/fixtures/lean4export/README.md and VERIFY.md),
# reproduced as existing negative/positive controls. (verified, unsupported, rejected, exit)
EXISTING = {
    "KGuardCollision": (3, 0, 1, 1), "CongruenceFirst": (184, 0, 1, 1), "NestedReduction": (64, 0, 1, 1),
    "DeepTerm": (5, 0, 1, 1), "ProjOutOfProp": (5, 0, 2, 1), "ProjRecIndexed": (22, 0, 0, 0),
    "CtorListLie": (3, 0, 7, 1), "RecRuleTruth": (12, 0, 3, 1), "RecRuleJunk": (7, 0, 8, 1),
    "RecRuleControl": (3, 0, 2, 1), "RecNameMixedStyleTruth": (9, 0, 4, 1), "RecNameMixedStyle": (8, 0, 5, 1),
    "RecNameFlat": (7, 0, 8, 1), "simple_add": (23, 0, 0, 0), "point_swap_swap": (16, 0, 0, 0),
    "Parity.isEven": (181, 0, 0, 0), "QuotPartialApp": (66, 0, 0, 0), "ReductionChain": (36, 0, 0, 0),
    "SharedSubterms": (60, 0, 0, 0), "Syntax": (269, 0, 0, 0), "Tree_Forest": (1, 0, 0, 0),
    "Tree_Forest_full": (37, 0, 0, 0), "Nat.add_succ": (19, 0, 0, 0),
}

FAKE_MODES = {  # mode -> (control file, request target, expected assessment, failing requirement)
    "truncated": ("NC02-matching-challenge/solution.ndjson", "simple_add", "INVALID", "backend_report"),
    "not-json": ("NC02-matching-challenge/solution.ndjson", "simple_add", "INVALID", "backend_report"),
    "empty": ("NC02-matching-challenge/solution.ndjson", "simple_add", "INVALID", "backend_report"),
    "missing-field": ("NC02-matching-challenge/solution.ndjson", "simple_add", "INVALID", "backend_report"),
    "unexpected-field": ("NC02-matching-challenge/solution.ndjson", "simple_add", "INVALID", "backend_report"),
    "totals-inconsistent": ("NC02-matching-challenge/solution.ndjson", "simple_add", "INVALID", "backend_report"),
    "drop-declaration": ("NC02-matching-challenge/solution.ndjson", "simple_add", "INVALID", "backend_report"),
    "exit-zero-on-reject": ("NC04-invalid-proof-term/export.ndjson", "simple_add", "INVALID", "backend_report"),
    "wrong-input-digest": ("NC02-matching-challenge/solution.ndjson", "simple_add", "INVALID", "backend_report"),
    "wrong-version": ("NC02-matching-challenge/solution.ndjson", "simple_add", "INVALID", "backend_identity"),
    "crash": ("NC02-matching-challenge/solution.ndjson", "simple_add", "UNRESOLVED", "backend_execution"),
    "hang": ("NC02-matching-challenge/solution.ndjson", "simple_add", "UNRESOLVED", "backend_execution"),
    "forge-established": ("NC01-wrong-statement", "simple_add", "INVALID", "backend_report"),
    "forge-consistent": ("NC04-invalid-proof-term/export.ndjson", "simple_add", "VERIFIED_PASS", None),
}


def backend_block(exe: str, prov: dict, provenance_path: str | None) -> dict:
    b = {"executable": exe, "sha256": ox.sha256_file(exe), "version": prov["version"],
         "lean4export_commit": prov["lean4export_commit"],
         "source": {"repository": prov["source_repository"], "commit": prov["source_commit"],
                    "cargo_lock_sha256": prov["cargo_lock_sha256"], "rust_toolchain": prov["rust_toolchain"],
                    "cargo_lock_origin": prov["cargo_lock_origin"]}}
    if provenance_path:
        b["provenance"] = provenance_path
    return b


def cli(exe, path, extra=(), timeout=600):
    t0 = time.monotonic()
    cp = subprocess.run([exe, "--no-color", "--quiet", "--json", "-", "--json-full", *extra, path],
                        capture_output=True, timeout=timeout)
    wall = time.monotonic() - t0
    try:
        doc = json.loads(cp.stdout)
    except json.JSONDecodeError:
        doc = None
    return cp.returncode, doc, cp.stderr.decode(errors="replace").strip().splitlines()[-1:] or [""], round(wall, 3)


def check_cli(exp: dict, code: int, doc, compare_code=None, compare_doc=None) -> list[str]:
    bad = []
    if "plain_exit" in exp and code != exp["plain_exit"]:
        bad.append(f"exit {code}, expected {exp['plain_exit']}")
    if "plain_exit_in" in exp and code not in exp["plain_exit_in"]:
        bad.append(f"exit {code}, expected one of {exp['plain_exit_in']}")
    verdicts = {d["name"]: d["verdict"] for d in (doc or {}).get("decls", [])}
    for n, v in exp.get("decls", {}).items():
        if verdicts.get(n) != v:
            bad.append(f"{n}: {verdicts.get(n)}, expected {v}")
    for n, v in exp.get("decls_not", {}).items():
        if verdicts.get(n) == v:
            bad.append(f"{n}: {v}, expected anything else")
    if "compare_exit" in exp and compare_code != exp["compare_exit"]:
        bad.append(f"--compare exit {compare_code}, expected {exp['compare_exit']}")
    if "compare_verdict" in exp:
        est = (compare_doc or {}).get("compare", {}).get("established")
        if est != (exp["compare_verdict"] == "ESTABLISHED"):
            bad.append(f"--compare established={est}, expected {exp['compare_verdict']}")
    return bad


def failing(report) -> tuple[set, set]:
    f, u = set(), set()
    for k, r in report["requirements"].items():
        (f if r["status"] == "FAILED" else u if r["status"] == "UNRESOLVED" else set()).add(k)
    for t in report["targets"].values():
        for k, r in t.items():
            (f if r["status"] == "FAILED" else u if r["status"] == "UNRESOLVED" else set()).add(k)
    return f, u


def check_adapter(exp: dict, report: dict) -> list[str]:
    bad = []
    a = report["assessment"]
    f, u = failing(report)
    if "assessment" in exp and a != exp["assessment"]:
        bad.append(f"assessment {a}, expected {exp['assessment']}")
    if "assessment_in" in exp and a not in exp["assessment_in"]:
        bad.append(f"assessment {a}, expected one of {exp['assessment_in']}")
    for k in exp.get("failed", []):
        if k not in f:
            bad.append(f"{k} not FAILED")
    if exp.get("failed_any") and not (f & set(exp["failed_any"])):
        bad.append(f"none of {exp['failed_any']} FAILED")
    for k in exp.get("unresolved", []):
        if k not in u:
            bad.append(f"{k} not UNRESOLVED")
    if exp.get("refutation") is False and a == "VERIFIED_FAIL":
        bad.append("a proof rejection was reported as a refutation")
    if a == "VERIFIED_PASS" and exp.get("assessment") != "VERIFIED_PASS":
        bad.append("VERIFIED_PASS where the control forbids it")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--controls", required=True)
    ap.add_argument("--oxilean-root", required=True)
    ap.add_argument("--verify", required=True)
    ap.add_argument("--provenance", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cdir, out = Path(a.controls).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    exe = str(Path(a.verify).resolve())
    prov = json.loads(Path(a.provenance).read_text())
    backend = backend_block(exe, prov, str(Path(a.provenance).resolve()))
    reg = json.loads((cdir / "controls.json").read_text())
    results = {"format": "rlt-oxi-001/controls-results/1", "registry_sha256": ox.sha256_file(cdir / "controls.json"),
               "executable_sha256": backend["sha256"], "existing": [], "controls": [], "forged_reports": []}

    # ---- B0: upstream fixtures with documented splits ---------------------------------------
    fx = Path(a.oxilean_root) / "tests/fixtures/lean4export"
    for name, (v, u, r, e) in sorted(EXISTING.items()):
        code, doc, err, wall = cli(exe, str(fx / f"{name}.ndjson"))
        got = (doc["totals"]["verified"], doc["totals"]["unsupported"], doc["totals"]["rejected"], code) if doc else (None, None, None, code)
        results["existing"].append({"fixture": name, "sha256": ox.sha256_file(fx / f"{name}.ndjson"),
                                    "expected": [v, u, r, e], "observed": list(got), "wall_s": wall,
                                    "ok": list(got) == [v, u, r, e],
                                    "rejected": [x["name"] for x in (doc or {}).get("rejected", [])]})

    # ---- registered controls ------------------------------------------------------------------
    for c in reg["controls"]:
        files = {k: str(cdir / f["path"]) for k, f in c["files"].items()}
        for k, f in c["files"].items():
            if ox.sha256_file(files[k]) != f["sha256"]:
                raise SystemExit(f"{c['id']}: {k} does not match its registered digest")
        exp = c["expect"]["oxilean"]
        rq = c["request"]
        main_file = files[rq["export"]]
        extra = exp.get("plain_args", [])
        code, doc, err, wall = cli(exe, main_file, extra)
        ccode = cdoc = None
        if "challenge" in rq:
            ccode, cdoc, _, _ = cli(exe, main_file, ["--compare", files[rq["challenge"]], "--theorems",
                                                     ",".join(rq["targets"])])
        cli_bad = check_cli(exp, code, doc, ccode, cdoc)
        req = {"format": ox.REQUEST_FORMAT, "id": c["id"], "backend": backend,
               "export": {"path": main_file, "sha256": ox.sha256_file(main_file)},
               "targets": [{"name": t} for t in rq["targets"]], "permitted_axioms": rq["permitted_axioms"]}
        if "challenge" in rq:
            req["challenge"] = {"path": files[rq["challenge"]], "sha256": ox.sha256_file(files[rq["challenge"]])}
        if "kinds" in rq:
            req["kinds"] = rq["kinds"]
        if "limits" in rq:
            req["limits"] = rq["limits"]
        rep = ox.verify(req)
        ad_bad = check_adapter(c["expect"]["adapter"], rep)
        f, u = failing(rep)
        results["controls"].append({
            "id": c["id"], "title": c["title"], "obligation": c["obligation"],
            "cli": {"exit": code, "totals": (doc or {}).get("totals"), "stderr_tail": err[0][:300], "wall_s": wall,
                    "compare_exit": ccode, "compare_established": ((cdoc or {}).get("compare") or {}).get("established"),
                    "rejected": [x["name"] for x in (doc or {}).get("rejected", [])], "ok": not cli_bad, "problems": cli_bad},
            "adapter": {"assessment": rep["assessment"], "failed": sorted(f), "unresolved": sorted(u),
                        "report_sha256": rep["report_sha256"], "disagreements": rep["disagreements"],
                        "resources": rep["resources"], "ok": not ad_bad, "problems": ad_bad}})
        (out / "reports").mkdir(exist_ok=True)
        (out / "reports" / f"{c['id']}.json").write_text(json.dumps(rep, indent=1, sort_keys=True) + "\n")

    # ---- forged / damaged backend reports ----------------------------------------------------
    fake_src = HERE / "fake_backend.py"
    fake = out / "fake-oxilean-verify"
    shutil.copyfile(fake_src, fake)
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    os.environ["RLT_OXI_REAL_VERIFY"] = exe
    fb = {**backend, "executable": str(fake), "sha256": ox.sha256_file(fake)}
    fb.pop("provenance", None)
    for mode, (rel, target, want, req_name) in FAKE_MODES.items():
        os.environ["RLT_OXI_FAKE_MODE"] = mode
        if rel.endswith(".ndjson"):
            req = {"format": ox.REQUEST_FORMAT, "backend": fb, "export": {"path": str(cdir / rel), "sha256": ox.sha256_file(cdir / rel)},
                   "targets": [{"name": target}], "permitted_axioms": STD}
        else:
            sol, ch = cdir / rel / "solution.ndjson", cdir / rel / "challenge.ndjson"
            req = {"format": ox.REQUEST_FORMAT, "backend": fb, "export": {"path": str(sol), "sha256": ox.sha256_file(sol)},
                   "challenge": {"path": str(ch), "sha256": ox.sha256_file(ch)}, "targets": [{"name": target}], "permitted_axioms": STD}
        if mode == "hang":
            req["limits"] = {"wall_timeout_s": 3}
        if mode == "forge-consistent":  # register the honest statement, so only the forged verdict is in play
            from rlt_rv.backends import lean_export
            honest = lean_export.read(cdir / "NC02-matching-challenge/solution.ndjson")
            req["targets"][0]["statement_closure_sha256"] = honest.statement_closure_sha256(target)[0]
        rep = ox.verify(req)
        f, u = failing(rep)
        ok = rep["assessment"] == want and (req_name is None or req_name in f | u)
        results["forged_reports"].append({"mode": mode, "file": rel, "expected": want, "requirement": req_name,
                                          "assessment": rep["assessment"], "failed": sorted(f), "unresolved": sorted(u),
                                          "detail": next((r["detail"] for k, r in rep["requirements"].items() if r["status"] != "SATISFIED"), None),
                                          "ok": ok})
    os.environ.pop("RLT_OXI_FAKE_MODE", None)

    n_ok = sum(x["ok"] for x in results["existing"]) + sum(x["cli"]["ok"] and x["adapter"]["ok"] for x in results["controls"]) \
        + sum(x["ok"] for x in results["forged_reports"])
    n = len(results["existing"]) + len(results["controls"]) + len(results["forged_reports"])
    results["summary"] = {"existing": [sum(x["ok"] for x in results["existing"]), len(results["existing"])],
                          "controls": [sum(x["cli"]["ok"] and x["adapter"]["ok"] for x in results["controls"]), len(results["controls"])],
                          "forged_reports": [sum(x["ok"] for x in results["forged_reports"]), len(results["forged_reports"])],
                          "all_met": n_ok == n}
    (out / "controls-results.json").write_text(json.dumps(results, indent=1, sort_keys=True) + "\n")
    print(json.dumps(results["summary"]))
    for x in results["existing"]:
        if not x["ok"]:
            print("EXISTING", x["fixture"], x["expected"], x["observed"])
    for x in results["controls"]:
        if not (x["cli"]["ok"] and x["adapter"]["ok"]):
            print("CONTROL", x["id"], x["cli"]["problems"], x["adapter"]["assessment"], x["adapter"]["problems"])
    for x in results["forged_reports"]:
        if not x["ok"]:
            print("FORGED", x["mode"], x["expected"], x["assessment"], x["failed"], x["unresolved"], x["detail"])
    return 0 if n_ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
