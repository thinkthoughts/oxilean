/-
RLT-OXI-002 (obligation E): every constant of the environment a module list imports, one JSON
object per line, written independently of any exporter.

  lean --run ListConstants.lean MODULE...

Fields: `n` name components (strings, or numbers), `k` kind, `unsafe` (ConstantInfo.isUnsafe),
`partial` (definition with safety partial), `internal` (Name.isInternal, LeanExport's filter),
`unsafeRec` (Compiler.isUnsafeRecName?, the probe's second exclusion rule upstream).
Sorted by the printed name, so the output is independent of hash-map order.
-/
import Lean
open Lean

def kindOf : ConstantInfo → String
  | .thmInfo _ => "thm" | .defnInfo _ => "defn" | .axiomInfo _ => "axiom" | .opaqueInfo _ => "opaque"
  | .quotInfo _ => "quot" | .inductInfo _ => "induct" | .ctorInfo _ => "ctor" | .recInfo _ => "rec"

def comps (n : Name) : List Json :=
  (n.componentsRev.reverse).map fun
    | .str _ s => Json.str s
    | .num _ i => Json.num (JsonNumber.fromNat i)
    | .anonymous => Json.null

def isPartialDefn : ConstantInfo → Bool
  | .defnInfo v => v.safety == .partial
  | _ => false

def main (args : List String) : IO UInt32 := do
  initSearchPath (← findSysroot)
  let env ← importModules (args.toArray.map fun m => { module := m.toName }) {}
  let mut rows : Array (String × String) := #[]
  for (n, ci) in env.constants.toList do
    let j := Json.mkObj [("n", Json.arr (comps n).toArray), ("k", kindOf ci), ("unsafe", ci.isUnsafe),
      ("partial", isPartialDefn ci), ("internal", n.isInternal),
      ("unsafeRec", (Compiler.isUnsafeRecName? n).isSome)]
    rows := rows.push (n.toString, j.compress)
  for (_, s) in rows.qsort (fun a b => a.1 < b.1) do IO.println s
  return 0
