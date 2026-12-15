#!/usr/bin/env bash
# RLT-NANODA-001 — one consolidated independent replay.
#
#   cd oxilean && git checkout <rlt-nanoda-001 commit>          # see rlt-nanoda-001/REPORT.md
#   LEAN_PREFIX=…  OXILEAN_VERIFY=…  RV=…  rlt-nanoda-001/replay.sh OUT_DIR
#
# Needs: git, cargo/rustc 1.97.0, python3 >= 3.10, network to github.com and crates.io (nanoda_lib and
# its crates; nothing else). LEAN_PREFIX: Lean v4.37.0-rc1 (bin/lean, bin/leanchecker, bin/leanexport);
# OXILEAN_VERIFY: the installed oxilean-verify; RV: thinkthoughts/rlt-rv checkout containing
# rlt_rv.backends (e.g. rlt-oxi-002 at 8af8d0f). Optional NANODA_HARNESS: an existing RLT-OXI-001
# harness binary (else built here, --locked). Builds Nanoda itself (about 20 s per revision). No AI model.
#
#   S2  native nanoda_bin at the pin on the original fixture (outside all RLT code)
#   S1  RLT harness on the same fixture (rows 30-32)
#   S3  checker-thread stacks 8, 32, 256, 512, 1024 MiB, native and harness
#   S4  current upstream master and branch early_pirrel2
#   S5  bisect: parent of 8e02a15 and 8e02a15
#   S6  minimal reproducer: Lean source check, export digest, OxiLean, Nanoda native and harness on the same bytes
#   S8  candidate patch: git am onto the pin (tree digest), upstream test suite (59 pass), tests without the fix
#       (5 fail, 54 pass), patched native on all exports, patched harness on the RLT corpora (3 rows change)
#
# Exit 0 only if every required step matches its registered expectation. OUT_DIR/steps.tsv records each step.
set -u
OUT=$(mkdir -p "$1" && cd "$1" && pwd)
ROOT=$(git rev-parse --show-toplevel); cd "$ROOT"
HERE="$ROOT/rlt-nanoda-001"; RUN="python3 $HERE/tools/run_case.py"
PIN=7aa17cf6d5aca6a298db935f5a317076db2d1e25; PARENT=f58f2f6d535e189a40fcb02ede8eb95f97a92d37
REGRESS=8e02a15296e9ebfee247c160e58a73f2946829f1; BRANCH=4a606f03ca58b4da4e2d4ed7005faf8dd212e240
PATCHED_TREE=7fa75d0c7ee002e5c472e831088308d71f6d14aa
FX="$ROOT/tests/fixtures/lean4export/ProjRecIndexed.ndjson"; RP="$HERE/reproducer"
STEPS="$OUT/steps.tsv"; : > "$STEPS"; fail=0
step() { printf '%s\t%s\t%s\n' "$1" "$2" "$3" >> "$STEPS"; echo "== $1: $2${3:+ — $3}"; [ "$2" = PASS ] || [ "$2" = NOTE ] || fail=1; }
for v in LEAN_PREFIX OXILEAN_VERIFY RV; do [ -n "${!v:-}" ] || { echo "set $v" >&2; exit 64; }; done
export PATH="$LEAN_PREFIX/bin:$PATH"
EXPECTED="panic 101 src/tc.rs:499:59: called \`Option::unwrap()\` on a \`None\` value"
cls() { [ -f "$1" ] || { echo "MISSING $1"; return; }; python3 -c "import json,sys;r=json.load(open(sys.argv[1]));print(r['classification'],r['exit_code'],(r['panic_location'] or '').split(' panicked at ')[-1],r['panic_message'] or '')" "$1"; }

[ "$(sha256sum "$FX" | cut -d' ' -f1)" = 53905a2f589da6eccda8081eb04bd88794b2374e39fcb9c2d98a5f448c93b28b ] \
  && step fixture PASS "ProjRecIndexed.ndjson 53905a2f…" || step fixture FAIL "fixture digest differs"
{ rustc --version; cargo --version; lean --version; sha256sum "$OXILEAN_VERIFY"; uname -srm; } > "$OUT/identities.txt" 2>&1

