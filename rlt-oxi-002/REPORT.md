# RLT-OXI-002 — Export reproducibility and declaration correspondence: report

Registration: `2f8f992a7dde58d41f8a568e1aaf34f6f42ce4b4` ([REGISTRATION.md](REGISTRATION.md)). The corpus was registered at `7f2d3b2`, before any engine run on it. The prediction B-PREDICTION-001 was registered at `4d0c161`, before the observation that tests it. RLT-RV capability: thinkthoughts/rlt-rv branch `rlt-oxi-002` at `8af8d0f61dc127907b08998882cd81424cafaa5b`, from the accepted RV-005 baseline `a87d30e`. Short introduction: [SUMMARY.md](SUMMARY.md). Machine-readable record: `evidence/`, with every file's SHA-256 in `evidence/provenance.json`.

Producer: the RLT-OXI-002 developer session, an Anthropic cloud workspace (Linux x86_64, 2 CPUs, 8 GB). Nothing here is an independent replay; the acceptance procedure is at the end. RLT-OXI-001 evidence, its manifests and their strict digest gate, the three RLT pins, outcome specification 1.0.0 and the permanent SDK installation are unchanged (`preserved` in provenance).

## Obligation status

| | Obligation | Disposition |
|---|---|---|
| A | Recover original exports; freeze VPS artifacts | **Partially discharged.** The original files were not recovered, and direct comparison of the original files is `NOT_RUN`. The content of all 11 is now known through hash-verified reconstruction (11/11) and unedited source-build regeneration (11/11). The VPS artifacts are operator-held: `NOT_RUN`, with an acquisition command. |
| B | Cross-environment export differences | **Discharged.** The whole difference is one header field, the exporter's Lean version string (`4.37.0` vs `4.37.0-rc1`). Byte-exact and structural evidence, with the mechanism in Lean's build configuration. A registered prediction was confirmed by an unedited source-build regeneration (11/11). The VPS side is supported for Init and predicted for the ten RLT exports. |
| C | Correspondence levels and canonicalization | **Discharged.** `rlt_rv.correspondence`: nine levels; two profiles registered with stated limitations; 21 tests. |
| D | New manifests; pinned engines on the same bytes | **Discharged.** Corpus `rlt-oxi-002/corpus-rlt-lean-r2` (12,024 records): 0 kernel disagreements. Row by row identical to the RLT-OXI-001 R- rows, within a correspondence scope that C establishes. |
| E | Init count | **Discharged.** 61,002 vs 67,292 is a constant-selection difference: 6,290 records, all internal-named constants. Reproduced 67,292 · 0 · 0 on upstream's documented selection with the pinned exporter and verifier. Bounded mutations behave as registered. The asserting gate is `NOT_RUN`: upstream's expected-replay inputs are unavailable. |
| F | Reusable methods for RLT-RV | **Discharged.** A package, tests and a CLI; no new dependencies and no pin changes. Research statuses are kept separate from verification outcomes. |

## A. Original artifacts

`evidence/A/artifacts.json`.

**Search.** Nothing was found in any of these places:

- the committed RLT-OXI-001 evidence tree;
- the history of oxilean `rlt-oxi-001` (15 commits) and `rlt-oxi-002`;
- every `.ndjson` blob on rlt-rv `rlt-oxi-001`, `rlt-rv-005` and `rlt-sdk-preview-001`.

The developer session's working files are not accessible. **Direct comparison of the original files: NOT_RUN.**

**Regeneration.** A source build of the pinned Lean commit regenerates all 11 files byte-identically, without edits (`evidence/B/source-build.json`). The label is `REGENERATED_BYTE_IDENTICAL`.

**Reconstruction.** B (below) reconstructs each developer export from the official-release export by changing one field of its first line. All 11 resulting SHA-256 digests equal the historical ones: the 10 entries of `corpus-rlt-lean.json` and Init `ca3ef1d8…`. Every record labels this `HASH_VERIFIED_RECONSTRUCTION`, never recovery. The bytes are thereby known exactly; the original file objects remain unrecovered.

