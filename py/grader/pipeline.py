"""grade_listing: find comparable listings, estimate resale price, grade the buy A–F.

Stages (the names the X-ray shows):
  words      tokenize the title
  shelves    Zane's AttributeIndex.search narrows by brand / category / condition (fallback ladder)
  word_index keyword index lookups (Zane's HashMap), skipping very common words
  narrowing  keyword candidates ∩ shelf pool
  how_alike  Jaccard similarity on title words
  shortlist  top-k most similar with a bounded min-heap (heapq)
  worth      Zane's priceStats over the comps: median, p25, p75
  make       fees, profit, margin, grade
  how_sure   confidence
"""

from __future__ import annotations

import heapq
import time
from dataclasses import dataclass, field

from resale_grader.pricing import priceStats

from grader.confidence import confidence
from grader.economics import ORDER, band, economics, max_ask_for
from grader.fees import PRESETS, FeePreset
from grader.market import Market
from grader.tokenize import dropped_tokens, tokenize
from grader.trace import NULL, intersect_event, lookup_event


@dataclass
class Query:
    title: str
    category: str
    ask: float
    brand: str = ""
    condition: int | None = None
    buy_ship: float = 0.0
    resale_label: float = 0.0
    ship_charged: float = 0.0
    preset: str = "mercari"


@dataclass
class GradeOpts:
    k: int = 20
    thresh: float = 0.2
    cap: float = 0.05          # words in more than this share of listings are not used to gather candidates
    min_comps: int = 5
    condition_mode: str = "pm1"  # "exact" | "pm1" | "none"
    max_scan: int = 5000
    digits_must_match: bool = True  # "iphone 7" comps must contain "7"; kept only if the backtest agrees
    fee_preset: FeePreset | None = None
    extra: dict = field(default_factory=dict)


