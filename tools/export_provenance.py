"""Who built what: measure the split between Zane's code and the AI-built app, for /built and the X-ray.

Everything here is computed, not written by hand:
- files:      every tracked file, sorted into Zane's (vendor/) or AI-built, with non-blank line counts
- functions:  every function in Zane's vendored files, its line range and source, and whether the app calls it
- calls:      exact call counts into Zane's functions while the site builds its index and grades the examples
- lock:       the vendored files re-hashed against vendor/MANIFEST.json
- commits:    this repo's commits, and how many carry an AI co-author trailer

Reads only this repo (never ~/ResaleClassifier). Run after export_web.py and export_traces.py:

    uv run python tools/export_provenance.py
"""

from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import grader  # noqa: E402,F401
from grader import web  # noqa: E402
from grader.data import ListingsFrame, from_columns  # noqa: E402
from grader.market import KeywordIndex  # noqa: E402
from grader.tokenize import tokenize  # noqa: E402
from resale_grader.search import AttributeIndex  # noqa: E402

VENDOR_CODE = ["hashmap.py", "search.py", "pricing.py"]
CODE_EXT = {".py", ".ts", ".tsx", ".astro", ".css", ".mjs", ".js"}

# Plain-language groups for the file table. First match wins.
GROUPS = [
    ("zane", "vendor/resale_grader/", "His data structures (hash map, attribute index, price stats)"),
    ("zane", "vendor/tests/", "His unit tests"),
    ("ai", "grader/", "Grader: words, word index, similarity, fallback ladder, fees, grades, confidence, tracing"),
    ("ai", "eval/", "Backtest harness"),
    ("ai", "tests/", "Grader tests"),
    ("ai", "tools/", "Build tools: vendoring + hash lock, exports, benchmarks"),
    ("ai", "web/", "Website, X-ray visualizations, in-browser engine"),
]


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout


def nonblank(path: Path) -> int:
    try:
        return sum(1 for line in path.read_text().splitlines() if line.strip())
    except UnicodeDecodeError:
        return 0


def file_table() -> list[dict]:
    rows = []
    for owner, prefix, label in GROUPS:
        files = [f for f in git("ls-files", prefix).splitlines()
                 if Path(f).suffix in CODE_EXT and "/public/data/" not in f]
        if prefix == "tests/":
            files = [f for f in files if not f.startswith("vendor/")]
        lines = sum(nonblank(ROOT / f) for f in files)
        rows.append({"owner": owner, "group": prefix, "label": label, "files": len(files), "lines": lines,
                     "paths": files})
    return rows


def functions() -> list[dict]:
    out = []
    for name in VENDOR_CODE:
        path = ROOT / "vendor" / "resale_grader" / name
        src = path.read_text()
        lines = src.splitlines()
        tree = ast.parse(src)
        for node in tree.body:
            defs = [(None, node)] if isinstance(node, ast.FunctionDef) else []
            if isinstance(node, ast.ClassDef):
                defs = [(node.name, n) for n in node.body if isinstance(n, ast.FunctionDef)]
            for cls, fn in defs:
                qual = f"{cls}.{fn.name}" if cls else fn.name
                start = fn.lineno
                # include the comment lines directly above the def: they're his words too
                while start > 1 and lines[start - 2].strip().startswith("#"):
                    start -= 1
                out.append({"file": name, "qualname": qual, "key": f"{name}:{qual}", "start": start,
                            "end": fn.end_lineno, "source": "\n".join(lines[start - 1: fn.end_lineno])})
    return out


def lock() -> dict:
    man = json.loads((ROOT / "vendor" / "MANIFEST.json").read_text())
    files = []
    for rel, want in man["files"].items():
        got = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        files.append({"path": rel, "sha256": want, "ok": got == want})
    return {"source": man["source"], "sha": man["sha"], "files": files, "all_ok": all(f["ok"] for f in files)}


def commits() -> dict:
    log = git("log", "--format=%H%x1f%s%x1f%b%x1e").strip("\x1e\n").split("\x1e")
    total = len([c for c in log if c.strip()])
    ai = sum(1 for c in log if "Co-Authored-By: Claude" in c)
    return {"total": total, "ai_coauthored": ai}


def main() -> None:
    pub = ROOT / "web" / "public" / "data"
    opts = json.loads((pub.parent / "py" / "manifest.json").read_text()).get("opts", {})
    examples = json.loads((pub / "examples.json").read_text())["examples"]

    print("building the 100k index under the call counter (slow on purpose)…")
    market_text = (pub / "market.json").read_text()
    _, build_calls = web.count_calls(lambda: web.init(market_text, json.dumps(opts)))
    # The same two builds again, apart: his AttributeIndex alone, and the AI word index stored in his HashMap.
    rows = from_columns(json.loads(market_text))
    _, attr_calls = web.count_calls(lambda: AttributeIndex().build(ListingsFrame(rows)))
    toks = [frozenset(tokenize(r["name"])) for r in rows]
    _, kw_calls = web.count_calls(lambda: KeywordIndex().build(toks))

    grades = {}
    used: dict[str, int] = dict(build_calls["zane_by_fn"])
    for ex in examples:
        g = json.loads(web.grade(json.dumps(ex["query"]), False))["calls"]  # the same counted run the site shows
        r = ex["out"]["result"]["fallback"]["rung"]
        f = {"brand": r["brand"], "category": r["category"], "condition": ex["query"].get("condition")}
        _, rc = web.count_calls(lambda: web.race(json.dumps(f), 1))
        grades[ex["id"]] = {"grade": g, "race": rc}
        for src in (g, rc):
            for k, v in src["zane_by_fn"].items():
                used[k] = used.get(k, 0) + v

    fns = functions()
    for f in fns:
        f["called"] = used.get(f["key"], 0) > 0

    out = {
        "submission": {"repo": "https://github.com/QuasiBroom14489/ResaleClassifier",
                       "docs_sha": "ce48b60",
                       "ai_note": "I used AI during development for explanation and documentation.",
                       "ai_note_source": "README.md, last line"},
        "files": file_table(),
        "functions": fns,
        "build_calls": build_calls,
        "build_split": {"attribute_index": attr_calls["zane"], "keyword_index": kw_calls["zane"]},
        "example_calls": grades,
        "lock": lock(),
        "commits": commits(),
    }
    (pub / "provenance.json").write_text(json.dumps(out, indent=1))
    z = sum(r["lines"] for r in out["files"] if r["owner"] == "zane")
    a = sum(r["lines"] for r in out["files"] if r["owner"] == "ai")
    print(f"build calls into his code: AttributeIndex {attr_calls['zane']:,} · AI word index {kw_calls['zane']:,}")
    print(f"lines: Zane {z:,} · AI {a:,}  |  functions called: {sum(f['called'] for f in fns)}/{len(fns)}  |  "
          f"build calls into Zane's code: {build_calls['zane']:,}  |  lock ok: {out['lock']['all_ok']}")
    for k, v in grades.items():
        print(f"  {k:10s} grade: zane {v['grade']['zane']:>5}  ai {v['grade']['ai']:>5}")
    print("wrote web/public/data/provenance.json")


if __name__ == "__main__":
    main()
