import heapq
import random

import pytest

import grader  # noqa: F401  (puts vendor/ on the path)
from resale_grader.hashmap import HashMap

from grader.confidence import confidence
from grader.economics import band, economics, letter, max_ask_for
from grader.fees import PRESETS, custom
from grader.market import Market, live_keys
from grader.pipeline import GradeOpts, Query, _comps_for_pool, grade_listing, jaccard, ladder
from grader.tokenize import tokenize
from grader.trace import Tracer, djb2_steps, intersect_event, lookup_event


def row(i, name, brand, cat, cond, price):
    return {"train_id": i, "name": name, "brand_name": brand, "category_name": cat,
            "item_condition_id": cond, "price": price, "shipping": 0}


ROWS = [
    row(0, "Nike Air Max 90 white", "Nike", "Men/Shoes/Athletic", 3, 40.0),
    row(1, "Nike Air Max 90 infrared", "Nike", "Men/Shoes/Athletic", 2, 60.0),
    row(2, "Nike air max 95", "Nike", "Men/Shoes/Athletic", 3, 55.0),
    row(3, "nike air max 90 black", "Nike", "Men/Shoes/Athletic", 4, 30.0),
    row(4, "Nike Air Max 90", "Nike", "Men/Shoes/Athletic", 3, 45.0),
    row(5, "Adidas Ultraboost", "Adidas", "Men/Shoes/Athletic", 3, 70.0),
    row(6, "Air Max 90 Nike kids", "Nike", "Kids/Shoes/Athletic", 3, 20.0),
    row(7, "Lululemon align leggings", "Lululemon", "Women/Athletic Apparel/Pants", 2, 48.0),
    row(8, "iPhone 7 128gb", "Apple", "Electronics/Phones", 3, 300.0),
    row(9, "iPhone 6 128gb", "Apple", "Electronics/Phones", 3, 150.0),
]


@pytest.fixture(scope="module")
def market():
    return Market.build(ROWS)


# tokenizer
def test_tokenize_keeps_digits_drops_letters_and_stopwords():
    assert tokenize("Apple iPhone 7 — 128GB!! NWT [rm] a") == ["apple", "iphone", "7", "128gb"]


def test_tokenize_folds_accents_and_dedupes():
    assert tokenize("Café café CAFÉ") == ["cafe"]


# fees (cents)
@pytest.mark.parametrize("item,expected", [(1499, 295), (1500, 300), (0, 295)])
def test_poshmark_threshold(item, expected):
    assert PRESETS["poshmark"].fee(item) == expected


@pytest.mark.parametrize("item,expected", [(1000, 136 + 30), (1001, 136 + 40), (750_000, 102_000 + 40)])
def test_ebay_thresholds(item, expected):
    assert PRESETS["ebay"].fee(item) == expected


def test_mercari_includes_buyer_shipping():
    assert PRESETS["mercari"].fee(5000, 800) == 580


def test_custom_preset():
    assert custom(12.5, 30).fee(1000) == 155


# economics
@pytest.mark.parametrize("m,g", [(0.40, "A"), (0.3999, "B"), (0.25, "B"), (0.10, "C"), (0.0, "D"), (-0.0001, "F")])
def test_grade_boundaries(m, g):
    assert letter(m) == g


def test_economics_hand_checked():
    # est $35, Mercari 10% -> fee $3.50, net $31.50, cost $25 -> profit $6.50, margin 26%
    e = economics(3500, 2500, 0, PRESETS["mercari"])
    assert (e.fee, e.net, e.profit, e.letter) == (350, 3150, 650, "B")
    assert e.margin == pytest.approx(0.26)


def test_economics_rejects_zero_cost():
    with pytest.raises(ValueError):
        economics(1000, 0, 0, PRESETS["mercari"])


def test_band_sorted_best_first():
    assert band(1000, 9000, 2000, 0, PRESETS["mercari"]) == ("A", "F")


def test_max_ask_reaches_target_and_not_reachable():
    e = economics(5000, 1000, 0, PRESETS["mercari"])
    ma = max_ask_for("A", e.net, 0)
    assert economics(5000, ma, 0, PRESETS["mercari"]).letter == "A"
    assert max_ask_for("A", 100, 500) is None


