// Explanations shown in the X-ray. Zane's submission docs are the source of truth.
// status "from-readme": quoted verbatim from his README / docs/analysis.md (read via git show, never edited).
// status "draft-from-code": written by AI from what the vendored code does and from Zane's own
// code comments, which it never extends into reasons he didn't give. The UI labels each one.

export interface Explain {
  id: string;
  title: string;
  status: "draft-from-code" | "from-readme";
  source: string;
  body: string[];
  complexity?: string;
}

export const EXPLAIN: Record<string, Explain> = {
  djb2: {
    id: "djb2",
    title: "Hashing a key (djb2)",
    status: "draft-from-code",
    source: "AI summary of hashmap.py · HashMap.hash and its comments",
    body: [
      "The key is turned into a string with str(key), so the condition 3 and the brand \"nike\" go through the same function.",
      "h starts at 5381. For every character, h becomes h × 33 + the character's code, kept to 32 bits. The slot is h % capacity.",
      "From the code comment: djb2 accounts for the order of characters, so \"abc\" does not just hash to the same value as \"cba\". After % capacity two keys can still share a slot (at capacity 8, both land in slot 3), and linear probing handles that.",
    ],
    complexity: "O(length of the key)",
  },
  probing: {
    id: "probing",
    title: "Collisions: linear probing",
    status: "from-readme",
    source: "docs/analysis.md §2 (text), §5 (complexity) @ce48b60",
    body: [
      "When a key hashes to an occupied position, the map checks the following positions until it finds the key or an available slot, wrapping around the table as necessary.",
      "Linear probing is simple and has good locality, but it can cause primary clustering. Groups of occupied slots can grow as new keys collide with them, increasing the number of probes required.",
    ],
    complexity: "Hash map lookup / deletion: Expected O(1), worst O(u) · Probing depends on collisions",
  },
  resize: {
    id: "resize",
    title: "Load factor, resizing and tombstones",
    status: "from-readme",
    source: "docs/analysis.md §2 (text), §5 (complexity) @ce48b60",
    body: [
      "Resizing the table as it fills helps keep probing costs manageable. The design uses a target load factor of 0.7 and doubles the capacity when resizing.",
      "Deletion uses tombstones rather than simply marking a slot empty. Clearing a slot would break a probe chain and could cause a lookup to stop before reaching a key that was inserted after a collision. A tombstone preserves the chain while allowing the position to be reused later.",
    ],
    complexity: "Hash map insertion: Expected amortized O(1) · Hash map resize: Expected O(u), Reinsert live entries",
  },
  prefixes: {
    id: "prefixes",
    title: "Category shelves: every prefix is a key",
    status: "from-readme",
    source: "docs/analysis.md §3 (text), §5 (complexity) @ce48b60",
    body: [
      "Each attribute map associates a normalized attribute value with a list of listing IDs. For example, the brand map might store nike -> [0, 4, 12].",
      "The category index stores every prefix of a category path. A listing in Men/Shoes/Sneakers is indexed under men, men/shoes, and men/shoes/sneakers. This allows a search at a broader category level without scanning all category strings. The tradeoff is extra storage for the additional posting lists.",
    ],
    complexity: "Build attribute maps: Expected O(Nd) · Store brand, condition, and category prefixes",
  },
  intersect: {
    id: "intersect",
    title: "Combining filters: smallest list first",
    status: "from-readme",
    source: "docs/analysis.md §3 (text), §5 (complexity) @ce48b60",
    body: [
      "For a query with multiple filters, the search retrieves the relevant ID lists and sorts them by length. It converts the smallest list into a set, intersects it with the remaining lists, and returns sorted matching IDs.",
      "Starting with the smallest list limits the size of the intermediate result. It does not eliminate the cost of examining the other candidate lists, which are passed to intersection_update as iterables.",
    ],
    complexity: "Indexed query: Expected O(S + k log k), plus O(log N) when using a price filter · Retrieve postings, intersect, sort final IDs",
  },
  bisect: {
    id: "bisect",
    title: "Price ranges: binary search",
    status: "from-readme",
    source: "docs/analysis.md §4 (text), §5 (complexity) @ce48b60",
    body: [
      "During index construction, the program creates a sorted list of (price, listingID) tuples. bisect_left and bisect_right locate the boundaries of an inclusive price range. Finding these boundaries takes O(log N), while retrieving the r IDs inside the range takes O(r).",
    ],
    complexity: "Price range retrieval: O(log N + r) · Binary search plus materializing matching IDs",
  },
  linear: {
    id: "linear",
    title: "The baseline: a linear scan",
    status: "from-readme",
    source: "docs/analysis.md §5, §8 @ce48b60",
    body: [
      "The linear baseline uses iterrows(), which has substantial Python overhead. Optimized vectorized pandas filtering was not benchmarked.",
      "The indexed search is not an O(1) algorithm just because it uses hash maps. Broad filters may retrieve a large fraction of the dataset, and sorting the final results adds work. In contrast, a selective brand query can avoid examining most listings.",
    ],
    complexity: "Linear search: O(N) · Examines each listing once; IDs are already in ascending order in the prepared datasets",
  },
  dict: {
    id: "dict",
    title: "Custom HashMap vs Python's dict",
    status: "from-readme",
    source: "docs/analysis.md §2, §9 @ce48b60",
    body: [
      "CPython's dict is implemented in optimized C and uses an open-addressed table with a perturbation-based probe sequence rather than simple linear probing. It has similar expected asymptotic operation costs, but different constant factors, memory layout, and collision behavior.",
      "The main benefit came from the attribute index rather than replacing Python's dictionary.",
    ],
  },
  worth: {
    id: "worth",
    title: "Median and percentiles",
    status: "from-readme",
    source: "docs/analysis.md §4 (text), §5 (complexity) @ce48b60",
    body: [
      "The pricing functions calculate the median and percentiles using sorted prices and linear interpolation. For a percentile p between 0 and 1, the position is p * (k - 1), where k is the number of prices. The fractional part of that position determines the weight between neighboring values.",
      "priceStats() sorts the price list once and passes the presorted list to its helper functions. Minimum and maximum can be read directly from the first and last elements.",
    ],
    complexity: "Complete price statistics: O(k log k) worst case · Sort once, then compute statistics",
  },
};

