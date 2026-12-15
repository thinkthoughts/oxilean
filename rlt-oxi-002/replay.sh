#!/usr/bin/env bash
# RLT-OXI-002 — one consolidated independent replay, reusing installed, verified artifacts.
#
#   cd oxilean && git checkout <rlt-oxi-002 commit>      # see rlt-oxi-002/REPORT.md
#   LEAN_PREFIX=…  OXILEAN_VERIFY=…  NANODA=…  rlt-oxi-002/replay.sh OUT_DIR [FREEZE_DIR]
#
# Builds nothing that already exists: LEAN_PREFIX is a Lean v4.37.0-rc1 installation (bin/lean,
# bin/leanexport, bin/leanc, lib/lean/libLeanExport.a), OXILEAN_VERIFY the installed oxilean-verify,
# NANODA the RLT-OXI-001 per-declaration Nanoda harness binary. Optional: LEAN_SOURCE_PREFIX (an existing
# source build of 0b77e129, for B-PREDICTION-001), RLT_CHECKOUT (thinkthoughts/rlt
# at 06763c72, else fetched), RV (thinkthoughts/rlt-rv at the rlt-oxi-002 commit recorded in
# REPORT.md, else fetched), FREEZE_DIR (output of acquire_vps_artifacts.sh, obligation A).
# Needs python3 >= 3.10 and git; no cargo, no network once RLT_CHECKOUT and RV are given. No AI model.
#
#   A  frozen VPS artifacts: verify FREEZE.sha256 and summarize exports.tsv (NOT_RUN without FREEZE_DIR)
#   B  ten RLT exports twice (byte determinism) and the Init export; compare with the R2 manifest
#      (official release), the RLT-OXI-001 developer reference and the recorded Init digests;
#      record which Lean installation produced them
#   C  rlt-rv correspondence tests (20) and a correspondence report of this machine's exports against
#      the committed R2 exports
#   D  registered comparison (OxiLean, Nanoda, Lean native) on corpus rlt-oxi-002/corpus-rlt-lean-r2;
#      matrix compared with the committed one and with RLT-OXI-001's R- rows
#   E  Init: independent constant inventory, both selections, upstream-selection replay (67,292 · 0 · 0
#      expected), four mutation kinds (+ the first-attempt broken-file observation)
#
# Exit 0 only if every required step passes; steps whose expectation is a research prediction
# (B: equality with R2) are NOTE, not FAIL, when they differ. OUT_DIR/steps.tsv records every step.
set -u
OUT=$(mkdir -p "$1" && cd "$1" && pwd); FREEZE=${2:-}
ROOT=$(git rev-parse --show-toplevel); cd "$ROOT"
HERE="$ROOT/rlt-oxi-002"; OLD="$ROOT/rlt-oxi-001"; EV="$HERE/evidence"
RLT_SDK_PIN=06763c72114953a9b1f2251b8e7d993aae9674a6
RV_COMMIT=$(python3 -c "import json;print(json.load(open('$EV/provenance.json'))['rlt_rv']['commit'])")
OLDCORPUS_SHA=$(python3 -c "import json;print(json.load(open('$EV/provenance.json'))['preserved']['rlt-oxi-001/corpus/corpus-rlt-lean.json'])")
STEPS="$OUT/steps.tsv"; : > "$STEPS"; req_fail=0
step() { printf '%s\t%s\t%s\n' "$1" "$2" "$3" >> "$STEPS"; echo "== $1: $2${3:+ — $3}"; }
required() { step "$1" "$2" "$3"; [ "$2" = PASS ] || req_fail=1; }
for v in LEAN_PREFIX OXILEAN_VERIFY NANODA; do
  [ -n "${!v:-}" ] || { echo "set $v (see the header of this script)" >&2; exit 64; }
done
LP=$(cd "$LEAN_PREFIX" && pwd); export PATH="$LP/bin:$PATH"
echo "RLT-OXI-002 replay → $OUT; harness $(git rev-parse HEAD)"
{ echo "lean $(lean --version)"; sha256sum "$LP/bin/lean" "$LP/bin/leanexport" "$OXILEAN_VERIFY" "$NANODA"; uname -srm; python3 --version; } > "$OUT/identities.txt" 2>&1

# ---- sources ---------------------------------------------------------------------------------
if [ -z "${RV:-}" ]; then
  RV="$OUT/rlt-rv"; git clone -q https://github.com/thinkthoughts/rlt-rv "$RV" && git -C "$RV" checkout -q "$RV_COMMIT"
