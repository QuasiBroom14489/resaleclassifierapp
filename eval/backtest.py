"""Backtest the grader's price estimate on held-out Mercari listings.

Split by a stable hash of train_id: buckets 0-7 = index (the market), 8 = validation, 9 = test.
  tune: one-at-a-time ablations on a seeded validation sample -> picks a config ->
        writes eval/preregistered/test_v1.json (frozen BEFORE the test run)
  test: runs the frozen config once on a seeded test sample -> eval/report.json
Every run appends to eval/runs.jsonl (append-only).

    uv run python -m eval.backtest tune --n 4000
    uv run python -m eval.backtest test --n 20000
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

import grader  # noqa: F401
from resale_grader.pricing import priceStats

from grader.data import load_tsv
from grader.market import Market
from grader.pipeline import GradeOpts, Query, grade_listing
from grader.tokenize import tokenize

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "eval"
PREREG = EVAL / "preregistered" / "test_v1.json"


def bucket(train_id: int) -> int:
    return int.from_bytes(hashlib.blake2b(str(train_id).encode(), digest_size=8).digest(), "big") % 10


def git_sha() -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True).stdout.strip()
    except Exception:
        return "unknown"


def relist_key(r: dict) -> tuple:
    return (" ".join(tokenize(r["name"])), r["brand_name"].strip().lower())


class Baselines:
    def __init__(self, market: Market):
        self.m = market
        self.glob = statistics.median(market.prices)
        self.cache: dict = {}

    def cat_median(self, path: str):
        key = path.strip().lower()
        if key not in self.cache:
            ids = self.m.attr.by_category.get(key, [])
            self.cache[key] = statistics.median([self.m.prices[i] for i in ids]) if ids else None
        return self.cache[key]

    def submission(self, r: dict):
        """Zane's submission alone: AttributeIndex.search(brand, category) + priceStats, widening the category."""
        parts = [p for p in r["category_name"].lower().split("/") if p]
        brand = r["brand_name"].strip().lower() or None
        if brand is not None and brand not in self.m.attr.by_brand:
            brand = None
        for depth in range(len(parts), 0, -1):
            ids = self.m.attr.search(brand=brand, category="/".join(parts[:depth]))
            if len(ids) >= 5:
                return priceStats([self.m.prices[i] for i in ids])["Median"]
        return self.glob


def metrics(rows: list[dict]) -> dict:
    graded = [r for r in rows if r["est"] is not None]
    if not graded:
        return {"n": len(rows), "graded_rate": 0}
    ape = [abs(r["est"] - r["y"]) / r["y"] for r in graded]
    covered = [r for r in graded if r["p25"] is not None and r["p25"] <= r["y"] <= r["p75"]]
    exp_cov = [(r["n"] - 1) / (2 * (r["n"] + 1)) for r in graded if r["n"]]
    out = {
        "n": len(rows),
        "graded_rate": len(graded) / len(rows),
        "mae": statistics.mean(abs(r["est"] - r["y"]) for r in graded),
        "median_ape": statistics.median(ape),
        "within_25": sum(a <= 0.25 for a in ape) / len(ape),
        "coverage": len(covered) / len(graded) if graded[0].get("p25") is not None else None,
        "coverage_expected": statistics.mean(exp_cov) if exp_cov else None,
    }
    return out


