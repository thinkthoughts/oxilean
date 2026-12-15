# OxiLean as an independent Lean verifier: export reproducibility and declaration correspondence (RLT-OXI-002)

*RLT FRO research summary, 2026-12-14. Full record: [REPORT.md](REPORT.md). Registration: [REGISTRATION.md](REGISTRATION.md).*

## Question

[OxiLean](https://github.com/cool-japan/oxilean) (`oxilean-verify` 0.1.7) is an independent kernel that checks Lean 4 declarations from `lean4export` files. RLT-OXI-001 compared it with Nanoda and with Lean's own checker, declaration by declaration. Its independent replay on a separate server (the VPS) left two questions open:

1. Why the same Lean sources produced different export files on different machines.
2. Why OxiLean's count on Lean's core library `Init` (61,002 declarations) differed from upstream's published 67,292.

RLT-OXI-002 answers both and adds a reusable way to say exactly in what sense two exports correspond.

## Findings

1. **The cross-machine export difference is one header field.** Each export's first line records the exporting Lean's version string. The developer's Lean, built from source, reports `4.37.0`; the official release reports `4.37.0-rc1`. Changing only that field turns the official-release exports into byte-exact copies of all 11 developer exports. Every declaration is identical in every recorded field. The cause is in Lean's build configuration: the release build adds the `rc1` descriptor, while a plain source build of the same commit omits it. A prediction was registered before testing: a source build of that commit regenerates all 11 developer exports byte for byte. It was confirmed.
2. **The Init count difference is which constants are exported.** Lean's bundled exporter takes the non-internal names as roots and adds their dependencies: 61,002 declaration records. Upstream exported every safe constant: 67,292 records. The 6,290 extra records are internal auxiliaries such as `_flat_ctor` and `_inherited_default`. Exporting upstream's documented selection with Lean's own exporter, OxiLean verifies **67,292 · 0 unsupported · 0 rejected**, upstream's figure. Both counts verify completely; they describe different exports.
3. **The verification results agree across the two export generations.** On a newly registered corpus of the same ten RLT Lean files (12,024 declaration records), OxiLean and Nanoda show 0 kernel disagreements. Every row matches the RLT-OXI-001 matrix cell for cell. This comparison is meaningful because finding 1 shows that the underlying declarations are identical.
4. **Planted errors are caught.** In the full Init export, a corrupted constructor type, a corrupted recursor rule and a theorem given another theorem's proof or statement are each rejected under the corrupted declaration. Their dependents are rejected in turn.

## Who has reproduced what

| Result | Upstream-reported | Developer-reproduced (RLT, cloud workspace) | Independently reproduced (VPS) |
|---|---|---|---|
| Init, every safe constant: 67,292 · 0 · 0 | yes (2026-12-06) | **yes** (RLT-OXI-002, Lean's exporter with upstream's selection) | pending |
| Init via `bin/leanexport`: 61,002 · 0 · 0 | — | yes (RLT-OXI-001 and RLT-OXI-002) | **yes** (RLT-OXI-001 replay) |
| Count difference explained by constant selection | — | **yes**: an independent inventory reproduces upstream's 69,422 / 68,748 constants | pending |
| Export difference = Lean version string in the header | — | **yes**: 11/11 developer digests reproduced by two routes (one-field reconstruction; unedited source-build regeneration, prediction registered first) | Init: **consistent** (VPS digest = official release); ten RLT exports: predicted, pending |
| Ten RLT files: 0 kernel disagreements, 12,024 records | — | yes (RLT-OXI-001, RLT-OXI-002) | 48-entry subset yes (RLT-OXI-001); full corpus pending |
| Four planted Init mutations rejected | upstream replay gate (asserting, with its own inputs) | **yes**: bounded, registered controls | pending |
| Correspondence tool and its 21 registered controls | — | yes | pending |

"Developer-reproduced" means RLT's own development session ran it. Independent acceptance is a separate operator's run, from the published commands, on the VPS.

## Reusable result

RLT-RV now includes `rlt_rv.correspondence`. It compares two Lean exports at separately reported levels: source bytes, export bytes, declaration, statement, proof body, dependency closure, axioms and verification outcomes. Two registered canonicalizations are available: every recorded field, or the kernel-relevant fields. Every rule was established and tested before it was applied to any research conclusion. Each level reports a correspondence status; proofs are left to the kernels.

## Scope of these results

The eleven reconstructed export digests establish that changing the exporter version metadata is sufficient to reproduce all eleven historical SHA-256 identities. They do not establish recovery, provenance or custody of the original file objects.

Independent checkers consuming the same serialized export share an export-path trust boundary. Agreement between them does not independently establish the export's fidelity to its source. Native source checking, structural correspondence and targeted mutation controls address distinct aspects of this boundary, but do not establish complete exporter correctness.

(Registered with RLT-NANODA-001, `rlt-nanoda-001/SCOPE-STATEMENT.md`.)

## Remaining research objectives

- **Independent acceptance on the VPS:** freeze the original VPS artifacts (`acquire_vps_artifacts.sh`), then run `replay.sh`. It reuses the installed Lean, OxiLean and Nanoda.
- **Confirm the VPS Lean installation:** that its ten RLT exports equal the official-release exports is a registered prediction.
- **Explain the different OxiLean executable digest on the VPS:** the VPS binary and its build log are needed.
- **Run upstream's asserting Init gate:** it needs upstream's `expected-replay` inputs.
- **Original files:** the developer's original export files remain unrecovered. Their exact content is known through hash-verified reconstruction and source-build regeneration.
