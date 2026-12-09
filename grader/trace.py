"""Trace events for the X-ray, captured WITHOUT modifying Zane's code.

- Hashing: djb2 is recomputed step by step and checked against his `HashMap.hash`.
- Probing: his probe loop is re-simulated read-only over his `keys` array and checked
  against what his `get` actually returned.
- Intersection: his `search` sorts the filter lists by length and intersects smallest
  first (in C). We rebuild the same lists, replay the steps in Python, and check the
  final set equals his result.
"""

from __future__ import annotations

import time
from bisect import bisect_left, bisect_right

WINDOW = 16  # slots shown on each side of the home slot


class NullTracer:
    enabled = False

    def emit(self, stage: str, t: str, **data) -> None:
        pass

    def stage(self, name: str):
        return _NullStage()


class _NullStage:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class Tracer:
    enabled = True

    def __init__(self):
        self.events: list[dict] = []
        self.stage_ms: dict[str, float] = {}

    def emit(self, stage: str, t: str, **data) -> None:
        self.events.append({"seq": len(self.events), "stage": stage, "t": t, **data})

    def stage(self, name: str):
        return _Stage(self, name)


class _Stage:
    def __init__(self, tracer: Tracer, name: str):
        self.tr, self.name = tracer, name

    def __enter__(self):
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, *exc):
        self.tr.stage_ms[self.name] = self.tr.stage_ms.get(self.name, 0.0) + (time.perf_counter() - self.t0) * 1000
        return False


NULL = NullTracer()


def djb2_steps(key) -> list[tuple[str, int]]:
    """Same arithmetic as Zane's HashMap.hash, before the final `% capacity`."""
    h = 5381
    steps = []
    for ch in str(key):
        h = (h * 33 + ord(ch)) & 0xFFFFFFFF
        steps.append((ch, h))
    return steps


def lookup_event(m, key, label: str) -> dict:
    """Replay one `m.get(key)` on Zane's HashMap: hash steps, home slot, probe sequence, nearby slots."""
    cap = m.capacity
    steps = djb2_steps(key)
    h = steps[-1][1] if steps else 5381
    home = m.hash(key)  # where his probe loop actually starts
    if "hash" not in vars(m):  # tests may override hash per instance to force collisions
        assert home == h % cap, "djb2 replay disagrees with HashMap.hash"

    tomb = type(m).TOMBSTONE
    probes, i, found = [], home, None
    while m.keys[i] is not None:
        k = m.keys[i]
        if k is tomb:
            probes.append({"slot": i, "state": "tombstone"})
        elif k == key:
            probes.append({"slot": i, "state": "match", "key": str(k)})
            found = m.values[i]
            break
        else:
            probes.append({"slot": i, "state": "occupied", "key": str(k)})
        i = (i + 1) % cap
        if i == home:
            break
    else:
        probes.append({"slot": i, "state": "empty"})
    actual = m.get(key)
    assert (found is actual) or (found is None and actual is None), "probe replay disagrees with HashMap.get"

    lo = max(0, home - WINDOW)
    hi = min(cap, home + WINDOW + max(0, len(probes) - 1) + 1)
    window = []
    for j in range(lo, hi):
        k = m.keys[j]
        window.append("empty" if k is None else "tombstone" if k is tomb else "occupied")
    return {
        "map": label,
        "key": str(key),
        "steps": [[c, v] for c, v in steps],
        "hash": h,
        "capacity": cap,
        "home": home,
        "probes": probes,
        "window_lo": lo,
        "window": window,
        "found": found is not None,
        "postings": len(found) if isinstance(found, list) else 0,
    }


def intersect_event(attr, brand=None, category=None, condition=None, minPrice=None, maxPrice=None,
                    result=None) -> dict:
    """Replay the smallest-first intersection inside Zane's AttributeIndex.search."""
    lists = []
    if brand is not None:
        lists.append(("brand", brand.strip().lower(), attr.by_brand.get(brand.strip().lower(), [])))
    if category is not None:
        lists.append(("category", category.strip().lower(), attr.by_category.get(category.strip().lower(), [])))
    if condition is not None:
        lists.append(("condition", str(condition), attr.by_condition.get(condition, [])))
    if minPrice is not None or maxPrice is not None:
        left = bisect_left(attr.by_price, (minPrice, -1)) if minPrice is not None else 0
        right = bisect_right(attr.by_price, (maxPrice, float("inf"))) if maxPrice is not None else len(attr.by_price)
        lists.append(("price", f"{minPrice}-{maxPrice}", [i for _, i in attr.by_price[left:right]]))
    order = sorted(range(len(lists)), key=lambda i: len(lists[i][2]))
    work, steps = None, []
    for i in order:
        work = set(lists[i][2]) if work is None else (work & set(lists[i][2]))
        steps.append(len(work))
    if result is not None:
        assert sorted(work or []) == list(result), "intersection replay disagrees with search()"
    return {
        "lists": [{"filter": f, "key": k, "size": len(ids)} for f, k, ids in lists],
        "order": order,
        "steps": steps,
        "out": steps[-1] if steps else 0,
    }