def jaccard(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 0.0
    inter = len(a & b)
    return inter / (len(a) + len(b) - inter)


def _cents(x: float) -> int:
    return int(round(x * 100))


def ladder(market: Market, brand: str, category: str) -> list[dict]:
    """Rungs from narrowest to widest. Brand rungs only apply when the brand is in Zane's brand index."""
    path = category.strip().lower()
    parts = [p for p in path.split("/") if p]
    if not parts:
        raise ValueError("category is required")
    full, parent, top = path, "/".join(parts[:2]), parts[0]
    b = brand.strip().lower()
    has_brand = bool(b) and (b in market.attr.by_brand)
    rungs, seen = [], set()
    cands = []
    if has_brand:
        cands += [(b, full), (b, parent), (b, top)]
    cands += [(None, full), (None, parent), (None, top)]
    for br, cat in cands:
        if (br, cat) in seen:
            continue
        seen.add((br, cat))
        rungs.append({"brand": br, "category": cat})
    return rungs


def _pool(market: Market, rung: dict, condition: int | None, mode: str) -> list[int]:
    """Listings on this shelf, via Zane's AttributeIndex.search (smallest-first intersection)."""
    s = market.attr.search
    if condition is None or mode == "none":
        return s(brand=rung["brand"], category=rung["category"])
    if mode == "exact":
        return s(brand=rung["brand"], category=rung["category"], condition=int(condition))
    ids: set[int] = set()
    for c in (condition - 1, condition, condition + 1):
        if 1 <= c <= 5:
            ids.update(s(brand=rung["brand"], category=rung["category"], condition=int(c)))
    return sorted(ids)


def _comps_for_pool(market: Market, qtok: frozenset, pool: list[int], gathered: dict[int, int] | None,
                    opts: GradeOpts):
    if gathered is not None:
        cands = [i for i in pool if i in gathered]
    else:
        cands = pool[: opts.max_scan]
    heap: list[tuple[float, int]] = []
    passed = 0
    qdig = frozenset(t for t in qtok if t.isdigit()) if opts.digits_must_match else frozenset()
    for i in cands:
        if qdig and not qdig <= market.tokens[i]:
            continue
        sc = jaccard(qtok, market.tokens[i])
        if sc < opts.thresh:
            continue
        passed += 1
        item = (sc, -i)  # ties: lower position wins, deterministically
        if len(heap) < opts.k:
            heapq.heappush(heap, item)
        elif item > heap[0]:
            heapq.heapreplace(heap, item)
    comps = sorted(heap, reverse=True)
    return cands, passed, [(-neg, sc) for sc, neg in comps]


def grade_listing(q: Query, market: Market, opts: GradeOpts | None = None, tracer=NULL) -> dict:
    opts = opts or GradeOpts()
    tr = tracer
    t_start = time.perf_counter()
    if q.ask < 0 or q.buy_ship < 0:
        raise ValueError("prices can't be negative")
    if not q.title.strip():
        raise ValueError("title is required")
    cond = int(q.condition) if q.condition not in (None, "") else None
    preset = opts.fee_preset or PRESETS[q.preset]

    # words
    with tr.stage("words"):
        qtok = frozenset(tokenize(q.title))
        if tr.enabled:
            tr.emit("words", "tokens", raw=q.title, kept=tokenize(q.title),
                    dropped=[{"tok": t, "why": w} for t, w in dropped_tokens(q.title)])

    # word_index: gather candidates from uncapped words
    with tr.stage("word_index"):
        cap_df = opts.cap * len(market)
        gathered: dict[int, int] = {}
        uncapped = 0
        for tok in sorted(qtok):
            post = market.kw.postings(tok)
            capped = len(post) > cap_df
            if tr.enabled:
                ev = lookup_event(market.kw.map, tok, "keyword")
                tr.emit("word_index", "lookup", **ev)
                tr.emit("word_index", "posting", token=tok, df=len(post), capped=capped)
            if capped or not post:
                continue
            uncapped += 1
            for i in post:
                gathered[i] = gathered.get(i, 0) + 1
        gathered_or_none = gathered if uncapped else None

    # shelves + narrowing + how_alike + shortlist, rung by rung
    rungs = ladder(market, q.brand, q.category)
    chosen = None
    tried = []
    with tr.stage("shelves"):
        if tr.enabled:
            b = q.brand.strip().lower()
            if b:
                tr.emit("shelves", "lookup", **lookup_event(market.attr.by_brand, b, "brand"))
            tr.emit("shelves", "lookup", **lookup_event(market.attr.by_category, q.category.strip().lower(), "category"))
            if cond is not None:
                tr.emit("shelves", "lookup", **lookup_event(market.attr.by_condition, cond, "condition"))
    for depth, rung in enumerate(rungs):
        with tr.stage("shelves"):
            pool = _pool(market, rung, cond, opts.condition_mode)
        with tr.stage("how_alike"):
            cands, passed, comps = _comps_for_pool(market, qtok, pool, gathered_or_none, opts)
        rec = {"depth": depth, "rung": rung, "pool": len(pool), "candidates": len(cands),
               "passed": passed, "comps": comps}
        tried.append(rec)
        if tr.enabled:
            tr.emit("shelves", "fallback", depth=depth, brand=rung["brand"], category=rung["category"],
                    pool=len(pool), candidates=len(cands), passed=passed, comps=len(comps))
        if len(comps) >= opts.min_comps:
            chosen = rec
            break
    if chosen is None:  # nothing reached min_comps: take the rung with the most comps (shallowest on ties)
        chosen = max(tried, key=lambda r: (len(r["comps"]), -r["depth"]))

    if tr.enabled:
        r = chosen["rung"]
        c = None if (cond is None or opts.condition_mode != "exact") else cond
        res = market.attr.search(brand=r["brand"], category=r["category"], condition=c)
        tr.emit("shelves", "intersect", **intersect_event(market.attr, r["brand"], r["category"], c, result=res))
        tr.emit("narrowing", "narrow", pool=chosen["pool"], gathered=len(gathered),
                candidates=chosen["candidates"], passed=chosen["passed"], k=opts.k)

    comps = chosen["comps"]
    # worth
    with tr.stage("worth"):
        prices = [market.prices[i] for i, _ in comps]
        st = priceStats(prices)  # Zane's percentile code
    n = st["Count"]
    result: dict = {
        "query": q.__dict__,
        "tokens": sorted(qtok),
        "fallback": {"depth": chosen["depth"], "rung": chosen["rung"], "tried": [
            {k: v for k, v in t.items() if k != "comps"} | {"comps": len(t["comps"])} for t in tried]},
        "comps": [{"id": i, "score": round(sc, 4), "price": market.prices[i], "title": market.rows[i]["name"],
                   "brand": market.rows[i]["brand_name"], "condition": market.rows[i]["item_condition_id"],
                   "category": market.rows[i]["category_name"]} for i, sc in comps],
        "preset": {"id": preset.id, "label": preset.label, "summary": preset.summary,
                   "source": preset.source, "as_of": preset.as_of},
    }
    mean_sim = sum(sc for _, sc in comps) / n if n else 0.0
    if n:
        median, p25, p75 = st["Median"], st["25th Percentile"], st["75th Percentile"]
        iqr_rel = (p75 - p25) / median if median else 0.0
    else:
        median = p25 = p75 = None
        iqr_rel = 0.0
    with tr.stage("how_sure"):
        conf = confidence(n, iqr_rel, chosen["depth"], mean_sim)
    result["confidence"] = conf
    result["estimate"] = {"n": n, "median": median, "p25": p25, "p75": p75,
                          "min": st["Minimum"], "max": st["Maximum"]}

    if conf["level"] == "Insufficient":
        result.update(letter=None, band=None, econ=None, max_ask=None)
    else:
        with tr.stage("make"):
            ask, bs = _cents(q.ask), _cents(q.buy_ship)
            sc_, rl = _cents(q.ship_charged), _cents(q.resale_label)
            e = economics(_cents(median), ask, bs, preset, sc_, rl)
            result["econ"] = e.to_dict()
            result["letter"] = e.letter
            result["band"] = list(band(_cents(p25), _cents(p75), ask, bs, preset, sc_, rl))
            result["max_ask"] = {g: max_ask_for(g, e.net, bs) for g in "ABC"}
    if tr.enabled:
        tr.emit("worth", "price", prices=sorted(prices), n=n, median=median, p25=p25, p75=p75)
        if result.get("econ"):
            tr.emit("make", "econ", **result["econ"], preset=preset.id)
        tr.emit("how_sure", "grade", letter=result["letter"], band=result["band"], confidence=conf["level"],
                reasons=conf["reasons"])
    result["ms"] = (time.perf_counter() - t_start) * 1000
    return result


__all__ = ["Query", "GradeOpts", "grade_listing", "jaccard", "ladder", "ORDER"]
