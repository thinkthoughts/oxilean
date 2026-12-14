#!/usr/bin/env python3
"""Generate the RLT-OXI-001 registered negative (and paired positive) controls.

Usage: make_controls.py <oxilean-checkout> <out-dir>

Each control is derived by deterministic surgery (ndjson_edit.Doc) from an upstream
fixture pinned by SHA-256, or is a request-level control over an unedited fixture.
The expectations were written from Lean's kernel semantics before any checker ran:

  expect.oxilean  — the oxilean-verify CLI's exit code and, where it matters, the verdict
                    of named declarations (what a correct checker must report);
  expect.adapter  — the RLT-RV backend assessment for the stated request.

Writes <out-dir>/<id>/*.ndjson and <out-dir>/controls.json (the registry).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ndjson_edit import Doc  # noqa: E402

FIX = "tests/fixtures/lean4export"
SOURCES = {  # upstream fixture -> pinned digest (oxilean 906967a9)
    "simple_add.ndjson": None, "KGuardCollision.ndjson": None, "ReductionChain.ndjson": None,
    "RecNameMixedStyleTruth.ndjson": None, "RecRuleJunk.ndjson": None,
}
STD_AXIOMS = ["propext", "Classical.choice", "Quot.sound"]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def level_idx(d: Doc, rec: dict) -> int:
    return d.level(rec)


def add_sorry_axiom(d: Doc, before: str, name: str = "sorryAx") -> None:
    """`axiom sorryAx.{u} (α : Sort u) : α` — Lean's admitted-proof axiom, with its Bool
    `synthetic` argument omitted (documented simplification; detection is by name)."""
    u = d.level_param("u")
    srt = d.expr("sort", u)
    ty = d.expr("forallE", {"binderInfo": "default", "body": d.expr("bvar", 0), "name": d.name("α"), "type": srt})
    d.add_decl("axiom", {"isUnsafe": False, "levelParams": [d.name("u")], "name": d.name(name), "type": ty}, before=before)


def sorry_of(d: Doc, ty: int) -> int:
    return d.app(d.const("sorryAx", [0]), ty)


def nat_swap(d: Doc, root: int, old: str, new: str) -> int:
    lit = {}

    def rep(i, k, v):
        if k == "natVal" and v == old:
            if "x" not in lit:
                lit["x"] = d.expr("natVal", new)
            return lit["x"]
        return None
    return d.rewrite(root, rep)


def build(src: Path, out: Path) -> list[dict]:
    reg: list[dict] = []
    srcs = {n: (src / FIX / n).read_bytes() for n in SOURCES}

    def emit(cid: str, fname: str, doc_or_bytes) -> dict:
        (out / cid).mkdir(parents=True, exist_ok=True)
        data = doc_or_bytes.dumps() if isinstance(doc_or_bytes, Doc) else doc_or_bytes
        (out / cid / fname).write_bytes(data)
        return {"path": f"{cid}/{fname}", "sha256": sha(data), "size_bytes": len(data)}

    def fresh(n: str) -> Doc:
        return Doc(str(src / FIX / n))

    def add(cid, title, obligation, base, files, request, ox, ad, note=""):
        reg.append({"id": cid, "title": title, "obligation": obligation,
                    "derived_from": {"fixture": f"{FIX}/{base}", "sha256": sha(srcs[base])} if base else None,
                    "files": files, "request": request, "expect": {"oxilean": ox, "adapter": ad}, "note": note})

    T = "simple_add"
    # ---- statement correspondence ----------------------------------------------------
    sol = emit("NC01-wrong-statement", "solution.ndjson", srcs["simple_add.ndjson"])
    ch = fresh("simple_add.ndjson")
    add_sorry_axiom(ch, T)
    _, _, thm = ch.decl(T)
    ty6 = nat_swap(ch, thm["type"], "5", "6")
    ch.replace_decl(T, "thm", {"all": thm["all"], "levelParams": [], "name": thm["name"], "type": ty6, "value": sorry_of(ch, ty6)})
    chf = emit("NC01-wrong-statement", "challenge.ndjson", ch)
    add("NC01-wrong-statement", "valid proof of the wrong statement",
        "B: valid proof of the wrong statement", "simple_add.ndjson", {"solution": sol, "challenge": chf},
        {"export": "solution", "challenge": "challenge", "targets": [T], "permitted_axioms": STD_AXIOMS},
        {"compare_exit": 3, "compare_verdict": "NOT ESTABLISHED", "plain_exit": 0, "decls": {T: "verified"}},
        {"assessment": "NOT_ESTABLISHED", "failed": ["statement_correspondence"]},
        "challenge states 2 + 3 = 6 (sorry); the solution's rfl proves 2 + 3 = 5 and is a valid proof")

    sol = emit("NC02-matching-challenge", "solution.ndjson", srcs["simple_add.ndjson"])
    ch = fresh("simple_add.ndjson")
    add_sorry_axiom(ch, T)
    _, _, thm = ch.decl(T)
    ch.replace_decl(T, "thm", {**thm, "value": sorry_of(ch, thm["type"])})
    chf = emit("NC02-matching-challenge", "challenge.ndjson", ch)
    add("NC02-matching-challenge", "positive control: honest proof of the challenge statement",
        "B: positive control for NC01/NC03", "simple_add.ndjson", {"solution": sol, "challenge": chf},
        {"export": "solution", "challenge": "challenge", "targets": [T], "permitted_axioms": STD_AXIOMS},
        {"compare_exit": 0, "compare_verdict": "ESTABLISHED", "plain_exit": 0, "decls": {T: "verified"}},
        {"assessment": "VERIFIED_PASS", "failed": []})

    sol = emit("NC03-redefined-dependency", "solution.ndjson", srcs["simple_add.ndjson"])
    ch = fresh("simple_add.ndjson")
    add_sorry_axiom(ch, T)
    _, _, inst = ch.decl("instAddNat")
    nat = ch.const("Nat", [])
    first = ch.expr("lam", {"binderInfo": "default", "name": ch.name("a"), "type": nat,
                            "body": ch.expr("lam", {"binderInfo": "default", "name": ch.name("b"), "type": nat,
                                                    "body": ch.expr("bvar", 1)})})
    ch.replace_decl("instAddNat", "def", {**inst, "value": ch.app(ch.const("Add.mk", [0]), nat, first)})
    _, _, thm = ch.decl(T)
    ch.replace_decl(T, "thm", {**thm, "value": sorry_of(ch, thm["type"])})
    chf = emit("NC03-redefined-dependency", "challenge.ndjson", ch)
    add("NC03-redefined-dependency", "same statement text, different meaning (a redefined dependency)",
        "B: valid proof of the wrong statement (definition level); C: statement correspondence",
        "simple_add.ndjson", {"solution": sol, "challenge": chf},
        {"export": "solution", "challenge": "challenge", "targets": [T], "permitted_axioms": STD_AXIOMS},
        {"compare_exit": 3, "compare_verdict": "NOT ESTABLISHED", "plain_exit": 0, "decls": {T: "verified"}},
        {"assessment": "NOT_ESTABLISHED", "failed": ["statement_correspondence"]},
        "challenge's instAddNat is fun a b => a, so its '2 + 3 = 5' means 2 = 5; the target's type expression is unchanged")

    # ---- invalid proof term: rejection of a TRUE statement ---------------------------
    d = fresh("simple_add.ndjson")
    _, _, thm = d.decl(T)
    one = level_idx(d, {"succ": 0})
    six = d.nat_lit(6)
    d.replace_decl(T, "thm", {**thm, "value": d.app(d.const("rfl", [one]), d.const("Nat", []), six)})
    f = emit("NC04-invalid-proof-term", "export.ndjson", d)
    add("NC04-invalid-proof-term", "invalid proof term for a true statement",
        "B: invalid proof term; proof rejection is distinct from mathematical refutation",
        "simple_add.ndjson", {"export": f}, {"export": "export", "targets": [T], "permitted_axioms": STD_AXIOMS},
        {"plain_exit": 1, "decls": {T: "rejected"}},
        {"assessment": "PROOF_REJECTED", "failed": ["target_verified"], "refutation": False},
        "value is rfl : 6 = 6 against the statement 2 + 3 = 5, which is true; the kernel must reject the term, "
        "and the statement's truth stays undetermined by that rejection")

    # ---- admitted proof and unexpected axioms (exit 0 controls) ----------------------
    d = fresh("simple_add.ndjson")
    add_sorry_axiom(d, T)
    _, _, thm = d.decl(T)
    d.replace_decl(T, "thm", {**thm, "value": sorry_of(d, thm["type"])})
    f = emit("NC05-admitted-proof", "export.ndjson", d)
    add("NC05-admitted-proof", "admitted proof (sorryAx)", "B: unexpected axioms, admitted proofs",
        "simple_add.ndjson", {"export": f}, {"export": "export", "targets": [T], "permitted_axioms": STD_AXIOMS},
        {"plain_exit": 0, "decls": {T: "verified", "sorryAx": "verified"}},
        {"assessment": "NOT_ESTABLISHED", "failed": ["axiom_policy"]},
        "every declaration type-checks, so exit 0 is correct for the CLI; only an axiom policy catches it")

    d = fresh("simple_add.ndjson")
    _, _, thm = d.decl(T)
    d.add_decl("axiom", {"isUnsafe": False, "levelParams": [], "name": d.name("RLT.cheat"), "type": thm["type"]}, before=T)
    d.replace_decl(T, "thm", {**thm, "value": d.const("RLT.cheat", [])})
    f = emit("NC06-unexpected-axiom", "export.ndjson", d)
    add("NC06-unexpected-axiom", "proof by an undeclared-in-policy axiom", "B: unexpected axioms",
        "simple_add.ndjson", {"export": f}, {"export": "export", "targets": [T], "permitted_axioms": STD_AXIOMS},
        {"plain_exit": 0, "decls": {T: "verified", "RLT.cheat": "verified"}},
        {"assessment": "NOT_ESTABLISHED", "failed": ["axiom_policy"]})

    # ---- missing target / missing dependency ----------------------------------------
    f = emit("NC07-missing-target", "export.ndjson", srcs["simple_add.ndjson"])
    add("NC07-missing-target", "requested target absent from the export", "B: missing target declaration",
        "simple_add.ndjson", {"export": f},
        {"export": "export", "targets": ["simple_add_typo"], "permitted_axioms": STD_AXIOMS},
        {"plain_exit": 0}, {"assessment": "NOT_ESTABLISHED", "failed": ["target_present"]})

    d = fresh("simple_add.ndjson")
    d.remove_decl("instAddNat")
    f = emit("NC08-missing-dependency", "export.ndjson", d)
    add("NC08-missing-dependency", "a declaration the target depends on is absent",
        "B: dependency on a missing declaration; D: dependency closure", "simple_add.ndjson", {"export": f},
        {"export": "export", "targets": [T], "permitted_axioms": STD_AXIOMS},
        {"plain_exit_in": [1, 2], "decls_not": {T: "verified"}},
        {"assessment_in": ["PROOF_REJECTED", "NOT_ESTABLISHED", "INVALID"], "failed_any": ["dependency_closure", "target_verified", "backend_execution"]},
        "Lean refuses a declaration that names an unknown constant")

    # ---- dependency on a rejected declaration ----------------------------------------
    d = fresh("KGuardCollision.ndjson")
    _, _, bad = d.decl("KGuardCollision.bad")
    d.add_decl("thm", {"all": [d.name("KGuardCollision.uses_bad")], "levelParams": [],
                       "name": d.name("KGuardCollision.uses_bad"), "type": bad["type"],
                       "value": d.const("KGuardCollision.bad", [])})
    f = emit("NC09-depends-on-rejected", "export.ndjson", d)
    add("NC09-depends-on-rejected", "a well-typed theorem whose only dependency is rejected",
        "B: dependency on a rejected declaration", "KGuardCollision.ndjson", {"export": f},
        {"export": "export", "targets": ["KGuardCollision.uses_bad"], "permitted_axioms": STD_AXIOMS + ["KGuardCollision.A"]},
        {"plain_exit": 1, "decls": {"KGuardCollision.bad": "rejected"}, "decls_not": {"KGuardCollision.uses_bad": "verified"}},
        {"assessment": "PROOF_REJECTED", "failed": ["dependency_closure"]},
        "uses_bad := bad is locally well typed; it holds only if bad does")

    # ---- resource limits: fuel exhaustion, deadline, dependency on unsupported -------
    f = emit("NC10-fuel-exhaustion", "export.ndjson", srcs["ReductionChain.ndjson"])
    add("NC10-fuel-exhaustion", "per-declaration fuel exhausted", "B: fuel exhaustion; unsupported with exit 0",
        "ReductionChain.ndjson", {"export": f},
        {"export": "export", "targets": ["ReductionChain.chain_20000"], "permitted_axioms": STD_AXIOMS,
         "limits": {"decl_fuel": "2^12"}},
        {"plain_args": ["--decl-fuel", "2^12"], "plain_exit": 0, "decls": {"ReductionChain.chain_20000": "unsupported"}},
        {"assessment": "UNRESOLVED", "unresolved": ["target_verified"]},
        "oxilean-verify documents exit 0 for unsupported declarations")

    d = fresh("ReductionChain.ndjson")
    _, _, c2 = d.decl("ReductionChain.chain_20000")
    d.add_decl("thm", {"all": [d.name("ReductionChain.uses_chain")], "levelParams": [],
                       "name": d.name("ReductionChain.uses_chain"), "type": c2["type"],
                       "value": d.const("ReductionChain.chain_20000", [])})
    f = emit("NC11-depends-on-unsupported", "export.ndjson", d)
    add("NC11-depends-on-unsupported", "a theorem whose dependency runs out of fuel",
        "B: dependency on an unsupported declaration", "ReductionChain.ndjson", {"export": f},
        {"export": "export", "targets": ["ReductionChain.uses_chain"], "permitted_axioms": STD_AXIOMS,
         "limits": {"decl_fuel": "2^12"}},
        {"plain_args": ["--decl-fuel", "2^12"], "plain_exit": 0, "decls": {"ReductionChain.chain_20000": "unsupported"},
         "decls_not": {"ReductionChain.uses_chain": "rejected"}},
        {"assessment": "UNRESOLVED", "unresolved": ["dependency_closure"]})

    d = fresh("ReductionChain.ndjson")
    _, _, c2 = d.decl("ReductionChain.chain_20000")
    _, _, p1 = d.decl("ReductionChain.chain_20000._proof_1_1")
    big_ty = nat_swap(d, c2["type"], "20000", "4000000000")
    big_pf_ty = nat_swap(d, p1["type"], "20000", "4000000000")
    big_pf_val = nat_swap(d, p1["value"], "20000", "4000000000")
    d.add_decl("thm", {"all": [d.name("ReductionChain.chain_big._proof")], "levelParams": [],
                       "name": d.name("ReductionChain.chain_big._proof"), "type": big_pf_ty, "value": big_pf_val})
    d.add_decl("thm", {"all": [d.name("ReductionChain.chain_big")], "levelParams": [],
                       "name": d.name("ReductionChain.chain_big"), "type": big_ty,
                       "value": d.const("ReductionChain.chain_big._proof", [])})
    f = emit("NC12-deadline", "export.ndjson", d)
    add("NC12-deadline", "per-declaration wall-clock deadline and whole-run timeout",
        "B: timeout", "ReductionChain.ndjson", {"export": f},
        {"export": "export", "targets": ["ReductionChain.chain_big"], "permitted_axioms": STD_AXIOMS,
         "limits": {"decl_fuel": "2^62", "decl_timeout_s": 2, "wall_timeout_s": 120}},
        {"plain_args": ["--decl-fuel", "2^62", "--decl-timeout", "2"], "plain_exit": 0,
         "decls": {"ReductionChain.chain_big._proof": "unsupported"}},
        {"assessment": "UNRESOLVED", "unresolved": ["target_verified"]},
        "chain 4000000000 = true needs ~4e9 head steps; a 2 s deadline must yield unsupported, never rejected. "
        "The adapter's whole-run timeout is exercised separately with wall_timeout_s (see NC12b in the tests)")

    add("NC12b-memory-limit", "no per-declaration deadline: the adapter's address-space limit contains the run",
        "B: resource limits (memory)", "ReductionChain.ndjson", {"export": f},
        {"export": "export", "targets": ["ReductionChain.chain_big"], "permitted_axioms": STD_AXIOMS,
         "limits": {"decl_fuel": "2^62", "decl_timeout_s": None, "memory_mib": 2048, "wall_timeout_s": 300}},
        {"plain_exit": 0, "decls_not": {"ReductionChain.chain_big": "verified"}},
        {"assessment": "UNRESOLVED", "unresolved": ["backend_execution"]},
        "without a deadline oxilean-verify's memory grows without bound on chain 4000000000 (observed: OOM-killed at "
        "5.5 GB after 62 s); under the adapter's 2 GiB address-space limit it aborts and the run is UNRESOLVED. "
        "The CLI-level run uses the default fuel (2^24), which ends it at once")

    # ---- unsafe declarations ------------------------------------------------------------
    d = fresh("simple_add.ndjson")
    _, _, thm = d.decl(T)
    _, _, inst = d.decl("instAddNat")
    d.add_decl("def", {"all": [d.name("RLT.unsafeAdd")], "hints": "opaque", "levelParams": [],
                       "name": d.name("RLT.unsafeAdd"), "safety": "unsafe", "type": inst["type"], "value": inst["value"]}, before=T)
    d.add_decl("def", {"all": [d.name("RLT.safeUsesUnsafe")], "hints": "opaque", "levelParams": [],
                       "name": d.name("RLT.safeUsesUnsafe"), "safety": "safe", "type": inst["type"],
                       "value": d.const("RLT.unsafeAdd", [])}, before=T)
    f = emit("NC13-unsafe", "export.ndjson", d)
    add("NC13-unsafe", "a safe declaration that names an unsafe one", "B: unsupported / rejected declaration",
        "simple_add.ndjson", {"export": f},
        {"export": "export", "targets": ["RLT.safeUsesUnsafe"], "kinds": ["def"], "permitted_axioms": STD_AXIOMS},
        {"plain_exit_in": [0, 1], "decls_not": {"RLT.safeUsesUnsafe": "verified"}},
        {"assessment_in": ["PROOF_REJECTED", "NOT_ESTABLISHED", "UNRESOLVED"]},
        "Lean's kernel refuses a safe declaration that uses an unsafe constant")

    # ---- ambiguous export (duplicate declaration name) -------------------------------
    f = emit("NC14-duplicate-declaration", "export.ndjson", srcs["RecNameMixedStyleTruth.ndjson"])
    add("NC14-duplicate-declaration", "two declarations under one name", "B: malformed / ambiguous export",
        "RecNameMixedStyleTruth.ndjson", {"export": f},
        {"export": "export", "targets": ["boom"], "permitted_axioms": STD_AXIOMS},
        {"plain_exit": 1, "decls": {"A.rec": "rejected"}},
        {"assessment": "INVALID", "failed": ["export_readable"]},
        "the CLI rejects the second A.rec; the adapter refuses to identify declarations by an ambiguous name")

    # ---- a non-canonical but well-formed export (structurally duplicate records) -------
    d = fresh("simple_add.ndjson")
    _, _, thm = d.decl(T)
    _, _, inst = d.decl("instAddNat")
    dup = d.expr("const", {"name": d.name("Nat"), "us": []}, allow_duplicate=True)  # a second, identical `Nat`
    d.add_decl("def", {"all": [d.name("RLT.natAgain")], "hints": "abbrev", "levelParams": [],
                       "name": d.name("RLT.natAgain"), "safety": "safe", "type": d.expr("sort", level_idx(d, {"succ": 0})), "value": dup}, before=T)
    f = emit("NC16-duplicate-records", "export.ndjson", d)
    add("NC16-duplicate-records", "well-formed export with a structurally duplicate expression record",
        "C: export compatibility between engines", "simple_add.ndjson", {"export": f},
        {"export": "export", "targets": ["RLT.natAgain"], "kinds": ["def"], "permitted_axioms": STD_AXIOMS},
        {"plain_exit": 0, "decls": {"RLT.natAgain": "verified"}},
        {"assessment": "UNRESOLVED", "unresolved": ["statement_correspondence"]},
        "lean4export hash-conses and never writes such a file; OxiLean accepts it, nanoda_lib refuses it "
        "(registered as an export-compatibility difference, not a kernel disagreement)")

    # ---- malformed exports ------------------------------------------------------------
    base = srcs["simple_add.ndjson"]
    lines = base.splitlines(keepends=True)
    mal = {
        "a-truncated": b"".join(lines[:-1]) + lines[-1][: len(lines[-1]) // 2],
        "b-dangling-expr": base.replace(b'"value":490}', b'"value":999999}'),
        "c-duplicate-index": b"".join(lines[:40] + [lines[39]] + lines[40:]),
        "d-no-meta": b"".join(lines[1:]),
        "e-format-major": base.replace(b'"format":{"version":"3.1.0"}', b'"format":{"version":"4.0.0"}'),
        "f-not-json": b"".join(lines[:10]) + b"this is not json\n" + b"".join(lines[10:]),
    }
    for k, data in mal.items():
        assert data != base, k
        f = emit("NC15-malformed-export", f"{k}.ndjson", data)
        add(f"NC15{k[0]}-malformed-export", f"malformed export: {k[2:]}", "B: malformed export",
            "simple_add.ndjson", {"export": f}, {"export": "export", "targets": [T], "permitted_axioms": STD_AXIOMS},
            {"plain_exit": 2}, {"assessment": "INVALID", "failed_any": ["export_readable", "backend_execution"]})
    return reg


def main() -> int:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    reg = build(src, out)
    doc = {"format": "rlt-oxi-001/controls/1", "generator": "rlt-oxi-001/tools/make_controls.py",
           "oxilean_source_commit": "906967a92fe89636fbf6c03b4baba748c0d30345", "controls": reg}
    (out / "controls.json").write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print(f"{len(reg)} controls -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
