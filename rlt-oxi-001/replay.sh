#!/usr/bin/env bash
# RLT-OXI-001 — one consolidated independent replay.
#
#   git clone https://github.com/thinkthoughts/oxilean && cd oxilean
#   git checkout <rlt-oxi-001 commit>          # see rlt-oxi-001/REPRODUCTION.md
#   rlt-oxi-001/replay.sh OUT_DIR              # optional: LEAN_PREFIX=/path/to/lean-v4.37.0-rc1
#
# Re-derives every RLT-OXI-001 result from source on this machine and compares it with the
# evidence committed in rlt-oxi-001/evidence/. Needs: git, cargo/rustc 1.97.0, python3 >= 3.10,
# network access to github.com and crates.io (rlt-rv, rlt, nanoda_lib, crates). No AI model.
#
#   A  baseline: build oxilean-verify (--locked, RLT-generated Cargo.lock), provenance, TCB gates, tests
#   B  negative controls: regenerate (byte-identical to the registry), run at CLI and adapter level
#   S  the RLT-RV outcome specification (rlt-rv/verification-outcomes 1.0.0) and the report generator
#   C  registered comparison: OxiLean, Nanoda (and Lean) under that specification; identical matrix
#   D  rlt-rv adapter regression tests (with and without OxiLean)
#   E  SDK: tests with and without OxiLean, `rlt-sdk lean demo`; existing SDK pins unchanged
#   L  (with LEAN_PREFIX) RLT Lean replay artifacts: native check + export + comparison; Init replay
#
# Exit 0 only if every required step passes. OUT_DIR/replay-summary.json records each step.
set -u
OUT=$(mkdir -p "$1" && cd "$1" && pwd)
ROOT=$(git rev-parse --show-toplevel); cd "$ROOT"
HERE="$ROOT/rlt-oxi-001"; EV="$HERE/evidence"
RLT_RV_REPO=https://github.com/thinkthoughts/rlt-rv
RLT_RV_COMMIT=$(python3 -c "import json;print(json.load(open('$EV/provenance.json'))['repositories']['rlt-rv']['commit'])")
RLT_REPO=https://github.com/thinkthoughts/rlt
RLT_SDK_PIN=06763c72114953a9b1f2251b8e7d993aae9674a6
RLT_RV003_PIN=58f1d40b3e07fb0e2681e5208da319a1f388a7ce
RLT_RV004_PIN=5b89f97a32f0628e5a810e3e47eb049352535107
STEPS="$OUT/steps.tsv"; : > "$STEPS"
step() { echo "$1	$2	$3" >> "$STEPS"; echo "== $1: $2${3:+ — $3}"; }
req_fail=0
required() { step "$1" "$2" "$3"; [ "$2" = PASS ] || req_fail=1; }

echo "RLT-OXI-001 replay → $OUT"
echo "harness commit $(git rev-parse HEAD)"

# ---- sources -----------------------------------------------------------------------------
mkdir -p "$OUT/src"
if [ ! -d "$OUT/src/rlt-rv/.git" ]; then git clone -q "$RLT_RV_REPO" "$OUT/src/rlt-rv"; fi
git -C "$OUT/src/rlt-rv" fetch -q origin "$RLT_RV_COMMIT" 2>/dev/null || git -C "$OUT/src/rlt-rv" fetch -q origin rlt-oxi-001
git -C "$OUT/src/rlt-rv" checkout -q "$RLT_RV_COMMIT" && required sources-rlt-rv PASS "$RLT_RV_COMMIT" || required sources-rlt-rv FAIL "cannot check out $RLT_RV_COMMIT"
if [ ! -d "$OUT/src/rlt/.git" ]; then git init -q "$OUT/src/rlt" && git -C "$OUT/src/rlt" remote add origin "$RLT_REPO"; fi
pins_ok=1
for c in $RLT_SDK_PIN $RLT_RV003_PIN $RLT_RV004_PIN; do
  GIT_LFS_SKIP_SMUDGE=1 git -C "$OUT/src/rlt" fetch -q --depth=1 origin "$c" && git -C "$OUT/src/rlt" cat-file -e "$c^{commit}" || pins_ok=0
