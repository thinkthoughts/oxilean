#!/usr/bin/env bash
# RLT-OXI-001: reproduce upstream's documented Init result with the pinned exporter.
#
# Usage: init_replay.sh LEAN_PREFIX OXILEAN_VERIFY OUT_DIR
#
# Exports every safe constant of `Init` with metadata (`leanexport --export-mdata Init`, the
# bundled exporter of Lean v4.37.0-rc1) and replays it with `oxilean-verify --limits corpus`.
# Upstream documents (crates/oxilean-verify/README.md, 2026-12-06):
#   "the full safe Init export (every safe constant, with mdata) 67,292 verified · 0 unsupported · 0 rejected".
# This is a reproduction of that reported result, distinct from the asserting replay_gate test
# (which also needs upstream's expected-replay file from tools/lean-library-dump).
set -u
LP=$(cd "$1" && pwd); V=$2; export PATH="$LP/bin:$PATH"; OUT=$(mkdir -p "$3" && cd "$3" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
python3 "$HERE/../tools/measure.py" "$OUT/init-export.res.json" sh -c "\"$LP/bin/leanexport\" --export-mdata Init > \"$OUT/Init.ndjson\""
python3 "$HERE/../tools/measure.py" "$OUT/init-replay.res.json" "$V" --no-color --quiet --limits corpus --json "$OUT/init-replay.json" "$OUT/Init.ndjson"
code=$?
python3 - "$OUT" "$code" <<'PY'
import hashlib, json, sys
out, code = sys.argv[1], int(sys.argv[2])
r = json.load(open(f"{out}/init-replay.json"))
t = r["totals"]
doc = {"export_sha256": hashlib.sha256(open(f"{out}/Init.ndjson", "rb").read()).hexdigest(),
       "export_lean": r["pins"]["file_lean_version"], "export_githash": r["pins"]["file_lean_githash"],
       "observed": [t["verified"], t["unsupported"], t["rejected"]], "documented": [67292, 0, 0], "exit_code": code,
       "export_resources": json.load(open(f"{out}/init-export.res.json")),
       "replay_resources": json.load(open(f"{out}/init-replay.res.json")),
       "unsupported_features": r["unsupported_features"], "rejected": r["rejected"][:20]}
doc["reproduced"] = doc["observed"] == doc["documented"] and code == 0
json.dump(doc, open(f"{out}/init-replay-summary.json", "w"), indent=1)
print(f"Init: observed {doc['observed']}, documented {doc['documented']}, reproduced={doc['reproduced']}")
PY
