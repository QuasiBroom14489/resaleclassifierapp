"""Copy Zane's submitted data structures into vendor/ byte-for-byte, read-only.

The only command this runs against the submission repo is `git show <ref>:<path>`.
Nothing is written to, or executed inside, the submission repo.

    uv run python tools/vendor_submission.py --repo ~/ResaleClassifier --ref dd6e936
"""

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "vendor"

# Code the app runs (pandas-free) and the tests that come with it.
CODE = ["hashmap.py", "search.py", "pricing.py", "__init__.py"]
TESTS = ["test_hahshmap.py", "test_pricing.py", "test_search.py"]


def git_show(repo: Path, ref: str, path: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(repo), "show", f"{ref}:{path}"],
        check=True,
        capture_output=True,
    ).stdout


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, type=Path)
    ap.add_argument("--ref", required=True)
    args = ap.parse_args()
    repo = args.repo.expanduser().resolve()

    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", args.ref],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    files = {}
    targets = [(f"src/resale_grader/{f}", VENDOR / "resale_grader" / f) for f in CODE]
    targets += [(f"tests/{f}", VENDOR / "tests" / f) for f in TESTS]
    for src, dst in targets:
        data = git_show(repo, sha, src)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            os.chmod(dst, 0o644)
        dst.write_bytes(data)
        os.chmod(dst, 0o444)  # read-only on disk as a second guard
        files[str(dst.relative_to(ROOT))] = hashlib.sha256(data).hexdigest()

    manifest = {
        "source": "github.com/QuasiBroom14489/ResaleClassifier",
        "ref": args.ref,
        "sha": sha,
        "note": "Hand-written by Zane for CSE 20312. Never edit; re-vendor instead.",
        "files": files,
    }
    (VENDOR / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"vendored {len(files)} files from {sha[:7]}")


if __name__ == "__main__":
    main()
