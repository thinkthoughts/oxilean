#!/usr/bin/env python3
"""Count cargo test outcomes per crate and per test binary: passed, failed, ignored (never merged)."""
import json, re, sys
from pathlib import Path

out = {}
for log in sys.argv[1:]:
    crate = Path(log).stem.removeprefix("tests-")
    binaries, cur = [], None
    failed, ignored = [], []
    for line in Path(log).read_text(errors="replace").splitlines():
        m = re.match(r"\s*Running (?:unittests )?(\S+)", line) or re.match(r"\s*Doc-tests (\S+)", line)
        if m:
            cur = {"binary": m.group(1) if "Doc-tests" not in line else f"doctests {m.group(1)}"}
            binaries.append(cur)
            continue
        m = re.match(r"test (.+?) \.\.\. (ok|FAILED|ignored)(?:, (.*))?$", line)
        if m and m.group(2) == "FAILED":
            failed.append(m.group(1))
        if m and m.group(2) == "ignored":
            ignored.append(m.group(1) + (f" ({m.group(3)})" if m.group(3) else ""))
        m = re.match(r"test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored; (\d+) measured; (\d+) filtered out", line)
        if m and cur is not None:
            cur.update(result=m.group(1), passed=int(m.group(2)), failed=int(m.group(3)), ignored=int(m.group(4)),
                       measured=int(m.group(5)), filtered=int(m.group(6)))
    tot = {k: sum(b.get(k, 0) for b in binaries) for k in ("passed", "failed", "ignored", "measured")}
    complete = all("result" in b for b in binaries) and bool(binaries)
    out[crate] = {"totals": tot, "binaries": binaries, "failed_tests": failed, "ignored_tests": ignored,
                  "all_binaries_reported": complete}
print(json.dumps(out, indent=1, sort_keys=True))
sys.exit(0 if all(v["totals"]["failed"] == 0 and v["all_binaries_reported"] for v in out.values()) else 1)
