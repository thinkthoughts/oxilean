#!/usr/bin/env python3
"""A deliberately misbehaving stand-in for oxilean-verify (RLT-OXI-001 report controls).

It runs the real executable (RLT_OXI_REAL_VERIFY) and then damages its JSON report or its
exit status in one registered way (RLT_OXI_FAKE_MODE). The RLT adapter must refuse every
damaged report (INVALID) or, for runs that never finish, stay UNRESOLVED. One mode,
`forge-consistent`, forges a verdict *consistently*; no report-level check can see it, and
it documents the adapter's trust boundary (an engine's kernel verdict is trusted evidence;
independent engines are the check on it).
"""

import json
import os
import subprocess
import sys
import time

real = os.environ["RLT_OXI_REAL_VERIFY"]
mode = os.environ.get("RLT_OXI_FAKE_MODE", "")
argv = sys.argv[1:]
if argv[:1] in (["--version"], ["-V"]):
    if mode == "wrong-version":
        print("oxilean-verify 9.9.9")
        sys.exit(0)
    os.execv(real, [real] + argv)
if mode == "hang":
    time.sleep(3600)
if mode == "crash":
    sys.stderr.write("thread 'main' panicked\n")
    sys.exit(101)
cp = subprocess.run([real] + argv, capture_output=True)
out, code = cp.stdout, cp.returncode
sys.stderr.buffer.write(cp.stderr)
if mode == "truncated":
    out = out[: len(out) // 2]
elif mode == "not-json":
    out = b"verification finished\n"
elif mode == "empty":
    out, code = b"", 0
else:
    d = json.loads(out)
    if mode == "missing-field":
        del d["totals"]["rejected"]
    elif mode == "unexpected-field":
        d["totals"]["axioms_ok"] = True
    elif mode == "totals-inconsistent":
        d["totals"]["verified"] += 1
    elif mode == "drop-declaration":
        gone = d["decls"].pop()
        d["totals"][gone["verdict"]] -= 1
        d["rejected"] = [r for r in d["rejected"] if r["name"] != gone["name"]]
    elif mode == "exit-zero-on-reject":
        code = 0
    elif mode == "wrong-input-digest":
        d["input"]["sha256"] = "0" * 64
    elif mode == "forge-established":
        if "compare" in d:
            d["compare"]["established"] = True
        code = 0
    elif mode == "forge-consistent":
        for x in d["decls"]:
            if x["verdict"] == "rejected":
                x["verdict"], x["detail"] = "verified", None
                d["totals"]["rejected"] -= 1
                d["totals"]["verified"] += 1
        d["rejected"] = []
        code = 0
    out = json.dumps(d).encode()
sys.stdout.buffer.write(out)
sys.exit(code)
