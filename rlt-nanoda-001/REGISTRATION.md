# RLT-NANODA-001 — Registration (before any execution)

Registered 2026-12-14 on thinkthoughts/oxilean branch `rlt-nanoda-001`, from `f26e7145427df3be8948b15a86747c0ef63c79df` (RLT-OXI-002 brief). This is an independent RLT FRO investigation of the Nanoda execution failure recorded in RLT-OXI-001. Nothing in this file has been executed at registration time.

## Subject

These are rows 30–32 of the RLT-OXI-001 disagreement list (entry `U-ProjRecIndexed`):

| Declaration | OxiLean | Nanoda (RLT harness) | Nanoda closure |
|---|---|---|---|
| `ProjRecIndexed.Tagged.val` | PASS | ERROR/execution_failure: internal panic `called Option::unwrap() on a None value` at `src/tc.rs:499` | ERROR |
| `ProjRecIndexed.Tagged.tag` | PASS | same | ERROR |
| `ProjRecIndexed.proj_mk` | PASS | PASS (local) | ERROR (dependency) |

## Exact identities

| Item | Identity |
|---|---|
| Fixture (export bundle) | oxilean `tests/fixtures/lean4export/ProjRecIndexed.ndjson`, SHA-256 `53905a2f589da6eccda8081eb04bd88794b2374e39fcb9c2d98a5f448c93b28b` (= corpus entry `U-ProjRecIndexed`); header lean4export 3.1.0, format 3.1.0, Lean 4.32.0-rc1 `b4812ae5…` |
| Fixture source | `tests/fixtures/lean4export/ProjRecIndexed.lean`, SHA-256 `8228c89fe96624319825482a5fcb19b213ef99e2d92a862acf513d09be2371f7` |
| Nanoda (historical pin) | ammkrn/nanoda_lib `7aa17cf6d5aca6a298db935f5a317076db2d1e25` (0.4.33, tree `cf94c44954e71bc4085c49337491d23f49513b08`) |
| Nanoda current master | `7aa17cf6…` when fetched 2026-12-14 (the same commit; master has no later commits). Newest other branch: `early_pirrel2` `4a606f0`, 1 commit ahead of master. |
| RLT harness | `rlt-oxi-001/harness/nanoda-perdecl`: `src/main.rs` `9f24b29f…`, `Cargo.lock` `cba56cdc…` |
| OxiLean | `906967a92fe89636fbf6c03b4baba748c0d30345` (0.1.7); `oxilean-verify` `f6b54318…` (rlt-oxi-001/baseline.sh) |
| Lean | v4.37.0-rc1 `0b77e12952ad39077d80d8bd6b66d601f225c321`, official release (asset `2e1bbb83…`), bundled `leanexport` (3.1.0), `leanchecker` |
| Rust | 1.97.0 |
| Outcome specification | `rlt-rv/verification-outcomes` 1.0.0, SHA-256 `dc77329d…` (unchanged). An execution panic is ERROR/execution_failure, never FAIL |

## Disclosure: source reading before registration (no execution)

Before registering, I read the source, history and documents listed here. Nothing was compiled or run.

