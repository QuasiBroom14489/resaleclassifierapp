"""`rca grade ...`: grade one listing against a local Mercari TSV."""

from __future__ import annotations

import argparse
import json
import time

from grader.data import load_tsv
from grader.fees import PRESETS
from grader.market import Market
from grader.pipeline import GradeOpts, Query, grade_listing


def main() -> None:
    ap = argparse.ArgumentParser(prog="rca", description="Resale grader")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grade", help="grade one listing")
    g.add_argument("--title", required=True)
    g.add_argument("--category", required=True, help='e.g. "Men/Shoes/Athletic"')
    g.add_argument("--brand", default="")
    g.add_argument("--condition", type=int, choices=[1, 2, 3, 4, 5])
    g.add_argument("--price", type=float, required=True, help="asking price you'd pay")
    g.add_argument("--shipping", type=float, default=0.0, help="shipping you'd pay to buy it")
    g.add_argument("--label", type=float, default=0.0, help="label cost when you resell")
    g.add_argument("--preset", default="mercari", choices=list(PRESETS))
    g.add_argument("--data", default="data/subset_100k.tsv")
    g.add_argument("--json", action="store_true")
    a = ap.parse_args()

    t0 = time.perf_counter()
    market = Market.build(load_tsv(a.data))
    build_s = time.perf_counter() - t0
    q = Query(title=a.title, category=a.category, brand=a.brand, condition=a.condition, ask=a.price,
              buy_ship=a.shipping, resale_label=a.label, preset=a.preset)
    r = grade_listing(q, market, GradeOpts())
    if a.json:
        print(json.dumps(r, indent=2, default=str))
        return
    est, conf = r["estimate"], r["confidence"]
    print(f"\nindexed {len(market):,} listings in {build_s:.1f}s · graded in {r['ms']:.1f} ms")
    if r["letter"] is None:
        print(f"Not enough comparable listings ({conf['reasons'][0]})")
        return
    e = r["econ"]
    print(f"\n  Grade {r['letter']}   (could be {r['band'][0]}–{r['band'][1]})   confidence {conf['level']}: {conf['reasons'][0]}")
    print(f"  Est. resale ${est['median']:.2f}  (middle half ${est['p25']:.2f}–${est['p75']:.2f}, {est['n']} comps)")
    print(f"  {r['preset']['label']} fee ${e['fee']/100:.2f} · net ${e['net']/100:.2f} · cost ${e['cost']/100:.2f}")
    print(f"  Profit ${e['profit']/100:.2f} · margin {e['margin']:.0%}")
    ma = r["max_ask"]["A"]
    print(f"  Max ask for an A: {'$%.2f' % (ma/100) if ma else 'not reachable'}")
    print("\n  Top comps:")
    for c in r["comps"][:5]:
        print(f"    {c['score']:.2f}  ${c['price']:>7.2f}  {c['title']}")


if __name__ == "__main__":
    main()
