/-!
RLT-NANODA-001 minimal reproducer: a projection out of a one-constructor inductive family
with an index. Ordinary Lean; nothing is added without kernel checking.

`Idx : Nat → Type` has exactly one constructor and one index and no parameters. `Idx.get`
reads the constructor's field with `t.1`, which Lean elaborates to `Expr.proj Idx 0 t`.
Lean's kernel types it (one constructor; arguments = parameters + indices).
`NoIdx` is the control: the same shape without an index.
-/
inductive Idx : Nat → Type where
  | mk (n : Nat) : Idx n

def Idx.get {n : Nat} (t : Idx n) : Nat := t.1

inductive NoIdx : Type where
  | mk (n : Nat) : NoIdx

def NoIdx.get (t : NoIdx) : Nat := t.1