done
[ $pins_ok = 1 ] && required sources-rlt-pins PASS "RV-003 $RLT_RV003_PIN, RV-004 $RLT_RV004_PIN, SDK $RLT_SDK_PIN reachable" \
                 || required sources-rlt-pins FAIL "an RLT pin is unreachable"
RV="$OUT/src/rlt-rv"
python3 - "$RV" "$RLT_SDK_PIN" "$RLT_RV003_PIN" "$RLT_RV004_PIN" > "$OUT/pins.txt" <<'EOF' && required pins-preserved PASS "$(cat "$OUT/pins.txt")" || required pins-preserved FAIL "$(cat "$OUT/pins.txt")"
import re, sys
rv, sdk, rv3, rv4 = sys.argv[1:]
src = lambda p: open(f"{rv}/{p}").read()
got = {"sdk": re.search(r'^RLT_COMMIT = "([0-9a-f]{40})"', src("sdk/src/rlt_sdk/_pins.py"), re.M).group(1),
       "rv003": re.search(r'^RLT_COMMIT = "([0-9a-f]{40})"', src("src/rlt_rv/formal/__init__.py"), re.M).group(1),
       "rv004": re.search(r'^RLT_AUDIT_COMMIT = "([0-9a-f]{40})"', src("src/rlt_rv/compare/__init__.py"), re.M).group(1)}
want = {"sdk": sdk, "rv003": rv3, "rv004": rv4}
print("; ".join(f"{k} {got[k][:12]}" for k in got))
sys.exit(0 if got == want else 1)
EOF

# ---- A: baseline -------------------------------------------------------------------------
bash "$HERE/baseline.sh" "$OUT/a"
a=$?
EXE="$OUT/a/oxilean-verify"; PROV="$OUT/a/build-provenance.json"
[ $a -eq 0 ] && required A-baseline PASS "build, gates, tests (see $OUT/a/tests.json)" || required A-baseline FAIL "baseline.sh exit $a"
python3 - "$PROV" "$EV/build-provenance.json" > "$OUT/a/digest-compare.txt" <<'EOF'
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:])
keys = ["source_commit", "cargo_lock_sha256", "rust_toolchain", "version", "lean4export_commit", "tcb_closure"]
bad = [k for k in keys if a.get(k) != b.get(k)]
print("identity fields equal" if not bad else f"identity fields differ: {bad}")
print("executable digest " + ("IDENTICAL to the reference build" if a["executable_sha256"] == b["executable_sha256"]
      else f"differs from the reference ({a['executable_sha256'][:16]} vs {b['executable_sha256'][:16]}): reproducibility observation"))
sys.exit(1 if bad else 0)
EOF
[ $? -eq 0 ] && required A-identity PASS "$(tail -1 "$OUT/a/digest-compare.txt")" || required A-identity FAIL "$(head -1 "$OUT/a/digest-compare.txt")"
python3 - "$OUT/a/tests.json" "$EV/tests.json" <<'EOF' && required A-test-counts PASS "identical to the committed counts" || required A-test-counts FAIL "differ from the committed counts"
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:])
t = lambda d: {c: v["totals"] for c, v in d.items()}
print(json.dumps(t(a))); sys.exit(0 if t(a) == t(b) else 1)
EOF

# ---- environment for B-E -----------------------------------------------------------------
python3 -m venv "$OUT/venv" && . "$OUT/venv/bin/activate" && pip install -q -e "$RV" -e "$RV/sdk" > "$OUT/pip.log" 2>&1 \
  && required venv PASS "rlt-rv and rlt-sdk installed from $RLT_RV_COMMIT" || required venv FAIL "see $OUT/pip.log"
NANODA_DIR="$HERE/harness/nanoda-perdecl"
(cd "$NANODA_DIR" && CARGO_NET_GIT_FETCH_WITH_CLI=true cargo build --release --locked -q --target-dir "$OUT/nanoda-target") > "$OUT/nanoda-build.log" 2>&1 \
  && required nanoda-harness PASS "nanoda_lib 7aa17cf6 per-declaration harness built" || required nanoda-harness FAIL "see $OUT/nanoda-build.log"