fi
[ "$(git -C "$RV" rev-parse HEAD)" = "$RV_COMMIT" ] && required rlt-rv PASS "$RV_COMMIT" || required rlt-rv FAIL "RV is not at $RV_COMMIT"
if [ -z "${RLT_CHECKOUT:-}" ]; then
  RLT_CHECKOUT="$OUT/rlt"; git init -q "$RLT_CHECKOUT" && git -C "$RLT_CHECKOUT" fetch -q --depth 1 https://github.com/thinkthoughts/rlt "$RLT_SDK_PIN" \
    && git -C "$RLT_CHECKOUT" checkout -q FETCH_HEAD
fi
[ "$(git -C "$RLT_CHECKOUT" rev-parse HEAD)" = "$RLT_SDK_PIN" ] && required rlt-source PASS "$RLT_SDK_PIN" || required rlt-source FAIL "RLT_CHECKOUT is not at $RLT_SDK_PIN"
export PYTHONPATH="$RV/src"

[ "$(sha256sum "$OLD/corpus/corpus-rlt-lean.json" | cut -d' ' -f1)" = "$OLDCORPUS_SHA" ] \
  && required preserved-oxi-001 PASS "RLT-OXI-001 manifest unchanged" || required preserved-oxi-001 FAIL "RLT-OXI-001 manifest changed"
python3 -c "
import re,sys
rv='$RV'; src=lambda p: open(rv+'/'+p).read()
got=[re.search(r'^RLT_COMMIT = \"([0-9a-f]{40})\"', src('sdk/src/rlt_sdk/_pins.py'), re.M).group(1),
     re.search(r'^RLT_COMMIT = \"([0-9a-f]{40})\"', src('src/rlt_rv/formal/__init__.py'), re.M).group(1),
     re.search(r'^RLT_AUDIT_COMMIT = \"([0-9a-f]{40})\"', src('src/rlt_rv/compare/__init__.py'), re.M).group(1)]
sys.exit(0 if got==['06763c72114953a9b1f2251b8e7d993aae9674a6','58f1d40b3e07fb0e2681e5208da319a1f388a7ce','5b89f97a32f0628e5a810e3e47eb049352535107'] else 1)" \
  && required pins-preserved PASS "SDK 06763c72, RV-003 58f1d40b, RV-004 5b89f97a" || required pins-preserved FAIL "an RLT pin changed"

# ---- A ---------------------------------------------------------------------------------------
if [ -n "$FREEZE" ]; then
  (cd "$FREEZE" && sha256sum -c FREEZE.sha256 > "$OUT/A-freeze-check.txt" 2>&1) \
    && required A-freeze PASS "$(awk -F'\t' 'NR>1' "$FREEZE/exports.tsv" | wc -l) exports frozen; $(awk -F'\t' 'NR>1 && $5=="EQUAL"' "$FREEZE/exports.tsv" | wc -l) equal to R2, $(awk -F'\t' 'NR>1 && $4=="EQUAL"' "$FREEZE/exports.tsv" | wc -l) to the developer reference" \
    || required A-freeze FAIL "FREEZE.sha256 does not verify"
else
  step A-freeze NOT_RUN "no FREEZE_DIR: run rlt-oxi-002/acquire_vps_artifacts.sh first (original exports stay unrecovered)"
fi

# ---- B ---------------------------------------------------------------------------------------
FILES=$(python3 -c "import json;print(' '.join(e['path'].split(':')[1].replace('.ndjson','.lean') for e in json.load(open('$HERE/corpus/corpus-rlt-lean-r2.json'))['entries']))")
mkdir -p "$OUT/B"
for r in 1 2; do bash "$OLD/lean/export_rlt_lean.sh" "$LP" "$RLT_CHECKOUT" "$OUT/B/run$r" $FILES > "$OUT/B/run$r.log" 2>&1; done
python3 - "$OUT/B" "$HERE/corpus/corpus-rlt-lean-r2.json" "$OLD/corpus/corpus-rlt-lean.json" > "$OUT/B-exports.json" <<'PY'
import json, sys
b, r2p, refp = sys.argv[1:]
r2 = {e["id"][3:]: e for e in json.load(open(r2p))["entries"]}
ref = {e["id"][2:]: e["sha256"] for e in json.load(open(refp))["entries"]}
x1, x2 = (json.load(open(f"{b}/run{i}/exports.json")) for i in (1, 2))
rows = {}
for m, e in r2.items():
    a, c = x1.get("R-" + m, {}), x2.get("R-" + m, {})
    rows[m] = {"sha256": a.get("sha256"), "source_equal": a.get("source_sha256") == e["source_sha256"],
               "repeat_identical": a.get("sha256") == c.get("sha256"), "equal_r2": a.get("sha256") == e["sha256"],
               "equal_developer_reference": a.get("sha256") == ref[m]}
n = lambda k: sum(r[k] for r in rows.values())
print(json.dumps({"files": rows, "source_equal": n("source_equal"), "repeat_identical": n("repeat_identical"),
                  "equal_r2": n("equal_r2"), "equal_developer_reference": n("equal_developer_reference")}, indent=1))