**VPS.** The artifacts are operator-held and were not accessible to this study. `acquire_vps_artifacts.sh` freezes them non-destructively. It produces:

- an inventory of every file;
- digests of the operator logs;
- tool identities;
- `exports.tsv`, which classifies each export against the developer reference and against R2;
- a content-addressed archive;
- `FREEZE.sha256`.

**Retained here.** The ten R2 exports (`evidence/exports/r2-official-release.tar.xz`) and the Init constant inventory. The Init exports (372–387 MB) are not committed. They regenerate deterministically, and their digests are recorded.

## B. Cross-environment differences

`evidence/B/observations.json`, `evidence/B/reconstruction.json`.

| Environment | Lean | Ten RLT exports | Init export | oxilean-verify |
|---|---|---|---|---|
| Developer (RLT-OXI-001) | source build of `0b77e129` | reference digests | `ca3ef1d8…` | `f6b54318…` |
| VPS (independent replay) | not in the committed record | all differ from the reference; each repeated byte-identically | `0d307876…` | `ae23a89f…` |
| This study | official release asset `2e1bbb83…` | R2 digests; two runs byte-identical | `0d307876…` (= VPS) | `f6b54318…` (rebuilt; = developer) |

Observations:

1. The official-release Init export is byte-identical to the VPS Init export.
2. In each official-release export, replacing only `"version":"4.37.0-rc1"` by `"version":"4.37.0"` in the `meta` line reproduces **all 11 developer digests**. Every byte after the first line is identical.
3. `rlt_rv.correspondence` independently classifies each pair, reconstructed developer export against release export, as `META_HEADER_ONLY`: every constant is identical under the strict profile (`evidence/C/`).
4. Mechanism, from Lean's `src/CMakeLists.txt` at `0b77e129` (lines 13–19): with `LEAN_VERSION_IS_RELEASE 1` and an empty `LEAN_SPECIAL_VERSION_DESC`, the version string is `4.37.0`. The release build adds the descriptor `rc1`. A source build configured here records `LEAN_VERSION_STRING "4.37.0"` in its `version.h`. LeanExport writes `Lean.versionString` into the `meta` line.
5. **B-PREDICTION-001, confirmed.** It was registered at `4d0c161` before the exporter existed. This study then completed the source build of `0b77e129` (`cmake --preset release`, static libuv v1.51.0, about 85 min on 2 CPUs). That build reports `Lean (version 4.37.0, commit 0b77e129…)`, and its own `leanexport` writes the ten RLT exports and Init with **all 11 developer digests, without any edit** (`evidence/B/source-build.json`).
6. The stage-1 `.olean` files of that source build differ from the release's. For 786 of 799, only the 88-byte header differs (version `4.37.0-pre`, the stage-0 compiler's githash); 13 also differ in size. Observations 2 and 5 show this does not reach the exported Init content.

Hypotheses (`observations.json`):

- **H-B1:** a plain source build on the developer side and a `-rc1` installation on the VPS. **Supported** for the developer side. The VPS side is supported for Init and **predicted** for the ten RLT exports. `replay.sh` step B and `exports.tsv` from the acquisition test that prediction.
- **H-B2:** binder names depend on export order. **Not supported** on the tested sample: reversed order and subset exports both left every shared constant strict-identical.
- **H-B3:** B-PREDICTION-001, that this commit's source-built `leanexport` reproduces the developer digests unedited. **Confirmed**, 11/11.
- **H-B4:** the VPS `oxilean-verify` digest. **Unresolved.** It needs the VPS binary and build log; no claim is made.

Consequence: RLT-OXI-001's comparative harness refused the VPS exports at its strict digest gate, so the VPS produced no full matrix. That refusal was correct; the exports were different files. Their declaration content, however, is identical to the reference. No kernel disagreement was involved.

## C. Correspondence