def score(market: Market, base: Baselines, sample: list[dict], opts: GradeOpts, relists: set) -> dict:
    out = {"grader": [], "global": [], "category_top": [], "category_full": [], "submission": []}
    tiers: dict[str, list] = {}
    lat = []
    for r in sample:
        q = Query(title=r["name"], brand=r["brand_name"], category=r["category_name"] or "other",
                  condition=r["item_condition_id"], ask=max(r["price"], 1.0))
        try:
            g = grade_listing(q, market, opts)
        except ValueError:
            continue
        lat.append(g["ms"])
        est = g["estimate"]
        graded = g["letter"] is not None
        rec = {"y": r["price"], "est": est["median"] if graded else None, "p25": est["p25"], "p75": est["p75"],
               "n": est["n"], "relist": relist_key(r) in relists, "tier": g["confidence"]["level"]}
        out["grader"].append(rec)
        tiers.setdefault(rec["tier"], []).append(rec)
        y = r["price"]
        top = (r["category_name"].split("/")[0] if r["category_name"] else "")
        out["global"].append({"y": y, "est": base.glob, "p25": None, "p75": None, "n": 0})
        out["category_top"].append({"y": y, "est": base.cat_median(top) or base.glob, "p25": None, "p75": None, "n": 0})
        out["category_full"].append({"y": y, "est": base.cat_median(r["category_name"]) or base.glob,
                                     "p25": None, "p75": None, "n": 0})
        out["submission"].append({"y": y, "est": base.submission(r), "p25": None, "p75": None, "n": 0})
    res = {k: metrics(v) for k, v in out.items()}
    # fair comparison: every baseline scored on exactly the rows the grader graded
    mask = [x["est"] is not None for x in out["grader"]]
    res["on_graded_rows"] = {k: metrics([x for x, keep in zip(v, mask) if keep])
                             for k, v in out.items() if k != "grader"}
    res["grader_no_relists"] = metrics([x for x in out["grader"] if not x["relist"]])
    res["relist_share"] = sum(x["relist"] for x in out["grader"]) / max(1, len(out["grader"]))
    res["by_tier"] = {k: metrics(v) for k, v in tiers.items()}
    res["latency_ms"] = {"p50": statistics.median(lat), "p95": sorted(lat)[int(0.95 * len(lat)) - 1]} if lat else {}
    return res


def load_split(path: str):
    t0 = time.perf_counter()
    rows = load_tsv(path)
    idx, val, test = [], [], []
    for r in rows:
        b = bucket(r["train_id"])
        (idx if b < 8 else val if b == 8 else test).append(r)
    print(f"loaded {len(rows):,} rows in {time.perf_counter() - t0:.1f}s: index {len(idx):,} / val {len(val):,} / test {len(test):,}",
          flush=True)
    t0 = time.perf_counter()
    market = Market.build(idx)
    print(f"built market on Zane's HashMap in {time.perf_counter() - t0:.1f}s {market.build_ms}", flush=True)
    relists = {relist_key(r) for r in idx}
    return market, val, test, relists


def opts_dict(o: GradeOpts) -> dict:
    d = asdict(o)
    d.pop("fee_preset", None)
    d.pop("extra", None)
    return d


def append_run(kind: str, config: dict, res: dict, n: int) -> None:
    with open(EVAL / "runs.jsonl", "a") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "git_sha": git_sha(),
                            "submission_sha": json.loads((ROOT / "vendor/MANIFEST.json").read_text())["sha"],
                            "n": n, "config": config, "metrics": res}) + "\n")


