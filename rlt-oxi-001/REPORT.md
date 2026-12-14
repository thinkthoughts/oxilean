# RLT-OXI-001 — Independent Verification Backend: report

Independent RLT software engineering: OxiLean (`oxilean-verify`) investigated and implemented
as an optional verification backend for RLT-RV and the RLT SDK. Branch `rlt-oxi-001` of
thinkthoughts/oxilean holds the research harness and evidence; branch `rlt-oxi-001` of
thinkthoughts/rlt-rv holds the adapter and the SDK integration. Default branches stay as they
were; no upstream PR, package publication or release tag.

## Identities

| What | Identity |
|---|---|
| OxiLean source (tree under test) | thinkthoughts/oxilean `906967a92fe89636fbf6c03b4baba748c0d30345` (= cool-japan/oxilean 0.1.7) |
| OxiLean harness branch | `rlt-oxi-001` = that tree + `Cargo.lock` + `rlt-oxi-001/` (0 upstream files modified; checked by `baseline.sh`) |
| Cargo.lock | **RLT-generated dependency resolution** (`cargo generate-lockfile`, cargo 1.97.0, 2026-12-14), SHA-256 `7a4e22b0d38ae539912aac04c33d82465f021f342ac673616ee5bc5e365c6a13`; upstream commits none. The verify TCB closure resolves to the three path crates only. |
| Toolchain | rustc 1.97.0 (2d8144b78 2026-07-07), cargo 1.97.0, Linux x86_64 |
| `oxilean-verify` release executable | SHA-256 `f6b543187edb1b40e02c5aaafc1b7cbf1d4f66ec239c33b861681e7103084ab0` (path-remapped build; identical with and without remapping here) |
| Exporter pin reported by the binary | lean4export `0b77e12952ad39077d80d8bd6b66d601f225c321` (Lean v4.37.0-rc1 `bin/leanexport`), NDJSON 3.1.0 |
| RLT-RV / SDK | thinkthoughts/rlt-rv `rlt-oxi-001` @ `2a5ced5e6e0eb64cc3120380aac70df24cb5926f`, from `rlt-sdk-001` @ `dc997548d93013376939a6ce8a2f42f8f5f94557` |
| RLT pins (all preserved) | RV-003 formalization kernel `58f1d40b…`; RV-004 audit engine `5b89f97a…`; RLT-SDK-001 installed executable `06763c72…` |
| Nanoda | ammkrn/nanoda_lib `7aa17cf6d5aca6a298db935f5a317076db2d1e25` (0.4.33) through `harness/nanoda-perdecl` |
| Lean | leanprover/lean4 v4.37.0-rc1 `0b77e129…`, built from source here (see section C) |

`evidence/provenance.json` records all of these, the environment, and the SHA-256 of every evidence file.

## A. Baseline reproduction

`baseline.sh` builds the release `oxilean-verify` with `--locked`, writes
`evidence/build-provenance.json`, runs upstream's trusted-computing-base gates and the tests of
the three crates.

| TCB gate | Result |
|---|---|
| `gate-zero-deps.sh oxilean-kernel oxilean-export oxilean-verify` | pass |
| `gate-allow-list.sh` | pass |
| `gate-forbid-unsafe.sh` (three crates) | pass |
| `gate-determinism.sh` (native half: two runs byte-identical) | pass |

