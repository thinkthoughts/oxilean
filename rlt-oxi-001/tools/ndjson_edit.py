"""Deterministic surgery on lean4export NDJSON files (RLT-OXI-001 negative-control generator).

Every edit appends fresh records (new indices above the file's maxima) or replaces whole
declaration records; existing name/level/expression records are never renumbered, so an
edited file differs from its source only where the control says it does. Output is
byte-deterministic: records keep the source's key order; appended records use sorted keys.
"""

from __future__ import annotations

import copy
import json


class Doc:
    def __init__(self, path: str):
        self.lines: list[dict] = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
        self.max = {"in": 0, "il": 0, "ie": -1}
        self.names: dict[int, tuple] = {0: ()}
        self.exprs: dict[int, tuple[str, object]] = {}
        for r in self.lines:
            for k in ("in", "il", "ie"):
                if k in r:
                    self.max[k] = max(self.max[k], r[k])
            if "in" in r:
                (k, v), = ((a, b) for a, b in r.items() if a != "in")
                self.names[r["in"]] = self.names[v["pre"]] + ((v["str"] if k == "str" else v["i"]),)
            if "ie" in r:
                (k, v), = ((a, b) for a, b in r.items() if a != "ie")
                self.exprs[r["ie"]] = (k, v)
        self.name_idx = {".".join(map(str, v)): k for k, v in self.names.items() if v}
        # Hash-consing tables: lean4export never writes two structurally identical records,
        # and some readers (nanoda_lib) refuse files that do; appended records reuse a match.
        self.level_of: dict[str, int] = {}
        self.expr_of: dict[str, int] = {}
        for r in self.lines:
            if "il" in r:
                self.level_of.setdefault(self._key(r, "il"), r["il"])
            if "ie" in r:
                self.expr_of.setdefault(self._key(r, "ie"), r["ie"])
        self.first_edit: int | None = None  # position of the first edited / inserted declaration

    @staticmethod
    def _key(r: dict, idx_key: str) -> str:
        return json.dumps({k: v for k, v in r.items() if k != idx_key}, sort_keys=True)

    # ---- allocation -------------------------------------------------------------
    def _append(self, rec: dict) -> None:
        self.lines.append(rec)  # name / level / expression records: always after every original one

    def name(self, dotted: str) -> int:
        if dotted in self.name_idx:
            return self.name_idx[dotted]
        parts = dotted.split(".")
        pre = 0
        for i in range(1, len(parts) + 1):
            key = ".".join(parts[:i])
            if key in self.name_idx:
                pre = self.name_idx[key]
                continue
            self.max["in"] += 1
            idx = self.max["in"]
            self._append({"in": idx, "str": {"pre": pre, "str": parts[i - 1]}})
            self.names[idx] = self.names[pre] + (parts[i - 1],)
            self.name_idx[key] = idx
            pre = idx
        return pre

    def level(self, rec: dict) -> int:
        key = json.dumps(rec, sort_keys=True)
        if key in self.level_of:
            return self.level_of[key]
        self.max["il"] += 1
        self._append({"il": self.max["il"], **rec})
        self.level_of[key] = self.max["il"]
        return self.max["il"]

    def level_param(self, name: str) -> int:
        return self.level({"param": self.name(name)})

    def expr(self, kind: str, payload, *, allow_duplicate: bool = False) -> int:
        key = json.dumps({kind: payload}, sort_keys=True)
        if key in self.expr_of and not allow_duplicate:
            return self.expr_of[key]
        self.max["ie"] += 1
        idx = self.max["ie"]
        self._append({"ie": idx, kind: payload})
        self.exprs[idx] = (kind, payload)
        self.expr_of.setdefault(key, idx)
        return idx

    def const(self, name: str, us: list[int]) -> int:
        return self.expr("const", {"name": self.name(name), "us": list(us)})

    def app(self, f: int, *args: int) -> int:
        for a in args:
            f = self.expr("app", {"arg": a, "fn": f})
        return f

    def nat_lit(self, n: int) -> int:
        """`@OfNat.ofNat Nat n (instOfNatNat n)` with fresh records (as Lean elaborates a numeral)."""
        lit = self.expr("natVal", str(n))
        nat = self.const("Nat", [])
        return self.app(self.const("OfNat.ofNat", [0]), nat, lit, self.app(self.const("instOfNatNat", []), lit))

    def rewrite(self, root: int, replace) -> int:
        """Copy the expression DAG under `root`, substituting nodes for which replace(idx, kind, payload)
        returns a new index; unchanged subterms are shared, changed paths get fresh records."""
        memo: dict[int, int] = {}

        def go(i: int) -> int:
            if i in memo:
                return memo[i]
            k, v = self.exprs[i]
            r = replace(i, k, v)
            if r is None:
                keys = {"app": ("fn", "arg"), "lam": ("type", "body"), "forallE": ("type", "body"),
                        "letE": ("type", "value", "body"), "proj": ("struct",), "mdata": ("expr",)}.get(k, ())
                new = {key: go(v[key]) for key in keys}
                if any(new[key] != v[key] for key in keys):
                    p = copy.deepcopy(v)
                    p.update(new)
                    r = self.expr(k, p)
                else:
                    r = i
            memo[i] = r
            return r

        return go(root)

    # ---- declarations -------------------------------------------------------------
    def decl(self, dotted: str) -> tuple[int, str, dict]:
        idx = self.name_idx[dotted]
        for i, r in enumerate(self.lines):
            for k in ("def", "thm", "opaque", "axiom"):
                if k in r and isinstance(r[k], dict) and r[k].get("name") == idx:
                    return i, k, r[k]
        raise KeyError(dotted)

    def _edited(self, i: int) -> None:
        self.first_edit = i if self.first_edit is None else min(self.first_edit, i)

    def replace_decl(self, dotted: str, kind: str, body: dict) -> None:
        i, _, _ = self.decl(dotted)
        self.lines[i] = {kind: body, "_rlt_edit": True}
        self._edited(i)

    def remove_decl(self, dotted: str) -> None:
        i, _, _ = self.decl(dotted)
        del self.lines[i]
        self._edited(i)

    def add_decl(self, kind: str, body: dict, before: str | None = None) -> None:
        rec = {kind: body, "_rlt_edit": True}
        if before is None:
            self.lines.append(rec)
            self._edited(len(self.lines) - 1)
        else:
            i, _, _ = self.decl(before)
            self.lines.insert(i, rec)
            self._edited(i)

    def raw_line(self, text: str, at_end: bool = True) -> None:
        """Append a raw (possibly malformed) line verbatim — malformed-input controls only."""
        self.lines.append({"_raw": text})

    @staticmethod
    def _is_aux(r: dict) -> bool:
        return any(k in r for k in ("in", "il", "ie", "meta"))

    def ordered(self) -> list[dict]:
        """Records in a dense, reference-before-use order: up to the first edit the file is
        unchanged; after it, every name/level/expression record (original ones in their order,
        appended ones last) precedes the declaration records, which keep their relative order."""
        if self.first_edit is None:
            return list(self.lines)
        head, tail = self.lines[: self.first_edit], self.lines[self.first_edit:]
        return head + [r for r in tail if self._is_aux(r)] + [r for r in tail if not self._is_aux(r)]

    def dumps(self) -> bytes:
        out = []
        for r in self.ordered():
            if "_raw" in r:
                out.append(r["_raw"].encode())
                continue
            r = {k: v for k, v in r.items() if k != "_rlt_edit"}
            out.append(json.dumps(r, ensure_ascii=False, separators=(",", ":")).encode() + b"\n")
        return b"".join(out)

    def write(self, path: str) -> None:
        open(path, "wb").write(self.dumps())
