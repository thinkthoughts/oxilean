# RLT-OXI-002 — independent VPS acceptance

Operator-provided terminal transcript, 2026-12-14. This is a summary of the supplied transcript, not an authenticated raw log. The raw log remains at ~/rlt-oxi-002-acceptance.log.

## Identities

- Replay harness d9c39f79a8ac5eba8d73e5015da5a1792e8500cf.
- RLT-RV correspondence candidate 8af8d0f61dc127907b08998882cd81424cafaa5b.
- RLT SDK kernel 06763c72114953a9b1f2251b8e7d993aae9674a6; all three historical pins preserved.
- Official Lean v4.37.0-rc1, commit 0b77e12952ad39077d80d8bd6b66d601f225c321, Linux x86_64.
- Installed OxiLean 0.1.7, source 906967a92fe8, executable digest ae23a89ff768fe66e0546eca2ed65a491bc31dce0ec9816f42b150556e9a3443; installed Nanoda harness reused.

## Replay outcomes

17 PASS, 1 NOT_RUN (optional B-source), zero FAIL or NOTE. Required replay PASS.

- A: 130 exports inventoried; 20 file instances equal official-release R2 reference, zero equal original developer reference. All five freeze digests verified.
- B: 10/10 sources equal; 10/10 repeated byte-identically; 10/10 equal R2; 0/10 equal historical developer bytes without reconstruction. Replacing only meta lean.version reproduces 11/11 historical digests including Init. Official-release Init digest reproduced. Optional source build NOT_RUN independently.
- C: correspondence test command passed (last log line is expected refusal of missing meta header); ten comparisons classified BYTE_IDENTICAL.
- D: registered matrix byte-identical to developer R2 matrix; 12,024 historical and new rows, zero differing cells, zero missing rows. Scope is outcomes per module/record, not unique theorem count or direct export correspondence.
- E: inventory 69,422 constants; standard selection 62,454 constants / 61,002 records; upstream rule 68,748 constants / 67,292 records. Reconstructed upstream-selection export: 67,292 verified, zero unsupported, zero rejected. Six mutation expectations met: two malformed forward-reference files refused; four corrected/other mutations rejected under target declaration.
- Permanent SDK remains at accepted a87d30e baseline, doctor --verify-lib 14 OK, no failures/warnings. No installed correspondence upgrade.

## Frozen evidence

Original workspace ~/rlt-oxi-001.Mf6ZB5; freeze ~/rlt-oxi-002-freeze; replay ~/rlt-oxi-002-replay; source ~/rlt-oxi-002-source.DZSbHZ.

Freeze digests:
```
f3dc77bb863ff8541472365e95ea5179dfe258328ac56505b31e0c139c96be88  workspace.sha256
849c1c1e0dc20b1a72c4d95995a32f6fdfa743edf3ce7de26b85d57bfab52f2b  logs.sha256
b1564ee88b9a9db6e7af54dea90a0aa77dcbb0a010aad0d6e19f16820e6054b1  identities.txt
4f7e27ee771e85bbf3b39b3536cc06891cb3693f680610e91cac6b784b9b9044  exports.tsv
a7116fc229f229a64f8c9720cc25ab561a1ac6aadc11020225b9e53126aa1734  workspace.tar.gz
```
All verified in operator transcript. Archive remains local, not uploaded or independently inspected. Freeze 655M, replay 3.6G, 15G free.

## Boundaries and open work

Original developer exports were not recovered; historical digests were reconstructed, not original files retrieved. Source-build prediction was confirmed by developer, not independently rebuilt on VPS. Upstream original asserting Init gate remains NOT_RUN; reconstructed selection replay is distinct. Cross-machine OxiLean executable digest discrepancy remains unresolved. Upstream 59,710 mutation comparisons not reproduced. Native Lean source checks are distinct from independent checking of serialized exports. No universal kernel correctness claim. Full RV regression and correspondence development tests reported by developer; this replay checks registered correspondence tests and matrix, not a fresh full RV regression. No default-branch merges or installed upgrades.
