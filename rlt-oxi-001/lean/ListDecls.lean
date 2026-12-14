/-
RLT-OXI-001: list the constants a compiled module itself declares (not its imports),
one per line as `KIND NAME`, skipping compiler-internal names.

  LEAN_PATH=<dir with MODULE.olean> lean --run ListDecls.lean MODULE
-/
import Lean
open Lean

def kindOf : ConstantInfo → String
  | .thmInfo _ => "thm" | .defnInfo _ => "def" | .axiomInfo _ => "axiom" | .opaqueInfo _ => "opaque"
  | .quotInfo _ => "quot" | .inductInfo _ => "inductive" | .ctorInfo _ => "ctor" | .recInfo _ => "recursor"

def main (args : List String) : IO UInt32 := do
  let some modStr := args.head? | IO.eprintln "usage: ListDecls MODULE"; return 2
  initSearchPath (← findSysroot)
  let mod := modStr.toName
  let env ← importModules #[{ module := mod }] {}
  let some idx := env.getModuleIdx? mod | IO.eprintln s!"module {mod} not loaded"; return 2
  let mut out : Array String := #[]
  let some md := env.header.moduleData[idx.toNat]? | IO.eprintln "no module data"; return 2
  for n in md.constNames do
    if !n.isInternal then
      if let some ci := env.find? n then
        out := out.push s!"{kindOf ci} {n}"
  for s in out.qsort (· < ·) do IO.println s
  return 0
