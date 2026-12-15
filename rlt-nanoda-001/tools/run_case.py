"""RLT-NANODA-001: run one Nanoda executable (native nanoda_bin or the RLT harness) on one export.

  python3 run_case.py --exe EXE --export FILE.ndjson --stack-mib N --label L --out DIR [--memory-mib 4096] [--timeout 900]

Writes the configuration RLT-OXI-001 used (rlt_rv.backends.engines.run_nanoda) with the given
checker-thread stack, plus print_success_message so a native success is visible. Runs with
RUST_BACKTRACE=full under the original address-space limit (4096 MiB) and wall clock (900 s).
Records everything in OUT/L.json: argv, configuration, exit status (or signal), wall time, peak
RSS of the child, full stdout and stderr (also as OUT/L.stdout / OUT/L.stderr), and a typed
classification that keeps execution panics, stack exhaustion, resource limits, timeouts and
explicit rejections apart:

  completed_ok        exit 0
  rejected            exit 1 from the harness (some declaration rejected; see its JSON lines)
  harness_error_rows  exit 1 from the harness with internal-error rows only
  panic               exit 101 with a Rust panic message
  stack_overflow      abort with "has overflowed its stack"
  resource_limit      memory allocation failure under the limit
  timeout             killed at the wall clock
  refused_input       exit 2
  other               anything else (kept verbatim)
"""
import argparse
import hashlib
import json
import os
import resource
import signal
import subprocess
import sys
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True)
    ap.add_argument("--export", required=True)
    ap.add_argument("--stack-mib", type=int, required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--memory-mib", type=int, default=4096)
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    cfg = {"export_file_path": os.path.abspath(a.export), "unsafe_permit_all_axioms": True,
           "unpermitted_axiom_hard_error": False, "nat_extension": True, "string_extension": True,
           "num_threads": 1, "stack_size_bytes": a.stack_mib * 1024 * 1024, "print_success_message": True}
    cfg_path = os.path.join(a.out, f"{a.label}.config.json")
    json.dump(cfg, open(cfg_path, "w"), indent=1, sort_keys=True)
    env = dict(os.environ, RUST_BACKTRACE="full")

    def limits():
        lim = a.memory_mib << 20
        resource.setrlimit(resource.RLIMIT_AS, (lim, lim))

    t0 = time.monotonic()
    p = subprocess.Popen([a.exe, cfg_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, preexec_fn=limits)
    timed_out = False
    try:
        out, err = p.communicate(timeout=a.timeout)
    except subprocess.TimeoutExpired:
        p.kill()
        out, err = p.communicate()
        timed_out = True
    wall = time.monotonic() - t0
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    rc = p.returncode
    so, se = out.decode(errors="replace"), err.decode(errors="replace")
    open(os.path.join(a.out, f"{a.label}.stdout"), "w").write(so)
    open(os.path.join(a.out, f"{a.label}.stderr"), "w").write(se)
    if timed_out:
        cls = "timeout"
    elif "has overflowed its stack" in se:
        cls = "stack_overflow"
    elif "memory allocation of" in se or "out of memory" in se.lower():
        cls = "resource_limit"
    elif rc == 0:
        cls = "completed_ok"
    elif rc == 101 or "panicked at" in se:
        cls = "panic"
    elif rc == 2:
        cls = "refused_input"
    elif rc == 1:
        rows = [json.loads(l) for l in so.splitlines() if l.startswith("{")]
        cls = "rejected" if any(r.get("verdict") == "rejected" for r in rows) else \
            ("harness_error_rows" if any(r.get("verdict") == "error" for r in rows) else "other")
    else:
        cls = "other"
    panic_line = next((l for l in se.splitlines() if "panicked at" in l), None)
    panic_msg = None
    if panic_line:
        i = se.splitlines().index(panic_line)
        panic_msg = se.splitlines()[i + 1] if i + 1 < len(se.splitlines()) else None
    rec = {"label": a.label, "argv": [a.exe, cfg_path],
           "exe_sha256": hashlib.sha256(open(a.exe, "rb").read()).hexdigest(),
           "export_sha256": hashlib.sha256(open(a.export, "rb").read()).hexdigest(),
           "config": cfg, "memory_limit_mib": a.memory_mib, "timeout_s": a.timeout,
           "exit_code": rc if rc is not None and rc >= 0 else None,
           "signal": signal.Signals(-rc).name if rc is not None and rc < 0 else None,
           "timed_out": timed_out, "wall_s": round(wall, 3), "child_max_rss_kib": ru.ru_maxrss,
           "classification": cls, "panic_location": panic_line, "panic_message": panic_msg,
           "harness_rows": [json.loads(l) for l in so.splitlines() if l.startswith("{\"name\"")],
           "stdout_tail": so[-2000:], "stderr_head": se[:4000]}
    json.dump(rec, open(os.path.join(a.out, f"{a.label}.json"), "w"), indent=1)
    print(f"{a.label}: {cls} exit={rec['exit_code']} signal={rec['signal']} wall={rec['wall_s']}s "
          f"rss={rec['child_max_rss_kib']}KiB {panic_line or ''} {panic_msg or ''}")


if __name__ == "__main__":
    main()
