"""Marketplace seller-fee presets, in integer cents.

A single percentage can't express these schedules, so each preset is a function of the
item price and the shipping the buyer pays. Sources were accessed 2026-12-08.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


def _pct(cents: int, rate: float) -> int:
    return int(round(cents * rate))


def mercari(item: int, ship_charged: int) -> int:
    # 10% of item price + buyer-paid shipping; no seller processing fee.
    return _pct(item + ship_charged, 0.10)


def ebay(item: int, ship_charged: int) -> int:
    # Most categories: 13.6% of the total up to $7,500, 2.35% above, plus a per-order fee.
    # eBay's real base also includes sales tax, which this omits.
    total = item + ship_charged
    fee = _pct(min(total, 750_000), 0.136) + _pct(max(total - 750_000, 0), 0.0235)
    return fee + (40 if total > 1_000 else 30)


def poshmark(item: int, ship_charged: int) -> int:
    # $2.95 flat under $15, otherwise 20%. The buyer pays the prepaid label.
    return 295 if item < 1_500 else _pct(item, 0.20)


def depop(item: int, ship_charged: int) -> int:
    # US: 0% selling fee; payment processing 3.3% + $0.45 on item + shipping.
    return _pct(item + ship_charged, 0.033) + 45


@dataclass(frozen=True)
class FeePreset:
    id: str
    label: str
    fn: Callable[[int, int], int]
    summary: str
    source: str
    as_of: str
    verified: bool

    def fee(self, item_cents: int, ship_charged_cents: int = 0) -> int:
        return self.fn(item_cents, ship_charged_cents)


PRESETS: dict[str, FeePreset] = {
    p.id: p
    for p in [
        FeePreset("mercari", "Mercari", mercari, "10% of item + buyer-paid shipping",
                  "https://www.mercari.com/us/help_center/article/169/", "2026-10-23", True),
        FeePreset("ebay", "eBay", ebay, "13.6% of total (2.35% above $7,500) + $0.30/$0.40 per order",
                  "https://www.ebay.com/help/selling/fees-credits-invoices/selling-fees?id=4822", "2026-12-08", True),
        FeePreset("poshmark", "Poshmark", poshmark, "$2.95 under $15, otherwise 20%",
                  "https://support.poshmark.com/s/article/297755057", "2026-12-08", False),
        FeePreset("depop", "Depop (US)", depop, "0% selling fee + 3.3% + $0.45 processing",
                  "https://news.depop.com/depop-removes-selling-fees-in-the-united-states-evolves-fee-structure/",
                  "2026-12-08", False),
    ]
}


def custom(pct: float, fixed_cents: int = 0) -> FeePreset:
    return FeePreset("custom", "Custom", lambda item, ship: _pct(item + ship, pct / 100) + fixed_cents,
                     f"{pct:g}% + ${fixed_cents / 100:.2f}", "", "", True)