# ---- Nanoda revisions ------------------------------------------------------------------------
N="$OUT/nanoda"; git init -q "$N" 2>/dev/null; git -C "$N" remote add origin https://github.com/ammkrn/nanoda_lib 2>/dev/null
git -C "$N" fetch -q origin "$PIN" "$PARENT" "$REGRESS" "$BRANCH" master
MASTER=$(git -C "$N" rev-parse FETCH_HEAD 2>/dev/null); MASTER=$(git ls-remote https://github.com/ammkrn/nanoda_lib refs/heads/master | cut -f1)
echo "upstream master $MASTER" >> "$OUT/identities.txt"
build() { # REV DIR [debug]
  [ -d "$2" ] || git -C "$N" worktree add -q "$2" "$1"
  (cd "$2" && cargo build --release --locked -q && if [ -n "${3:-}" ]; then cargo build --locked -q; fi) > "$2.build.log" 2>&1; }
for r in $PIN $PARENT $REGRESS $BRANCH; do build $r "$OUT/n-${r:0:7}" $([ $r = $PIN ] && echo debug); done
NB="$OUT/n-${PIN:0:7}/target/release/nanoda_bin"; [ -x "$NB" ] && step build PASS "nanoda_bin $(sha256sum "$NB" | cut -c1-16)…" || step build FAIL "see $OUT/n-*.build.log"

# ---- S2, S1, S3 --------------------------------------------------------------------------------
R="$OUT/runs"
$RUN --exe "$NB" --export "$FX" --stack-mib 512 --label S2-native-512 --out "$R" > /dev/null
$RUN --exe "$OUT/n-${PIN:0:7}/target/debug/nanoda_bin" --export "$FX" --stack-mib 512 --label S2-native-debug-512 --out "$R" > /dev/null
c=$(cls "$R/S2-native-512.json"); [ "$c" = "$EXPECTED" ] && step S2-native PASS "$c" || step S2-native FAIL "$c"
d=$(cls "$R/S2-native-debug-512.json"); [ "$d" = "$EXPECTED" ] && step S2-native-debug PASS "debug build: same panic; backtrace in runs/S2-native-debug-512.stderr" || step S2-native-debug FAIL "$d"
if [ -z "${NANODA_HARNESS:-}" ]; then
  (cd "$ROOT/rlt-oxi-001/harness/nanoda-perdecl" && CARGO_NET_GIT_FETCH_WITH_CLI=true cargo build --release --locked -q --target-dir "$OUT/harness-target") > "$OUT/harness.build.log" 2>&1
  NANODA_HARNESS="$OUT/harness-target/release/rlt-oxi-nanoda-perdecl"
fi
s3ok=1
for s in 8 32 256 512 1024; do
  $RUN --exe "$NB" --export "$FX" --stack-mib $s --label S3-native-$s --out "$R" > /dev/null
  $RUN --exe "$NANODA_HARNESS" --export "$FX" --stack-mib $s --label S3-harness-$s --out "$R" > /dev/null
  [ "$(cls "$R/S3-native-$s.json")" = "$EXPECTED" ] || s3ok=0
  python3 - "$R/S3-harness-$s.json" <<'PY' || s3ok=0
import json, sys
r = json.load(open(sys.argv[1]))
bad = {x["name"]: (x["verdict"], x["at"] or "") for x in r["harness_rows"] if x["verdict"] != "verified"}
ok = set(bad) == {"ProjRecIndexed.Tagged.val", "ProjRecIndexed.Tagged.tag"} and all(v == "error" and a.endswith("src/tc.rs:499") for v, a in bad.values())
ok = ok and r["exit_code"] == 1 and any(x["name"] == "ProjRecIndexed.proj_mk" and x["verdict"] == "verified" for x in r["harness_rows"])
sys.exit(0 if ok else 1)
PY
done
python3 -c "import json;r=json.load(open('$R/S3-harness-512.json'));print(len(r['harness_rows']))" > /dev/null
[ $s3ok = 1 ] && step S1-S3 PASS "harness rows 30-32 reproduced; identical native panic and harness rows at 8/32/256/512/1024 MiB" \
              || step S1-S3 FAIL "a stack size or harness row differs (see runs/)"

# ---- S4, S5 ------------------------------------------------------------------------------------
[ "$MASTER" = "$PIN" ] && step S4-master PASS "upstream master is still $PIN" || step S4-master NOTE "upstream master moved to $MASTER: rerun with it (expectation not registered)"
$RUN --exe "$OUT/n-${BRANCH:0:7}/target/release/nanoda_bin" --export "$FX" --stack-mib 512 --label S4-early_pirrel2 --out "$R" > /dev/null
[ "$(cls "$R/S4-early_pirrel2.json")" = "$EXPECTED" ] && step S4-branch PASS "early_pirrel2 panics identically" || step S4-branch NOTE "$(cls "$R/S4-early_pirrel2.json")"
$RUN --exe "$OUT/n-${PARENT:0:7}/target/release/nanoda_bin" --export "$FX" --stack-mib 512 --label S5-parent --out "$R" > /dev/null
$RUN --exe "$OUT/n-${REGRESS:0:7}/target/release/nanoda_bin" --export "$FX" --stack-mib 512 --label S5-8e02a15 --out "$R" > /dev/null
p=$(cls "$R/S5-parent.json"); q=$(cls "$R/S5-8e02a15.json")
[ "${p%% *}" = completed_ok ] && [ "$q" = "panic 101 src/tc.rs:440:59: called \`Option::unwrap()\` on a \`None\` value" ] && step S5-bisect PASS "parent: $p; 8e02a15: $q" || step S5-bisect FAIL "parent: $p; 8e02a15: $q"

# ---- S6 ----------------------------------------------------------------------------------------
W="$OUT/lean"; mkdir -p "$W"; s6=1
for m in IndexedProj IndexedProjParam; do
  cp "$RP/$m.lean" "$W/"
  (cd "$W" && lean -o $m.olean $m.lean && LEAN_PATH="$W:$LEAN_PREFIX/lib/lean" leanchecker $m) > "$W/$m.check.log" 2>&1 || s6=0
done
(cd "$W" && LEAN_PATH="$W" leanexport IndexedProj -- Idx.get > IndexedProj.ndjson && LEAN_PATH="$W" leanexport IndexedProj -- NoIdx.get > IndexedProj-control.ndjson \
   && LEAN_PATH="$W" leanexport IndexedProjParam -- Tagged.proj_mk > IndexedProjParam.ndjson)
[ $s6 = 1 ] && step S6-lean PASS "lean and leanchecker accept both sources" || step S6-lean FAIL "see lean/*.check.log"
eq=0; for f in IndexedProj IndexedProj-control IndexedProjParam; do cmp -s "$W/$f.ndjson" "$RP/$f.ndjson" && eq=$((eq+1)); done
[ $eq = 3 ] && step S6-export PASS "3/3 exports byte-identical to the committed reproducer" || step S6-export NOTE "$eq/3 identical (the committed bytes are used below either way)"
"$OXILEAN_VERIFY" --no-color --quiet "$RP/IndexedProj.ndjson" > "$OUT/S6-oxilean.txt" 2>&1 && ox=0 || ox=$?
$RUN --exe "$NB" --export "$RP/IndexedProj.ndjson" --stack-mib 32 --label S6-native --out "$R" > /dev/null
$RUN --exe "$NB" --export "$RP/IndexedProj-control.ndjson" --stack-mib 32 --label S6-native-control --out "$R" > /dev/null
$RUN --exe "$NANODA_HARNESS" --export "$RP/IndexedProj.ndjson" --stack-mib 512 --label S6-harness --out "$R" > /dev/null
[ $ox = 0 ] && [ "$(cls "$R/S6-native.json")" = "$EXPECTED" ] && [ "$(cls "$R/S6-native-control.json" | cut -d' ' -f1)" = completed_ok ] \
  && step S6-same-export PASS "same bytes c31f3d7f…: OxiLean verifies; native Nanoda panics at tc.rs:499:59; control passes" \
  || step S6-same-export FAIL "oxilean exit $ox; native $(cls "$R/S6-native.json")"

# ---- S8 ----------------------------------------------------------------------------------------
P="$OUT/n-patched"; git -C "$N" worktree add -q "$P" "$PIN" && (cd "$P" && git -c user.name=replay -c user.email=replay@localhost am -q "$HERE"/patch/0001-*.patch)
[ "$(git -C "$P" rev-parse HEAD^{tree})" = "$PATCHED_TREE" ] && step S8-patch PASS "applies to the pin; tree $PATCHED_TREE" || step S8-patch FAIL "tree differs"
(cd "$P" && cargo test --release --locked) > "$OUT/S8-tests-patched.log" 2>&1
grep -q "test result: ok. 59 passed; 0 failed" "$OUT/S8-tests-patched.log" && step S8-tests PASS "59 passed (54 existing + 5 new)" || step S8-tests FAIL "see S8-tests-patched.log"
T="$OUT/n-testsonly"; git -C "$N" worktree add -q "$T" "$PIN"; cp -r "$P/test_resources/ProjIndexed" "$T/test_resources/"; cp "$P/src/tests/util.rs" "$T/src/tests/util.rs"
(cd "$T" && cargo test --release --locked) > "$OUT/S8-tests-without-fix.log" 2>&1
grep -q "54 passed; 5 failed" "$OUT/S8-tests-without-fix.log" && step S8-tests-detect PASS "without the fix: 54 passed, the 5 new tests fail" || step S8-tests-detect FAIL "see S8-tests-without-fix.log"
(cd "$P" && cargo build --release --locked -q) > /dev/null 2>&1; NP="$P/target/release/nanoda_bin"; s8=1
for f in "$FX" "$RP/IndexedProj.ndjson" "$RP/IndexedProjParam.ndjson" "$RP/IndexedProj-control.ndjson"; do
  $RUN --exe "$NP" --export "$f" --stack-mib 512 --label "S8-patched-$(basename "$f" .ndjson)" --out "$R" > /dev/null
  [ "$(cls "$R/S8-patched-$(basename "$f" .ndjson).json" | cut -d' ' -f1)" = completed_ok ] || s8=0
done
for f in "$RP"/negatives/*.ndjson; do b=$(basename "$f" .ndjson)
  $RUN --exe "$NP" --export "$f" --stack-mib 512 --label "S8-patched-$b" --out "$R" > /dev/null
  m=$(cls "$R/S8-patched-$b.json"); case "$m" in panic*"Invalid projection"*|panic*"Ran out of constructor telescope getting field"*) ;; *) s8=0;; esac
  "$OXILEAN_VERIFY" --no-color --quiet "$f" > /dev/null 2>&1; [ $? = 1 ] || s8=0
done
[ $s8 = 1 ] && step S8-native PASS "patched: fixture and positives check; N1-N3 rejected with explicit messages (OxiLean rejects them too)" || step S8-native FAIL "see runs/S8-patched-*"
H="$OUT/harness-patched"; cp -r "$ROOT/rlt-oxi-001/harness/nanoda-perdecl" "$H"
printf '\n[patch."https://github.com/ammkrn/nanoda_lib"]\nnanoda_lib = { path = "%s" }\n' "$P" >> "$H/Cargo.toml"
(cd "$H" && cargo build --release -q --target-dir "$OUT/harness-patched-target") > "$OUT/harness-patched.build.log" 2>&1
HP="$OUT/harness-patched-target/release/rlt-oxi-nanoda-perdecl"
python3 "$ROOT/rlt-oxi-001/tools/make_controls.py" "$ROOT" "$OUT/controls" > /dev/null
for v in pinned patched; do H2=$([ $v = pinned ] && echo "$NANODA_HARNESS" || echo "$HP")
  PYTHONPATH="$RV/src" python3 "$ROOT/rlt-oxi-001/tools/comparative.py" --registry "$ROOT/rlt-oxi-001/registry/outcomes.json" \
    --spec "$RV/spec/verification-outcomes.json" --root oxilean="$ROOT" --root controls="$OUT/controls" \
    --corpus "$ROOT/rlt-oxi-001/corpus/corpus.json" --oxilean "$OXILEAN_VERIFY" --nanoda "$H2" --out "$OUT/corpus-$v" > "$OUT/corpus-$v.log" 2>&1
done
cmp -s "$OUT/corpus-patched/matrix.tsv" "$HERE/evidence/corpus/historical-patched-harness.matrix.tsv" \
  && step S8-corpus PASS "patched harness matrix byte-identical to evidence (only the three ProjRecIndexed rows differ from the pinned harness)" \
  || step S8-corpus NOTE "patched matrix differs from evidence/corpus (inspect; may reflect a different oxilean-verify build)"
python3 - "$OUT/corpus-pinned/matrix.tsv" "$OUT/corpus-patched/matrix.tsv" > "$OUT/S8-corpus-diff.json" <<'PY'
import csv, json, sys
k = lambda r: (r["entry"], r["record"])
a = {k(r): r for r in csv.DictReader(open(sys.argv[1]), delimiter="\t")}
b = {k(r): r for r in csv.DictReader(open(sys.argv[2]), delimiter="\t")}
d = [x for x in a if a[x] != b.get(x)]
print(json.dumps({"rows": len(a), "differing": sorted(map(list, d))}, indent=1))
sys.exit(0 if sorted(d) == [("U-ProjRecIndexed", "ProjRecIndexed.Tagged.tag"), ("U-ProjRecIndexed", "ProjRecIndexed.Tagged.val"),
                            ("U-ProjRecIndexed", "ProjRecIndexed.proj_mk")] and set(a) == set(b) else 1)
PY
[ $? = 0 ] && step S8-corpus-diff PASS "exactly the three ProjRecIndexed rows change (pinned vs patched harness, this machine)" || step S8-corpus-diff FAIL "see S8-corpus-diff.json"

[ $fail = 0 ] && echo "RLT-NANODA-001 REPLAY: PASS" || echo "RLT-NANODA-001 REPLAY: FAIL"
exit $fail