PY
read -r SRC REP R2 REF < <(python3 -c "import json;d=json.load(open('$OUT/B-exports.json'));print(d['source_equal'],d['repeat_identical'],d['equal_r2'],d['equal_developer_reference'])")
[ "$SRC" = 10 ] && [ "$REP" = 10 ] && required B-exports PASS "10/10 sources equal, 10/10 repeated byte-identically" || required B-exports FAIL "sources $SRC/10, repeats $REP/10"
[ "$R2" = 10 ] && step B-r2-prediction PASS "10/10 exports equal to the R2 (official-release) exports" \
  || step B-r2-prediction NOTE "$R2/10 equal to R2, $REF/10 to the developer reference (see B-exports.json and identities.txt)"
ARGS=$(python3 -c "
import json
for e in json.load(open('$OLD/corpus/corpus-rlt-lean.json'))['entries']:
    print(e['id'] + '=$OUT/B/run1/' + e['id'][2:] + '.ndjson:' + e['sha256'])")
leanexport --export-mdata Init > "$OUT/B/Init.ndjson"
# Developer-digest reconstruction (B-PREDICTION/H-B1): only the meta lean.version replaced by "4.37.0".
python3 "$HERE/tools/header_reconstruct.py" "$OUT/B/recon" $ARGS \
    "Init=$OUT/B/Init.ndjson:ca3ef1d8b44737f8e158534462946bedb2988a539cf8da886a0d4602acd971d9" > "$OUT/B-reconstruction.log" 2>&1 \
  && step B-reconstruction PASS "11/11 developer digests reproduced by replacing only meta lean.version" \
  || step B-reconstruction NOTE "$(grep -c HASH_VERIFIED "$OUT/B-reconstruction.log")/11 developer digests reproduced (see B/recon/reconstruction.json)"
INIT=$(sha256sum "$OUT/B/Init.ndjson" | cut -d' ' -f1)
case $INIT in
  0d30787664ac9a1cbaa2251eace472be4e96750ab8bccf3786e833a2e085179a) step B-init PASS "Init export = official-release digest (VPS record, this study)";;
  ca3ef1d8b44737f8e158534462946bedb2988a539cf8da886a0d4602acd971d9) step B-init NOTE "Init export = developer source-build digest";;
  *) step B-init NOTE "Init export $INIT matches neither recorded digest";;
esac

