"""Confidence: the weakest of four factors sets the level."""

from __future__ import annotations

LEVELS = ("High", "Medium", "Low")

MIN_GRADE = 3  # fewer comps than this: no letter at all


def _level(value: float, high, med, higher_is_better: bool = True) -> str:
    if higher_is_better:
        return "High" if value >= high else "Medium" if value >= med else "Low"
    return "High" if value <= high else "Medium" if value <= med else "Low"


def confidence(n: int, iqr_rel: float, depth: int, mean_sim: float) -> dict:
    if n < MIN_GRADE:
        return {"level": "Insufficient", "limiting": "comps",
                "reasons": [f"Only {n} comparable listing{'s' if n != 1 else ''} found"]}
    factors = {
        "comps": (_level(n, 10, 5), f"{n} comparable listings"),
        "spread": (_level(iqr_rel, 0.5, 1.0, higher_is_better=False),
                   f"prices spread {iqr_rel:.0%} of the median"),
        "fallback": ("High" if depth == 0 else "Medium" if depth <= 2 else "Low",
                     "exact category" if depth == 0 else f"widened the search {depth} step{'s' if depth > 1 else ''}"),
        "similarity": (_level(mean_sim, 0.4, 0.25), f"average title match {mean_sim:.0%}"),
    }
    worst = max(factors, key=lambda k: LEVELS.index(factors[k][0]))
    return {
        "level": factors[worst][0],
        "limiting": worst,
        "reasons": [factors[worst][1]] + [v[1] for k, v in factors.items() if k != worst],
        "factors": {k: v[0] for k, v in factors.items()},
    }