// who: "zane" rows quote his docs/analysis.md §5 table; "ai" rows are the grader built on top.
export const COMPLEXITY: { op: string; cost: string; note: string; who: "zane" | "ai" }[] = [
  { op: "Hash map lookup / deletion", cost: "Expected O(1), worst O(u)", note: "Probing depends on collisions", who: "zane" },
  { op: "Hash map insertion", cost: "Expected amortized O(1)", note: "Occasional resize and reinsertion", who: "zane" },
  { op: "Hash map resize", cost: "Expected O(u)", note: "Reinsert live entries", who: "zane" },
  { op: "Build attribute maps", cost: "Expected O(Nd)", note: "Store brand, condition, and category prefixes", who: "zane" },
  { op: "Indexed query", cost: "Expected O(S + k log k), plus O(log N) when using a price filter", note: "Retrieve postings, intersect, sort final IDs", who: "zane" },
  { op: "Price range retrieval", cost: "O(log N + r)", note: "Binary search plus materializing matching IDs", who: "zane" },
  { op: "Linear search", cost: "O(N)", note: "Examines each listing once; IDs are already in ascending order in the prepared datasets", who: "zane" },
  { op: "Complete price statistics", cost: "O(k log k) worst case", note: "Sort once, then compute statistics", who: "zane" },
  { op: "Top-k by similarity (heap)", cost: "O(M log k)", note: "AI-built grader: vs O(M log M) to sort", who: "ai" },
];
