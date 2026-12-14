<!-- Hand-written narrative of RLT-OXI-001, included verbatim as section 7 of REPRODUCTION.md. Numbers here are cross-checked against the generated sections; the generated sections and evidence/ are authoritative. -->

Independent RLT software engineering: OxiLean (`oxilean-verify`) investigated and implemented
as an optional verification backend for RLT-RV and the RLT SDK. Branch `rlt-oxi-001` of
thinkthoughts/oxilean holds the research harness and evidence; branch `rlt-oxi-001` of
thinkthoughts/rlt-rv holds the adapter and the SDK integration. Default branches stay as they
were; no upstream PR, package publication or release tag.

### Identities

| What | Identity |
|---|---|
| OxiLean source (tree under test) | thinkthoughts/oxilean `906967a92fe89636fbf6c03b4baba748c0d30345` (= cool-japan/oxilean 0.1.7) |
| OxiLean harness branch | `rlt-oxi-001` = that tree + `Cargo.lock` + `rlt-oxi-001/` (0 upstream files modified; checked by `baseline.sh`) |
| Cargo.lock | **RLT-generated dependency resolution** (`cargo generate-lockfile`, cargo 1.97.0, 2026-12-14), SHA-256 `7a4e22b0d38ae539912aac04c33d82465f021f342ac673616ee5bc5e365c6a13`; upstream commits none. The verify TCB closure resolves to the three path crates only. |
| Toolchain | rustc 1.97.0 (2d8144b78 2026-07-07), cargo 1.97.0, Linux x86_64 |
| `oxilean-verify` release executable | SHA-256 `f6b543187edb1b40e02c5aaafc1b7cbf1d4f66ec239c33b861681e7103084ab0` (path-remapped build; identical with and without remapping here) |
| Exporter pin reported by the binary | lean4export `0b77e12952ad39077d80d8bd6b66d601f225c321` (Lean v4.37.0-rc1 `bin/leanexport`), NDJSON 3.1.0 |
| RLT-RV / SDK | thinkthoughts/rlt-rv `rlt-oxi-001` @ `d21905cbce43cba95ba9380fc659d448f199d8f5`, from `rlt-sdk-001` @ `dc997548d93013376939a6ce8a2f42f8f5f94557` |
| Outcome specification | `rlt-rv/verification-outcomes` 1.0.0 (rlt-rv `spec/verification-outcomes.json`), SHA-256 `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c`; study registration `registry/outcomes.json` @ `f0a3e76f` |
| RLT pins (all preserved) | RV-003 formalization kernel `58f1d40b…`; RV-004 audit engine `5b89f97a…`; RLT-SDK-001 installed executable `06763c72…` |
| Nanoda | ammkrn/nanoda_lib `7aa17cf6d5aca6a298db935f5a317076db2d1e25` (0.4.33) through `harness/nanoda-perdecl` |
| Lean | leanprover/lean4 v4.37.0-rc1 `0b77e129…`, built from source here (54 min; static libuv v1.51.0 `5152db2c`, since the host's libuv 1.48 lacks `UV_ENOEXEC`) |

`evidence/provenance.json` records all of these, the environment, and the SHA-256 of every evidence file.

### A. Baseline reproduction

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

### B. Negative controls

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

### C. Comparative verification

#### Registered outcome vocabulary (before comparative execution)

Every comparison uses one declaration-level vocabulary with identical definitions for Lean,
Nanoda and OxiLean, each cell keeping the checker's native verdict and diagnostic:
**PASS** (the exact registered declaration and proof are accepted), **FAIL** (the checker
explicitly rejects the proof), **UNSUPPORTED** (unsupported feature or deterministic resource
limit), **TIMEOUT** (registered wall-clock limit exceeded), **ERROR** (malformed input, export
incompatibility or execution failure), **NOT_RUN** (not attempted). A process exit is never
evidence of PASS: a declaration without a declaration-level verdict is ERROR/missing_evidence
or NOT_RUN/after_abort. Row classes keep **kernel disagreements** apart from coverage
differences, export failures, execution errors and resource limitations.

* **Registration.** First registered for this study in `registry/outcomes.json` (with the
  engine profiles: how each checker's native verdicts map onto the outcomes), commit
  `f0a3e76f140ce839593b000da255081e91867496`, pushed before any registered run.
* **Reusable RLT-RV specification.** The same definitions, engine-neutral and versioned, are
  `spec/verification-outcomes.json` in thinkthoughts/rlt-rv — `rlt-rv/verification-outcomes`
  **1.0.0**, SHA-256 `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c`. The
  engine comparison, the OxiLean adapter and the report generator
  (`python -m rlt_rv.outcome_report`) load that file through `rlt_rv.outcomes.load_spec`, which
  refuses an unpublished version, a changed byte, an unknown or missing outcome, subkind,
  definition or row class; every assessment records `{spec, version, sha256}`. Published
  versions are immutable (`spec/history/`); evidence is read under the version it records. A
  frozen copy is in `evidence/spec/`. Regression tests: rlt-rv `tests/test_outcome_spec.py`.
* **Exploratory runs.** Comparative runs made before registration used an ad-hoc vocabulary;
  they are identified in `evidence/exploratory/README.json` and kept in
  `evidence/exploratory/comparative-pre-registration/`. Every tool change they prompted
  (hash-consed controls, Nanoda internal panics apart from rejections, stack overflow as a
  resource limit) was made before registration.
* **Registered runs.** `evidence/comparative-r1/`: the first registered run, under
  `registry/outcomes.json`. `evidence/comparative/`: the same comparison under
  `rlt-rv/verification-outcomes` 1.0.0 — `matrix.tsv` byte-identical to r1. The report generator
  renders `evidence/comparative/` and refuses r1 (which records the study registry, not a spec
  identity), so neither can be re-read under different rules.

#### Registered corpus and result

58 exports, 15,516 declaration records: the 23 upstream fixtures, upstream's 2,000-declaration
Init slice, the 24 distinct control files (`corpus/corpus.json`), and 10 RLT Lean replay
artifacts (`corpus/corpus-rlt-lean.json`: `lean/*.lean` of thinkthoughts/rlt at the SDK pin
`06763c72`, theorems exported with Lean v4.37.0-rc1's `leanexport`; exports byte-deterministic
across runs). Lean's column is its native source check (`lean FILE`: all 10 files PASS),
joined on the declarations each module declares and kept distinct from replay of the export;
for every other record Lean is NOT_RUN/not_in_scope. The full run takes 37 s.

Generated by `python -m rlt_rv.outcome_report evidence/comparative/disagreements.json` — outcome specification: `rlt-rv/verification-outcomes` 1.0.0 (SHA-256 `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c`)

| Row class | Kind | Records | Definition |
|---|---|---|---|
| kernel_disagreement | contradiction | 0 | two engines with genuine verdicts disagree: one closure PASS, another closure FAIL |
| agree_pass | agreement | 15,383 | every engine with an outcome reports local PASS and closure PASS (at least two engines) |
| agree_fail | agreement | 23 | every engine with an outcome reports closure FAIL and the same local outcome (at least two engines) |
| dependency_propagation | agreement | 13 | closure outcomes agree (all PASS or all FAIL) and local outcomes differ |
| export_failure | export | 78 | an engine reports ERROR with subkind malformed_input or export_incompatibility |
| execution_error | execution | 3 | an engine reports ERROR with subkind execution_failure or missing_evidence |
| resource_limitation | resource | 7 | an engine reports TIMEOUT, or UNSUPPORTED with subkind resource_limit, in the cell or its closure |
| coverage_difference | coverage | 9 | an engine reports UNSUPPORTED (feature or dependency) where another reports PASS or FAIL |
| not_run | incomplete | 0 | fewer than two engines produced a declaration-level outcome (cell and closure) for the declaration |

Kernel disagreements: **0**


| Engine | PASS | FAIL | UNSUPPORTED | TIMEOUT | ERROR | NOT_RUN |
|---|---|---|---|---|---|---|
| lean | 268 | 0 | 0 | 0 | 0 | 15,248 |
| nanoda | 15,411 | 23 | 1 | 0 | 80 | 1 |
| oxilean | 15,456 | 44 | 16 | 0 | 0 | 0 |

| Entry | Class | Kind | Rows | Example |
|---|---|---|---|---|
| U-CtorListLie | export_failure | export | 10 | `Nat`: lean NOT_RUN/not_in_scope, nanoda ERROR/export_incompatibility, oxilean PASS |
| U-CtorListLie | engine_run | engine run | 1 | nanoda refused: rlt-oxi-nanoda-perdecl: refused input: invalid inductive block at line 79: inductive 13 must l |
| U-Nat.add_succ | export_failure | export | 19 | `Nat`: lean NOT_RUN/not_in_scope, nanoda ERROR/export_incompatibility, oxilean PASS |
| U-Nat.add_succ | engine_run | engine run | 1 | nanoda refused: rlt-oxi-nanoda-perdecl: refused input: export format version is less than the minimum supporte |
| U-ProjRecIndexed | execution_error | execution | 3 | `ProjRecIndexed.Tagged.val`: lean NOT_RUN/not_in_scope, nanoda ERROR/execution_failure, oxilean PASS |
| U-RecNameFlat | dependency_propagation | agreement | 1 | `boom`: lean NOT_RUN/not_in_scope, nanoda PASS, oxilean FAIL |
| U-RecNameMixedStyle | dependency_propagation | agreement | 4 | `X`: lean NOT_RUN/not_in_scope, nanoda PASS, oxilean FAIL |
| U-RecNameMixedStyleTruth | export_failure | export | 1 | RLT's lean4export reader refuses the file (no record can be identified): duplicate declaration 'A.rec' |
| U-RecRuleJunk | dependency_propagation | agreement | 6 | `val`: lean NOT_RUN/not_in_scope, nanoda PASS, oxilean FAIL |
| U-RecRuleTruth | dependency_propagation | agreement | 1 | `boom`: lean NOT_RUN/not_in_scope, nanoda PASS, oxilean FAIL |
| N-NC09-depends-on-rejected-export | dependency_propagation | agreement | 1 | `KGuardCollision.uses_bad`: lean NOT_RUN/not_in_scope, nanoda PASS, oxilean FAIL |
| N-NC10-fuel-exhaustion-export | resource_limitation | resource | 2 | `ReductionChain.chain_1000._proof_1_1`: lean NOT_RUN/not_in_scope, nanoda PASS, oxilean UNSUPPORTED/resource_limit |
| N-NC10-fuel-exhaustion-export | coverage_difference | coverage | 2 | `ReductionChain.chain_1000`: lean NOT_RUN/not_in_scope, nanoda PASS, oxilean UNSUPPORTED/dependency |
| N-NC11-depends-on-unsupported-export | resource_limitation | resource | 2 | `ReductionChain.chain_1000._proof_1_1`: lean NOT_RUN/not_in_scope, nanoda PASS, oxilean UNSUPPORTED/resource_limit |
| N-NC11-depends-on-unsupported-export | coverage_difference | coverage | 3 | `ReductionChain.chain_1000`: lean NOT_RUN/not_in_scope, nanoda PASS, oxilean UNSUPPORTED/dependency |
| N-NC12-deadline-export | resource_limitation | resource | 2 | `ReductionChain.chain_big._proof`: lean NOT_RUN/not_in_scope, nanoda UNSUPPORTED/resource_limit, oxilean UNSUPPORTED/resource_limit |
| N-NC12-deadline-export | engine_run | engine run | 1 | nanoda aborted: exit -6 after 52 declarations: thread '<unknown>' (11096) has overflowed its stack
fatal runti |
| N-NC13-unsafe-export | export_failure | export | 25 | `Eq`: lean NOT_RUN/not_in_scope, nanoda ERROR/export_incompatibility, oxilean PASS |
| N-NC13-unsafe-export | engine_run | engine run | 1 | nanoda refused: unsafe and partial definitions not supported; found Unsafe |
| N-NC14-duplicate-declaration-export | export_failure | export | 1 | RLT's lean4export reader refuses the file (no record can be identified): duplicate declaration 'A.rec' |
| N-NC16-duplicate-records-export | export_failure | export | 24 | `Eq`: lean NOT_RUN/not_in_scope, nanoda ERROR/export_incompatibility, oxilean PASS |
| N-NC16-duplicate-records-export | engine_run | engine run | 1 | nanoda refused: Attempted to insert duplicate Expr; not supported by this checker |
| N-NC15-malformed-export-a-truncated | export_failure | export | 1 | RLT's lean4export reader refuses the file (no record can be identified): line 643: invalid JSON (Expecting ',' |
| N-NC15-malformed-export-b-dangling-expr | export_failure | export | 1 | RLT's lean4export reader refuses the file (no record can be identified): dangling expression index 999999 |
| N-NC15-malformed-export-c-duplicate-index | export_failure | export | 1 | RLT's lean4export reader refuses the file (no record can be identified): line 41: malformed or duplicate expre |
| N-NC15-malformed-export-d-no-meta | export_failure | export | 1 | RLT's lean4export reader refuses the file (no record can be identified): no meta record (not a lean4export fil |
| N-NC15-malformed-export-e-format-major | export_failure | export | 1 | RLT's lean4export reader refuses the file (no record can be identified): unsupported export format version '4. |
| N-NC15-malformed-export-f-not-json | export_failure | export | 1 | RLT's lean4export reader refuses the file (no record can be identified): line 11: invalid JSON (Expecting valu |
| R-RLT006BGP212 | resource_limitation | resource | 1 | `BGP212.Challenge.h45_omits_below_213._proof_1_1`: lean NOT_RUN/not_in_scope, nanoda PASS, oxilean UNSUPPORTED/resource_limit |
| R-RLT006BGP212 | coverage_difference | coverage | 4 | `BGP212.Challenge.h45_omits_below_213`: lean PASS, nanoda PASS, oxilean UNSUPPORTED/dependency |

#### Disagreement register (all entries in `evidence/comparative/disagreements.json`)

**No kernel disagreement** on any of the 15,516 records. Every other difference is classed:

| # | Where | Class | Finding |
|---|---|---|---|
| R1 | RLT006BGP212 (`h45_omits_below_213._proof_1_1`; 4 dependents incl. `lemma_12_1_bgp212`) | resource_limitation; coverage_difference | OxiLean's default fuel (2^24) ends the kernel `decide` proof of H₄₅'s small-prime omissions (UNSUPPORTED/resource_limit); Lean (native) and Nanoda PASS. With OxiLean's `corpus` preset (2^26) or 2^30, all 1,630 records verify in 3 s (observation outside the registered run). |
| R2 | ProjRecIndexed `Tagged.val`, `Tagged.tag` (+ `proj_mk`) | execution_error | Nanoda panics (`Option::unwrap()` on `None`, `tc.rs:499`, `get_structure(…).unwrap()`) on a projection out of an *indexed* one-constructor family; Lean's kernel accepts these (fixture provenance) and OxiLean PASSes. A missing Nanoda feature surfacing as a panic. |
| R3 | RecRuleJunk, RecRuleTruth, RecNameFlat, RecNameMixedStyle, NC09 (13) | dependency_propagation | OxiLean FAILs dependents of a rejected declaration itself; Nanoda checks each against the full exported environment (local PASS); closure outcomes agree (FAIL). With the junk recursor installed Nanoda even FAILs the honest `honest_val_is_t` and PASSes `bad_val_is_f` locally: closure evaluation is what makes its verdicts usable. |
| R4 | Nat.add_succ (19) | export_failure | Nanoda refuses format 3.0.0 (needs ≥ 3.1.0); OxiLean reads both. |
| R5 | CtorListLie (10) | export_failure | Nanoda refuses the hand-edited bundle at load; OxiLean FAILs the three bundles and their dependents record by record. |
| R6 | NC13 (25) | export_failure | Nanoda refuses any file with an unsafe definition; OxiLean FAILs the safe declaration that uses it. |
| R7 | NC16 (24) | export_failure | Nanoda refuses structurally duplicate records; OxiLean accepts them. lean4export hash-conses, so real exports hold none. |
| R8 | RecNameMixedStyleTruth, NC14, NC15a–f | export_failure | RLT's reader refuses the file (duplicate declaration name; malformed input): no record can be identified. |
| R9 | NC10, NC11 | resource_limitation; coverage_difference | OxiLean's registered fuel (2^12) ends `_proof_1_1` (resource_limit) and its dependents (dependency); Nanoda PASSes. |
| R10 | NC12 (chain 4,000,000,000) | resource_limitation | OxiLean's 2 s deadline → UNSUPPORTED/resource_limit; Nanoda overflows its 512 MiB stack on the same record (UNSUPPORTED/resource_limit; the records it checked before keep their PASS). |
| R11 | NC12 report text | observation | OxiLean reports a deadline expiry with the fuel reason text ("per-declaration clone-fuel budget"), as documented in `engine.rs`; the verdict is the safe `unsupported`. |
| R12 | NC12 without a deadline | observation | With `--decl-fuel 2^62 --decl-timeout none` `oxilean-verify` grew to 5.5 GB in 62 s (OOM-killed); the adapter's address-space limit contains it (NC12b). |

#### Init

`lean/init_replay.sh`: Lean v4.37.0-rc1's `leanexport --export-mdata Init` (every safe constant;
372 MB) replayed with `--limits corpus`: **61,002 verified · 0 unsupported · 0 rejected**, exit 0,
109 s, 963 MiB. Upstream documents 67,292 · 0 · 0 for its export written through
`tools/lean-library-dump` (a different constant selection and counting). Status: **partially
reproduced** — the zero-unsupported, zero-rejected outcome reproduces; the count differs with the
export's selection (`evidence/lean/init-replay-summary.json`).

The 59,710 upstream mutation comparisons are a separate reproduction obligation and are not
claimed; the bounded negative-control subset (B1, B2, and the four planted mutations of the
replay gate, environment-gated) is the starting point.

### D. RLT-RV backend

`src/rlt_rv/backends/` in rlt-rv (`docs/RLT-OXI-001.md` there): an independent lean4export
reader (dependency closure, axioms, `sorryAx`, Merkle statement and record digests), the
adapter (explicit executable/source identity, exact export identity, statement correspondence
by challenge — OxiLean `--compare` and RLT's digests must agree — or by a registered
statement-closure digest, RLT-computed dependency closure, axiom policy, fuel/deadline/
wall-time/address-space limits, typed per-declaration outcomes, deterministic report digest,
strict schema with completeness and consistency checks), and an `oxilean` rlt-rv engine whose
PASS requires `VERIFIED_PASS`. Each adapter report records the outcome specification's identity
and gives every declaration its common outcome beside the typed one. Regression tests:
`tests/test_oxilean_backend.py` (27 tests; 25 run without OxiLean via a stub that replays genuine
captured reports, 2 live) and `tests/test_outcome_spec.py` (14). The RLT mathematical kernel is
untouched.

### E. SDK integration

`rlt_sdk.lean_backends` (optional, imported lazily), `rlt-sdk lean status | verify | digest |
compare | demo`, an always-OK optional line in `rlt-sdk doctor`, new `OXILEAN_*` pins beside
the unchanged `RLT_COMMIT`. `rlt-sdk lean demo` is the local demonstration (no AI model): five
situations for one theorem (raw exit status vs RLT-RV assessment) and an OxiLean/Nanoda
declaration-level comparison. SDK tests: `sdk/tests/test_lean_backends.py` (9; 6 run without
OxiLean). Without OxiLean the SDK installs and verifies as before: `test_sdk.py` 16 tests OK
(4 skipped) on both the baseline and the branch.

rlt-rv full suite: baseline `dc99754` 128 tests, branch 169 tests; the single failure is the
same on both — `test_replay` step 8/8 (RV-004 isolated execution), where this container's
sandbox probe reports isolation unavailable. The VPS, where isolation works, is the place to
confirm it.

### F. Acceptance and evidence

| Deliverable | Where |
|---|---|
| Baseline and negative-control results | `evidence/build-provenance.json`, `tests.json`, `gates.txt`, `logs/`, `controls.json`, `controls-results.json`, `reports/` |
| Registered vocabulary | rlt-rv `spec/verification-outcomes.json` 1.0.0 (frozen copy `evidence/spec/`), study registration `registry/outcomes.json`; exploratory runs in `evidence/exploratory/` |
| Comparative verification matrix | `evidence/comparative/matrix.json`, `matrix.tsv`, `summary.json`, `report.md` (generated); first registered run `evidence/comparative-r1/` |
| Complete disagreement register | `evidence/comparative/disagreements.json` and the table above |
| Lean records | `evidence/lean/` (selection, native checks, export and Init resources, Init summary) |
| Adapter implementation and regression tests | rlt-rv `rlt-oxi-001`: `src/rlt_rv/backends/`, `tests/test_oxilean_backend.py`, `sdk/…/lean_*.py`, `sdk/tests/test_lean_backends.py` |
| Resource consumption records | `evidence/resources/`, `comparative/resources.json`, `resources` in every adapter report |
| Machine-readable provenance | `evidence/provenance.json` |
| One consolidated independent replay command | `rlt-oxi-001/replay.sh OUT_DIR` (optionally `LEAN_PREFIX=…`) |

#### Replay

```sh
git clone https://github.com/thinkthoughts/oxilean && cd oxilean
git checkout rlt-oxi-001            # the commit recorded at the end of this report
rlt-oxi-001/replay.sh ~/rlt-oxi-001-replay
```

It rebuilds and re-tests OxiLean, checks every identity and the three RLT pins, regenerates the
controls (byte-identical registry required), runs all expectations, rebuilds the matrix
(identical `matrix.tsv` required), and runs the adapter and SDK tests with and without OxiLean
plus the demo. `replay-summary.json` lists every step.

### Limitations

* **Environment of this run.** A 2-CPU, 8 GB cloud container. Independent acceptance is the
  VPS replay; this report makes no claim of independence for its own run.
* **Replay gate.** The asserting `replay_gate` (and its four planted mutations) needs upstream's
  `tools/lean-library-dump` pipeline; it is registered as environment-gated.
* **Lean toolchain skew.** RLT registers its Lean files for v4.34.0-rc2; the Lean stage uses
  v4.37.0-rc1, the toolchain of OxiLean's pinned exporter (all 10 files check under it).
* **Lean's column is native source checking.** Lean replay of the exported NDJSON (e.g. with the
  bundled `leanchecker`, which reads `.olean` files) is not attempted; for records outside the
  checked modules Lean is NOT_RUN.
