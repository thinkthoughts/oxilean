# RLT-NANODA-001 — independent VPS acceptance

Operator-provided terminal excerpts, December 14, 2026. This record summarizes the supplied excerpts, not authenticated raw logs.

Harness: 6f07f255a8a10d4d426c468a752ab9b606e54e1e. Nanoda pin: 7aa17cf6d5aca6a298db935f5a317076db2d1e25. Patched tree: 7fa75d0c7ee002e5c472e831088308d71f6d14aa. Replay source: ~/rlt-nanoda-001-source.arm951; output ~/rlt-nanoda-001-replay; operator log ~/rlt-nanoda-001-acceptance.log.

## Registered outcomes

All 17 stages PASS; no FAIL or NOTE.

- fixture: original ProjRecIndexed.ndjson digest matches.
- build: native binary built; reported SHA prefix 3cc3b67cc1a2b23c.
- S2-native/debug: native Nanoda panic exit 101 at tc.rs:499:59, Option::unwrap on None; debug reproduces.
- S1-S3: harness rows 30–32 reproduced; identical failure at 8/32/256/512/1024 MiB.
- S4-master/branch: upstream master still 7aa17cf; early_pirrel2 panics identically.
- S5-bisect: parent completes; 8e02a15 panics at tc.rs:440:59.
- S6-lean/export/same-export: Lean and leanchecker accept both sources; 3/3 committed exports byte-identical; OxiLean accepts minimal export; native Nanoda panics; non-indexed control passes.
- S8-patch: exact registered patched tree.
- S8-tests: 59 active tests passed, zero failed; eight ignored doc tests. Without correction: 54 passed, five new tests failed.
- S8-native: patched positives pass; N1–N3 rejected with explicit diagnostics; OxiLean rejects these too.
- S8-corpus: patched matrix byte-identical to developer evidence. S8-corpus-diff: 3,500 rows, exactly three change (Tagged.tag, Tagged.val, proj_mk in U-ProjRecIndexed).

Replay storage 683M; 14G available at completion. The replay does not independently rerun the patched 12,024-row R2 matrix; that remains developer-reproduced. No universal correctness claim. Native checker panic is ERROR, not a mathematical FAIL. Shared export path remains a trust boundary. Raw VPS logs remain local.

## Upstream issue search (separate ChatGPT repository review)

Queries scoped to ammkrn/nanoda_lib: ProjRecIndexed, Tagged.val, projection, unwrap, indices, 55. No matching ProjRecIndexed or Tagged.val issues returned. Related issues #35 (abstract universe projection), #47 (invalid projection accepted), #55 (reduction/stack overflow), #61 (stack sensitivity), #88 (parser refusal/panic) have different mechanisms; no exact duplicate identified in this bounded search. PR #59 relevance was checked in developer report. This is not an exhaustive issue-history proof.

Candidate remains separate from installed SDK and upstream acceptance. Full developer report and original diagnostics at the harness pin.
