#!/usr/bin/env python3
"""Write rlt-oxi-001/evidence/provenance.json: every identity RLT-OXI-001 rests on, machine-readable.

Usage: write_provenance.py EVIDENCE_DIR --rlt-rv-commit SHA [--lean-status TEXT]

Records the repositories and commits, the three RLT pins, the toolchains, the build identity,
the execution environment, and the SHA-256 of every evidence file (provenance.json excluded).
"""

import argparse
import hashlib
import json
import os
import platform
import subprocess
from pathlib import Path


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def out(*cmd) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("evidence")
    ap.add_argument("--rlt-rv-commit", required=True)
    ap.add_argument("--lean-status", default="")
    a = ap.parse_args()
    ev = Path(a.evidence)
    bp = json.loads((ev / "build-provenance.json").read_text())
    mem = next((l.split()[1] for l in open("/proc/meminfo") if l.startswith("MemTotal")), None) if os.path.exists("/proc/meminfo") else None
    doc = {
        "format": "rlt-oxi-001/provenance/1",
        "milestone": "RLT-OXI-001 — Independent Verification Backend",
        "repositories": {
            "oxilean": {"repository": "https://github.com/thinkthoughts/oxilean", "upstream": "https://github.com/cool-japan/oxilean",
                        "source_commit": "906967a92fe89636fbf6c03b4baba748c0d30345", "harness_branch": "rlt-oxi-001",
                        "harness_commit": "the commit holding this file (git rev-parse HEAD on branch rlt-oxi-001)",
                        "upstream_files_modified": bp["upstream_files_modified"]},
            "rlt-rv": {"repository": "https://github.com/thinkthoughts/rlt-rv", "branch": "rlt-oxi-001",
                       "base": "rlt-sdk-001 @ dc997548d93013376939a6ce8a2f42f8f5f94557", "commit": a.rlt_rv_commit},
            "rlt": {"repository": "https://github.com/thinkthoughts/rlt",
                    "pins": {"rv003_formalization_kernel": "58f1d40b3e07fb0e2681e5208da319a1f388a7ce",
                             "rv004_audit_engine": "5b89f97a32f0628e5a810e3e47eb049352535107",
                             "sdk001_installed_executable": "06763c72114953a9b1f2251b8e7d993aae9674a6"},
                    "corpus_source_commit": "06763c72114953a9b1f2251b8e7d993aae9674a6"},
            "nanoda_lib": {"repository": "https://github.com/ammkrn/nanoda_lib", "commit": "7aa17cf6d5aca6a298db935f5a317076db2d1e25",
                           "version": "0.4.33", "used_through": "rlt-oxi-001/harness/nanoda-perdecl"},
            "lean4": {"repository": "https://github.com/leanprover/lean4", "tag": "v4.37.0-rc1",
                      "commit": "0b77e12952ad39077d80d8bd6b66d601f225c321", "status": a.lean_status},
            "libuv_for_lean_build": {"repository": "https://github.com/libuv/libuv", "tag": "v1.51.0",
                                     "commit": "5152db2cbfeb5582e9c27c5ea1dba2cd9e10759b",
                                     "note": "static, -fPIC; the host's libuv 1.48 lacks UV_ENOEXEC used by Lean 4.37"},
        },
        "oxilean_build": {k: bp[k] for k in ("version", "lean4export_commit", "cargo_lock_sha256", "cargo_lock_origin",
                                             "cargo_lock_note", "rust_toolchain", "cargo", "rustflags", "profile",
                                             "tcb_closure", "executable_sha256", "executable_size_bytes")},
        "formats": {"request": "rlt-rv/lean-backend-request/1", "report": "rlt-rv/lean-backend-report/1",
                    "controls": "rlt-oxi-001/controls/1", "corpus": "rlt-oxi-001/corpus/1", "comparative": "rlt-oxi-001/comparative/1"},
        "environment": {"platform": platform.platform(), "machine": platform.machine(), "cpus": os.cpu_count(),
                        "mem_total_kib": int(mem) if mem else None, "python": platform.python_version(),
                        "rustc": out("rustc", "-V"), "cargo": out("cargo", "-V"), "cmake": out("cmake", "--version").splitlines()[0] if out("cmake", "--version") else "",
                        "note": "Anthropic cloud workspace (Linux container, 2 CPUs, 8 GB); independent acceptance is the VPS replay"},
        "evidence_sha256": {str(p.relative_to(ev)): sha(p) for p in sorted(ev.rglob("*")) if p.is_file() and p.name != "provenance.json"},
    }
    (ev / "provenance.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    print(f"provenance.json: {len(doc['evidence_sha256'])} evidence files")


if __name__ == "__main__":
    main()
