"""Precompute the example grades (with full X-ray traces) and the catalog, so the page is
instant before Pyodide loads. Uses the exact same market the browser builds.

    uv run python tools/export_traces.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import grader  # noqa: E402,F401
from grader import web  # noqa: E402

EXAMPLES = [  # ordered so the chips read A, B, C, D, F
    ("funko", "Funko Pop", {"title": "Funko Pop Harry Potter", "brand": "Funko",
                            "category": "Kids/Toys/Action Figures & Statues", "condition": 1, "ask": 8}),
    ("katespade", "Kate Spade wallet", {"title": "Kate Spade wallet", "brand": "Kate Spade",
                                        "category": "Women/Women's Accessories/Wallets", "condition": 2, "ask": 32}),
    ("pink", "PINK hoodie", {"title": "PINK hoodie", "brand": "PINK", "category": "Women/Tops & Blouses/Hoodie",
                             "condition": 2, "ask": 18}),
    ("nike", "Nike Air Max 90", {"title": "Nike Air Max 90", "brand": "Nike", "category": "Men/Shoes/Athletic",
                                 "condition": 3, "ask": 30, "buy_ship": 0}),
    ("jordan", "Air Jordan 11", {"title": "Air Jordan 11 retro", "brand": "Air Jordan", "category": "Men/Shoes/Athletic",
                                 "condition": 3, "ask": 120}),
]


def main() -> None:
    pub = ROOT / "web" / "public" / "data"
    opts = json.loads((pub.parent / "py" / "manifest.json").read_text()).get("opts", {})
    stats = json.loads(web.init((pub / "market.json").read_text(), json.dumps(opts)))
    out = []
    for ex_id, label, q in EXAMPLES:
        g = json.loads(web.grade(json.dumps(q), True))
        r = g["result"]
        rung = r["fallback"]["rung"]
        race = json.loads(web.race(json.dumps({"brand": rung["brand"], "category": rung["category"],
                                               "condition": q.get("condition")}), 3))
        race["runtime"] = "cpython"
        out.append({"id": ex_id, "label": label, "query": q, "out": g, "race": race})
        print(f"{label:22s} {r['letter']}  n={r['estimate']['n']}  conf={r['confidence']['level']}  "
              f"median={r['estimate']['median']}  depth={r['fallback']['depth']}  events={len(g['events'])}")
    (pub / "examples.json").write_text(json.dumps({"stats": stats, "examples": out}, default=str))
    (pub / "catalog.json").write_text(web.catalog())
    print("wrote examples.json, catalog.json")


if __name__ == "__main__":
    main()