| Crate | Passed | Failed | Skipped (needs an environment) | Unsupported here |
|---|---|---|---|---|
| oxilean-kernel | 3,853 | 0 | 0 | 7 doc examples marked `ignore` |
| oxilean-export | 147 | 0 | 1 (`writer_round_trip`: needs a full export) | 0 |
| oxilean-verify | 71 | 0 | 5 (`replay_gate` and its 4 planted mutations: need the full `Init` export and upstream's expected-replay file from `tools/lean-library-dump`) | 0 |

Total 4,071 passed, 0 failed. Resources: release build 56 s / 988 MiB peak; kernel tests 2.7 min /
1.37 GiB; export 0.3 min; verify 0.1 min (`evidence/resources/`).

## B. Negative controls

Three layers, all run by `tools/run_controls.py` (`evidence/controls-results.json`):

**B0 — upstream fixtures (23):** every documented split reproduces exactly, e.g. KGuardCollision
3·0·1, CongruenceFirst 184·0·1, RecRuleJunk 7·0·8, RecNameMixedStyle 8·0·5, ProjOutOfProp 5·0·2,
CtorListLie 3·0·7, plus the 10 accepting fixtures. **23/23.**

**B1 — registered RLT controls (22)**, generated deterministically by `tools/make_controls.py`
from pinned upstream fixtures (`evidence/controls.json`: source digest, edit, expected CLI
outcome and expected adapter assessment, written from Lean's kernel semantics before any run).
**22/22 met at both levels.**

| Control | Raw CLI | RLT-RV assessment |
|---|---|---|
| NC01 valid proof of the wrong statement (challenge 2+3=6) | exit 0; `--compare` exit 3 | NOT_ESTABLISHED (statement_correspondence) |
| NC02 honest proof, matching challenge (positive) | exit 0; `--compare` 0 | VERIFIED_PASS |
| NC03 same statement text, redefined dependency (`instAddNat := fun a b => a`) | exit 0; `--compare` 3 | NOT_ESTABLISHED |
| NC04 invalid proof term for a true statement | exit 1 | PROOF_REJECTED (rejection of the proof; 2+3=5 stays true) |
| NC05 admitted proof (`sorryAx`) | **exit 0** | NOT_ESTABLISHED (axiom_policy) |
| NC06 proof by an unregistered axiom | **exit 0** | NOT_ESTABLISHED (axiom_policy) |
| NC07 missing target | exit 0 | NOT_ESTABLISHED (target_present) |
| NC08 missing dependency (`instAddNat` removed) | exit 1 | PROOF_REJECTED (closure names an undeclared constant) |
| NC09 well-typed theorem resting on a rejected one | exit 1 | PROOF_REJECTED (dependency_closure) |
| NC10 fuel exhaustion (2^12) | **exit 0**, unsupported | UNRESOLVED |
| NC11 dependency on an unsupported declaration | **exit 0** | UNRESOLVED |
| NC12 per-declaration deadline (chain 4,000,000,000, 2 s) | **exit 0**, unsupported | UNRESOLVED |
| NC12b no deadline: memory | (default fuel) | UNRESOLVED — the adapter's 2 GiB address-space limit ends the run in 15 s |
| NC13 safe declaration using an unsafe one | exit 1 | PROOF_REJECTED (+ axiom_policy: unsafe in closure) |
| NC14 duplicate declaration name | exit 1 | INVALID (RLT refuses an ambiguous export) |
| NC15a–f malformed exports (truncated, dangling index, duplicate index, no meta, format 4.0.0, non-JSON) | exit 2 | INVALID |
| NC16 structurally duplicate records (non-canonical, well-formed) | exit 0 | UNRESOLVED (no registered statement) |

**B2 — malformed or incomplete JSON results (14)** from `tools/fake_backend.py`, which runs the
real binary and damages its output in one registered way: truncated, not JSON, empty, missing
field, unexpected field, inconsistent totals, dropped declaration, exit 0 on a rejection, wrong
input digest, wrong version, forged `established` → all INVALID; crash and hang → UNRESOLVED.
**14/14.** The fourteenth, *forge-consistent*, flips a rejection to verified with every count
adjusted: it passes every report-level check, which marks the adapter's trust boundary (the
engine's kernel verdict is evidence the adapter trusts); the comparative layer is the check on
it, since Nanoda rejects that same record.

Exit status zero is treated as necessary at most: NC05, NC06, NC10–NC12 and NC16 all exit 0.
Proof rejection is reported as PROOF_REJECTED with the note "proof rejection, not mathematical
refutation"; the rlt-rv engine maps it to BLOCKED unless a check opts into `reject_as: FAIL`.

## C. Comparative verification

`tools/comparative.py` replays the registered corpus (`corpus/corpus.json`, 48 exports: the 23
upstream fixtures, upstream's 2,000-declaration Init slice, and the 24 distinct control files)
through OxiLean and Nanoda, joins them per declaration record with closure verdicts computed by
RLT, and writes `evidence/comparative/` (`matrix.json`, `matrix.tsv`, `disagreements.json`,
`resources.json`). The whole corpus runs in about 10 s.

| Class | Records |
|---|---|
| agree_verified | 3,328 |
| agree_rejected | 23 |
| dependency_propagation | 14 |
| resource_limit | 47 |
| export_compatibility | 78 |
| execution_error | 2 |
| possible_kernel_disagreement | **0** |

### Disagreement register (all 154 entries, grouped; full list in `disagreements.json`)

| # | Where | Class | Finding |
|---|---|---|---|
| R1 | ProjRecIndexed `Tagged.val`, `Tagged.tag` | execution_error | Nanoda panics (`Option::unwrap()` on `None`, `tc.rs:499`, `get_structure(…).unwrap()`) on a projection out of an *indexed* one-constructor family. Lean's kernel accepts these (upstream fixture provenance); OxiLean verifies them. Root cause: a missing feature in Nanoda surfaced as a panic. `proj_mk` follows as dependency propagation. |
| R2 | RecRuleJunk, RecRuleTruth, RecNameFlat, RecNameMixedStyle, NC09 (13 records) | dependency_propagation | OxiLean refuses dependents of a rejected declaration itself; Nanoda checks each declaration against the full exported environment and verifies them locally. Closure verdicts agree on every one. With the junk recursor installed, Nanoda even rejects the honest `honest_val_is_t` and accepts `bad_val_is_f` locally — closure evaluation is what makes Nanoda's verdicts sound to use. |
| R3 | Nat.add_succ (19) | export_compatibility | Nanoda requires format ≥ 3.1.0; this upstream fixture is lean4export 3.0.0 (OxiLean reads both). |
| R4 | CtorListLie (10) | export_compatibility | Nanoda refuses the hand-edited bundle at load (whole file); OxiLean rejects the three bundles and their dependents record by record. Same conclusion, different granularity. |
| R5 | NC13 (25) | export_compatibility | Nanoda refuses any file with an unsafe definition; OxiLean rejects the safe declaration that uses it. |
| R6 | NC16 (24) | export_compatibility | Nanoda refuses structurally duplicate records ("not supported by this checker"); OxiLean accepts them. lean4export hash-conses, so real exports never contain them. (An earlier version of the control generator produced such records by accident; it now hash-conses every appended record.) |
| R7 | RecNameMixedStyleTruth, NC14, NC15a–f | export_compatibility | RLT's reader refuses the file (duplicate declaration name; malformed input). OxiLean exits 2 on NC15 and processes NC14. |
| R8 | NC10, NC11 (9) | resource_limit | OxiLean's fuel budget (2^12) ends `_proof_1_1`; Nanoda (no fuel) verifies. |
| R9 | NC12 (38) | resource_limit | Nanoda overflows its 512 MiB stack on chain 4,000,000,000 (abort after 52 declarations); OxiLean's 2 s deadline yields unsupported. |
| R10 | NC12 report text | observation | OxiLean reports a deadline expiry with the fuel reason text ("per-declaration clone-fuel budget"); this is documented (`engine.rs`: an over-time declaration "is degraded like a fuel-exhausted one"). The verdict is the safe `unsupported`; the report cannot tell deadline from fuel apart. |
| R11 | NC12 without a deadline | observation | With `--decl-fuel 2^62 --decl-timeout none`, `oxilean-verify` grew to 5.5 GB in 62 s and was killed by the OOM killer. The adapter's address-space limit contains it (NC12b). Default fuel (2^24) ends the same declaration at once. |

No verified-versus-rejected contradiction remains between the engines on any record of the corpus.

### Lean

Native Lean source checking (elaboration + kernel on a `.lean` file) and replay of exported
declarations are kept distinct: the matrix's `lean_native` column marks records declared by a
module whose source Lean accepted; it never stands in for an engine's replay verdict.

*Lean section: see "C2. RLT Lean replay artifacts" below.*

The 59,710 upstream mutation comparisons are a separate reproduction obligation and are not
claimed; the bounded negative-control subset here (B1, B2, and the four planted mutations of
the replay gate, environment-gated) is the starting point.

## D. RLT-RV backend

`src/rlt_rv/backends/` in rlt-rv (`docs/RLT-OXI-001.md` there): an independent lean4export
reader (dependency closure, axioms, `sorryAx`, Merkle statement and record digests), the
adapter (explicit executable/source identity, exact export identity, statement correspondence
by challenge — OxiLean `--compare` and RLT's digests must agree — or by a registered
statement-closure digest, RLT-computed dependency closure, axiom policy, fuel/deadline/
wall-time/address-space limits, typed per-declaration outcomes, deterministic report digest,
strict schema with completeness and consistency checks), and an `oxilean` rlt-rv engine whose
PASS requires `VERIFIED_PASS`. Regression tests: `tests/test_oxilean_backend.py` (24 tests; 22
run without OxiLean via a stub that replays genuine captured reports, 2 live). The RLT
mathematical kernel is untouched.

## E. SDK integration

`rlt_sdk.lean_backends` (optional, imported lazily), `rlt-sdk lean status | verify | digest |
compare | demo`, an always-OK optional line in `rlt-sdk doctor`, new `OXILEAN_*` pins beside
the unchanged `RLT_COMMIT`. `rlt-sdk lean demo` is the local demonstration (no AI model): five
situations for one theorem (raw exit status vs RLT-RV assessment) and an OxiLean/Nanoda
declaration-level comparison. SDK tests: `sdk/tests/test_lean_backends.py` (9; 6 run without
OxiLean). Without OxiLean the SDK installs and verifies as before: `test_sdk.py` 16 tests OK
(4 skipped) on both the baseline and the branch.

rlt-rv full suite: baseline `dc99754` 128 tests, branch 152 tests; the single failure is the
same on both — `test_replay` step 8/8 (RV-004 isolated execution), where this container's
sandbox probe reports isolation unavailable. The VPS, where isolation works, is the place to
confirm it.

## F. Acceptance and evidence

| Deliverable | Where |
|---|---|
| Baseline and negative-control results | `evidence/build-provenance.json`, `tests.json`, `gates.txt`, `logs/`, `controls.json`, `controls-results.json`, `reports/` |
| Comparative verification matrix | `evidence/comparative/matrix.json`, `matrix.tsv` |
| Complete disagreement register | `evidence/comparative/disagreements.json` (154 entries) and the table above |
| Adapter implementation and regression tests | rlt-rv `rlt-oxi-001`: `src/rlt_rv/backends/`, `tests/test_oxilean_backend.py`, `sdk/…/lean_*.py`, `sdk/tests/test_lean_backends.py` |
| Resource consumption records | `evidence/resources/`, `comparative/resources.json`, `resources` in every adapter report |
| Machine-readable provenance | `evidence/provenance.json` |
| One consolidated independent replay command | `rlt-oxi-001/replay.sh OUT_DIR` (optionally `LEAN_PREFIX=…`) |

### Replay

```sh
git clone https://github.com/thinkthoughts/oxilean && cd oxilean
git checkout rlt-oxi-001            # the commit recorded at the end of this report
rlt-oxi-001/replay.sh ~/rlt-oxi-001-replay
```

It rebuilds and re-tests OxiLean, checks every identity and the three RLT pins, regenerates the
controls (byte-identical registry required), runs all expectations, rebuilds the matrix
(identical `matrix.tsv` required), and runs the adapter and SDK tests with and without OxiLean
plus the demo. `replay-summary.json` lists every step.

## Limitations

* **Environment of this run.** A 2-CPU, 8 GB cloud container. Independent acceptance is the
  VPS replay; this report makes no claim of independence for its own run.
* **Replay gate.** The asserting `replay_gate` (and its four planted mutations) needs upstream's
  `tools/lean-library-dump` pipeline; it is registered as environment-gated.
* **Lean toolchain skew.** RLT registers its Lean files for v4.34.0-rc2; the Lean stage uses
  v4.37.0-rc1, the toolchain of OxiLean's pinned exporter.
* **Nanoda harness semantics.** Each declaration is checked against the environment of all
  exported declarations (as `nanoda_bin` does); RLT supplies the closure. Rust standard-library
  panics are classed as internal errors, nanoda's own assertions as rejections.
* **Statement correspondence** establishes structural identity of the statement and of every
  definition it rests on, against a challenge or a registered digest. Whether the statement says
  what a reader takes it to say stays a matter of reading the source.
* **Trust boundary.** The adapter trusts the engine's per-declaration kernel verdicts; a
  self-consistent forged report is caught only by an independent engine (B2, forge-consistent).
* **Corpus scale.** Bounded to the VPS; Mathlib-scale and RH/GRH benchmark reproduction, and the
  59,710 mutation comparisons, are later milestones.

## Qualification

*See the closing section.*
