Outcome specification: `rlt-rv/verification-outcomes` 1.0.0 (SHA-256 `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c`)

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
