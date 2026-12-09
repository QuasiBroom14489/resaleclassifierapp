from bisect import bisect_left, bisect_right
from re import match

from resale_grader.hashmap import HashMap
from resale_grader.pricing import priceStats


class AttributeIndex:
    def __init__(self, mapUsed=HashMap):
        self.by_brand = mapUsed()
        self.by_category = mapUsed()
        self.by_condition = mapUsed()
        self.by_price = []
        self.listings = None

    def build(self, listings):
        self.listings = listings
        # iterrows allows loop through data frame 1 row at a time
        for index, row in listings.iterrows():
            # strip and to lower so that brand names that have trailing spaces or different capitalization are still same
            brand = row["brand_name"].strip().lower()

            if brand:
                if brand in self.by_brand:
                    self.by_brand.get(brand).append(index)
                else:
                    self.by_brand[brand] = [index]

            category = row["category_name"].strip().lower()
            # the mercari dataset that I am use=ing handles categories with multiple levels Ex: mens/shoes/boots
            # these listing should be stored in: "mens", "mens/shoes", and "mens/shoes/boots"
            parts = category.split("/")
            prefixes = []

            i = 0
            prefix = parts[i]
            while i < len(parts):
                prefixes.append(prefix)
                i += 1

                if i < len(parts):
                    prefix = prefix + "/" + parts[i]

            # same as by brand check if exists if not add if it does just add the index to the list of vals
            for prefix in prefixes:
                if prefix in self.by_category:
                    self.by_category.get(prefix).append(index)
                else:
                    self.by_category[prefix] = [index]

            condition = row["item_condition_id"]

            if condition in self.by_condition:
                self.by_condition.get(condition).append(index)
            else:
                self.by_condition[condition] = [index]

            price = row["price"]
            self.by_price.append((price, index))

        self.by_price.sort()

    def search(
        self, brand=None, category=None, condition=None, minPrice=None, maxPrice=None
    ):
        matches = []

        # check if attribute is none, if not add all of the ids to matches

        if brand is not None:
            brand = brand.strip().lower()
            ids = self.by_brand.get(brand, [])
            matches.append(ids)

        if category is not None:
            category = category.strip().lower()
            ids = self.by_category.get(category, [])
            matches.append(ids)

        if condition is not None:
            ids = self.by_condition.get(condition, [])
            matches.append(ids)

        # Add Binary search for min and max price
        # can use python bisect functions

        if minPrice is not None or maxPrice is not None:
            if minPrice is not None:
                left = bisect_left(self.by_price, (minPrice, -1))
            else:
                left = 0

            if maxPrice is not None:
                right = bisect_right(self.by_price, (maxPrice, float("inf")))
            else:
                right = len(self.by_price)

            priceIds = [listingID for price, listingID in self.by_price[left:right]]

            matches.append(priceIds)

        # we now have matces wich contains at most four lists of id "matches" for each respective attribute
        # We sort matches by length because starting with the smallest list makes handling set intersection more efficient
        # ex: len(matches[condition]) = 50,000. len(matches[brand]) = 2000 len(matches[category]) = 300
        # there can at most be 300 elements in the intersection so start with category attribute
        if not matches:
            raise ValueError("At least one search filter is required")

        matches.sort(key=len)
        result = set(matches[0])

        # intersection_update modifies set to only keep elements shared with other set
        # index 0 already processed so start at 1

        for l in matches[1:]:
            result.intersection_update(l)

        return sorted(result)

    def searchStats(
        self, brand=None, category=None, condition=None, minPrice=None, maxPrice=None
    ):
        # self.listings already initialized none in init
        if self.listings is None:
            raise ValueError("Index not build")

        results = self.search(brand, category, condition, minPrice, maxPrice)
        prices = []

        for listingID in results:
            prices.append(self.listings.iloc[listingID]["price"])

        return priceStats(prices)


# search until found all the way through list  O(n)
def searchLinear(
    listings, brand=None, category=None, condition=None, minPrice=None, maxPrice=None
):

    filters = [brand, category, condition, minPrice, maxPrice]

    if all(f is None for f in filters):
        raise ValueError("At least one search filter required")

    results = []

    if category is not None:
        category = category.strip().lower()

    if brand is not None:
        brand = brand.strip().lower()

    for listingID, row in listings.iterrows():
        if brand is not None:
            rowBrand = row["brand_name"].strip().lower()

            if not rowBrand or rowBrand != brand:
                continue

        if condition is not None:
            if row["item_condition_id"] != condition:
                continue

        if category is not None:
            rowCategory = row["category_name"].strip().lower()
            searchCategory = category
            if not (
                rowCategory == searchCategory
                or rowCategory.startswith(searchCategory + "/")
            ):
                continue

        price = row["price"]

        if minPrice is not None and price < minPrice:
            continue
        if maxPrice is not None and price > maxPrice:
            continue

        results.append(listingID)

    return results


if __name__ == "__main__":
    from resale_grader.data import loadListings

    listings = loadListings("data/subset_10k.tsv")
    index = AttributeIndex()
    index.build(listings)

    print(index.search(brand="Nike", category="Men/Shoes", condition=1)[:10])

    results = index.search(brand="Nike", category="Men/Shoes", condition=1)
    print("Total matches:", len(results))

    for listingID in results[:5]:
        row = listings.iloc[listingID]
        print(row["brand_name"], row["category_name"], row["item_condition_id"])
