"""Profit, margin and the A–F grade (from the original proposal), in integer cents."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from grader.fees import FeePreset

# Lower bounds are inclusive: A >= 40%, B >= 25%, C >= 10%, D >= 0%, F < 0%.
CUTOFFS = (("A", 0.40), ("B", 0.25), ("C", 0.10), ("D", 0.0))
ORDER = "ABCDF"


def letter(margin: float) -> str:
    m = round(margin, 4)
    for g, t in CUTOFFS:
        if m >= t:
            return g
    return "F"


@dataclass
class Econ:
    est: int
    ship_charged: int
    fee: int
    resale_label: int
    net: int
    cost: int
    profit: int
    margin: float
    letter: str

    def to_dict(self) -> dict:
        return asdict(self)


def economics(est: int, ask: int, buy_ship: int, preset: FeePreset,
              ship_charged: int = 0, resale_label: int = 0) -> Econ:
    """cost = ask + buy_ship; net = est + ship_charged − fee − resale_label; margin = profit / cost."""
    if ask + buy_ship <= 0:
        raise ValueError("asking price plus shipping must be more than $0")
    fee = preset.fee(est, ship_charged)
    net = est + ship_charged - fee - resale_label
    cost = ask + buy_ship
    profit = net - cost
    margin = profit / cost
    return Econ(est, ship_charged, fee, resale_label, net, cost, profit, margin, letter(margin))


def band(p25: int, p75: int, ask: int, buy_ship: int, preset: FeePreset,
         ship_charged: int = 0, resale_label: int = 0) -> tuple[str, str]:
    """The letters you'd get if the item sold at the 25th vs 75th percentile, best first."""
    lo = economics(p25, ask, buy_ship, preset, ship_charged, resale_label).letter
    hi = economics(p75, ask, buy_ship, preset, ship_charged, resale_label).letter
    a, b = sorted((lo, hi), key=ORDER.index)
    return (a, b)


def max_ask_for(target: str, net: int, buy_ship: int) -> int | None:
    """Highest asking price (cents) that still earns `target`: net / (1 + cutoff) − buy_ship."""
    t = dict(CUTOFFS)[target]
    v = int(net / (1 + t)) - buy_ship
    return v if v > 0 else None
