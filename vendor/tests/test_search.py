import re
import unittest

import pandas as pd

from resale_grader.search import AttributeIndex, searchLinear


class TestAttributeIndex(unittest.TestCase):
    # setup function for unittest allows us to know what expected output is rather than using entire set.
    def setUp(self):
        self.listings = pd.DataFrame(
            [
                {
                    "brand_name": "Nike",
                    "category_name": "Men/Shoes/Sneakers",
                    "item_condition_id": 1,
                    "price": 90.0,
                },
                {
                    "brand_name": "Adidas",
                    "category_name": "Men/Shoes/Running",
                    "item_condition_id": 2,
                    "price": 40.0,
                },
                {
                    "brand_name": "Nike",
                    "category_name": "Men/Shirts",
                    "item_condition_id": 1,
                    "price": 50.0,
                },
                {
                    "brand_name": "",
                    "category_name": "Kids/Shoes",
                    "item_condition_id": 1,
                    "price": 20.0,
                },
            ]
        )

        self.index = AttributeIndex()
        self.index.build(self.listings)

    def testBrandSearch(self):
        results = self.index.search(brand="Nike")
        self.assertEqual(results, [0, 2])

    def testCategoryPrefix(self):
        results = self.index.search(category="Men/Shoes")
        self.assertEqual(results, [0, 1])

    def testMultipleFilters(self):
        results = self.index.search(brand="Nike", category="Men/Shoes", condition=1)
        self.assertEqual(results, [0])

    def testUnknownBrand(self):
        results = self.index.search(brand="SuperTottttallyRealBrand")
        self.assertEqual(results, [])

    def testCaseSensitiity(self):
        results = self.index.search(brand="NIKE")
        self.assertEqual(results, [0, 2])

    def testCompareHashVsDict(self):
        dictIndex = AttributeIndex(mapUsed=dict)
        dictIndex.build(self.listings)

        customResults = self.index.search(
            brand="Nike", category="Men/Shoes", condition=1
        )
        dictResults = dictIndex.search(brand="Nike", category="Men/Shoes", condition=1)

        self.assertEqual(customResults, dictResults)

    def testEmptyBrand(self):
        results = self.index.search(category="Kids/shoes")
        self.assertEqual(results, [3])

    def testPriceIndexSorted(self):
        prices = [price for price, index in self.index.by_price]
        self.assertEqual(prices, sorted(prices))

    def testPriceRange(self):
        results = self.index.search(minPrice=30, maxPrice=50)
        self.assertEqual(results, [1, 2])

    def testPriceWithBrand(self):
        results = self.index.search(brand="nike", minPrice=30, maxPrice=60)
        self.assertEqual(results, [2])

    def testPriceBounds(self):
        results = self.index.search(minPrice=40, maxPrice=40)
        self.assertEqual(results, [1])

    def testEmptyBounds(self):
        results = self.index.search(minPrice=60, maxPrice=80)
        self.assertEqual(results, [])

    def testNoFilters(self):
        with self.assertRaises(ValueError):
            self.index.search()

    def testSearchStats(self):
        stats = self.index.searchStats(brand="Nike")

        expected = {
            "Count": 2,
            "Median": 70,
            "25th Percentile": 60,
            "75th Percentile": 80,
            "Minimum": 50,
            "Maximum": 90,
        }

        self.assertEqual(stats, expected)

    def testSearchStatsEmpty(self):
        stats = self.index.searchStats(brand="UnknownBrand")

        expected = {
            "Count": 0,
            "Median": None,
            "25th Percentile": None,
            "75th Percentile": None,
            "Minimum": None,
            "Maximum": None,
        }

        self.assertEqual(stats, expected)

    def testSearchStatsPriceRange(self):
        stats = self.index.searchStats(minPrice=30, maxPrice=60)

        expected = {
            "Count": 2,
            "Median": 45,
            "25th Percentile": 42.5,
            "75th Percentile": 47.5,
            "Minimum": 40,
            "Maximum": 50,
        }

        self.assertEqual(stats, expected)

    def testSearchStatsNotBuilt(self):
        index = AttributeIndex()

        with self.assertRaises(ValueError):
            index.searchStats(brand="Nike")

    def testLinearBrand(self):
        indexed = self.index.search(brand="Nike")
        linear = searchLinear(self.listings, brand="Nike")

        self.assertEqual(indexed, linear)

    def testLinearCategory(self):
        indexed = self.index.search(category="Men/Shoes")
        linear = searchLinear(self.listings, category="Men/Shoes")

        self.assertEqual(indexed, linear)

    def testLinearCondition(self):
        indexed = self.index.search(condition=1)
        linear = searchLinear(self.listings, condition=1)

        self.assertEqual(linear, indexed)

    def testLinearPriceRange(self):
        indexed = self.index.search(minPrice=30, maxPrice=60)
        linear = searchLinear(self.listings, minPrice=30, maxPrice=60)

        self.assertEqual(indexed, linear)

    def testLinearMultipleFilters(self):
        indexed = self.index.search(brand="Nike", condition=1, maxPrice=60)
        linear = searchLinear(self.listings, brand="Nike", condition=1, maxPrice=60)

        self.assertEqual(indexed, linear)

    def testLinearUnknownBrand(self):
        indexed = self.index.search(brand="UnknownBrand")
        linear = searchLinear(self.listings, brand="UnknownBrand")

        self.assertEqual(indexed, linear)

    def testLinearEmptyBrand(self):
        self.assertEqual(searchLinear(self.listings, brand=""), [])

    def testLinearCaseSensitivity(self):
        self.assertEqual(
            searchLinear(self.listings, brand="NIKE"),
            searchLinear(self.listings, brand="Nike"),
        )

    def testLinearNoFilters(self):
        with self.assertRaises(ValueError):
            searchLinear(self.listings)