rlt-rv `docs/RLT-OXI-002-CORRESPONDENCE.md`. The levels are source bytes, export bytes and header, declaration and kind, header fields, statement, body, dependency closure, axioms, and native outcomes. Two profiles were registered before use:

- `strict`: every recorded field.
- `kernel`: drops binder names and information, `mdata` and `nondep`; universe parameters are positional.

**Limitations.** These are structural digests only. Equal digests do not mean definitional equality, and no digest is a verification result. The reader refuses malformed, dangling, cyclic, duplicate and ambiguous input.

**Tests (21).** The controls that renumber indices, reorder records and unshare subterms are tested separately from those that change binder names, `mdata`, statement, proof, dependency, axiom, universe names and the header.

## D. Registered corpus and engines

**Corpus.** `corpus/corpus-rlt-lean-r2.json`: new identities `R2-<Module>`, the official-release exports of the same ten files at RLT `06763c72`. It was registered and pushed at `7f2d3b2` before the run.

**Engines.** OxiLean `f6b54318…` and the Nanoda harness (nanoda_lib `7aa17cf6`) ran on these bytes. Lean's native source check is a separate observation (268 module declarations PASS); it is not export replay. Results are under spec 1.0.0 (`evidence/D/`):

| Row class | Records |
|---|---|
| kernel_disagreement | 0 |
| agree_pass | 12,019 |
| resource_limitation | 1 |
| coverage_difference | 4 |
| other classes, not_run | 0 |

The one resource limitation and four coverage differences are the same RLT006BGP212 rows as in RLT-OXI-001: OxiLean UNSUPPORTED (resource limit), Nanoda PASS.

**Historical comparison** (`evidence/D/historical-rows.json`): 12,024 of 12,024 rows join on (module, record), with **0 differing cells** across every engine's outcome, closure and native columns. The comparison is justified at full scope: by A and C, the R2 exports and the RLT-OXI-001 exports hold strict-identical declarations and differ only in the header.

## E. Init count

`evidence/E/`.

**Inventory.** An independent inventory (`lean/ListConstants.lean`) finds 69,422 constants in the `Init` environment, matching upstream's documented count.

**Upstream's documented rule** (`tools/lean-library-dump/RECORDS.md` §3: every constant except `isUnsafe` and partial definitions) gives exactly upstream's figures:

- 68,748 constants (axiom 4, ctor 840, defn 18,354, induct 614, opaque 255, quot 4, rec 616, thm 48,061);
- exclusions of 531 partial definitions (= 531 `isUnsafeRecName`) and 143 unsafe constants;
- 67,292 declaration records, one per declaration and one per inductive record, with no mutual blocks.

**`bin/leanexport` without names** (`src/LeanExport/Basic.lean:466`) takes the non-internal names as roots and adds their dependency closure. It gives 62,454 constants in 61,002 records. That is a strict subset of the upstream selection.

**The difference** is 6,294 constants and 6,290 records, all internal-named and none a dependency of the roots:

| Kind | Count |
|---|---|
| defn | 2,530 |
| thm | 3,750 |
| opaque | 9 |
| induct / ctor / rec | 1 / 3 / 1 |

Examples: `_flat_ctor`, `_inherited_default`, `_aux_…_macroRules_…`. OxiLean counts one event per record under both rules, so no counting rule differs and no proof was rejected.

**Reproduction.** `lean/ExportSelected.lean` calls Lean's own `LeanExport.dumpEnv` with upstream's list. It is linked against the release's `libLeanExport.a`, and its control mode reproduces `bin/leanexport` byte for byte. Its export (`749f8218…`, deterministic) replayed with `oxilean-verify --limits corpus` gives **67,292 verified · 0 unsupported · 0 rejected**, exit 0, in 94 s. This is a developer-session reproduction on Lean's exporter. It is not upstream's dump bytes and not the asserting gate.

**Bounded mutations** (`tools/init_mutations.py`). Each changes exactly one line of that export, using upstream's four kinds:

