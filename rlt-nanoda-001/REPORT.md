# RLT-NANODA-001 — Nanoda execution failure on `ProjRecIndexed`: report

Registration: [REGISTRATION.md](REGISTRATION.md), commit `80f21fd`, and amendment 1 at `1bbe058`, both pushed before any execution. Branch `rlt-nanoda-001` of thinkthoughts/oxilean, from `f26e714`. Machine-readable evidence: `evidence/`, with SHA-256 digests in `evidence/provenance.json`. Producer: the RLT-NANODA-001 developer session (Anthropic cloud workspace, Linux x86_64, 2 CPUs). Nothing here is independent acceptance; see the replay section.

## Result

The RLT-OXI-001 execution failure is a **Nanoda defect**. It does not come from the RLT harness, the export path or another dependency.

- Nanoda's `infer_proj` (`src/tc.rs:499`) types a projection only when `get_structure(.., true)` returns `Some`.
- `get_structure` additionally requires `num_indices == 0` (`src/env.rs:314`).
- For `Expr.proj` out of a one-constructor inductive family *with an index*, which Lean's kernel accepts, the `None` is unwrapped and the checker panics.

The defect was introduced by `8e02a15` (PR #22, 2026-07-26). It is present at the historical pin `7aa17cf`, which is still upstream `master`, and on the newest branch `early_pirrel2`. A narrowly scoped candidate correction with regression tests is in `patch/`.

## Registered steps and outcomes

| Step | Expectation (registered) | Observed |
|---|---|---|
| S2 native `nanoda_bin` @ `7aa17cf`, original bundle `53905a2f…`, no RLT code | panic at `tc.rs:499`, exit 101 | **as registered**: `called Option::unwrap() on a None value` at `src/tc.rs:499:59`, exit 101, 0.06 s; the debug backtrace runs `check_declar` → `infer` → `infer_lambda` → `infer` → `infer_proj` |
| S1 RLT harness, same bundle | rows 30–32 | **as registered**: `Tagged.val` and `Tagged.tag` → `error` (unwrap at `tc.rs:499`); `proj_mk` and the other 42 declarations verified; exit 1. Under spec 1.0.0 these are ERROR/execution_failure, not FAIL |
| S3 stacks 8, 32 (Nanoda default), 256, 512 (RLT-OXI-001 original), 1024 MiB | no change | **as registered**: identical native panic and harness rows at every size; no stack overflow; about 0.06 s and 38 MiB peak RSS. H2 holds: the failure is deterministic and independent of resources |
| S4 current upstream | `master` = pin | **as registered**: `master` = `7aa17cf` (ls-remote, 2026-12-14). `early_pirrel2` (`4a606f0`, the only branch ahead of master) panics identically |
| S5 bisect | `8e02a15^` passes, `8e02a15` panics | **as registered**: `f58f2f6` reports "Checked 44 declarations with no typechecker errors"; `8e02a15` panics at the same statement (line 440 there) |
| S6 minimal reproducer | Lean accepts; OxiLean verifies; Nanoda panics; control passes | **as registered**, after one recorded elaborator refusal (below): `IndexedProj.lean` accepted by `lean` and `leanchecker` 4.37.0-rc1; export `c31f3d7f…` (94 lines, deterministic); OxiLean 3 verified · 0 · 0; native Nanoda panic at `tc.rs:499:59` (32 and 512 MiB); harness `Idx.get` → error; non-indexed control passes in all |
| S7 shared-export boundary | stated | OxiLean and Nanoda read the identical bytes. Lean's `lean`/`leanchecker` results are source-level observations, not replay of those bytes |
| S8 candidate correction | see registration | **as registered**, detailed below |

**Recorded non-registered observations:**

- **First reproducer attempt.** `inductive Idx : Nat → Type | mk (n : Nat) : Idx n` was refused by Lean's elaborator ("`Idx n` … has no fields"). Lean promoted the index to a parameter, leaving the constructor without fields. The source is kept in `reproducer/attempts/`. The working source places a field before the index, as the fixture does.
- **Pretty-printer message.** With `print_success_message`, Nanoda reports "1 pretty printer errors: Unable to print axioms" on several successful runs, including the pre-regression parent. This is unrelated to type checking.
- **Replay self-check.** The first self-check of `replay.sh` found two defects in the script: a build command parsed wrongly, and a comparison of two missing results passed vacuously. Both were fixed (literal expected panic, MISSING sentinel) before the passing self-check.

## Implementation behaviour

Lean's kernel, `type_checker::infer_proj` (`src/kernel/type_checker.cpp:240–257` at `0b77e129`), types `Expr.proj I i e` when:

- the whnf of `e`'s type is `I args` with `I` an inductive with **exactly one constructor**;
- `args.size() == nparams + nindices`;

and then instantiates the constructor's parameters and walks `i` fields. Recursion and indices are allowed. Structure eta and unit-like equality are narrower (no indices, non-recursive).

Nanoda had the narrower predicate in one function, `get_structure(n, rec_ok)`: one constructor and no indices, with recursion allowed when `rec_ok`. It used that predicate in three places. Two are correct (`tc.rs:262` structure eta, `tc.rs:371` unit-like, both `rec_ok = false`). The third, typing projections (`tc.rs:499`, `rec_ok = true`), waives only recursion. That is why `Tree`/`Stream` (recursive) verify while `Tagged`/`Idx` (indexed) panic. Before `8e02a15`, `infer_proj` used `get_inductive`; it then admitted indexed families, and also types with several constructors.

PR #59 (merge `998e0a8`, `alpha_eq`) adds a quick alpha-equivalence check to definitional equality. It does not touch `infer_proj` and is unrelated to this failure; that was checked against the diff, not assumed. The text of issue #55, and the issue search, are **NOT_RUN**: the GitHub API and web fetch are refused for this repository in this session, and search engines do not index its issues. For the reviewer: `gh issue view 55 -R ammkrn/nanoda_lib` and `gh search issues --repo ammkrn/nanoda_lib "proj" "unwrap" "indices"`.

## Candidate correction (`patch/0001-…patch`, SHA-256 `33ab0aa5…`; patched tree `7fa75d0c…`)

**The change in `infer_proj` only:**

- Lean's condition: `get_inductive`, exactly one constructor, `args.len() == num_params + num_indices`.
- The two precondition `unwrap`s become explicit `Invalid projection` panics. Nanoda signals rejection by panicking with a message, so a malformed projection becomes a rejection instead of an internal error.
- 19 lines changed in `src/tc.rs`.

**Tests, in Nanoda's own style** (`src/tests/util.rs`, `test_resources/ProjIndexed/`):

- two positives: `IndexedProj`, and `IndexedProjParam` with a parameter, both fields and a theorem; Lean accepts both;
- three `should_panic` negatives, written by hand, rejected by Lean's kernel rule and by OxiLean:
  - N1: a projection out of `Nat` (two constructors);
  - N2: field index out of range;
  - N3: projected value not of an inductive type.

**Regression evidence:**

| Build | Upstream suite |
|---|---|
| pin | 54 passed |
| pin + new tests, no fix | 54 passed, **the 5 new tests fail**, at `tc.rs:499` (`496` for N3) |
| patched | 59 passed |

**Native results:**

| Export | Pin | Patched |
|---|---|---|
| fixture, `IndexedProj`, `IndexedProjParam` | unwrap panic | check cleanly |
| N1, N2, N3 | unwrap panic (an internal error, not a rejection) | each rejected with an explicit message |

**Corpus.** A harness built against the patched library ran over the RLT-OXI-001 corpus (48 files, 3,500 declaration rows). It changes **exactly the three `ProjRecIndexed` rows**, from `execution_error` to `agree_pass`. Every negative-control row keeps its outcome. The pinned harness reproduces the historical RLT-OXI-001 matrix (non-Lean rows) byte-identically. The R2 matrix (12,024 rows) is identical with either harness.

**Limitations:**

- The patch was reviewed only by this study.
- It does not address other `unwrap`s in Nanoda.
- No thinkthoughts fork of `nanoda_lib` exists, and this session cannot create one. The correction lives as a patch file and patched builds within this branch.

## Trust boundaries (scope)

The registered scope statement for the RLT-OXI-002 documentation is in [SCOPE-STATEMENT.md](SCOPE-STATEMENT.md) and is added to `rlt-oxi-002/REPORT.md` and `SUMMARY.md` on this branch.

Here, OxiLean and Nanoda disagree on identical bytes. Agreement or disagreement on shared bytes speaks only about the checkers. Lean's source check (`lean`, `leanchecker`) is a separate observation and does not establish that the export is faithful to the source.

## Deliverables

| | Path |
|---|---|
| Minimal standalone reproducer | `reproducer/IndexedProj.lean` (`83fac00f…`), `IndexedProj.ndjson` (`c31f3d7f…`), control `IndexedProj-control.ndjson`, companion `IndexedProjParam.*`, negatives `negatives/` |
| Maintainer-facing issue draft | [ISSUE-DRAFT.md](ISSUE-DRAFT.md); **not filed** |
| Candidate patch and regression tests | `patch/0001-fix-type-projections-out-of-indexed-one-constructor.patch` (`git am` onto `7aa17cf`) |
| Evidence | `evidence/results.json` (every run: exit, classification, panic, stack, wall, RSS, binary and export digests), `evidence/runs/` (configurations, full stdout and stderr with `RUST_BACKTRACE=full`), `evidence/tests/`, `evidence/oxilean/`, `evidence/corpus/` |
| Independent replay | `replay.sh` |

## Independent VPS replay

```sh
cd ~/oxilean && git fetch origin rlt-nanoda-001 && git checkout <this commit>
LEAN_PREFIX=<Lean v4.37.0-rc1 prefix> OXILEAN_VERIFY=<installed oxilean-verify> RV=<rlt-rv @ 8af8d0f> \
  [NANODA_HARNESS=<existing RLT-OXI-001 harness>] rlt-nanoda-001/replay.sh ~/rlt-nanoda-001-replay
```

The replay builds the five Nanoda revisions it needs (pin release and debug, parent, `8e02a15`, `early_pirrel2`, patched). It needs cargo and network access to github.com and crates.io. Each step is compared with its registered expectation, and `steps.tsv` is written. Self-check in this workspace (not independent): all 17 steps PASS in 3 min 36 s.

No upstream issue or PR is filed before independent acceptance and review. The installed SDK is unchanged, and no default branch was merged.
