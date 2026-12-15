# B-PREDICTION-001 (registered before the observation)

Registered 2026-12-14, while the source build of Lean v4.37.0-rc1 (`0b77e129`, `cmake --preset release`,
static libuv v1.51.0 `5152db2c`) is still compiling stage 1, i.e. before its `bin/leanexport` exists.

Observation that motivates it (this study, official release `lean-4.37.0-rc1-linux.tar.zst`,
SHA-256 `2e1bbb83…`): replacing, in the first (meta) line of each official-release export, the field
`"version":"4.37.0-rc1"` by `"version":"4.37.0"` and changing nothing else yields files whose SHA-256
equals the RLT-OXI-001 developer reference for all 10 registered RLT exports (corpus-rlt-lean.json)
and for the developer Init export (`ca3ef1d8…`).

Mechanism hypothesised from Lean's source at that commit (`src/CMakeLists.txt` lines 13–19):
`LEAN_VERSION_IS_RELEASE 1` and an empty `LEAN_SPECIAL_VERSION_DESC` make a plain source build report
`4.37.0`; the release build supplies the descriptor `rc1` (`4.37.0-rc1`). LeanExport writes
`Lean.versionString` into the meta line.

Prediction: the stage-1 `bin/leanexport` of this source build writes `"version":"4.37.0"` with githash
`0b77e12952ad39077d80d8bd6b66d601f225c321`, and its exports of the 10 RLT files and of Init are
byte-identical to the RLT-OXI-001 developer reference digests, without any edit.
Falsified if any of the 11 digests differs.
