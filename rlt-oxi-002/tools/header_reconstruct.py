"""RLT-OXI-002 A/B: hash-verified reconstruction of RLT-OXI-001 developer exports from official-release exports.

  python3 header_reconstruct.py OUT_DIR NAME=RELEASE.ndjson:EXPECTED_SHA256 ...

For each export: replace the first (meta) line's `lean.version` by "4.37.0" and change nothing else;
record the SHA-256 of the result, whether it equals the developer digest, the SHA-256 of the bytes
after the first line (identical in both files by construction, so equality of the whole-file digest
shows the developer file had exactly these remaining bytes), and both meta lines field by field.
This is a reconstruction verified against a historical digest; it is not recovery of the original
file object, and it is labelled as such in every record.
"""
import hashlib
import json
import os
import sys


def main(out, specs):
    os.makedirs(out, exist_ok=True)
    rows = {}
    for spec in specs:
        name, rest = spec.split("=", 1)
        path, want = rest.rsplit(":", 1)
        with open(path, "rb") as f:
            first = f.readline()
            meta = json.loads(first)
            new = json.loads(first)
            if new["meta"]["lean"]["version"] != "4.37.0-rc1":
                raise SystemExit(f"{name}: unexpected meta {first!r}")
            new["meta"]["lean"]["version"] = "4.37.0"
            line = (json.dumps(new, separators=(",", ":")) + "\n").encode()
            whole, tail = hashlib.sha256(line), hashlib.sha256()
            dst = os.path.join(out, os.path.basename(path))
            with open(dst, "wb") as o:
                o.write(line)
                for b in iter(lambda: f.read(1 << 22), b""):
                    whole.update(b); tail.update(b); o.write(b)
        got = whole.hexdigest()
        rows[name] = {"release_sha256": hashlib.sha256(open(path, "rb").read()).hexdigest(),
                      "reconstructed_sha256": got, "developer_sha256": want, "equal": got == want,
                      "tail_sha256": tail.hexdigest(), "meta_release": meta["meta"], "meta_reconstructed": new["meta"],
                      "status": "HASH_VERIFIED_RECONSTRUCTION" if got == want else "RECONSTRUCTION_MISMATCH",
                      "note": "not the original file object; byte content verified by SHA-256 against the historical digest"}
        print(name, rows[name]["status"])
    json.dump(rows, open(os.path.join(out, "reconstruction.json"), "w"), indent=1, sort_keys=True)
    return 0 if all(r["equal"] for r in rows.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