* **Init count.** 61,002 vs upstream's documented 67,292 (different export selection); zero
  unsupported and zero rejected reproduce.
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

### Qualification

**OxiLean qualifies as a candidate backend** for RLT-RV and the RLT SDK, optional and held to
account by the adapter:

* its three-bucket report is precise enough to be checked completely: one verdict per record in
  file order, matching RLT's independent reading of every one of 58 exports;
* it reproduces every documented upstream split (23/23), catches every registered invalid proof,
  and `--compare` establishes statement correspondence and dependency closure in agreement with
  RLT's own digests on every control;
* across 15,516 records it never contradicts Lean or Nanoda; its differences are its fuel limits
  (default 2^24 is short for H₄₅'s `decide` proof; `corpus` suffices) and stricter export
  handling, all classed;
* the adapter turns its exit-0 cases (unsupported, admitted proofs, foreign axioms, missing
  statements) into explicit UNRESOLVED / NOT_ESTABLISHED, and refuses every damaged report.

Conditions of use: run it through the adapter, never on exit status; register a statement
(challenge or digest) for every target; set a per-declaration deadline and the adapter's memory
limit; choose fuel per corpus (`corpus` preset for kernel-evaluation proofs); and keep an
independent engine (Nanoda, Lean) in the comparative layer, which is the check on the adapter's
trust boundary. Promotion beyond candidate awaits the independent VPS replay.