| Control | Result |
|---|---|
| Nat constructor type | rejected at `Nat` (`isRec` derived false); 54,700 rejected by dependency |
| Nat.rec rule | rejected at `Nat` (recursor mismatch) |
| Nat.mul_comm value (M1b) | rejected at `Nat.mul_comm` (type mismatch); 22,635 rejected |
| Nat.mul_comm type (M2b) | rejected at `Nat.mul_comm` (type mismatch); 22,635 rejected |
| First attempt, M1 and M2: `Nat.add_comm` with `Nat.mul_comm`'s terms | refused as broken files (forward reference; exit 2, "not a rejected proof"). Kept as an observation of the reader; amended, as recorded in the tool, before rerunning. |

**Not run.** The full asserting gate needs upstream's `expected-replay` file, so it is NOT_RUN. Upstream's 59,710 mutation comparisons were not required.

## F. Reusable methods

The capability is `rlt_rv.correspondence` (rlt-rv `8af8d0f`). It needs no new dependencies, changes no SDK interface or pin, and leaves existing modules untouched.

**Research-only tools** (`rlt-oxi-002/tools/`, `lean/`) remain separate from the registered runs:

- `init_selection.py`, `init_mutations.py`, `header_reconstruct.py`, `matrix_rows.py`, `e_check.py`;
- `ListConstants.lean`, `ExportSelected.lean`.

**Statuses are kept apart:**

- obligation dispositions (this table);
- correspondence statuses (IDENTICAL, DIFFERENT, ABSENT, NOT_APPLICABLE, NOT_ESTABLISHED, NOT_RUN);
- declaration outcomes (PASS, FAIL, UNSUPPORTED, TIMEOUT, ERROR, NOT_RUN under spec 1.0.0).

## Independent acceptance (VPS)

```sh
cd ~/oxilean && git fetch origin rlt-oxi-002 && git checkout <this commit>
sh rlt-oxi-002/acquire_vps_artifacts.sh                       # A: freeze first (non-destructive)
LEAN_PREFIX=<Lean v4.37.0-rc1 prefix> OXILEAN_VERIFY=<installed oxilean-verify> NANODA=<nanoda harness binary> \
RLT_CHECKOUT=<rlt @ 06763c72> rlt-oxi-002/replay.sh ~/rlt-oxi-002-replay ~/rlt-oxi-002-freeze
```

The replay rebuilds neither Lean nor OxiLean nor Nanoda. It runs A through E and writes `steps.tsv` and `replay-summary.json`. Self-check in this workspace (not independent): every required step PASS in about 9 min, including the optional source-build step (`LEAN_SOURCE_PREFIX`, 11/11). Research predictions (B-r2-prediction, B-reconstruction, B-init) report NOTE rather than FAIL when they do not hold; they are findings.

## Scope of these results

The eleven reconstructed export digests establish that changing the exporter version metadata is sufficient to reproduce all eleven historical SHA-256 identities. They do not establish recovery, provenance or custody of the original file objects.

Independent checkers consuming the same serialized export share an export-path trust boundary. Agreement between them does not independently establish the export's fidelity to its source. Native source checking, structural correspondence and targeted mutation controls address distinct aspects of this boundary, but do not establish complete exporter correctness.

(Registered with RLT-NANODA-001, `rlt-nanoda-001/SCOPE-STATEMENT.md`.)

## Limitations and open items

- The original files are not recovered (A). The VPS freeze is pending the operator.
- The VPS Lean installation is not recorded. That its ten RLT exports equal R2 is a prediction until `exports.tsv` or replay step B reports.
- The `oxilean-verify` digest difference between VPS and developer (H-B4) is unresolved.
- Correspondence is structural. RLT-OXI-002 adds no proof checking beyond the registered engine runs.
- The Init structural comparison is byte-level (identical after line 1). The Python correspondence reader was not run on the 7.1-million-record Init exports.