if [ -n "${LEAN_SOURCE_PREFIX:-}" ]; then   # optional: an existing source build of 0b77e129 (B-PREDICTION-001)
  bash "$OLD/lean/export_rlt_lean.sh" "$LEAN_SOURCE_PREFIX" "$RLT_CHECKOUT" "$OUT/B/source" $FILES > "$OUT/B/source.log" 2>&1
  "$LEAN_SOURCE_PREFIX/bin/leanexport" --export-mdata Init > "$OUT/B/source/Init.ndjson"
  n=$(python3 -c "
import json, hashlib
ref = {e['id']: e['sha256'] for e in json.load(open('$OLD/corpus/corpus-rlt-lean.json'))['entries']}
got = json.load(open('$OUT/B/source/exports.json'))
k = sum(got.get(i, {}).get('sha256') == s for i, s in ref.items())
k += hashlib.sha256(open('$OUT/B/source/Init.ndjson', 'rb').read()).hexdigest() == 'ca3ef1d8b44737f8e158534462946bedb2988a539cf8da886a0d4602acd971d9'
print(k)")
  [ "$n" = 11 ] && step B-source PASS "source build regenerates 11/11 developer digests unedited" || step B-source NOTE "$n/11 developer digests from the source build"
else
  step B-source NOT_RUN "LEAN_SOURCE_PREFIX unset (optional: an existing source build of 0b77e129; nothing is built here)"
fi

# ---- C ---------------------------------------------------------------------------------------
(cd "$RV" && python3 -m unittest tests.test_declaration_correspondence) > "$OUT/C-tests.log" 2>&1 \
  && required C-tests PASS "$(tail -1 "$OUT/C-tests.log")" || required C-tests FAIL "see C-tests.log"
mkdir -p "$OUT/C/r2"; tar -xJf "$EV/exports/r2-official-release.tar.xz" -C "$OUT/C/r2"
cok=1; : > "$OUT/C-classes.tsv"
for f in $FILES; do m=${f%.lean}
  python3 -m rlt_rv.correspondence "$OUT/C/r2/$m.ndjson" "$OUT/B/run1/$m.ndjson" --out "$OUT/C/$m.json" 2> /dev/null || cok=0
  printf '%s\t%s\n' "$m" "$(python3 -c "import json;print(json.load(open('$OUT/C/$m.json'))['diagnosis']['class'])" 2>/dev/null)" >> "$OUT/C-classes.tsv"
done
[ $cok = 1 ] && required C-correspondence PASS "$(cut -f2 "$OUT/C-classes.tsv" | sort | uniq -c | tr '\n' ' ')" || required C-correspondence FAIL "an export was refused"

# ---- D ---------------------------------------------------------------------------------------
python3 -c "import json;n=json.load(open('$OUT/B/run1/native.json'));json.dump({'R2-'+k[2:]:v for k,v in n.items()},open('$OUT/native-r2.json','w'),indent=1,sort_keys=True)"
python3 "$OLD/tools/comparative.py" --registry "$OLD/registry/outcomes.json" --spec "$RV/spec/verification-outcomes.json" \
  --root rltlean2="$OUT/C/r2" --corpus "$HERE/corpus/corpus-rlt-lean-r2.json" --oxilean "$OXILEAN_VERIFY" --nanoda "$NANODA" \
  --lean-native "$OUT/native-r2.json" --out "$OUT/D" > "$OUT/D.log" 2>&1 \
  && required D-run PASS "registered comparison completed" || required D-run FAIL "see D.log"
cmp -s "$OUT/D/matrix.tsv" "$EV/D/matrix.tsv" && required D-matrix PASS "matrix.tsv byte-identical to evidence/D" \
  || required D-matrix FAIL "matrix differs from evidence/D/matrix.tsv"
python3 "$HERE/tools/matrix_rows.py" "$OLD/evidence/comparative/matrix.tsv" "$OUT/D/matrix.tsv" > "$OUT/D-historical.json" \
  && step D-historical PASS "$(python3 -c "import json;d=json.load(open('$OUT/D-historical.json'));print(d['rows_compared'],'rows,',d['differing_cells'],'differing cells against RLT-OXI-001 R- rows')")" \
  || step D-historical NOTE "see D-historical.json"

# ---- E ---------------------------------------------------------------------------------------
mkdir -p "$OUT/E" && cd "$OUT/E"
lean --run "$HERE/lean/ListConstants.lean" Init > constants.jsonl 2> constants.err
python3 "$HERE/tools/init_selection.py" constants.jsonl "$OUT/B/Init.ndjson" selection-leanexport.json > /dev/null
cp "$HERE/lean/ExportSelected.lean" . && lean -c ExportSelected.c ExportSelected.lean && leanc ExportSelected.c -o exportselected -lLeanExport \
  && ./exportselected upstream --export-mdata Init > Init-upstream.ndjson
python3 "$HERE/tools/init_selection.py" constants.jsonl Init-upstream.ndjson selection-upstream.json > /dev/null
python3 "$HERE/tools/e_check.py" "$EV/E" . > E-check.json && required E-selection PASS "$(python3 -c "import json;print(json.load(open('E-check.json'))['selection'])")" \
  || required E-selection FAIL "see E/E-check.json"
"$OXILEAN_VERIFY" --no-color --quiet --limits corpus --json init-upstream-replay.json Init-upstream.ndjson > init-upstream.out 2>&1
python3 -c "import json,sys;t=json.load(open('init-upstream-replay.json'))['totals'];sys.exit(0 if (t['verified'],t['unsupported'],t['rejected'])==(67292,0,0) else 1)" \
  && required E-replay PASS "67,292 verified · 0 unsupported · 0 rejected (upstream selection, pinned exporter)" || required E-replay FAIL "$(tail -1 init-upstream.out)"
python3 "$HERE/tools/init_mutations.py" Init-upstream.ndjson mut > /dev/null
mok=1
for m in M1-theorem-value M2-theorem-type M3-constructor-type M4-recursor-rule M1b-theorem-value M2b-theorem-type; do
  "$OXILEAN_VERIFY" --no-color --quiet --limits corpus --json "mut/$m.replay.json" "mut/$m.ndjson" > "mut/$m.out" 2>&1; echo "$m $?" >> mut/exits.txt
done
python3 "$HERE/tools/e_check.py" --mutations "$EV/E" mut > E-mutations.json && required E-mutations PASS "$(python3 -c "import json;print(json.load(open('E-mutations.json'))['summary'])")" \
  || required E-mutations FAIL "see E/E-mutations.json"
cd "$ROOT"

python3 -c "
import csv, json
rows = [dict(zip(('step', 'status', 'detail'), l.rstrip('\n').split('\t', 2))) for l in open('$STEPS')]
json.dump({'harness': '$(git rev-parse HEAD)', 'rlt_rv': '$RV_COMMIT', 'steps': rows, 'required_failed': $req_fail}, open('$OUT/replay-summary.json', 'w'), indent=1)"
[ $req_fail = 0 ] && echo "RLT-OXI-002 REPLAY: PASS (required steps)" || echo "RLT-OXI-002 REPLAY: FAIL"
exit $req_fail
