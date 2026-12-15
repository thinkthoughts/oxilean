# RLT-OXI-001 — Independent replay record

2026-12-14. Operator-provided VPS transcripts summarized by ChatGPT; not signed or independently authenticated logs.

Historical harness: 201c32c46c40b1ba6addfac17a3ed7800316254c. RLT-RV: d21905cbce43cba95ba9380fc659d448f199d8f5. RLT SDK source: 06763c72114953a9b1f2251b8e7d993aae9674a6. Rust 1.97.0; Lean 4.37.0-rc1 commit 0b77e12952ad39077d80d8bd6b66d601f225c321; export format 3.1.0.

## Observations

- Both VPS runs passed all 18 required replay stages, 4,071 focused tests (13 ignored), four TCB gates, 23 upstream fixture controls, 22 registered controls and 14 damaged-report controls.
- VPS executable SHA256 ae23a89ff768fe66e0546eca2ed65a491bc31dce0ec9816f42b150556e9a3443 identical across VPS runs; differs from developer reference.
- Outcome specification 1.0.0 SHA256 dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c and report reproduced.
- 48-entry subset matrix byte-identical twice: 3364 agree_pass, 23 agree_fail, 13 dependency propagation, 78 export failure, 3 execution error, 6 resource limitation, 5 coverage difference, 0 classified kernel disagreements, 0 not_run (3492 classified declaration rows).
- Historical full RV suite NOTE (one failure). Separate corrected RV-005 acceptance passed at ad867bc62f633a0ba8d419622093bab32484a012; corrected CI passed at a87d30e9c5ceb7bf4955def99468bbfeca50ec01. This does not retroactively change the historical replay.
- Ten native Lean source checks succeeded; 230 theorem names enumerated. This is not same-export kernel replay.
- Ten source hashes matched reference; all ten exports repeated byte-identically on VPS, in separate output directories. All ten export hashes differ from reference. Comparative harness refused the first mismatch, producing no full matrix. Cause unknown; do not classify as kernel disagreement.
- Init: 61,002 verified, 0 unsupported, 0 rejected, exit 0, independently matching developer observation. Upstream reported 67,292; difference 6,290, not rejected proofs. Export SHA256 0d30787664ac9a1cbaa2251eace472be4e96750ab8bccf3786e833a2e085179a. Export 22.141 s, verification 121.611 s. Full asserting Init gate and upstream 59,710 mutation benchmark not reproduced.

## Evidence locations

Operator logs: ~/rlt-oxi-001.log, ~/rlt-oxi-001-lean.log, ~/rlt-oxi-001-lean-diagnostic.log, ~/rlt-oxi-001-export-repeat.log. Workspace ~/rlt-oxi-001.Mf6ZB5 with replay, replay-lean.kZZ1cw and export-repeat.rnYwLw. Original raw reference exports not found in committed evidence tree; availability elsewhere unknown. Raw VPS exports and logs remain on VPS, not included here.

Historical digests and outcome rules unchanged. Full matrix and cross-environment correspondence remain open. Optional SDK backend acceptance is distinct from research coverage.
