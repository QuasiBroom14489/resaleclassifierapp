// Explanations shown in the X-ray. Zane's submission README is the source of truth.
// status "draft-from-code": written by AI from what the vendored code does and from Zane's own
// code comments, which it never extends into reasons he didn't give. Replace each draft with the
// matching README section (status "from-readme"); the launch checklist lists any drafts left.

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
    source: "vendor/resale_grader/hashmap.py · HashMap.hash",
    body: [
      "The key is turned into a string with str(key), so the condition 3 and the brand \"nike\" go through the same function.",
      "h starts at 5381. For every character, h becomes h × 33 + the character's code, kept to 32 bits. The slot is h % capacity.",
      "From the code comment: the result depends on character order, so \"abc\" and \"cba\" don't land in the same place.",
    ],
    complexity: "O(length of the key)",
  },
  probing: {
    id: "probing",
    title: "Collisions: linear probing",
    status: "draft-from-code",
    source: "hashmap.py · put / get",
    body: [
      "If the home slot holds a different key, the map checks the next slot, then the next, wrapping around at the end of the table.",
      "A lookup stops at the matching key or at the first empty slot. Deleted keys leave a tombstone, so later lookups keep probing past them.",
      "Runs of filled slots next to each other (clusters) make probe chains longer, which is what the window above shows.",
    ],
    complexity: "O(1) on average per lookup · O(n) worst case when keys pile into one cluster",
  },
  resize: {
    id: "resize",
    title: "Load factor and resizing",
    status: "draft-from-code",
    source: "hashmap.py · put / resize",
    body: [
      "Before inserting, the map checks (size + 1) / capacity. If it would pass 0.7, capacity doubles and every key is re-inserted into the new table.",
      "The gauge shows live keys / capacity, counted directly from the slot array.",
    ],
    complexity: "Resize O(n), amortized O(1) per insert because capacity doubles",
  },
  prefixes: {
    id: "prefixes",
    title: "Category shelves: every prefix is a key",
    status: "draft-from-code",
    source: "search.py · AttributeIndex.build",
    body: [
      "A listing in Men/Shoes/Athletic is stored under \"men\", \"men/shoes\", and \"men/shoes/athletic\", so searching any level is a single lookup.",
      "Brand and condition get their own maps: value → list of listing IDs. Keys are stripped and lowercased.",
    ],
    complexity: "Build O(N × category depth) · one hash lookup per filter",
  },
  intersect: {
    id: "intersect",
    title: "Combining filters: smallest list first",
    status: "draft-from-code",
    source: "search.py · AttributeIndex.search",
    body: [
      "Each filter returns a list of listing IDs. The lists are sorted by length, the shortest becomes a set, and each longer list is intersected into it.",
      "From the code comment: the intersection can never be larger than the smallest list, so starting there keeps the working set small.",
      "Each later list is still read once while intersecting, so the work grows with the total length of the lists. The bars show both numbers.",
    ],
    complexity: "O(total length of the filter lists) · result ≤ smallest list",
  },
  bisect: {
    id: "bisect",
    title: "Price ranges: binary search",
    status: "draft-from-code",
    source: "search.py · by_price + bisect",
    body: [
      "All (price, id) pairs are kept in one sorted list. bisect_left and bisect_right find where a price range starts and ends.",
    ],
    complexity: "O(log N) to find the range + O(k) to collect its k listings",
  },
  linear: {
    id: "linear",
    title: "The baseline: a linear scan",
    status: "draft-from-code",
    source: "search.py · searchLinear",
    body: [
      "searchLinear checks every listing against every filter. It returns exactly the same IDs as the indexed search, which the race below verifies on every run.",
    ],
    complexity: "O(N) per query",
  },
  dict: {
    id: "dict",
    title: "Custom HashMap vs Python's dict",
    status: "draft-from-code",
    source: "benchmarks/bench_search.py (re-run here)",
    body: [
      "Swapping the custom HashMap for dict (AttributeIndex(mapUsed=dict)) gives identical results, so the two can be timed head to head.",
    ],
  },
};

export const COMPLEXITY: { op: string; cost: string; note: string }[] = [
  { op: "HashMap get / put", cost: "O(1) average · O(n) worst", note: "worst case: every key collides" },
  { op: "Resize (double + rehash)", cost: "O(n) · O(1) amortized", note: "triggered past load 0.7" },
  { op: "Build attribute index", cost: "O(N × category depth)", note: "one pass over the listings" },
  { op: "Filter lookup", cost: "O(1) average", note: "one hash per filter value" },
  { op: "Intersect filters", cost: "O(Σ list lengths)", note: "result ≤ smallest list" },
  { op: "Price range (bisect)", cost: "O(log N + k)", note: "k = listings in range" },
  { op: "Linear scan", cost: "O(N)", note: "the baseline" },
  { op: "Top-k by similarity (heap)", cost: "O(M log k)", note: "vs O(M log M) to sort" },
  { op: "Median / percentiles", cost: "O(c log c)", note: "sort c comp prices" },
];
