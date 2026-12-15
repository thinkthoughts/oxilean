**Summary.** nanoda_lib `7aa17cf` (current `master`, 0.4.33) panics with `called Option::unwrap() on a None value` at `src/tc.rs:499:59` when it types `Expr.proj I i e`, where `I` is an inductive family with exactly one constructor and at least one index. Lean's kernel accepts these declarations. The cause is the `num_indices == 0` condition in `get_structure`, which `infer_proj` uses since `8e02a15`. Its parent, `f58f2f6`, checks the same export without error.

## Reproducer

Lean v4.37.0-rc1 (`0b77e12952ad39077d80d8bd6b66d601f225c321`, official release) accepts this file: `lean` and `leanchecker` both exit 0.

```lean
inductive Idx : Nat → Type where
  | mk (v : Nat) (n : Nat) : Idx n     -- `v` precedes `n`, so `n` stays an index

def Idx.get {n : Nat} (t : Idx n) : Nat := t.1   -- elaborates to `Expr.proj Idx 0 t`
```

Export: `leanexport IndexedProj -- Idx.get` (the bundled exporter, format 3.1.0), 94 lines, SHA-256 `c31f3d7f49aa641056cbac36518f432f518f7ea28e5c229e74d8f11ebd0e4085`. [Exact NDJSON input](https://github.com/thinkthoughts/oxilean/blob/6f07f255a8a10d4d426c468a752ab9b606e54e1e/rlt-nanoda-001/reproducer/IndexedProj.ndjson) and [Lean source](https://github.com/thinkthoughts/oxilean/blob/6f07f255a8a10d4d426c468a752ab9b606e54e1e/rlt-nanoda-001/reproducer/IndexedProj.lean).

```sh
cargo build --release --locked          # at 7aa17cf, rustc 1.97.0
cat > cfg.json <<'EOF'
{"export_file_path": "IndexedProj.ndjson", "permitted_axioms": [], "print_success_message": true}
EOF
RUST_BACKTRACE=1 ./target/release/nanoda_bin cfg.json; echo "exit $?"
```

```
thread 'thread_0' panicked at src/tc.rs:499:59:
called `Option::unwrap()` on a `None` value
   ...
  19: nanoda_lib::tc::TypeChecker::infer_proj           at src/tc.rs:499:59
  20: nanoda_lib::tc::TypeChecker::infer                at src/tc.rs:561:58
  21: nanoda_lib::tc::TypeChecker::infer_lambda         at src/tc.rs:670:25
  22: nanoda_lib::tc::TypeChecker::infer                at src/tc.rs:558:35
  23: nanoda_lib::util::ExportFile::check_declar::{closure#2}  at src/tc.rs:91:44
exit 101
```

(The frames above are from the debug build. A release build gives the same panic and location, with `infer_proj` inlined.)

- The result is the same with `stack_size_bytes` of 8, 32 (default), 256, 512 and 1024 MiB. This is not a stack issue; each run takes about 0.06 s.
- The same file without the index (`inductive NoIdx | mk (v n : Nat)`, `NoIdx.get t := t.1`) checks fine.
- A larger natural example is OxiLean's positive fixture `tests/fixtures/lean4export/ProjRecIndexed.ndjson` (`Tagged (α : Type) : Nat → Type`, `Tagged.val`/`Tagged.tag`). It panics at the same place.
- Branch `early_pirrel2` (`4a606f0`) behaves the same.

## Cause

```rust
// src/tc.rs:498-499 (infer_proj)
let InductiveData { info: inductive_info, all_ctor_names, num_params, .. } =
    self.env.get_structure(&struct_ty_name, true).unwrap();
// src/env.rs:314 (get_structure)
if (all_ctor_names.len() == 1) && (*num_indices == 0) && (rec_ok || !is_recursive) => Some(i),
```

`rec_ok = true` waives non-recursion, but not the index condition. Lean's `type_checker::infer_proj` (src/kernel/type_checker.cpp:255–257 at v4.37.0-rc1) requires only:

```cpp
if (length(I_val.get_cnstrs()) != 1 || args.size() != I_val.get_nparams() + I_val.get_nindices())
    throw invalid_proj_exception(env(), m_lctx, e);
```

Structure eta and unit-like equality (`tc.rs:262`, `tc.rs:371`, `get_structure(.., false)`) correctly keep the narrower condition.

## Candidate fix ([patch with tests](https://github.com/thinkthoughts/oxilean/blob/6f07f255a8a10d4d426c468a752ab9b606e54e1e/rlt-nanoda-001/patch/0001-fix-type-projections-out-of-indexed-one-constructor.patch))

In `infer_proj`:

- Use Lean's condition: `get_inductive`, exactly one constructor, and `args.len() == num_params + num_indices`.
- Turn the two precondition `unwrap`s into explicit `Invalid projection` panics, so an ill-formed projection is rejected rather than reported as an internal error.

The patch changes 19 lines in `src/tc.rs` and adds 5 tests in `src/tests/util.rs`, with exports in `test_resources/ProjIndexed/`:

- positives: `Idx.get`, and a parameterised `Tagged` with both projections and a theorem using them;
- `should_panic` negatives, each hand-written and rejected by Lean's kernel: a projection out of `Nat` (two constructors), a field index out of range, and a projected value not of an inductive type.

Results:

- `cargo test --release --locked`: 59 passed (54 existing + 5 new).
- With only the tests applied to `7aa17cf`, the 5 new tests fail at `tc.rs:499`/`496` and the 54 existing tests pass.

Our cross-checks:

- OxiLean 0.1.7 accepts the positives and rejects each negative.
- On our 48-file comparison corpus (3,500 declaration rows), the patched build changes only the three `ProjRecIndexed` rows, from execution_error to agree_pass. Every negative control keeps its outcome.



## Independent reproduction

A separate VPS replay reproduced all 17 registered stages, including native invocation outside RLT, the historical regression, 3/3 export identities, all 59 active patched tests (8 ignored doctests), and exactly three changed rows out of 3,500. The five new tests fail without the correction. The candidate is offered for review, not claimed universally correct. The native panic on valid input is an execution error, not a rejected proof. OxiLean and Nanoda share the serialized export path; Lean source checks are separate observations.

[Independent acceptance](https://github.com/thinkthoughts/oxilean/blob/52f275cbf2c05634c4ad37b04c281a1ceff53681/rlt-nanoda-001/INDEPENDENT-ACCEPTANCE.md) · [Full developer report](https://github.com/thinkthoughts/oxilean/blob/6f07f255a8a10d4d426c468a752ab9b606e54e1e/rlt-nanoda-001/REPORT.md) · [Full backtraces and native logs](https://github.com/thinkthoughts/oxilean/tree/6f07f255a8a10d4d426c468a752ab9b606e54e1e/rlt-nanoda-001/evidence/runs)

Upstream master checked again on December 14: still 7aa17cf. Related #35, #47, #55 and #88 appear to have different mechanisms; no exact duplicate found in our bounded issue search. AI-assisted investigation and patch by RLT FRO, independently replayed by the operator. Happy to offer the regression tests and candidate patch for maintainer review.
