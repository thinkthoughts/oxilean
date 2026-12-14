#!/usr/bin/env bash
# RLT-OXI-001: native Lean checks and lean4export exports of RLT's Lean replay artifacts.
#
# Usage: export_rlt_lean.sh LEAN_PREFIX RLT_CHECKOUT OUT_DIR FILE.lean...
#   LEAN_PREFIX  a Lean v4.37.0-rc1 installation (bin/lean, bin/leanexport, lib/lean)
#   RLT_CHECKOUT thinkthoughts/rlt at the SDK pin 06763c72114953a9b1f2251b8e7d993aae9674a6
#
# For each file: `lean FILE` (native source check: elaboration + kernel; timed), then
# `lean -o` and `leanexport MODULE -- <the module's theorems>` (export of the theorems and
# their dependency closure). Writes OUT/<Module>.ndjson, OUT/native.json, OUT/exports.json.
# RLT's files are registered for Lean v4.34.0-rc2 (lean/lean-toolchain); this stage uses
# v4.37.0-rc1, the toolchain of OxiLean's pinned exporter, and records the difference.
set -u
LP=$(cd "$1" && pwd); RLT=$(cd "$2" && pwd); OUT=$(mkdir -p "$3" && cd "$3" && pwd); shift 3
HERE=$(cd "$(dirname "$0")" && pwd)
LEAN="$LP/bin/lean"; LEX="$LP/bin/leanexport"; export PATH="$LP/bin:$PATH"
WORK="$OUT/build"; mkdir -p "$WORK"
echo '{}' > "$OUT/native.json"; echo '{}' > "$OUT/exports.json"
for f in "$@"; do
  m=$(basename "$f" .lean)
  cp "$RLT/lean/$f" "$WORK/$m.lean"
  python3 "$HERE/../tools/measure.py" "$OUT/$m.native.res.json" "$LEAN" "$WORK/$m.lean" > "$OUT/$m.native.log" 2>&1
  nat=$?
  (cd "$WORK" && "$LEAN" -o "$m.olean" "$m.lean" > /dev/null 2>&1)
  LEAN_PATH="$WORK" "$LEAN" --run "$HERE/ListDecls.lean" "$m" > "$OUT/$m.decls.txt" 2> "$OUT/$m.decls.err"
  mapfile -t THMS < <(awk '$1=="thm"{print $2}' "$OUT/$m.decls.txt")
  thms="${THMS[*]:-}"
  if [ "${#THMS[@]}" -gt 0 ]; then  # names passed as separate arguments (some hold quotes)
    LEAN_PATH="$WORK" python3 "$HERE/../tools/measure.py" "$OUT/$m.export.res.json" \
      "$LEX" "$m" -- "${THMS[@]}" > "$OUT/$m.ndjson" 2> "$OUT/$m.export.err"
  fi
  python3 - "$OUT" "$m" "$nat" "$RLT/lean/$f" <<'PY'
import hashlib, json, sys
out, m, nat, src = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
decls = [l.split(None, 1) for l in open(f"{out}/{m}.decls.txt").read().splitlines() if l.strip()]
res = json.load(open(f"{out}/{m}.native.res.json"))
n = json.load(open(f"{out}/native.json"))
n[f"R-{m}"] = {"module": m, "source_sha256": sha(src), "exit_code": nat, "wall_s": res["wall_s"],
               "max_rss_kib": res["max_rss_kib"], "declarations": sorted(d[1] for d in decls),
               "theorems": sorted(d[1] for d in decls if d[0] == "thm")}
json.dump(n, open(f"{out}/native.json", "w"), indent=1, sort_keys=True)
import os
if os.path.exists(f"{out}/{m}.ndjson") and os.path.getsize(f"{out}/{m}.ndjson") > 0:
    e = json.load(open(f"{out}/exports.json"))
    e[f"R-{m}"] = {"path": f"rltlean:{m}.ndjson", "sha256": sha(f"{out}/{m}.ndjson"), "source_sha256": sha(src)}
    json.dump(e, open(f"{out}/exports.json", "w"), indent=1, sort_keys=True)
PY
  echo "$m native=$nat theorems=$(echo $thms | wc -w) export=$( [ -s "$OUT/$m.ndjson" ] && wc -l < "$OUT/$m.ndjson" || echo none)"
done