# confidence
def test_confidence_weakest_link_and_insufficient():
    assert confidence(2, 0.1, 0, 0.9)["level"] == "Insufficient"
    c = confidence(20, 0.2, 0, 0.1)
    assert c["level"] == "Low" and c["limiting"] == "similarity"
    assert confidence(12, 0.3, 0, 0.5)["level"] == "High"


# similarity + top-k
def test_jaccard_edges():
    a = frozenset("ab")
    assert jaccard(a, a) == 1 and jaccard(a, frozenset("cd")) == 0 and jaccard(frozenset(), frozenset()) == 0


def test_bounded_heap_matches_sort():
    rng = random.Random(7)

    class M:  # minimal market stand-in
        tokens = []

    vocab = [f"w{i}" for i in range(30)]
    M.tokens = [frozenset(rng.sample(vocab, 5)) for _ in range(400)]
    q = frozenset(vocab[:5])
    opts = GradeOpts(k=10, thresh=0.0, digits_must_match=False)
    _, _, comps = _comps_for_pool(M, q, list(range(400)), None, opts)
    expect = heapq.nlargest(10, ((jaccard(q, t), -i) for i, t in enumerate(M.tokens)))
    assert comps == [(-neg, sc) for sc, neg in expect]


# ladder
def test_ladder_skips_brand_rungs_for_unknown_brand(market):
    assert all(r["brand"] is None for r in ladder(market, "NoSuchBrand", "Men/Shoes/Athletic"))
    rungs = ladder(market, "Nike", "Men/Shoes/Athletic")
    assert rungs[0] == {"brand": "nike", "category": "men/shoes/athletic"}
    assert rungs[-1] == {"brand": None, "category": "men"}


def test_ladder_requires_category(market):
    with pytest.raises(ValueError):
        ladder(market, "Nike", "")


# end to end
def test_grade_listing_end_to_end(market):
    q = Query(title="Nike Air Max 90", brand="Nike", category="Men/Shoes/Athletic", condition=3, ask=25)
    r = grade_listing(q, market, GradeOpts(min_comps=3, condition_mode="none"))
    ids = [c["id"] for c in r["comps"]]
    assert 5 not in ids and 7 not in ids  # no Adidas, no leggings
    assert r["letter"] in "ABCDF" and r["estimate"]["n"] >= 3


def test_digits_must_match(market):
    q = Query(title="iPhone 7 128gb", brand="Apple", category="Electronics/Phones", ask=100)
    r = grade_listing(q, market, GradeOpts(min_comps=1, thresh=0.0))
    assert [c["id"] for c in r["comps"]] == [8]


def test_insufficient_has_no_letter(market):
    q = Query(title="Lululemon align", brand="Lululemon", category="Women/Athletic Apparel/Pants", ask=10)
    r = grade_listing(q, market)
    assert r["letter"] is None and r["confidence"]["level"] == "Insufficient"


# trace faithfulness (replays checked against Zane's own HashMap.get / search)
def test_djb2_replay_matches_hash():
    m = HashMap()
    for k in ["nike", "men/shoes", 3, "air"]:
        assert djb2_steps(k)[-1][1] % m.capacity == m.hash(k)


def test_lookup_replay_matches_get_under_collisions():
    m = HashMap()
    m.hash = lambda key: 0  # force every key into one probe chain (instance attr, class untouched)
    for i in range(5):
        m[f"k{i}"] = [i]
    ev = lookup_event(m, "k3", "test")
    assert [p["state"] for p in ev["probes"]] == ["occupied"] * 3 + ["match"]
    miss = lookup_event(m, "zzz", "test")
    assert miss["probes"][-1]["state"] == "empty" and not miss["found"]


def test_intersect_replay_matches_search(market):
    res = market.attr.search(brand="Nike", category="Men/Shoes", condition=3)
    ev = intersect_event(market.attr, "Nike", "Men/Shoes", 3, result=res)
    assert ev["out"] == len(res) and ev["steps"] == sorted(ev["steps"], reverse=True)


def test_traced_and_untraced_grades_match(market):
    q = Query(title="Nike Air Max 90", brand="Nike", category="Men/Shoes/Athletic", condition=3, ask=25)
    a = grade_listing(q, market)
    tr = Tracer()
    b = grade_listing(q, market, tracer=tr)
    strip = lambda r: {k: v for k, v in r.items() if k != "ms"}
    assert strip(a) == strip(b) and tr.events


def test_live_keys_counts_entries(market):
    assert live_keys(market.attr.by_brand) == len({r["brand_name"].lower() for r in ROWS})
