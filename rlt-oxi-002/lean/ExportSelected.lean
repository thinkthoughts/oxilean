/-
RLT-OXI-002 (obligation E): Lean's own LeanExport (`LeanExport.dumpEnv`, the code behind
`bin/leanexport`) applied to an explicit constant list instead of its default root filter.

  exportselected (upstream|leanexport) [--export-mdata] MODULE... > OUT.ndjson

`upstream`: the selection documented for tools/lean-library-dump (RECORDS.md section 3): modules
in environment order, within a module its `.olean` order (`ModuleData.constNames`), each name
once, leaving out every constant with `ConstantInfo.isUnsafe` and every partial definition.
`leanexport`: `bin/leanexport`'s own default (`env.constants` filtered by `!Name.isInternal`),
for a control that this program reproduces `bin/leanexport` byte for byte.
The records are LeanExport's; only the list of roots differs. Built natively against
libLeanExport.a of the same toolchain: `lean -c ExportSelected.c ExportSelected.lean && leanc ExportSelected.c -o exportselected -lLeanExport`.
-/
import LeanExport.Basic
open Lean

def isPartialDefn : ConstantInfo → Bool
  | .defnInfo v => v.safety == .partial
  | _ => false

def upstreamList (env : Environment) : List Name := Id.run do
  let mut seen : NameSet := {}
  let mut out : Array Name := #[]
  for md in env.header.moduleData do
    for n in md.constNames do
      if seen.contains n then continue
      seen := seen.insert n
      if let some ci := env.find? n then
        if !ci.isUnsafe && !isPartialDefn ci then out := out.push n
  return out.toList

def main (args : List String) : IO UInt32 := do
  initSearchPath (← findSysroot)
  let some mode := args.head? | IO.eprintln "usage: exportselected (upstream|leanexport) [--export-mdata] MODULE..."; return 2
  let (opts, mods) := args.tail.partition (·.startsWith "--")
  let env ← importModules (mods.toArray.map fun m => { module := m.toName }) {}
  let consts? ← match mode with
    | "upstream" => pure (some (upstreamList env))
    | "leanexport" => pure none
    | _ => do IO.eprintln s!"unknown mode {mode}"; return 2
  LeanExport.dumpEnv env consts? opts
  return 0
