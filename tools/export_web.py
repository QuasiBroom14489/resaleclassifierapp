"""Export what the browser needs into web/public/:

- data/market.json: the 100k Mercari subset, columnar, titles only (no descriptions)
- py/: Zane's vendored code + the grader, loaded into Pyodide as plain files
- py/manifest.json: file list + the vendored submission SHA

    uv run python tools/export_web.py --data data/subset_100k.tsv
"""

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys

sys.path.insert(0, str(ROOT))
from grader.data import load_tsv, to_columns  # noqa: E402

PY_FILES = {
    "resale_grader": ["__init__.py", "hashmap.py", "search.py", "pricing.py"],
    "grader": ["__init__.py", "data.py", "tokenize.py", "fees.py", "economics.py", "confidence.py",
               "market.py", "pipeline.py", "trace.py", "web.py"],
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/subset_100k.tsv")
    a = ap.parse_args()
    pub = ROOT / "web" / "public"
    (pub / "data").mkdir(parents=True, exist_ok=True)

    rows = load_tsv(str(ROOT / a.data))
    cols = to_columns(rows)
    (pub / "data" / "market.json").write_text(json.dumps(cols, separators=(",", ":")))
    print(f"market.json: {len(rows):,} rows, {(pub / 'data' / 'market.json').stat().st_size / 1e6:.1f} MB")

    out = pub / "py"
    if out.exists():
        shutil.rmtree(out)
    files = []
    for pkg, names in PY_FILES.items():
        src_dir = ROOT / ("vendor/resale_grader" if pkg == "resale_grader" else "grader")
        (out / pkg).mkdir(parents=True)
        for n in names:
            shutil.copyfile(src_dir / n, out / pkg / n)
            files.append(f"{pkg}/{n}")
    manifest = json.loads((ROOT / "vendor" / "MANIFEST.json").read_text())
    # The site grades with the settings frozen by the pre-registered backtest, so /accuracy describes what runs.
    prereg = ROOT / "eval" / "preregistered" / "test_v1.json"
    opts = {}
    if prereg.exists():
        opts = {k: v for k, v in json.loads(prereg.read_text())["config"].items() if k not in ("extra", "fee_preset")}
    (out / "manifest.json").write_text(json.dumps({"files": files, "submission_sha": manifest["sha"], "opts": opts}, indent=1))
    print(f"py/: {len(files)} files")


if __name__ == "__main__":
    main()
