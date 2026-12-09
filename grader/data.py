"""Load Mercari listings without pandas, and a tiny frame shim for Zane's AttributeIndex.

Zane's `AttributeIndex.build(listings)` and `searchLinear(listings, ...)` only call
`listings.iterrows()` and index rows by column name, so a list of dicts works. That
keeps pandas out of the browser (Pyodide).
"""

from __future__ import annotations

import csv
import sys
from typing import Iterable, Iterator

COLUMNS = ("train_id", "name", "brand_name", "category_name", "item_condition_id", "price", "shipping")

csv.field_size_limit(sys.maxsize)


def clean_row(raw: dict) -> dict | None:
    """Normalize one raw row the same way Zane's loadListings does (price > 0, empty strings for missing)."""
    try:
        price = float(raw["price"])
    except (TypeError, ValueError):
        return None
    if price <= 0:
        return None
    return {
        "train_id": int(raw["train_id"]),
        "name": raw.get("name") or "",
        "brand_name": raw.get("brand_name") or "",
        "category_name": raw.get("category_name") or "",
        # Zane's HashMap hashes str(key), so condition must be an int, never "3" or 3.0
        "item_condition_id": int(float(raw["item_condition_id"])),
        "price": price,
        "shipping": int(float(raw["shipping"])),
    }


def load_tsv(path: str, limit: int | None = None) -> list[dict]:
    rows: list[dict] = []
    with open(path, newline="", encoding="utf-8") as f:
        for raw in csv.DictReader(f, delimiter="\t"):
            row = clean_row(raw)
            if row is not None:
                rows.append(row)
                if limit is not None and len(rows) >= limit:
                    break
    return rows


class ListingsFrame:
    """Just enough of a DataFrame for Zane's code: `.iterrows()` yielding (position, row)."""

    def __init__(self, rows: list[dict]):
        self.rows = rows

    def iterrows(self) -> Iterator[tuple[int, dict]]:
        return enumerate(self.rows)

    def __len__(self) -> int:
        return len(self.rows)


def to_columns(rows: Iterable[dict]) -> dict:
    """Compact columnar form for shipping to the browser (titles only; no descriptions)."""
    rows = list(rows)
    brands: dict[str, int] = {}
    cats: dict[str, int] = {}
    out = {"name": [], "brand": [], "cat": [], "cond": [], "price": [], "ship": [], "tid": []}
    for r in rows:
        out["name"].append(r["name"])
        out["brand"].append(brands.setdefault(r["brand_name"], len(brands)))
        out["cat"].append(cats.setdefault(r["category_name"], len(cats)))
        out["cond"].append(r["item_condition_id"])
        out["price"].append(r["price"])
        out["ship"].append(r["shipping"])
        out["tid"].append(r["train_id"])
    out["brands"] = list(brands)
    out["cats"] = list(cats)
    return out


def from_columns(cols: dict) -> list[dict]:
    brands, cats = cols["brands"], cols["cats"]
    return [
        {
            "train_id": cols["tid"][i],
            "name": cols["name"][i],
            "brand_name": brands[cols["brand"][i]],
            "category_name": cats[cols["cat"][i]],
            "item_condition_id": cols["cond"][i],
            "price": cols["price"][i],
            "shipping": cols["ship"][i],
        }
        for i in range(len(cols["name"]))
    ]