ABLATIONS = [
    ("default", {}),
    ("digits_off", {"digits_must_match": False}),
    ("min_comps_3", {"min_comps": 3}),
    ("cond_exact", {"condition_mode": "exact"}),
    ("cond_none", {"condition_mode": "none"}),
    ("cap_2", {"cap": 0.02}),
    ("cap_10", {"cap": 0.10}),
    ("k_10", {"k": 10}),
    ("k_40", {"k": 40}),
    ("thresh_01", {"thresh": 0.1}),
    ("thresh_03", {"thresh": 0.3}),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["tune", "test"])
    ap.add_argument("--data", default=str(ROOT / "data/train.tsv"))
    ap.add_argument("--n", type=int, default=4000)
    a = ap.parse_args()
    market, val, test, relists = load_split(a.data)
    base = Baselines(market)

    if a.stage == "tune":
        sample = random.Random(8).sample(val, min(a.n, len(val)))
        results = {}
        for name, over in ABLATIONS:
            o = GradeOpts(**over)
            t0 = time.perf_counter()
            res = score(market, base, sample, o, relists)
            results[name] = res
            g = res["grader"]
            print(f"{name:12s} medAPE {g['median_ape']:.3f}  within25 {g['within_25']:.3f}  graded {g['graded_rate']:.3f}"
                  f"  ({time.perf_counter() - t0:.0f}s)", flush=True)
            append_run(f"tune:{name}", opts_dict(o), res, len(sample))
        # Pick: lowest median APE among configs that grade at least 95% of what default grades.
        floor = 0.95 * results["default"]["grader"]["graded_rate"]
        ok = {k: v for k, v in results.items() if v["grader"]["graded_rate"] >= floor}
        best_name = min(ok, key=lambda k: ok[k]["grader"]["median_ape"])
        # Combine each one-at-a-time winner that beat default by >= 0.5 points of median APE
        d = results["default"]["grader"]["median_ape"]
        combined = {}
        for name, over in ABLATIONS:
            if name in ok and ok[name]["grader"]["median_ape"] <= d - 0.005:
                for k, v in over.items():
                    if k not in combined or ok[name]["grader"]["median_ape"] < results[combined[k][1]]["grader"]["median_ape"]:
                        combined[k] = (v, name)
        cfg = GradeOpts(**{k: v for k, (v, _) in combined.items()})
        res_c = score(market, base, sample, cfg, relists)
        append_run("tune:combined", opts_dict(cfg), res_c, len(sample))
        print(f"combined     medAPE {res_c['grader']['median_ape']:.3f}  {combined}", flush=True)
        final = cfg if res_c["grader"]["median_ape"] <= results[best_name]["grader"]["median_ape"] else \
            GradeOpts(**dict(ABLATIONS)[best_name])
        if PREREG.exists():
            print(f"{PREREG} already exists; not overwriting (the test set is spent)")
            return
        PREREG.parent.mkdir(parents=True, exist_ok=True)
        PREREG.write_text(json.dumps({
            "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "git_sha": git_sha(),
            "config": opts_dict(final),
            "test_sample": {"seed": 9, "n": 20000, "split": "bucket 9 = blake2b(train_id) % 10"},
            "expectations": [
                "grader median APE lower than the category_full baseline",
                "error falls as confidence rises (High < Medium < Low)",
                "p25-p75 coverage near its n-specific expectation (n-1)/(2(n+1)), not 50%",
            ],
        }, indent=1) + "\n")
        print(f"pre-registered {PREREG.name}: {opts_dict(final)}")
    else:
        pre = json.loads(PREREG.read_text())
        runs = (EVAL / "runs.jsonl").read_text().splitlines() if (EVAL / "runs.jsonl").exists() else []
        if any(json.loads(l)["kind"] == "test:v1" for l in runs):
            sys.exit("test:v1 already ran; the test set is spent. Log changes as v2.")
        cfg = GradeOpts(**pre["config"])
        sample = random.Random(pre["test_sample"]["seed"]).sample(test, min(pre["test_sample"]["n"], len(test)))
        t0 = time.perf_counter()
        res = score(market, base, sample, cfg, relists)
        append_run("test:v1", pre["config"], res, len(sample))
        report = {"version": 1, "generated": time.strftime("%Y-%m-%d"), "rows_total": len(market) + len(val) + len(test),
                  "index_rows": len(market), "test_n": len(sample), "config": pre["config"],
                  "preregistered": pre, "results": res, "build_ms": market.build_ms}
        (EVAL / "report.json").write_text(json.dumps(report, indent=1) + "\n")
        print(json.dumps({k: res[k] for k in ("grader", "category_full", "submission")}, indent=1))
        print(f"test run done in {time.perf_counter() - t0:.0f}s")


if __name__ == "__main__":
    main()
