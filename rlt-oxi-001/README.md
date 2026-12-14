# rlt-oxi-001 — RLT research harness for OxiLean as an independent verification backend

This directory, the generated `Cargo.lock`, and nothing else distinguish branch `rlt-oxi-001`
from the upstream tree `906967a92fe89636fbf6c03b4baba748c0d30345` (cool-japan/oxilean 0.1.7).
The adapter and SDK integration live in thinkthoughts/rlt-rv, branch `rlt-oxi-001`.

**Start with [SUMMARY.md](SUMMARY.md); full record: [REPRODUCTION.md](REPRODUCTION.md). Replay: `rlt-oxi-001/replay.sh OUT_DIR`.**

| Path | Contents |
|---|---|
| `../Cargo.lock` | RLT-generated dependency resolution (cargo 1.97.0); upstream commits none |
| `baseline.sh` | Section A: locked, path-remapped release build, build provenance, TCB gates, crate tests |
| `tools/ndjson_edit.py`, `tools/make_controls.py` | Deterministic, hash-consing surgery on lean4export files; the registered controls |
| `tools/run_controls.py`, `tools/fake_backend.py` | Controls at CLI and adapter level; damaged-report controls |
| `harness/nanoda-perdecl/` | Per-declaration verdicts from nanoda_lib `7aa17cf6` (own workspace and lockfile) |
| `registry/outcomes.json` | Study registration of the outcome vocabulary and engine profiles (commit f0a3e76, before the registered run); the reusable vocabulary is rlt-rv `spec/verification-outcomes.json` 1.0.0 |
| `tools/comparative.py`, `corpus/*.json` | Registered declaration-level comparison of OxiLean, Nanoda and Lean under that specification |
| `lean/` | Native Lean checks and exports of RLT's Lean replay artifacts (Lean v4.37.0-rc1) |
| `tools/measure.py`, `tools/test_counts.py`, `tools/write_provenance.py` | Resource records, test counts, provenance |
| `evidence/` | Every result, with `provenance.json` holding the digest of each file |
| `replay.sh` | The one consolidated independent replay |
