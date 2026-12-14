#!/usr/bin/env python3
"""Run a command, record wall time, child max RSS and exit code as JSON (RLT-OXI-001)."""
import json, resource, subprocess, sys, time
out = sys.argv[1]; cmd = sys.argv[2:]
t0 = time.monotonic(); p = subprocess.run(cmd); wall = time.monotonic() - t0
ru = resource.getrusage(resource.RUSAGE_CHILDREN)
rec = {"argv": cmd, "exit_code": p.returncode, "wall_s": round(wall, 3),
       "user_s": round(ru.ru_utime, 3), "sys_s": round(ru.ru_stime, 3), "max_rss_kib": ru.ru_maxrss}
open(out, "w").write(json.dumps(rec, indent=1) + "\n"); sys.exit(p.returncode)
