"""Fail if any vendored submission file differs from vendor/MANIFEST.json."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    manifest = json.loads((ROOT / "vendor" / "MANIFEST.json").read_text())
    bad = []
    for rel, digest in manifest["files"].items():
        p = ROOT / rel
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            bad.append(rel)
    if bad:
        print("vendored submission files changed (re-vendor, never edit):", *bad, sep="\n  ")
        return 1
    print(f"vendor OK ({len(manifest['files'])} files @ {manifest['sha'][:7]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
