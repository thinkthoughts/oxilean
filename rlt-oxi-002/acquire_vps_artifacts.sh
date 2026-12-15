#!/bin/sh
# RLT-OXI-002 obligation A: freeze the RLT-OXI-001 VPS artifacts before any analysis. Non-destructive.
#
#   sh rlt-oxi-002/acquire_vps_artifacts.sh [WORKSPACE] [OUT_DIR]
#
# WORKSPACE defaults to the first ~/rlt-oxi-001.* directory (the record names ~/rlt-oxi-001.Mf6ZB5);
# OUT_DIR defaults to ~/rlt-oxi-002-freeze and must not exist yet. Reads, never moves or deletes.
# Writes: workspace.sha256 (every file, sorted), logs.sha256 (the operator logs named in
# rlt-oxi-001/INDEPENDENT-REPLAY.md), identities.txt, exports.tsv (every *.ndjson with SHA-256,
# size and its comparison with the developer reference and with this study's R2 exports),
# workspace.tar.gz (the workspace and the logs), FREEZE.sha256 (digests of the above).
# Hand OUT_DIR (or at least everything except workspace.tar.gz) to the study; the archive is
# the retrievable content-addressed copy (its SHA-256 is in FREEZE.sha256).
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
WS=${1:-}
if [ -z "$WS" ]; then
  for d in "$HOME"/rlt-oxi-001.*; do [ -d "$d" ] && WS=$d && break; done
fi
[ -n "$WS" ] && [ -d "$WS" ] || { echo "acquire: no RLT-OXI-001 workspace found (pass its path)" >&2; exit 2; }
OUT=${2:-$HOME/rlt-oxi-002-freeze}
[ ! -e "$OUT" ] || { echo "acquire: $OUT exists; choose a new directory (nothing is overwritten)" >&2; exit 2; }
mkdir -p "$OUT"
WS=$(cd "$WS" && pwd)

(cd "$WS" && find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$OUT/workspace.sha256"
LOGS=""
for l in rlt-oxi-001.log rlt-oxi-001-lean.log rlt-oxi-001-lean-diagnostic.log rlt-oxi-001-export-repeat.log \
         rlt-sdk-permanent-install.log; do
  if [ -f "$HOME/$l" ]; then sha256sum "$HOME/$l"; LOGS="$LOGS $l"; else echo "MISSING  $HOME/$l"; fi
done > "$OUT/logs.sha256"

{
  echo "date            $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "workspace       $WS"
  echo "host            $(uname -srm)"
  grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release 2>/dev/null || true
  echo "python          $(python3 --version 2>&1)"
  for x in lean leanexport; do
    p=$(command -v "$x" 2>/dev/null || true)
    [ -n "${LEAN_PREFIX:-}" ] && [ -x "$LEAN_PREFIX/bin/$x" ] && p="$LEAN_PREFIX/bin/$x"
    if [ -n "$p" ]; then echo "$x $(sha256sum "$p" | cut -d' ' -f1) $p"; else echo "$x NOT FOUND (set LEAN_PREFIX)"; fi
  done
  [ -n "${LEAN_PREFIX:-}" ] && "$LEAN_PREFIX/bin/lean" --version 2>/dev/null || true
  # How was Lean obtained? Release tarballs ship bin/leanexport beside bin/lean and record no build tree.
  [ -n "${LEAN_PREFIX:-}" ] && ls -la "$LEAN_PREFIX" 2>/dev/null | head -20 || true
  for x in oxilean-verify; do p=$(command -v $x 2>/dev/null || true); [ -n "$p" ] && echo "$x $(sha256sum "$p" | cut -d' ' -f1) $p"; done
} > "$OUT/identities.txt" 2>&1

python3 - "$WS" "$OUT/exports.tsv" "$HERE/../rlt-oxi-001/corpus/corpus-rlt-lean.json" \
         "$HERE/corpus/corpus-rlt-lean-r2.json" <<'PY'
import hashlib, json, os, sys
ws, out, ref_p, r2_p = sys.argv[1:5]
ref = {e["id"].split("-", 1)[1] + ".ndjson": e["sha256"] for e in json.load(open(ref_p))["entries"]}
r2 = {e["id"].split("-", 1)[1] + ".ndjson": e["sha256"] for e in json.load(open(r2_p))["entries"]}
known = {"0d30787664ac9a1cbaa2251eace472be4e96750ab8bccf3786e833a2e085179a": "Init (official-release leanexport; VPS record)",
         "ca3ef1d8b44737f8e158534462946bedb2988a539cf8da886a0d4602acd971d9": "Init (developer source build)"}
rows = ["path\tbytes\tsha256\tdeveloper_reference\tr2_official_release\tknown"]
for d, _, fs in os.walk(ws):
    for f in sorted(fs):
        if not f.endswith(".ndjson"):
            continue
        p = os.path.join(d, f)
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for b in iter(lambda: fh.read(1 << 20), b""):
                h.update(b)
        s = h.hexdigest()
        cmp = lambda table: ("-" if f not in table else ("EQUAL" if table[f] == s else "DIFFERENT"))
        rows.append(f"{os.path.relpath(p, ws)}\t{os.path.getsize(p)}\t{s}\t{cmp(ref)}\t{cmp(r2)}\t{known.get(s, '')}")
open(out, "w").write("\n".join(sorted(rows[1:], key=lambda r: r.split('\t')[0])).join([rows[0] + "\n", "\n"]))
print(f"{len(rows) - 1} exports inventoried")
PY

tar -C "$HOME" -czf "$OUT/workspace.tar.gz" "$(basename "$WS")" $LOGS
(cd "$OUT" && sha256sum workspace.sha256 logs.sha256 identities.txt exports.tsv workspace.tar.gz) > "$OUT/FREEZE.sha256"
echo "frozen into $OUT:"; cat "$OUT/FREEZE.sha256"
echo "export comparison: $(awk -F'\t' 'NR>1 && $5=="EQUAL"' "$OUT/exports.tsv" | wc -l) equal to R2 (official release), $(awk -F'\t' 'NR>1 && $4=="EQUAL"' "$OUT/exports.tsv" | wc -l) equal to the developer reference"
