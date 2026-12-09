"""The market: Zane's AttributeIndex + a keyword index on Zane's HashMap, over a list of listings."""

from __future__ import annotations

import time

from resale_grader.hashmap import HashMap
from resale_grader.search import AttributeIndex

from grader.data import ListingsFrame
from grader.tokenize import tokenize


class KeywordIndex:
    """Inverted index: title word -> sorted listing positions, stored in Zane's HashMap.

    Uses the same "if key in map: append else insert" pattern as his AttributeIndex.
    """

    def __init__(self, mapUsed=HashMap):
        self.map = mapUsed()
        self.n = 0

    def build(self, token_lists: list[frozenset[str]]) -> None:
        self.n = len(token_lists)
        m = self.map
        for pos, toks in enumerate(token_lists):
            for tok in toks:
                if tok in m:
                    m.get(tok).append(pos)
                else:
                    m[tok] = [pos]

    def postings(self, tok: str) -> list[int]:
        # Read-only: never mutate the list Zane's HashMap.get returns.
        return self.map.get(tok, [])

    def df(self, tok: str) -> int:
        return len(self.postings(tok))


def live_keys(m) -> int:
    """Live entries in a HashMap. His loadFactor() reports (size+1)/capacity, so count directly."""
    if isinstance(m, dict):
        return len(m)
    tomb = type(m).TOMBSTONE
    return sum(1 for k in m.keys if k is not None and k is not tomb)


class Market:
    def __init__(self, rows: list[dict], mapUsed=HashMap):
        self.rows = rows
        self.mapUsed = mapUsed
        self.prices: list[float] = [r["price"] for r in rows]
        self.tokens: list[frozenset[str]] = []
        self.attr = AttributeIndex(mapUsed=mapUsed)
        self.kw = KeywordIndex(mapUsed=mapUsed)
        self.build_ms: dict[str, float] = {}

    @classmethod
    def build(cls, rows: list[dict], mapUsed=HashMap) -> "Market":
        m = cls(rows, mapUsed)
        t0 = time.perf_counter()
        m.attr.build(ListingsFrame(rows))  # Zane's code, unmodified
        t1 = time.perf_counter()
        m.tokens = [frozenset(tokenize(r["name"])) for r in rows]
        t2 = time.perf_counter()
        m.kw.build(m.tokens)
        t3 = time.perf_counter()
        m.build_ms = {
            "attribute_index": (t1 - t0) * 1000,
            "tokenize": (t2 - t1) * 1000,
            "keyword_index": (t3 - t2) * 1000,
        }
        return m

    def __len__(self) -> int:
        return len(self.rows)

    def stats(self) -> dict:
        maps = {"brand": self.attr.by_brand, "category": self.attr.by_category,
                "condition": self.attr.by_condition, "keyword": self.kw.map}
        out = {}
        for name, mp in maps.items():
            cap = len(mp.keys) if not isinstance(mp, dict) else None
            live = live_keys(mp)
            out[name] = {"capacity": cap, "live": live, "load": (live / cap) if cap else None}
        return {"rows": len(self.rows), "maps": out, "build_ms": self.build_ms}