NANODA="$OUT/nanoda-target/release/rlt-oxi-nanoda-perdecl"

# ---- B: controls ---------------------------------------------------------------------------
python3 "$HERE/tools/make_controls.py" "$ROOT" "$OUT/controls" > /dev/null
cmp -s "$OUT/controls/controls.json" "$EV/controls.json" && required B-controls-regenerated PASS "registry byte-identical" \
  || required B-controls-regenerated FAIL "regenerated registry differs from evidence/controls.json"
python3 "$HERE/tools/run_controls.py" --controls "$OUT/controls" --oxilean-root "$ROOT" --verify "$EXE" --provenance "$PROV" --out "$OUT/b" > "$OUT/b.log" 2>&1
[ $? -eq 0 ] && required B-expectations PASS "$(head -1 "$OUT/b.log")" || required B-expectations FAIL "$(cat "$OUT/b.log" | head -5 | tr '\n' ' ')"

# ---- spec: the RLT-RV outcome specification the evidence was produced under ------------------
python -c "from rlt_rv.outcomes import load_spec; s=load_spec('$RV/spec/verification-outcomes.json'); print(s.version, s.sha256)" > "$OUT/spec.txt" 2>&1 \
  && cmp -s "$RV/spec/verification-outcomes.json" "$EV/spec/verification-outcomes-1.0.0.json" \
  && required spec PASS "rlt-rv/verification-outcomes $(cat "$OUT/spec.txt"), identical to evidence/spec" \
  || required spec FAIL "$(cat "$OUT/spec.txt")"
python -m rlt_rv.outcome_report "$EV/comparative/disagreements.json" --out "$OUT/report-from-evidence.md" \
  && cmp -s "$OUT/report-from-evidence.md" "$EV/comparative/report.md" \
  && required report-generator PASS "evidence/comparative/report.md regenerated byte-identical under its recorded spec" \
  || required report-generator FAIL "report regenerated from the evidence differs or was refused"

# ---- C: registered comparison (rlt-rv/verification-outcomes 1.0.0) --------------------------------
CMP_ARGS="--registry $HERE/registry/outcomes.json --spec $RV/spec/verification-outcomes.json --root oxilean=$ROOT --root controls=$OUT/controls --oxilean $EXE --nanoda $NANODA"
python3 "$HERE/tools/comparative.py" $CMP_ARGS --corpus "$HERE/corpus/corpus.json" --out "$OUT/c" > "$OUT/c.log" 2>&1
grep -v '^R-' "$EV/comparative/matrix.tsv" > "$OUT/c/expected-without-lean.tsv"
cmp -s "$OUT/c/matrix.tsv" "$OUT/c/expected-without-lean.tsv" \
  && required C-matrix PASS "48 entries: matrix.tsv identical to evidence ($(tail -1 "$OUT/c.log"))" \
  || { diff "$OUT/c/expected-without-lean.tsv" "$OUT/c/matrix.tsv" > "$OUT/c/matrix.diff"; required C-matrix FAIL "differs from evidence (see $OUT/c/matrix.diff)"; }

# ---- D/E: tests and demo -------------------------------------------------------------------
export RLT_SDK_OXILEAN_VERIFY="$EXE" RLT_SDK_OXILEAN_PROVENANCE="$PROV" RLT_SDK_NANODA_PERDECL="$NANODA"
(cd "$RV" && python -m unittest tests.test_oxilean_backend) > "$OUT/d-with.log" 2>&1 \
  && required D-adapter-tests PASS "$(grep -E '^Ran' "$OUT/d-with.log") with OxiLean" || required D-adapter-tests FAIL "see $OUT/d-with.log"
(cd "$RV" && python -m unittest discover -s sdk/tests -t sdk/tests) > "$OUT/e-with.log" 2>&1 \
  && required E-sdk-tests-with PASS "$(grep -E '^Ran' "$OUT/e-with.log")" || required E-sdk-tests-with FAIL "see $OUT/e-with.log"
