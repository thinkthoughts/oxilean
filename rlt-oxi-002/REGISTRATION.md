# RLT-OXI-002 — Export reproducibility and declaration correspondence

Registered 2026-12-14 before new implementation. Historical harness 201c32c46c40b1ba6addfac17a3ed7800316254c; independent record fb610ffe3c2b3228f0ce064af50f89efe50ba484. See ../rlt-oxi-001/INDEPENDENT-REPLAY.md.

## Questions and registered obligations

A. Recover the original raw exports, checking their historical hashes. If unavailable, explicitly record NOT_RUN for direct comparison; regeneration is not recovery. Freeze the VPS artifacts before analysis and retain raw exports or retrievable content-addressed archives.

B. Investigate cross-environment differences using pinned sources, Lean/exporter binaries and hashes, build inputs, module lists, environment and repeated exports. Separate observed differences from hypotheses. Do not claim serialization-only differences without structural evidence.

C. Define correspondence at separate levels: source bytes; export bytes; named declaration and kind; statement structure; proof/body structure; dependency closure; axiom identity; native verification results. Define any canonicalization algorithm and limitations before use. Reject malformed input, missing declarations and ambiguous identities. Test index renumbering/order differences separately from changed statement, proof, dependency and axiom controls. No digest alone constitutes verification or mathematical equivalence.

D. Register new corpus manifests with explicit new identities before checking them. Preserve the old manifest and its strict digest gate. Use pinned OxiLean and Nanoda with the same new export bytes; native Lean source checks are a distinct observation, not same-export replay. Report native verdicts, closure status, coverage, resource bounds and all disagreements under the existing versioned outcome specification. Missing evidence is never PASS. Compare outcomes with the historical matrix only within justified correspondence scope.

E. Reconcile Init count: independently observed 61002 verified, 0 unsupported, 0 rejected; upstream reported 67292. Audit exporter selection, safe constants, dependency closure, record types and counting rules, exact upstream version/command and expected manifest if available. Do not interpret the difference as rejected proofs. Run bounded negative controls and the full asserting gate only if its genuine registered inputs are available. Upstream 59710 mutation comparisons are not a required deliverable.

F. Package reusable correspondence methods for RLT-RV where appropriate; no mandatory new SDK dependencies or pin changes. Keep exploratory results separate from registered runs. Produce machine-readable evidence, reproducible commands, checksums, tests, report and limitations. Explicitly distinguish PASS, FAIL, UNSUPPORTED, TIMEOUT, ERROR, NOT_RUN under spec 1.0.0; separate research obligation status from declaration outcomes.

## Acceptance and constraints

Preserve historical OXI-001 evidence, all three RLT pins, RV-004 digest and RV-005 SDK acceptance. New work on rlt-oxi-002; any RV changes on separate branch from a documented accepted baseline. No default-branch merge, upstream PR, package publication or destructive VPS cleanup. Use existing VPS artifacts via operator-provided access only; do not assume access to developer-session files or VPS. Report missing original artifacts, incomplete scope and unresolved causes explicitly. Completion of the study requires honest disposition of each obligation, not successful resolution of every hypothesis. Deliver a consolidated independent replay command that avoids unnecessary rebuilds.

RLT software release is not contingent on full OXI-002 research resolution.
