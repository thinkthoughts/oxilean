"""RLT-OXI-002: write evidence/provenance.json (identities, preserved digests, SHA-256 of every evidence file).

  python3 provenance.py RLT_RV_COMMIT
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(HERE)
EV = os.path.join(HERE, "evidence")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main(rv_commit):
    files = {}
    for d, _, fs in os.walk(EV):
        for f in sorted(fs):
            p = os.path.join(d, f)
            rel = os.path.relpath(p, EV)
            if rel != "provenance.json":
                files[rel] = sha(p)
    preserved = {p: sha(os.path.join(ROOT, p)) for p in (
        "rlt-oxi-001/corpus/corpus-rlt-lean.json", "rlt-oxi-001/corpus/corpus.json", "rlt-oxi-001/registry/outcomes.json",
        "rlt-oxi-001/evidence/provenance.json", "rlt-oxi-001/evidence/comparative/matrix.tsv",
        "rlt-oxi-001/evidence/spec/verification-outcomes-1.0.0.json", "rlt-oxi-002/REGISTRATION.md")}
    doc = {
        "study": "RLT-OXI-002", "registration": "2f8f992a7dde58d41f8a568e1aaf34f6f42ce4b4",
        "corpus_registration_commit": "7f2d3b21ceb03a01b4031fd8423fc811b9fc240b",
        "prediction_registration_commit": "4d0c161 (registered/B-PREDICTION-001.md)",
        "rlt_rv": {"repository": "https://github.com/thinkthoughts/rlt-rv", "branch": "rlt-oxi-002", "commit": rv_commit,
                   "baseline": "a87d30e9c5ceb7bf4955def99468bbfeca50ec01 (accepted RV-005)"},
        "rlt_pins": {"sdk": "06763c72114953a9b1f2251b8e7d993aae9674a6", "rv003": "58f1d40b3e07fb0e2681e5208da319a1f388a7ce",
                     "rv004": "5b89f97a32f0628e5a810e3e47eb049352535107"},
        "outcome_spec": {"id": "rlt-rv/verification-outcomes", "version": "1.0.0",
                         "sha256": "dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c"},
        "tools": {
            "lean_release": {"asset": "https://github.com/leanprover/lean4/releases/download/v4.37.0-rc1/lean-4.37.0-rc1-linux.tar.zst",
                             "sha256": "2e1bbb832870bb81b7131cb70b13aec2cc7ed9f22e2bdbb236b86076ae20382d",
                             "bin/leanexport": "4f5226680a15811444273975284fcb78cf7f8e6af7afa6312ab41a5b945b8542",
                             "bin/lean": "d42bdbe506509e88ecadfef183c0df6f55ddb4dd0c7a9933cb224000c0688490"},
            "lean_source_build": {"commit": "0b77e12952ad39077d80d8bd6b66d601f225c321", "libuv": "v1.51.0 5152db2cbfeb5582e9c27c5ea1dba2cd9e10759b",
                                  "configure": "cmake --preset release (STRIP_BINARIES OFF); PKG_CONFIG_PATH to a static libuv"},
            "oxilean_verify": "f6b543187edb1b40e02c5aaafc1b7cbf1d4f66ec239c33b861681e7103084ab0 (rlt-oxi-001/baseline.sh, = RLT-OXI-001 developer executable)",
            "nanoda_harness": "8ecd5320d5f5aa5c198cbbf4804ba50365ac1f7ed8668d1c4b1bc6a981e0a149 (rlt-oxi-001/harness/nanoda-perdecl, nanoda_lib 7aa17cf6, --locked)",
            "exportselected": "6570f29d4392117cd0b6fc622b9355afb13c3676cc82cf80c75be8316dd4b7d5 (lean/ExportSelected.lean, official release toolchain)",
        },
        "environment": "Anthropic cloud workspace (Linux x86_64, 2 CPUs, 8 GB), developer session of RLT-OXI-002; not an independent replay",
        "preserved": preserved,
        "files": files,
    }
    json.dump(doc, open(os.path.join(EV, "provenance.json"), "w"), indent=1, sort_keys=True)
    print(f"{len(files)} evidence files")


if __name__ == "__main__":
    main(sys.argv[1])
