# rlt-oxi-002 — export reproducibility and declaration correspondence

Registered at `2f8f992` ([REGISTRATION.md](REGISTRATION.md)). **Start with [SUMMARY.md](SUMMARY.md); full record: [REPORT.md](REPORT.md).**
Upstream OxiLean files: unmodified. RLT-OXI-001 (`../rlt-oxi-001/`): unmodified.

| Path | Contents |
|---|---|
| `corpus/corpus-rlt-lean-r2.json` | D: new corpus (R2 identities), registered at `7f2d3b2` before any engine run |
| `registered/B-PREDICTION-001.md` | B: prediction registered before the source-built exporter existed |
| `acquire_vps_artifacts.sh` | A: non-destructive freeze of the VPS artifacts (inventory, export classification, archive) |
| `replay.sh` | the consolidated independent replay; reuses installed Lean, OxiLean and Nanoda |
| `lean/ListConstants.lean` | E: every constant of an environment, independent of any exporter |
| `lean/ExportSelected.lean` | E: Lean's own LeanExport with an explicit constant list (upstream's selection) |
| `tools/init_selection.py` | E: reconciliation of the Init count from first principles |
| `tools/init_mutations.py` | E: bounded planted mutations (four kinds, plus the recorded first attempt) |
| `tools/header_reconstruct.py` | A/B: hash-verified reconstruction of developer exports |
| `tools/matrix_rows.py`, `tools/e_check.py`, `tools/provenance.py` | D comparison, replay checks, provenance |
| `evidence/` | machine-readable results by obligation; `provenance.json` holds every file's SHA-256 |

The reusable correspondence capability is `rlt_rv.correspondence` in thinkthoughts/rlt-rv, branch `rlt-oxi-002`.