- **Nanoda `src/tc.rs:493–499`** (`infer_proj`): `self.env.get_structure(&struct_ty_name, true).unwrap()`.
- **Nanoda `src/env.rs:311–318`** (`get_structure`): returns `None` unless the type has exactly one constructor **and `num_indices == 0`** (`rec_ok` waives non-recursion only).
- **Nanoda history.** Commit `8e02a15` (PR #22, 2026-07-26, "fix: more struct and inductive checks") changed `infer_proj` from `get_inductive(..).unwrap()` to `get_structure(.., true).unwrap()`. Other callers (`tc.rs:262` structure eta, `tc.rs:371` unit-like equality) use `get_structure(.., false)`.
- **PR #59** (merge `998e0a8`, branch `alpha_eq`) adds a quick alpha-equivalence check to definitional equality and does not modify `infer_proj`.
- **Issue #55:** text unavailable to this session. The GitHub API and web fetch are refused for this repository, and search does not index it.
- **Lean v4.37.0-rc1 `src/kernel/type_checker.cpp:240–257`** (`infer_proj`): requires an inductive with exactly one constructor and `args.size() == nparams + nindices`. Indices are permitted.
- **The fixture's own documentation** (`tests/fixtures/lean4export/README.md`, `ProjRecIndexed.lean`): it is a positive fixture of ordinary Lean. `Tagged (α : Type) : Nat → Type` has one constructor, one parameter and one index, and `Tagged.val` and `Tagged.tag` are `Expr.proj Tagged 0/1 t`.

## Hypotheses and expected outcomes (registered predictions)

- **H1 (origin):** the failure originates in Nanoda's `infer_proj` typing a projection out of a one-constructor *indexed* inductive. `get_structure` is stricter than Lean's condition, and the `None` is unwrapped. It does not originate in the RLT harness, the export path or a dependency.
- **H2 (not resources):** the panic is deterministic and independent of the checker-thread stack size.

| Step | Registered expectation |
|---|---|
| S1 harness, historical pin, original fixture | rows 30–32 reproduced: `Tagged.val`, `Tagged.tag` → `error` with the unwrap message at `src/tc.rs:499`; `proj_mk` verified; other declarations verified; exit 1 |
| S2 native `nanoda_bin` (upstream binary, no RLT code), same bundle | panics at `src/tc.rs:499` with the same message at the first projection declaration; process exit 101 (Rust panic); no "Checked … with no errors" message |
| S3 stack sizes 8, 32 (default), 256, 1024 MiB (config `stack_size_bytes`), native and harness | identical panic and location at every size; no stack overflow |
| S4 current master | same commit as the pin: identical results (recorded, not inferred) |
| S5 bisect | the parent of `8e02a15` (`8e02a15^`) does not panic on `Tagged.val` / `Tagged.tag`; `8e02a15` does |
| S6 minimal reproducer | a standalone source (an indexed one-constructor family and one projection) is accepted by `lean` and `leanchecker` (Lean 4.37.0-rc1); its export with the bundled `leanexport` is verified by OxiLean (0 rejected); Nanoda native and harness panic at `src/tc.rs:499` on the projection declaration; a non-indexed control in the same file verifies in all three |
| S7 shared-export boundary | OxiLean and Nanoda read the same export bytes (SHA-256 recorded); the Lean source check is a separate observation, not same-export replay |
| S8 candidate correction (fork-local patch) | `infer_proj` uses Lean's condition (one constructor; arguments = params + indices) and turns every remaining failure into an explicit "Invalid projection" rejection. Expected: the fixture → all declarations verified; the minimal reproducer → verified. Negative controls (hand-edited exports) stay rejected and never PASS: a projection out of a two-constructor type, a field index out of range, a projection whose structure type is not an inductive application. The existing upstream test suite passes, including the ProjFromProp soundness test. The RLT R2 corpus is unchanged |

Falsification. H1 is falsified if S2 does not panic in native Nanoda, if the panic location differs, or if S6 does not reproduce. H2 is falsified if any stack size changes the outcome or yields a stack overflow. Negative and inconclusive results are preserved as found.

## Registered requirements (external methodological review)

1. **Standalone reproduction first.** Native `nanoda_bin` runs on the exact original bundle outside all RLT code and is compared with the harness. Nanoda is not blamed before that boundary is established.
2. **Resource sensitivity.** The original stack (32 MiB default) and registered larger stacks, including 256 MiB, are tested. Full backtraces (`RUST_BACKTRACE=full`), exit statuses and resource measurements are kept. Stack exhaustion, deterministic resource limits, execution panics and explicit rejection are kept distinct.
3. **Current upstream.** The master commit is pinned. Issues and PRs are searched as far as this session can reach (the limitation is recorded). Issue #55 and PR #59 are examined for relevance.
4. **Maintainer-ready reproducer.** Minimal Lean source, the exact export bundle with SHA-256, pins (Nanoda, Lean, exporter format, Rust), the triggering declaration, the direct native invocation, the full backtrace and exit status, stack sensitivity, and a regression test suitable for upstream.
5. **Scope statement** for the RLT-OXI-002 documentation (text in `SCOPE-STATEMENT.md`, registered with this file).

## Boundaries

There is no upstream issue or PR before independent acceptance and review. The installed SDK is not changed, no default branch is merged, and the RLT-OXI-001 and RLT-OXI-002 evidence is preserved. A "fork" correction is a patch file and a patched build inside this branch, because no thinkthoughts fork of nanoda_lib exists and this session cannot create one.

## Amendment 1 (registered before any execution, 2026-12-14)

The original RLT-OXI-001 configuration is the one `rlt_rv.backends.engines.run_nanoda` wrote, which ran the harness under `run_backend` with a 4096 MiB memory limit and a 900 s wall clock:

```
{"unsafe_permit_all_axioms": true, "unpermitted_axiom_hard_error": false, "nat_extension": true,
 "string_extension": true, "num_threads": 1, "stack_size_bytes": 536870912, "print_success_message": false}
```

So the original checker-thread stack is **512 MiB**. 32 MiB is Nanoda's own default (`util.rs` `default_stack_size_bytes`), not the original configuration as written above. Corrected S3: stack sizes **8, 32 (Nanoda default), 256, 512 (RLT-OXI-001 original), 1024 MiB**. The expectation is unchanged: the same panic at the same location at every size. The native run S2 uses this exact configuration, with `print_success_message: true` added so that success, if it occurs, is visible.
