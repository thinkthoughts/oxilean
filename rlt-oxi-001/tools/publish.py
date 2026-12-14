#!/usr/bin/env python3
"""Generate rlt-oxi-001/SUMMARY.md and rlt-oxi-001/REPRODUCTION.md from the recorded evidence.

Usage: publish.py --spec RLT_RV/spec/verification-outcomes.json [--reproduction-commit SHA]

* Verdict definitions are quoted verbatim from the outcome specification the harness consumes
  (loaded and verified through rlt_rv.outcomes.load_spec; its digest must be the one recorded
  in the evidence) and from the study's engine profiles (registry/outcomes.json).
* Every number and every disagreement row is read from evidence/ (comparative/disagreements.json,
  comparative/summary.json, controls-results.json, tests.json, provenance.json, lean/*.json).
  The disagreement list is printed in full, row by row, diagnostics unedited.
* REPRODUCTION.md is generated first; SUMMARY.md links to it at --reproduction-commit (a commit
  that already contains it), so the link is pinned.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rlt_rv.outcomes import for_evidence, load_spec

HERE = Path(__file__).resolve().parents[1]
EV = HERE / "evidence"
REPO_URL = "https://github.com/thinkthoughts/oxilean"
ENGINES = ("oxilean", "nanoda", "lean")


def j(p):
    return json.loads((EV / p).read_text())


def esc(s) -> str:
    return str(s if s is not None else "").replace("|", "\\|").replace("\n", " ⏎ ")


def load():
    summ = j("comparative/summary.json")
    dis = j("comparative/disagreements.json")
    sp = for_evidence(summ["outcome_spec"])  # the version the evidence was produced under
    return summ, dis, sp


def definitions(sp, reg, outcomes=("PASS", "FAIL", "UNSUPPORTED", "TIMEOUT", "ERROR", "NOT_RUN")) -> list[str]:
    o = sp.doc["outcomes"]
    L = [f"Source: `{sp.identity()['spec']}` {sp.version} (`spec/verification-outcomes.json` of thinkthoughts/rlt-rv, "
         f"SHA-256 `{sp.sha256}`), the file the verification harness loads; quoted verbatim.", "",
         "| Outcome | Definition | Subkinds |", "|---|---|---|"]
    for k in outcomes:
        L.append(f"| **{k}** | {o[k]} | {', '.join(sp.subkinds(k)) or '—'} |")
    L += ["", f"Evidence rule: {sp.doc['evidence_rule']}", "",
          f"Closure rule: PASS — {sp.doc['closure_rule']['PASS']}; FAIL — {sp.doc['closure_rule']['FAIL']}; otherwise "
          f"{sp.doc['closure_rule']['otherwise_rule']}: {', '.join(sp.doc['closure_rule']['otherwise'])}.", "",
          f"Disagreements: {sp.doc['disagreement_rule']}", "",
          "Engine profiles (registry/outcomes.json, registered at commit "
          "`f0a3e76f140ce839593b000da255081e91867496`; verbatim):", ""]
    for e in ENGINES:
        m = reg["mappings"][e]
        L.append(f"* **{e}** — native: {m['native']}")
        for k in outcomes:
            L.append(f"  * {k}: {m[k]}")
    return L


def class_table(sp, summ) -> list[str]:
    L = ["| Row class | Kind | Records | Definition |", "|---|---|---|---|"]
    for c in sp.doc["row_classes"]:
        L.append(f"| {c['name']} | {c['kind']} | {summ['row_classes'].get(c['name'], 0):,} | {c['definition']} |")
    return L


def kernel_counts(summ) -> list[str]:
    outs = ("PASS", "FAIL", "UNSUPPORTED", "TIMEOUT", "ERROR", "NOT_RUN")
    L = ["| Engine | Submitted | " + " | ".join(outs) + " | Classified |", "|---" * (len(outs) + 3) + "|"]
    for e in ENGINES:
        t = summ["cell_outcomes"].get(e, {})
        L.append(f"| {e} | {summ['records']:,} | " + " | ".join(f"{t.get(o, 0):,}" for o in outs) + f" | {sum(t.values()):,} |")
    return L


def disagreement_list(sp, dis) -> list[str]:
    rows = [r for r in dis["register"] if r.get("record") is not None]
    files = [r for r in dis["register"] if r.get("record") is None]
    kern = [r for r in rows if sp.is_disagreement(r["class"])]
    L = [f"**Kernel disagreements (kind `contradiction`): {len(kern)}.**", ""]
    for r in kern:
        L.append(f"* {r['entry']} `{r['record']}` — " + "; ".join(
            f"{e}: {c['outcome']} ({esc(c.get('native_verdict'))}: {esc(c.get('diagnostic'))})" for e, c in r["cells"].items()))
    L += ["", f"**Every other declaration-level difference: {len(rows) - len(kern)} rows**, in file order, as recorded "
          "(cell = outcome/subkind · native verdict · diagnostic; closure outcome in brackets). Rows of class "
          "`export_failure` are export incompatibilities (a checker refused the file or record as input), not kernel "
          "disagreements.", "",
          "| # | Entry | Record | Class (kind) | " + " | ".join(ENGINES) + " |", "|---|---|---|---|" + "---|" * len(ENGINES)]
    for i, r in enumerate([r for r in rows if not sp.is_disagreement(r["class"])], 1):
        cells = []
        for e in ENGINES:
            c, cl = r["cells"].get(e, {}), r["closure"].get(e, {})
            sub = f"/{c['subkind']}" if c.get("subkind") else ""
            cells.append(f"{c.get('outcome')}{sub} · {esc(c.get('native_verdict'))} · {esc(c.get('diagnostic'))} "
                         f"[{cl.get('outcome')}]")
        L.append(f"| {i} | {r['entry']} | `{esc(r['record'])}` | {r['class']} ({sp.kind_of(r['class'])}) | " + " | ".join(cells) + " |")
    L += ["", f"**File-level and engine-run entries: {len(files)}** (no declaration can be identified, or an engine run did "
          "not complete):", "", "| # | Entry | Class | Recorded detail |", "|---|---|---|---|"]
    for i, r in enumerate(files, 1):
        L.append(f"| {i} | {r['entry']} | {r['class']} | {esc(r['detail'])} |")
    return L


def pins(prov) -> list[str]:
    r = prov["repositories"]
    b = prov["oxilean_build"]
    return ["| Component | Pinned identity |", "|---|---|",
            f"| OxiLean (`oxilean-verify`) | {r['oxilean']['upstream']} tree `{r['oxilean']['source_commit']}` via "
            f"{r['oxilean']['repository']}; version {b['version']}; executable SHA-256 `{b['executable_sha256']}` |",
            f"| Nanoda | {r['nanoda_lib']['repository']} `{r['nanoda_lib']['commit']}` (nanoda_lib {r['nanoda_lib']['version']}), "
            "through the RLT per-declaration harness `harness/nanoda-perdecl` |",
            f"| Lean | {r['lean4']['repository']} {r['lean4']['tag']} `{r['lean4']['commit']}` |",
            f"| lean4export | bundled `bin/leanexport` of Lean {r['lean4']['tag']} (commit `{b['lean4export_commit']}`), "
            "NDJSON format 3.1.0 (OxiLean also reads 3.0.0; Nanoda requires ≥ 3.1.0) |",
            f"| Rust toolchain | {b['rust_toolchain']} ({b['cargo']}) |",
            f"| Cargo.lock | RLT-generated, SHA-256 `{b['cargo_lock_sha256']}` |",
            f"| RLT-RV / SDK | {r['rlt-rv']['repository']} `{r['rlt-rv']['branch']}` @ `{r['rlt-rv']['commit']}` |",
            f"| RLT pins | RV-003 `{r['rlt']['pins']['rv003_formalization_kernel']}`, RV-004 `{r['rlt']['pins']['rv004_audit_engine']}`, "
            f"SDK `{r['rlt']['pins']['sdk001_installed_executable']}` |"]


def summary_md(summ, dis, sp, reg, prov, repro_commit) -> str:
    link = f"{REPO_URL}/blob/{repro_commit}/rlt-oxi-001/REPRODUCTION.md"
    kern = sum(summ["row_classes"].get(c, 0) for c in sp.row_classes if sp.is_disagreement(c))
    files = sum(1 for r in dis["register"] if r.get("class") == "export_failure" and r.get("record") is None)
    L = ["# RLT-OXI-001 — Lean, Nanoda and OxiLean on one registered corpus: summary", "",
         "<!-- generated by rlt-oxi-001/tools/publish.py from rlt-oxi-001/evidence; do not edit by hand -->", "",
         f"Detailed reproduction report (commit-pinned): [{link}]({link})", "",
         "Independent RLT software engineering (RLT-OXI-001). Three proof checkers were run on the same "
         f"{summ['entries']} registered lean4export files ({summ['records']:,} declaration records); each record received one "
         "registered outcome per checker. Results were produced in an Anthropic cloud workspace and are published "
         "whether or not the checkers agree; the independent acceptance replay (VPS) is pending.", "",
         "## Pinned components", ""] + pins(prov) + [
         "", "## Declaration-level verdict rules", ""] + definitions(sp, reg) + [
         "", "## Counts", "",
         f"Unit: a declaration record (a definition, theorem, axiom or quotient, or one inductive bundle with its "
         f"constructors and recursors), identified by RLT's own lean4export reader. Submitted: {summ['entries']} files; "
         f"{summ['entries'] - files} were read into {summ['records']:,} records, each classified for every checker; {files} files "
         "could not be read into records by RLT's reader (malformed or ambiguous; listed below). "
         "Lean's column is its native source check of 10 RLT Lean files (elaboration and kernel), joined on the "
         "declarations those modules declare; it is NOT_RUN elsewhere.", ""] + kernel_counts(summ) + [
         "", "Row classes:", ""] + class_table(sp, summ) + [
         "", f"**Kernel disagreements: {kern}.** Export incompatibilities, coverage differences, execution errors and "
         "resource limitations are listed below, each under its own class.", "",
         "## Complete declaration-level disagreement list", ""] + disagreement_list(sp, dis) + [
         "", "## Evidence", "",
         "`rlt-oxi-001/evidence/comparative/` (matrix.json with every cell, matrix.tsv, disagreements.json, summary.json), "
         "`evidence/spec/` (the outcome specification as used), `evidence/provenance.json` (digests of every evidence file; "
         f"its SHA-256 `{__import__('hashlib').sha256((EV / 'provenance.json').read_bytes()).hexdigest()}`). "
         f"Reproduce: `rlt-oxi-001/replay.sh OUT_DIR` (see the report).", ""]
    return "\n".join(L)


def repro_md(summ, dis, sp, reg, prov) -> str:
    tests = j("tests.json")
    ctl = j("controls-results.json")
    bp = j("build-provenance.json")
    nat = j("lean/native.json")
    init = j("lean/init-replay-summary.json")
    rv = j("rlt-rv-tests.json")
    gates = (EV / "gates.txt").read_text().split()
    narrative = (HERE / "REPORT-NARRATIVE.md").read_text()
    L = ["# RLT-OXI-001 — Independent Verification Backend: reproduction report", "",
         "<!-- generated by rlt-oxi-001/tools/publish.py from rlt-oxi-001/evidence and REPORT-NARRATIVE.md; do not edit by hand -->", "",
         "Complete technical record. The one-page introduction is [SUMMARY.md](SUMMARY.md).", "",
         "## 1. Source provenance and pinned dependencies", ""] + pins(prov) + [
         "", f"OxiLean branch `rlt-oxi-001` = upstream tree + `Cargo.lock` + `rlt-oxi-001/`; upstream files modified: "
         f"{bp['upstream_files_modified']}. Cargo.lock: {bp['cargo_lock_note']}", "",
         f"Study registration: `registry/outcomes.json` (SHA-256 `{prov['study_registration']['sha256']}`, commit "
         f"`{prov['study_registration']['commit']}`). Outcome specification: `{sp.identity()['spec']}` {sp.version}, "
         f"SHA-256 `{sp.sha256}`.", "",
         "## 2. Environment and resource constraints", "",
         "| Item | Value |", "|---|---|"] + [f"| {k} | {esc(v)} |" for k, v in sorted(prov["environment"].items())] + [
         "", "| Step | Wall | Peak RSS |", "|---|---|---|"]
    for name in ("build", "tests-oxilean-kernel", "tests-oxilean-export", "tests-oxilean-verify", "lean-build"):
        r = j(f"resources/{name}.res.json")
        L.append(f"| {name} | {r['wall_s']:.0f} s | {r['max_rss_kib'] // 1024} MiB |")
    L += [f"| Init export / replay | {init['export_resources']['wall_s']:.0f} s / {init['replay_resources']['wall_s']:.0f} s | "
          f"{init['export_resources']['max_rss_kib'] // 1024} / {init['replay_resources']['max_rss_kib'] // 1024} MiB |",
          "", "Limits applied by the harness: " + json.dumps(reg["limits"]), "",
          "## 3. Exact reproduction commands", "", "```sh",
          f"git clone {REPO_URL} && cd oxilean && git checkout rlt-oxi-001",
          "rlt-oxi-001/replay.sh ~/rlt-oxi-001-replay                         # sections A-E",
          "LEAN_PREFIX=/path/to/lean-v4.37.0-rc1 rlt-oxi-001/replay.sh ~/r2    # + Lean stage (L)",
          "```", "", "Individual steps (each run by replay.sh):", "", "```sh",
          "rlt-oxi-001/baseline.sh OUT/a                                        # A: build, provenance, TCB gates, tests",
          "python3 rlt-oxi-001/tools/make_controls.py . OUT/controls             # B: regenerate registered controls",
          "python3 rlt-oxi-001/tools/run_controls.py --controls OUT/controls --oxilean-root . \\",
          "    --verify OUT/a/oxilean-verify --provenance OUT/a/build-provenance.json --out OUT/b",
          "bash rlt-oxi-001/lean/export_rlt_lean.sh LEAN_PREFIX RLT_CHECKOUT OUT/lean FILES…   # Lean native + exports",
          "python3 rlt-oxi-001/tools/comparative.py --registry rlt-oxi-001/registry/outcomes.json \\",
          "    --spec RLT_RV/spec/verification-outcomes.json --corpus rlt-oxi-001/corpus/corpus.json \\",
          "    --corpus rlt-oxi-001/corpus/corpus-rlt-lean.json --root oxilean=. --root controls=OUT/controls \\",
          "    --root rltlean=OUT/lean --oxilean OUT/a/oxilean-verify --nanoda NANODA --lean-native OUT/lean/native.json --out OUT/c",
          "python -m rlt_rv.outcome_report OUT/c/disagreements.json             # tables under the recorded spec",
          "bash rlt-oxi-001/lean/init_replay.sh LEAN_PREFIX OUT/a/oxilean-verify OUT/init",
          "python3 rlt-oxi-001/tools/publish.py --spec RLT_RV/spec/verification-outcomes.json   # these documents",
          "```", ""] + ([f"Replay self-check ({j('replay-selfcheck.json')['context']}): harness `{j('replay-selfcheck.json')['harness_commit']}`, "
          f"result **{j('replay-selfcheck.json')['result']}** — " + "; ".join(f"{x['step']} {x['status']}" for x in j('replay-selfcheck.json')['steps']) + ".", ""]
          if (EV / "replay-selfcheck.json").exists() else []) + [
          "## 4. Baseline and mutation-test procedures and results", "",
          "### TCB gates", "", "| Gate | Exit |", "|---|---|"]
    L += [f"| {gates[i]} | {gates[i + 1]} |" for i in range(0, len(gates), 2)]
    L += ["", "### Crate tests (`cargo test --locked -p CRATE --no-fail-fast`)", "",
          "| Crate | Passed | Failed | Ignored | Ignored tests (verbatim) |", "|---|---|---|---|---|"]
    for c, v in sorted(tests.items()):
        t = v["totals"]
        L.append(f"| {c} | {t['passed']:,} | {t['failed']} | {t['ignored']} | {esc('; '.join(v['ignored_tests']))} |")
    L += ["", "### Mutation tests: registered negative controls",
          "", "Generated deterministically by `tools/make_controls.py` (byte-identical registry required on replay); "
          "each states its expected CLI and adapter outcome, registered before execution.", "",
          f"Upstream fixtures with documented splits: {ctl['summary']['existing'][0]}/{ctl['summary']['existing'][1]} reproduced. "
          f"Registered controls: {ctl['summary']['controls'][0]}/{ctl['summary']['controls'][1]} met at both levels. "
          f"Damaged-report controls: {ctl['summary']['forged_reports'][0]}/{ctl['summary']['forged_reports'][1]}.", "",
          "| Fixture | Expected (V·U·R·exit) | Observed |", "|---|---|---|"]
    for x in ctl["existing"]:
        L.append(f"| {x['fixture']} | {'·'.join(map(str, x['expected']))} | {'·'.join(map(str, x['observed']))} |")
    L += ["", "| Control | Obligation | CLI exit | --compare exit | Adapter assessment | Failed | Unresolved | Met |", "|---|---|---|---|---|---|---|---|"]
    for x in ctl["controls"]:
        L.append(f"| {x['id']} | {esc(x['obligation'])} | {x['cli']['exit']} | {x['cli']['compare_exit'] if x['cli']['compare_exit'] is not None else '—'} | "
                 f"{x['adapter']['assessment']} | {', '.join(x['adapter']['failed']) or '—'} | {', '.join(x['adapter']['unresolved']) or '—'} | "
                 f"{'yes' if x['cli']['ok'] and x['adapter']['ok'] else 'NO'} |")
    L += ["", "| Damaged report | Expected | Observed | Detail |", "|---|---|---|---|"]
    for x in ctl["forged_reports"]:
        L.append(f"| {x['mode']} | {x['expected']} | {x['assessment']} | {esc(x['detail'])} |")
    L += ["", "## 5. Comparative verification: raw results", "", "### Verdict rules", ""] + definitions(sp, reg) + [
          "", "### Counts", ""] + kernel_counts(summ) + ["", ""] + class_table(sp, summ) + [
          "", "### Per file", "", "| Entry | Records | Classes | Engine runs |", "|---|---|---|---|"]
    mx = j("comparative/matrix.json")["matrix"]
    for e in mx:
        if "rlt_reader" in e:
            L.append(f"| {e['entry']} | — | RLT reader: {esc(e['rlt_reader'])} | — |")
        else:
            L.append(f"| {e['entry']} | {e['export']['records']} | {esc(json.dumps(e['classes']))} | "
                     + esc(", ".join(f"{x['engine']} {x['status']}" for x in e["engines"])) + " |")
    L += ["", "### Lean native source checks", "", "| Module | Exit | Wall | Declarations | Theorems exported |", "|---|---|---|---|---|"]
    for k, v in sorted(nat.items()):
        L.append(f"| {v['module']} | {v['exit_code']} | {v['wall_s']} s | {len(v['declarations'])} | {len(v['theorems'])} |")
    L += ["", "### Complete declaration-level disagreement list", ""] + disagreement_list(sp, dis)
    L += ["", "## 6. Upstream-reported versus reproduced here", "",
          "| Upstream claim (cool-japan/oxilean 0.1.7 documentation) | Status in this run |", "|---|---|",
          f"| Documented splits of the 23 lean4export fixtures | reproduced ({ctl['summary']['existing'][0]}/23) |",
          f"| oxilean-verify: 71 tests (+5 ignored replay gate) | reproduced: {tests['oxilean-verify']['totals']['passed']} passed, "
          f"{tests['oxilean-verify']['totals']['ignored']} ignored |",
          "| Zero external dependencies, allow-list, forbid(unsafe), native determinism | reproduced (all four gates exit 0) |",
          f"| Full safe Init export: 67,292 · 0 · 0 | partially reproduced: {init['observed'][0]:,} · {init['observed'][1]} · "
          f"{init['observed'][2]} on Lean's own `leanexport --export-mdata Init` (different constant selection) |",
          "| Replay gate and its 4 planted mutations (asserting) | not run: needs upstream's lean-library-dump pipeline |",
          "| RH / GRH (204,583 · 0 · 0, compare ESTABLISHED) | not attempted (later milestone) |",
          "| 59,710 mutation comparisons | not attempted; bounded negative-control subset only |",
          "| Mathlib slice 27,744 · 780 · 0 | not attempted (later milestone) |",
          "", "Findings first established here (not upstream-reported): see the disagreement list and section 7.",
          "", "## 7. Narrative record, limitations and unresolved observations", "", narrative,
          "", "## 8. Integrity digests", "",
          f"`evidence/provenance.json` lists the SHA-256 of all {len(prov['evidence_sha256'])} evidence files; "
          f"provenance.json itself: `{__import__('hashlib').sha256((EV / 'provenance.json').read_bytes()).hexdigest()}`. Key files:", "", "| File | SHA-256 |", "|---|---|"]
    for k in ("comparative/disagreements.json", "comparative/matrix.json", "comparative/matrix.tsv", "comparative/summary.json",
              "controls.json", "controls-results.json", "build-provenance.json", "tests.json", "spec/verification-outcomes-1.0.0.json",
              "lean/native.json", "lean/init-replay-summary.json"):
        L.append(f"| evidence/{k} | `{prov['evidence_sha256'][k]}` |")
    L += [f"| registry/outcomes.json | `{prov['study_registration']['sha256']}` |",
          f"| rlt-rv test record | {esc(json.dumps(rv['rlt_rv_branch']))} |", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--reproduction-commit")
    a = ap.parse_args()
    summ, dis, sp = load()
    if load_spec(a.spec).sha256 != sp.sha256:
        print("the given specification is not the one the evidence was produced under", file=sys.stderr)
        return 2
    reg = json.loads((HERE / "registry" / "outcomes.json").read_text())
    prov = j("provenance.json")
    (HERE / "REPRODUCTION.md").write_text(repro_md(summ, dis, sp, reg, prov))
    if a.reproduction_commit:
        (HERE / "SUMMARY.md").write_text(summary_md(summ, dis, sp, reg, prov, a.reproduction_commit))
    print("written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