rlt-sdk lean demo > "$OUT/e-demo.log" 2>&1 && required E-demo PASS "all registered expectations met" || required E-demo FAIL "see $OUT/e-demo.log"
unset RLT_SDK_OXILEAN_VERIFY RLT_SDK_OXILEAN_PROVENANCE RLT_SDK_NANODA_PERDECL
(cd "$RV" && env PATH="$OUT/venv/bin:/usr/bin:/bin" python -m unittest tests.test_oxilean_backend) > "$OUT/d-without.log" 2>&1 \
  && required D-adapter-tests-without PASS "$(grep -E '^Ran|OK' "$OUT/d-without.log" | tr '\n' ' ')" || required D-adapter-tests-without FAIL "see $OUT/d-without.log"
(cd "$RV" && env PATH="$OUT/venv/bin:/usr/bin:/bin" python -m unittest discover -s sdk/tests -t sdk/tests) > "$OUT/e-without.log" 2>&1 \
  && required E-sdk-tests-without PASS "$(grep -E '^Ran|OK' "$OUT/e-without.log" | tr '\n' ' ') (OxiLean absent)" || required E-sdk-tests-without FAIL "see $OUT/e-without.log"
(cd "$RV" && env PATH="$OUT/venv/bin:/usr/bin:/bin" python -m unittest discover -s tests -t .) > "$OUT/d-full.log" 2>&1
step D-rlt-rv-full-suite "$( [ $? -eq 0 ] && echo PASS || echo NOTE )" "$(grep -E '^Ran|^OK|^FAILED' "$OUT/d-full.log" | tr '\n' ' ') (baseline environment notes in REPRODUCTION.md)"

# ---- L: Lean (optional) --------------------------------------------------------------------
if [ -n "${LEAN_PREFIX:-}" ] && [ -x "$LEAN_PREFIX/bin/lean" ]; then
  git -C "$OUT/src/rlt" checkout -q "$RLT_SDK_PIN"
  FILES=$(python3 -c "import json;print(' '.join(json.load(open('$EV/lean/selection.json'))['files']))")
  bash "$HERE/lean/export_rlt_lean.sh" "$LEAN_PREFIX" "$OUT/src/rlt" "$OUT/lean" $FILES > "$OUT/lean.log" 2>&1
  python3 "$HERE/tools/comparative.py" $CMP_ARGS --root rltlean="$OUT/lean" --corpus "$HERE/corpus/corpus.json" \
    --corpus "$HERE/corpus/corpus-rlt-lean.json" --lean-native "$OUT/lean/native.json" --out "$OUT/c-lean" > "$OUT/c-lean.log" 2>&1
  cmp -s "$OUT/c-lean/matrix.tsv" "$EV/comparative/matrix.tsv" && step L-rlt-lean PASS "native checks, exports and the full matrix identical" \
    || step L-rlt-lean NOTE "differs from evidence (export digests depend on the exact Lean build; see $OUT/c-lean.log)"
  bash "$HERE/lean/init_replay.sh" "$LEAN_PREFIX" "$EXE" "$OUT/init" > "$OUT/init.log" 2>&1
  step L-init NOTE "$(tail -1 "$OUT/init.log")"
else
  step L-rlt-lean SKIPPED "set LEAN_PREFIX to a Lean v4.37.0-rc1 installation (bin/lean, bin/leanexport)"
fi

python3 - "$STEPS" "$OUT/replay-summary.json" "$req_fail" "$(git rev-parse HEAD)" "$RLT_RV_COMMIT" <<'EOF'
import json, sys
rows = [l.rstrip("\n").split("\t") for l in open(sys.argv[1]) if l.strip()]
doc = {"format": "rlt-oxi-001/replay/1", "harness_commit": sys.argv[4], "rlt_rv_commit": sys.argv[5],
       "steps": [{"step": r[0], "status": r[1], "detail": r[2] if len(r) > 2 else ""} for r in rows],
       "result": "PASS" if sys.argv[3] == "0" else "FAIL"}
json.dump(doc, open(sys.argv[2], "w"), indent=1)
print(f"REPLAY {doc['result']}: {sum(s['status'] == 'PASS' for s in doc['steps'])} pass, "
      f"{sum(s['status'] == 'FAIL' for s in doc['steps'])} fail, "
      f"{sum(s['status'] not in ('PASS', 'FAIL') for s in doc['steps'])} note/skipped")
EOF
exit $req_fail
