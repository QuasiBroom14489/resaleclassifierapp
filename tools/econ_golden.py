"""Generate golden fixtures for the TypeScript economics twin (web/src/lib/econ.ts)."""

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from grader.economics import economics, max_ask_for  # noqa: E402
from grader.fees import PRESETS  # noqa: E402

rng = random.Random(3)
edge = [0, 1, 999, 1000, 1001, 1499, 1500, 1501, 4999, 5000, 749_999, 750_000, 750_001]
cases = []
for preset in PRESETS:
    for est in edge + [rng.randint(100, 50_000) for _ in range(150)]:
        ask = rng.choice([1, 500, 2500, 9999, rng.randint(1, 60_000)])
        bs = rng.choice([0, 0, 499, 800])
        sc = rng.choice([0, 0, 650])
        e = economics(est, ask, bs, PRESETS[preset], sc)
        cases.append({"preset": preset, "est": est, "ask": ask, "buy_ship": bs, "ship_charged": sc, "fee": e.fee,
                      "net": e.net, "profit": e.profit, "letter": e.letter, "max_ask_A": max_ask_for("A", e.net, bs)})
(ROOT / "web/scripts/econ_golden.json").write_text(json.dumps(cases))
print(f"{len(cases)} cases")
