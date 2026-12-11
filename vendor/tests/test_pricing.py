import unittest

from resale_grader.pricing import median, percentile, priceStats

prices = [10, 20, 30, 40]


class TestPricingMethods(unittest.TestCase):
    def testMedianOdd(self):
        self.assertEqual(median([10, 20, 30]), 20)

    def testMedianEven(self):
        self.assertEqual(median([10, 20, 30, 30]), 25)

    def testUnordered(self):
        self.assertEqual(median([30, 10, 40, 90, 60, 80, 1]), 40)

    def testMedianEmpty(self):
        self.assertIsNone(median([]))

    def testMedianSingle(self):
        self.assertEqual(median([10]), 10)

    def testPercentile25(self):
        self.assertEqual(percentile(prices, 0.25), 17.5)

    def testPercentile50(self):
        self.assertEqual(percentile(prices, 0.50), 25)

    def testPercentile75(self):
        self.assertEqual(percentile(prices, 0.75), 32.5)

    def testPercentileMin(self):
        self.assertEqual(percentile(prices, 0), 10)

    def testPercentileMax(self):
        self.assertEqual(percentile(prices, 1), 40)

    def testPercentileEmpty(self):
        self.assertIsNone(percentile([], 0.25))

    def testPercentileSingle(self):
        self.assertEqual(percentile([15], 0.75), 15)

    def testPriceStatsNormal(self):
        expected = {
            "Count": 5,
            "Median": 30,
            "25th Percentile": 20,
            "75th Percentile": 40,
            "Minimum": 10,
            "Maximum": 50,
        }

        self.assertEqual(priceStats([10, 20, 30, 40, 50]), expected)

    def testPriceStatsEmpty(self):
        expected = {
            "Count": 0,
            "Median": None,
            "25th Percentile": None,
            "75th Percentile": None,
            "Minimum": None,
            "Maximum": None,
        }

        self.assertEqual(priceStats([]), expected)

    def testPriceStatsSingle(self):
        expected = {
            "Count": 1,
            "Median": 20,
            "25th Percentile": 20,
            "75th Percentile": 20,
            "Minimum": 20,
            "Maximum": 20,
        }

        self.assertEqual(priceStats([20]), expected)

    def testPriceStatsUnordered(self):
        expected = {
            "Count": 5,
            "Median": 30,
            "25th Percentile": 20,
            "75th Percentile": 40,
            "Minimum": 10,
            "Maximum": 50,
        }

        self.assertEqual(priceStats([50, 10, 40, 20, 30]), expected)

    def testMedianPresorted(self):
        self.assertEqual(median([10, 20, 30, 40], True), 25)

    def testPercentilePresorted(self):
        self.assertEqual(percentile([10, 20, 30, 40], 0.25, True), 17.5)
