"""The API the browser calls (through Pyodide). Every function takes and returns JSON strings."""

from __future__ import annotations

import json
import time

from resale_grader.search import searchLinear

from grader.data import ListingsFrame, from_columns
from grader.fees import PRESETS
from grader.market import Market
from grader.pipeline import GradeOpts, Query, grade_listing
from grader.trace import Tracer, intersect_event, lookup_event

_M: Market | None = None
_FRAME: ListingsFrame | None = None
OPTS = GradeOpts()


def init(cols_json: str, opts_json: str = "{}") -> str:
    global _M, _FRAME, OPTS
    t0 = time.perf_counter()
    rows = from_columns(json.loads(cols_json))
    t1 = time.perf_counter()
    _M = Market.build(rows)
    _FRAME = ListingsFrame(rows)
    for k, v in json.loads(opts_json).items():
        setattr(OPTS, k, v)
    st = _M.stats()
    st["build_ms"]["decode"] = (t1 - t0) * 1000
    st["build_ms"]["total"] = (time.perf_counter() - t0) * 1000
    return json.dumps(st)


def grade(query_json: str, trace: bool = True) -> str:
    q = Query(**json.loads(query_json))
    untraced = grade_listing(q, _M, OPTS)  # timings come from an untraced run
    out = {"result": untraced}
    if trace:
        tr = Tracer()
        grade_listing(q, _M, OPTS, tracer=tr)
        out["events"] = tr.events
        out["stage_ms_traced"] = tr.stage_ms
    return json.dumps(out, default=str)


def race(filters_json: str, repeats: int = 3) -> str:
    """Zane's indexed search vs his linear scan, same filters, same rows, in this browser."""
    f = json.loads(filters_json)
    f = {k: (int(v) if k == "condition" and v is not None else v) for k, v in f.items() if v not in (None, "")}

    def best(fn):
        ts, res = [], None
        for _ in range(repeats):
            t0 = time.perf_counter()
            res = fn()
            ts.append((time.perf_counter() - t0) * 1000)
        return min(ts), res

    idx_ms, idx_res = best(lambda: _M.attr.search(**f))
    lin_ms, lin_res = best(lambda: searchLinear(_FRAME, **f)) if repeats else (0, [])
    lin_ms, lin_res = (lin_ms, lin_res)
    assert sorted(lin_res) == list(idx_res), "indexed and linear results differ"
    ev = intersect_event(_M.attr, f.get("brand"), f.get("category"), f.get("condition"), result=idx_res)
    return json.dumps({"filters": f, "matches": len(idx_res), "indexed_ms": idx_ms, "linear_ms": lin_ms,
                       "rows": len(_M), "intersect": ev})


def lookup(map_name: str, key: str) -> str:
    maps = {"brand": _M.attr.by_brand, "category": _M.attr.by_category,
            "condition": _M.attr.by_condition, "keyword": _M.kw.map}
    k = int(key) if map_name == "condition" else key.strip().lower()
    return json.dumps(lookup_event(maps[map_name], k, map_name))


def catalog() -> str:
    """Brands (read from the live slots of Zane's brand HashMap) and the category tree."""
    m = _M.attr.by_brand
    tomb = type(m).TOMBSTONE
    brands = sorted(((k, len(v)) for k, v in zip(m.keys, m.values) if k is not None and k is not tomb),
                    key=lambda kv: -kv[1])
    display: dict[str, str] = {}
    for r in _M.rows:
        b = r["brand_name"]
        if b:
            display.setdefault(b.strip().lower(), b.strip())
    tree: dict = {}
    for r in _M.rows:
        parts = [p for p in r["category_name"].split("/") if p]
        node = tree
        for p in parts[:3]:
            node = node.setdefault(p, {})
    return json.dumps({
        "brands": [[display.get(k, k), n] for k, n in brands],
        "categories": tree,
        "presets": [{"id": p.id, "label": p.label, "summary": p.summary, "source": p.source,
                     "as_of": p.as_of, "verified": p.verified} for p in PRESETS.values()],
    })
