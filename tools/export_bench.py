"""Benchmark Zane's indexed search vs his linear scan vs a dict-backed index on the real data,
at 10k / 100k / full size. Re-implemented here (his bench script writes relative to its cwd)
but it calls only his unmodified functions. Writes web/public/data/bench.json.

    uv run python tools/export_bench.py
"""

import json
import platform
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import grader  # noqa: E402,F401
from resale_grader.hashmap import HashMap  # noqa: E402
from resale_grader.search import AttributeIndex, searchLinear  # noqa: E402

from grader.data import ListingsFrame, load_tsv  # noqa: E402

QUERIES = [
    {"brand": "Nike", "category": "Men/Shoes", "condition": 3},
    {"brand": "Apple", "category": "Electronics"},
    {"category": "Women/Athletic Apparel", "condition": 2},
    {"brand": "Lululemon"},
    {"brand": "Funko", "category": "Kids/Toys", "condition": 1},
]


def med(fn, n=5):
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1000)
    return statistics.median(ts)


def main() -> None:
    full = load_tsv(str(ROOT / "data/train.tsv"))
    rnd = random.Random(42)
    sizes = [10_000, 100_000, len(full)]
    out = {"generated": time.strftime("%Y-%m-%d"), "machine": f"{platform.machine()} · Python {platform.python_version()}",
           "queries": QUERIES, "search": [], "build": []}
    for n in sizes:
        rows = full[:n]  # contiguous slice: random samples scatter rows in memory and skew scan times
        frame = ListingsFrame(rows)
        idx_c, idx_d = AttributeIndex(mapUsed=HashMap), AttributeIndex(mapUsed=dict)
        t0 = time.perf_counter(); idx_c.build(frame); bc = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter(); idx_d.build(frame); bd = (time.perf_counter() - t0) * 1000
        out["build"].append({"rows": n, "custom_ms": bc, "dict_ms": bd})
        lin, cus, dct = [], [], []
        for q in QUERIES:
            r1, r2 = idx_c.search(**q), idx_d.search(**q)
            reps = 3 if n > 200_000 else 5
            r3 = searchLinear(frame, **q)
            assert r1 == r2 == sorted(r3)
            cus.append(med(lambda: idx_c.search(**q)))
            dct.append(med(lambda: idx_d.search(**q)))
            lin.append(med(lambda: searchLinear(frame, **q), reps))
        out["search"].append({"rows": n, "query": "median of 5 queries", "linear_ms": statistics.median(lin),
                              "custom_ms": statistics.median(cus), "dict_ms": statistics.median(dct)})
        print(out["build"][-1], out["search"][-1], flush=True)

    # His benchmark builds through pandas iterrows(); measure that path at 100k for the honest comparison.
    try:
        import pandas as pd
        df = pd.DataFrame(rnd.sample(full, 100_000))
        a, b = AttributeIndex(mapUsed=HashMap), AttributeIndex(mapUsed=dict)
        t0 = time.perf_counter(); a.build(df); pc = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter(); b.build(df); pd_ = (time.perf_counter() - t0) * 1000
        out["pandas_note"] = {"rows": 100_000, "custom_ms": pc, "dict_ms": pd_}
    except ImportError:
        pass
    (ROOT / "web/public/data/bench.json").write_text(json.dumps(out, indent=1) + "\n")
    print("wrote bench.json")


if __name__ == "__main__":
    main()
