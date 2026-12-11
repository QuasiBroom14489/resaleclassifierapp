# Calculate median - check list not empty, create sorted copy, get len, return // 2 (integer division). Worst case nlogn because sorted function
def median(prices, presorted=False):
    if not prices:
        return None

    if not presorted:
        prices = sorted(prices)

    n = len(prices)
    mid = n // 2

    if n % 2 == 0:
        return (prices[mid - 1] + prices[mid]) / 2

    return prices[mid]


# percentile calculation we want to calculate p percentile of list of prices. Result = Lower + weight(Upper-Lower)
def percentile(prices, p, presorted=False):
    if not 0 <= p <= 1:
        raise ValueError("P must be between 0 and 1")

    if not prices:
        return None

    if not presorted:
        prices = sorted(prices)

    n = len(prices)
    position = p * (n - 1)

    lower = int(position)
    # if lower != n-1:
    #     upper = lower + 1
    upper = min(lower + 1, n - 1)

    weight = position - lower

    return prices[lower] + weight * (prices[upper] - prices[lower])


# I can sort in this method to reduce time sorting seperatley for min max and median is slow
def priceStats(prices):

    if not prices:
        return {
            "Count": 0,
            "Median": None,
            "25th Percentile": None,
            "75th Percentile": None,
            "Minimum": None,
            "Maximum": None,
        }

    prices = sorted(prices)

    stats = {
        "Count": len(prices),
        "Median": median(prices, presorted=True),
        "25th Percentile": percentile(prices, 0.25, presorted=True),
        "75th Percentile": percentile(prices, 0.75, presorted=True),
        "Minimum": prices[0],
        "Maximum": prices[-1],
    }
    return stats
