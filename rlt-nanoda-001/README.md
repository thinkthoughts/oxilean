# rlt-nanoda-001 — Nanoda execution failure on `ProjRecIndexed`

Registered before execution ([REGISTRATION.md](REGISTRATION.md), `80f21fd`; amendment `1bbe058`). **Report: [REPORT.md](REPORT.md).**

| Path | Contents |
|---|---|
| `REGISTRATION.md`, `SCOPE-STATEMENT.md` | identities, predictions S1–S8, external-review requirements, scope statement |
| `reproducer/` | minimal standalone Lean source and its export, control, parameterised companion, hand-written negatives, first (refused) attempt |
| `ISSUE-DRAFT.md` | maintainer-facing issue draft (not filed) |
| `patch/` | candidate correction and regression tests for nanoda_lib (`git am` onto `7aa17cf`) |
| `tools/run_case.py`, `tools/make_negatives.py` | typed execution records (exit, signal, panic, stack, wall, RSS); negative controls |
| `evidence/` | every run, tests, OxiLean results, corpus comparison; `provenance.json` |
| `replay.sh` | the consolidated independent replay |
