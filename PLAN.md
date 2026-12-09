# ResaleClassifier App: Plan

*Drafted 2026-12-08. `~/ResaleClassifier` (the CSE 20312 submission) is **read-only** throughout. No AI tool edits it, runs anything inside it, or pushes to it. This repo holds everything new.*

---

## 0. What you've decided so far

| Question | Your answer |
|---|---|
| Main audience | **Recruiters / portfolio.** A highlight project on zanenaz.com. |
| How the "behind the scenes" shows up | **X-ray toggle.** The normal product view flips to reveal the structures working on *that exact* grade. |
| Hosting | **A public live link.** |
| Who builds it | **AI builds all of the app and grader.** You review the text and the UI/UX choices. Your hand-written work is the submission repo. |
| How a visitor starts | **Example chips plus a custom form.** |
| What the X-ray must show | **Hash map and probing; the index and smallest-first intersection; benchmarks and Big-O.** Comparables and the heap are secondary (P1). |
| Grader sophistication | **The proposal spec plus an evaluation.** Jaccard, top-k, median, fees and A–F, plus a backtest of how accurate the price estimate is. No TF-IDF in v1. |
| Visual style | **Engine room**: dark throughout (decided 2026-12-08; see §9). |
| Explanations of design choices | They come from **your submission README**, which you'll write. Until then the app uses **placeholder text drafted from your code**, marked as drafts, and you replace it later (§6). |
| Kaggle data | **You checked the Rules tab (2026-12-08): public use is fine.** Real listings can ship (see the sprint section below). |
| Deadline | **The app is due Fri Dec 11, 3:00 PM.** It's an extra portion with its own deadline, separate from the submission's. |
| Full dataset | **Raspberry Pi 4B serving all 1.48M rows, if feasible; otherwise the 100k subset.** For Friday: the 100k subset, static. The Pi is phase 2. |

---

## ★ Sprint to Fri Dec 11, 3:00 PM (supersedes the §11 timeline)

About 62 hours from Tue night. AI builds continuously; your part is four short checkpoints. Friday Dec 11 is also a finals exam day for you, so the Friday checkpoint is kept to 15 minutes.

**What ships Friday** (v1, a public live link on Vercel):
- Static Astro site, **engine-room** dark theme.
- **Your code runs in the browser** via Pyodide, over the **real 100k Mercari subset**:
  - titles, brand, category, condition, price and shipping only;
  - **no descriptions** (some contain emails and phone numbers);
  - gzipped to about 2.7 MB.
- Hero + example chips use precomputed traces (instant), and the custom form runs live once the engine loads.
- Grade card, fee waterfall + what-if (Mercari, eBay, Poshmark, Depop, Custom), and comps strip.
- **X-ray (P0 only):**
  - hash tape → slot table → probe row with load gauge;
  - posting bars → smallest-first intersection funnel;
  - your `searchLinear` vs `search` live on the same query;
  - benchmarks chart + complexity table.
- `/accuracy` with backtest metrics, from a local run on the full 1.48M (metrics only), and `/data` with caveats, fee sources and credits.
- Explanations stay as **drafts inferred from your code**, approved by you at C3. Your README text replaces them whenever you write it.

**Vendoring for Friday.** The app vendors your code from the current commit, read-only via `git show` (`dd6e936` on `implement-benchmarks`, hash-locked). It re-vendors from your tag later if the code changes. If you fix the HashMap bugs by hand, tell me the commit and I'll re-vendor.

**Schedule:**

| When | AI builds | Your checkpoint |
|---|---|---|
| Wed Dec 9, morning | Repo scaffold, vendor + guard, frame shim, CI, **Pyodide spike** (100k build time in a browser worker), engine-room shell | **C0 (~10 min, Wed midday):** spike numbers + first look at the shell. Go/no-go on Pyodide (fallback: precomputed grid). |
| Wed Dec 9, afternoon–night | Grader + tests + `rca grade` CLI; eval split + baselines; tuning on a 10k validation sample; one pre-registered test run on a 20k test sample | n/a |
| Thu Dec 10 (reading day), morning | Tracer + equivalence tests, worker API, hero/example traces, product UI (input, grade card, waterfall, what-if) | **C1 (~15 min, Thu midday):** grade card, example chips, copy, accuracy numbers |
| Thu Dec 10, afternoon–night | X-ray: rail + player, hash/probe, intersection funnel, linear vs indexed, benchmarks; `/accuracy`, `/data`, draft explanations | **C2 (~15 min, Thu night):** X-ray views + narration text |
| Fri Dec 11, morning | Accessibility + mobile pass, Vercel deploy (needs your Vercel login), OG card | **C3 (~15 min, before your exam or by ~1 PM):** final look, credits line, drafts OK'd |
| **Fri Dec 11, 3:00 PM** | **Done:** live link | n/a |

**Cut for Friday** (moved to phase 2):
- resize replay;
- Jaccard lanes and the heap view;
- the bisect view;
- `/under-the-hood` as its own page (benchmarks live inside X-ray instead);
- `sync_readme` automation (drafts are edited by hand).

If Wednesday's spike fails, the custom form falls back to a precomputed grid of ~200 listings.

**Phase 2 (after Friday): the Pi 4B full-dataset mode.**
- Needs a **4 GB or 8 GB** Pi. The full index used ~1 GB of RAM on your Mac and took 44 s to build there, and a Pi is several times slower. So the index is built once, pickled, and loaded at startup.
- A small API on the Pi runs your unmodified code over all 1.48M rows. A Cloudflare Tunnel or Tailscale Funnel exposes it, since the dorm network blocks inbound traffic.
- The site gets a "Full dataset" toggle that falls back to the 100k in-browser engine whenever the Pi is offline. Halls close Dec 20, so the Pi must never be the only path.

**Course note.** If this extra portion is turned in for the course, follow its AI-disclosure rule. The credits line already says the app and grader were built with AI assistance.

---

## 1. Three things to settle before building

These come first because each one changes what the app can pin, show or ship.

### 1a. Submission timing and course policy (yours)
- `implement-benchmarks` has 6 local commits that aren't pushed yet. `origin/main` is at `3f56c3e`, and the repo has no tags.
- ~~The app pins nothing until your final submission is in.~~ **Updated for the Friday deadline:** the app vendors read-only from commit `dd6e936` now, and re-vendors from your tag (for example `v1.0-submitted`) once that exists.
- Before the app repo or site goes public, check the course policy on publishing a project that builds on your final. The safe default: keep the repo **private** and the site **unlisted with `noindex`** until grades are posted.

### 1b. Bugs found in the submitted `HashMap` (yours to fix or not)
The research checked `hashmap.py` without changing it. Here's what it found:

| Issue | Status |
|---|---|
| **`put` hangs forever** once every slot holds a tombstone, because its probe loop has no wrap-around guard (`get` has one). | **I confirmed this myself:** 8 put/delete cycles at capacity 8 filled every slot with tombstones, and the next `put` never returned. |
| **`loadFactor()` returns `(size+1)/capacity`**, so an empty map reports 0.125. | **I confirmed this myself.** |
| **`resize()` re-inserts `TOMBSTONE` as a real key**: it filters only `is not None`. Afterwards `size` stays too high. | Reported by the research, which verified it with a script. |
| **Tombstones never count toward the 0.7 resize threshold.** | Reported by the research. This is what makes the hang above reachable. |
| **Updating an existing key can trigger a resize**: the threshold check runs before the existing-key check. | Reported by the research. |
| **Hashing uses `str(key)`**, so `get(3.0)` misses a key stored as `3`, and `search(condition="1")` returns 0 results. | Reported by the research. |

**Effect on the app:** none if you leave them. The grader never calls `delete()`, coerces condition to `int`, and computes load as live/capacity itself.

**If you fix any before submitting**, do it by hand: it's your graded code. The app then vendors the fixed version. Your call is also whether the X-ray mentions these as "v1 lessons" (§13, decision 9).

### 1c. Kaggle data rules (yours, about 10 minutes)
- Nobody could read the competition's Rules tab, because Kaggle renders it with JavaScript. Whether Mercari rows can be shown publicly is **unknown**.
- Log into Kaggle, open *Mercari Price Suggestion Challenge → Rules*, and read the "Competition Data" section. You accepted those rules when you downloaded `train.tsv`.
- **Until then the public site ships no real rows** (§7). This is the main constraint on "a public live link".

---

## 2. Direction options

You asked for options. Here are the three directions the planning panel developed, scored against your answers.

| | **A. Glass box (static site, your Python in the browser)** | **B. Python API + React** | **C. Story-first scrollytelling** |
|---|---|---|---|
| What it is | Static site. Your vendored code runs **unmodified in the browser via Pyodide** in a Web Worker. Grade-first UI with an X-ray toggle. | A server imports your package and returns a grade plus an operation trace. A React frontend draws the product and the X-ray. | A scroll-driven walkthrough of grading one listing, with a playground at the end. |
| Fits your answers | Grade-first ✔ · X-ray toggle ✔ · public with no server ✔ · "my real data structures are what runs" ✔ | X-ray ✔ · public, but a server must stay up for recruiters ✗ · cold starts | The grade sits behind a story ✗ (you chose X-ray toggle, not story) |
| Main risk | Pyodide load time (~6 MB without pandas) → mitigated by precomputed traces for the examples, plus a spike in M0 | Hosting cost and uptime for years | Heaviest frontend scope |

**Recommended: A, "glass box".** It is grade-first and static, and the code doing the hashing, probing and intersecting in the visitor's browser is **literally your submitted code**. That's the strongest portfolio story given that AI builds everything around it. Ideas carried over from B: a "submission search vs. full grader" baseline, append-only eval runs, and a local real-data mode for screenshots. Carried over from C: plain-language stage names on the pipeline rail.

**Engine fallback** (if the M0 spike fails): a TypeScript copy of the three structures, checked against your Python with golden fixtures. That's faster, but it's no longer your code running, and the site must say so.

---

## 3. Product and UX

**Pitch:** "Type a secondhand listing and get an A–F resale grade, a price range and your profit after fees. Then flip on X-ray to watch the hash map and indexes I built find the answer."

### Screens
1. **Hero (`/`).** A sample listing grades itself on load from a **precomputed trace**, so it's instant before Pyodide loads. The pipeline rail lights up stage by stage. Main button: **Grade a listing**.
2. **Recruiter strip** (under the hero). Three real numbers: ms per grade, the backtest error vs. the category-median baseline, and the indexed-vs-linear speedup. Links: *Open X-ray* · *See the data structures (submission repo)* · *How accurate is it?*
3. **Input.** Example chips (for example Nike Air Max, Lululemon leggings, Funko Pop, iPhone 7) plus a custom form:
   - title;
   - brand, autocompleting from the live slots of your brand `HashMap`;
   - a 3-level category cascade;
   - condition 1–5;
   - asking price, buy shipping, and resale label cost;
   - marketplace preset.

   Autocomplete and chips list only brands and categories the public market covers, with a coverage note.
4. **Grade card: the 5-second view.**
   - A big **letter**, with a shape glyph so colour isn't the only signal.
   - The **band**, the letter at p25 and at p75, e.g. "B · could be D–A".
   - A **range bar**: "Middle half of similar listings: $26–$51 · median $35".
   - **Profit $X · margin Y%** and a **confidence badge** with a one-line reason.
   - A **"Demo market"** chip while the data is synthetic, plus "Not financial advice".

   Below the card:
   - a fee waterfall;
   - a what-if slider for the asking price, where the letter changes live and "Max ask for an A: $X" updates;
   - a strip plot of comparable prices with an ask marker.
5. **X-ray toggle** (press `X`, or the switch in the header). The same screen gains a technical layer. Each number on the card links to the stage that produced it. The trace player has play, step, scrub and speed controls, with narration through `aria-live`. On mobile, X-ray becomes a bottom sheet with `Result | X-ray` tabs.
6. **`/accuracy`.**
   - the grader vs. baselines;
   - error by confidence tier;
   - interval coverage vs. its expected value;
   - run history.
7. **`/under-the-hood`.** Benchmarks, the complexity table and design-decision notes, from your README (§6).
8. **`/data`.** Data caveats, fee sources with "as of" dates, the licence stance, and a credits line.

**Credits line** (on `/data` and in the footer): "Data structures (hash map, attribute index, price stats): hand-written by Zane for CSE 20312, link. Grader, app and visualizations: built with AI assistance." Being upfront here protects you in interviews.

---

## 4. Grader spec (AI builds, following your proposal)

### Pipeline: `grade_listing(q, market, opts, tracer=NULL) -> GradeResult`
1. **Tokenize** the title:
   - NFKD fold, then lowercase;
   - strip `[rm]`;
   - split on `[^a-z0-9]+`;
   - drop 1-character *letters* but **keep digits** (otherwise "iPhone 7" matches iPhone 5s/6);
   - dedupe;
   - remove the words in `stopwords.txt` (~60).
2. **Structured pool** from *your* `AttributeIndex.search`, through a fallback ladder (this is the category-tree fallback, using your every-prefix category index):
   0. brand + full path
   1. brand + parent path
   2. brand + top level
   3. full path, no brand
   4. top level, no brand

   Ladder rules:
   - **First applicable rung with ≥ 5 comps wins.** If none reaches 5, use the rung with the most comps (ties go to the shallower rung).
   - Brand rungs are skipped when the brand is empty or unknown. 42.5% of rows have no brand.
   - `fallback_depth` counts from the *first applicable* rung, so a brandless query isn't penalized automatically.
   - Category is required input, so `search()` is never called with no filter (it would raise `ValueError`).
   - No price-range filters in the hot path: they cost 200 ms at 1.48M rows.
3. **Keyword candidates.**
   - A **4th instance of your `HashMap`**, word → sorted listing IDs (`KeywordIndex`).
   - Words in more than 5% of listings are capped: skipped for gathering, still used for similarity.
   - Candidates = keyword hits ∩ pool.
4. **Similarity.** `jaccard(A,B) = |A∩B| / |A∪B|`, keeping scores ≥ 0.2 (proposal spec).
5. **Top-k.** k = 20 with `heapq` as a bounded min-heap, O(M log k). That was the proposal's core plan; your own heap was an add-on.
6. **Price.** Your `priceStats(comp_prices)` gives median, p25, p75 and count. Prices come from a plain list indexed by position, never `.iloc` (656 ms vs 4 ms).
7. **Economics.** Computed in **integer cents**; margin rounded to 4 dp before the cutoffs.

   | Quantity | Formula |
   |---|---|
   | cost | ask + buy_ship |
   | fee | preset.fee(est, ship_charged) |
   | net | est + ship_charged − fee − resale_label |
   | profit | net − cost |
   | margin | profit / cost |

   - **Grade** (lower bounds inclusive): **A** ≥ 40%, **B** ≥ 25%, **C** ≥ 10%, **D** ≥ 0%, **F** < 0%.
   - **Band:** the letters at est = p25 and at p75, sorted.
   - **Max ask for an A:** `net / 1.40 − buy_ship`. It reads "not reachable" when that is ≤ 0.
8. **Confidence.** Weakest link wins: the lowest factor sets the level and is named in the badge.

   | Factor | High | Medium | Low |
   |---|---|---|---|
   | comps (n) | ≥ 10 | 5–9 | 3–4 |
   | IQR / median | ≤ 0.5 | ≤ 1.0 | > 1.0 |
   | fallback depth | 0 | 1–2 | ≥ 3 |
   | mean similarity | ≥ 0.4 | ≥ 0.25 | < 0.25 |

   - **Insufficient** (no letter) if n < 3.
   - The cut points start here and are tuned on validation data.

### Fee presets (each one is a function, because one flat % can't express them)
| Preset | Rule | Source (accessed 2026-12-08) |
|---|---|---|
| **Mercari** (default) | 10% of item + buyer-paid shipping; no seller processing fee | Mercari help article 169 (updated Oct 23 2026), official |
| eBay (most categories) | 13.6% of total up to $7,500, then 2.35%; plus $0.40 per order over $10 ($0.30 otherwise). The real base also includes sales tax, which the app omits and says so. | eBay help id=4822, official |
| Poshmark | $2.95 under $15, otherwise 20%. Buyer pays the label. | Support articles via search snippets: **verify before launch** |
| Depop (US) | 0% selling fee + 3.3% + $0.45 processing | 2024 announcement + help snippet: **verify before launch** |
| Custom | your % + a fixed fee | n/a |

Golden tests cover the thresholds: $14.99/$15.00 (Poshmark), $10.00/$10.01 and $7,500 (eBay), and $0.

### Module layout
```
grader/tokenize.py      tokenize(text, stop) -> list[str]
grader/keyword_index.py KeywordIndex(mapUsed=HashMap): build(pairs); postings(tok); df(tok)
grader/candidates.py    gather(tokens, kw, cap_df) -> dict[int, int]
grader/similarity.py    jaccard(a, b) -> float
grader/fallback.py      ladder(brand, path) -> list[Rung]; pick_rung(...)
grader/fees.py          FeePreset; fee(item_cents, ship_cents) -> int; PRESETS
grader/economics.py     economics(est, q, preset) -> Econ; letter(margin); max_ask_for(...)
grader/confidence.py    confidence(n, iqr_rel, depth, mean_sim) -> Confidence
grader/market.py        Market.build(rows): AttributeIndex + KeywordIndex + price list + token sets
grader/pipeline.py      grade_listing(q, market, opts, tracer=NULL) -> GradeResult
grader/trace.py         Tracer, NullTracer, TracedHashMap, probe_sim
grader/frame_shim.py    ListingsFrame(rows).iterrows()   # runs your AttributeIndex.build without pandas
```

---

## 5. Evaluation harness (`eval/`)

- **Split.**
  - `bucket = blake2b(str(train_id)) % 10`, a stable hash; Python's salted `hash()` is never used.
  - Buckets 0–7 are the index, 8 is validation, 9 is test.
  - Every split and leakage check uses `train_id`, never row positions (positions shift after price-0 rows are dropped).
- **Baselines.**
  - global median;
  - top-level category median;
  - full-path median;
  - **"submission search + ladder"**: your `AttributeIndex.search` + `priceStats`, with no keywords.
- **Metrics** (test rows; each also broken out by confidence tier):
  - MAE;
  - median absolute % error;
  - % within ±25%;
  - graded rate (share of rows not Insufficient);
  - latency p50/p95;
  - **p25–p75 coverage, compared with the expected value for n comps, not with 50%.** With your interpolated percentile it is (n−1)/(2(n+1)): 33% at n=5, 41% at n=10, 45% at n=20.
- **Leakage.** Every metric is reported both with and without relisted duplicates: rows whose normalized (title, brand) also appears in the index split.
- **Tuning.**
  - A small set of choices, made on a seeded, stratified 10k-row validation sample: digits kept/dropped, cap 2/5/10%, condition exact/±1/none, k ∈ {10, 20, 40}, threshold ∈ {0.1, 0.2, 0.3}.
  - Then **one pre-registered test run.** The config is frozen in `eval/preregistered/test_v1.json` first.
  - All runs append to `eval/runs.jsonl`, which is append-only.
  - Any later grader change is logged as v2.
- **Cost check first.** M2 starts by timing 500 validation queries on the full ~1.19M-row index. The ~3 ms figure was measured at 100k and won't hold at full size.
- **In the app:** `eval_report.json` (metrics only, no rows) drives `/accuracy`, the recruiter strip and the confidence tooltips. Whether it ships publicly is decided after you've read the Kaggle rules.

---

## 6. Explanations sourced from your README

You'll write the complexities, comparisons and design decisions (linear probing, etc.) in the submission README. The app treats that text as the source.

- **Content files.** `web/src/content/explain/<topic>.md`, each with frontmatter:
  - `status: draft-from-code | from-readme`
  - `source: README.md#<heading>@<sha>`
- **Topics:**
  - djb2 and `str(key)`;
  - linear probing vs. chaining and primary clustering;
  - why resize at 0.7, and doubling as amortized O(1);
  - tombstones;
  - every-prefix category indexing (and its memory cost);
  - smallest-first intersection;
  - bisect for price ranges, O(log N + k);
  - custom `HashMap` vs `dict`;
  - the complexity table.
- **Now:** AI drafts each one **from your code only**. Drafts state what the code does and never claim a reason you didn't give. Dev builds show a small "draft" marker.
- **Later:** `tools/sync_readme.py --ref <tag>` reads your README through `git show` (read-only) and fills in the matching sections by heading. Swapping your text in is a content update with no code changes.
- **Launch gate.** CI lists every topic still marked `draft-from-code`. The public launch waits until you've replaced or approved each one.

---

## 7. Architecture

### Using the submission without touching it
1. **Vendor** (after your tag exists). `tools/vendor_submission.py --repo ~/ResaleClassifier --ref <tag>`:
   - copies `hashmap.py`, `search.py` and `pricing.py` byte for byte through `git show` into `vendor/resale_grader/`;
   - generates an empty `__init__.py`, so pandas never loads;
   - writes `vendor/MANIFEST.json` with the SHA and per-file sha256.
2. **Guard.** `tools/check_vendor.py` runs in pre-commit and CI and fails on any change. `CLAUDE.md` in this repo forbids edits under `vendor/` and in `~/ResaleClassifier`.
3. **Never run inside your repo.** The only command that touches it is `git show <tag>:<path>`.
   - Your tests are copied at the tag into `vendor/tests/` and run from here with `PYTHONDONTWRITEBYTECODE=1 pytest -p no:cacheprovider`.
   - Benchmarks are re-implemented in `tools/export_bench.py`, because your script writes its CSV relative to the working directory.
4. **Instrumentation without edits.**
   - `TracedHashMap(HashMap)` overrides `hash` (djb2 steps, home slot) and `resize`. At 10k rows its slot layout matched the plain class exactly.
   - Probe sequences come from a read-only re-simulation over `m.keys`, asserted against the actual landing slot.
   - Intersection steps are recomputed from the input list sizes, because `set.intersection_update` runs in C.
5. **Workarounds for the quirks.**
   - Iterate by reading `m.keys`/`m.values` and skipping `None` and `TOMBSTONE`.
   - Compute load yourself.
   - Never call `delete()`.
   - Coerce condition to `int`.
   - Treat lists returned by `get()` as read-only.
   - The shim supplies `""`, never `None`, for missing fields.

### Stack
- **Python 3.14 via uv**, pinned to Pyodide's minor version (Pyodide ships 3.14). It runs the grader, eval and data builds offline.
- **Astro + React islands**, matching zanenaz.com.
- **Pyodide** in a Web Worker through Comlink.
- D3 for the maths; SVG for small views, Canvas for dense ones.
- Motion for animation; Observable Plot for the charts.
- pytest, Vitest and Playwright.
- The economics also exist as a small TypeScript function, golden-tested against the Python, so the what-if slider works before Pyodide loads.

### Repo tree
```
resaleclassifierapp/
  vendor/resale_grader/ vendor/tests/ MANIFEST.json   # your files, hash-locked, never edited
  grader/  eval/  tools/  tests/  cli.py              # `uv run rca grade|eval|build --data <tsv>`
  web/
    src/engine/   worker.ts pyodide-loader.ts
    src/trace/    schema.json (one source; TS types generated) player.ts
    src/viz/      HashTape SlotRing ProbeRow PostingBars IntersectFunnel BenchChart ComplexityTable ...
    src/components/ GradeCard WhatIf XrayToggle PipelineRail
    src/content/explain/*.md                          # README-sourced copy (§6)
    src/pages/    index accuracy under-the-hood data
    public/data/  demo_market.json.gz traces/*.json eval_report.json bench.json
  docs/DECISIONS.md  CLAUDE.md  .github/workflows/ci.yml
```

### Data pipeline (the default until you've read the Kaggle rules)
| Artifact | Built from | Ships publicly? |
|---|---|---|
| `train.tsv`, subsets | Kaggle | **Never.** Gitignored. |
| `demo_market.json.gz` | **Default:** a seeded synthetic market (~20k rows) from hand-written templates. **Variant:** shaped by real aggregates, only if the rules allow it. | Synthetic: yes, labelled "Demo market". Aggregate-shaped: your call. |
| `traces/*.json` (hero + examples) | the grader run on the demo market; each embeds the git SHA; CI fails if traces go stale | Yes |
| `eval_report.json`, `bench.json` | real data, metrics only | Your call after reading the rules (lower risk, but still derived) |
| Real-data screenshots / clip | `uv run rca grade --data ...` locally | Only grades, counts, timings and price dots. No real titles unless the rules allow it. |
| Real 100k subset in the browser | n/a | **Only if the rules clearly allow redistribution.** That would turn the demo market into real data. |

### Trace schema (summary; additions from the critique are included)
```ts
type Trace = { version: 1; submission_sha: string; runtime: "cpython"|"pyodide";
  data_mode: "synthetic"|"local-real"; input: Query; result: GradeResult;
  stage_ms: Record<Stage, number>;   // from a separate UNTRACED run, so timings aren't inflated
  events: Ev[] };
Ev = hash{map,key,steps[{ch,h}],home,cap} | probe{map,slot,state} 
   | table_window{map,cap,lo,slots[]}  // ±16 slots around home, for cluster brackets
   | resize{map,from,to,moves} | posting{token,df,capped}
   | intersect{lists[{label,size}],order,steps[],out}   // steps = working-set size after each list
   | linear_scan{rows,ms} | fallback{rung,filter,comps} | jaccard{...} | heap{...}
   | price{prices,p25,median,p75,n} | econ{preset,items,margin} | grade{letter,band,confidence,reasons}
```

### Deployment
- Its own Vercel project. Suggested domain: `resale.zanenaz.com`.
- `noindex` until launch.
- Pyodide self-hosted with immutable cache headers. CSP allows `wasm-unsafe-eval` and the worker.
- If the worker fails, the site falls back to a grid of precomputed listings.
- An OG card for sharing. A pixel-art window on the portfolio links to it.

---

## 8. Visualizations (prioritized by your picks)

| # | View | What it shows / interaction | Priority |
|---|---|---|---|
| 1 | Grade card, band and range bar | letter + shape, p25/median/p75, confidence reason | **P0** |
| 2 | Fee waterfall and what-if | est → −fee → −label → net → −cost → profit; the letter changes live; max ask for an A | **P0** |
| 3 | Pipeline rail + trace player | plain-language stages, in → out counts, real ms; play/step/scrub; narration | **P0** |
| 4 | **Hash tape → slot table → probe row** | djb2 per character → `% capacity` → home slot; linear probe steps over a ±16-slot window with cluster brackets; load gauge (live/capacity) | **P0** |
| 5 | **Resize replay** | the brand map doubling 8→16→…, keys rehashing to new slots | **P0** |
| 6 | **Posting bars → intersection funnel** | brand / category / condition / keyword list sizes on a log scale (capped words hatched), sorted smallest-first, working set shrinking after each step | **P0** |
| 7 | **Indexed vs linear, live** | your `searchLinear` and `search` on the same query in the browser, plus measured real-data numbers from `bench.json` | **P0** |
| 8 | **Benchmarks + Big-O** | log-log chart of linear / your `HashMap` / `dict` at 10k–1.48M; complexity table from your README; build gap shown honestly (1.6× through pandas `iterrows`, ~8× with the shim, and why) | **P0** |
| 9 | Comparable prices strip plot | comps over the p25–p75 band with the ask marker | **P0** (simple) |
| 10 | `/accuracy` | baselines table, error by tier, coverage vs expected | **P0** (minimal) |
| 11 | Jaccard lanes | shared tokens slide into an ∩ lane | P1 |
| 12 | Bounded heap at k = 20 | compare with the root, replace, sift | P1 |
| 13 | Bisect on the price array | lo/mid/hi narrowing | P2 |
| 14 | Tombstone / quirk lab | guarded toy (if you choose to show the v1 lessons) | P2 |

**Rule:** no animation shows behaviour the code doesn't have. Every view has step buttons, narration, "view as table" and a reduced-motion version.

---

## 9. Visual style: **engine room** (chosen 2026-12-08)

The whole app is dark: a near-black canvas (~#0E1116), slightly raised card surfaces (~#161B22) with hairline borders (~#2A313C), light ink (~#E6EAF0) and muted labels (~#8B95A3). X-ray doesn't change the theme. It reveals more of the machine: slot tables, probe highlights in amber, and intersection bars, all on the same dark surface. These values come from the preview and get tuned in the M0 prototype.

What this style needs:
- **Grade card readability.** The letter and the range bar must still read in 5 seconds. Use the lighter grade colours on dark (B #56B4E9, D #E69F00), and check every text and mark against contrast ratios of 4.5:1 for text and 3:1 for marks.
- **Restraint.** No neon glow or blur. Colour encodes state (empty / occupied / probing / match), never decoration.
- **A light-mode fallback** is not planned for v1. Revisit only if testing shows recruiters struggle to read it.

Rejected options, kept for reference: clean product (light throughout) and blend (light product, dark X-ray).

Applies to every style:
- **Grade colours** (colour-blind safe, Okabe–Ito):

  | Grade | Colour | Shape |
  |---|---|---|
  | A | #0072B2 | ◆ |
  | B | #56B4E9 | ● |
  | C | #9AA0A6 | ■ |
  | D | #E69F00 | ▲ |
  | F | #D55E00 | ✕ |

- **Accents.** ND navy and gold only, with no ND logos. Check the hex values against ND's brand guide.
- **Type.** A legible sans with tabular numbers; mono for traces. A pixel-art grade stamp ties the app to your portfolio.
- **Motion.** 150–250 ms UI transitions. Motion explains cause and effect, never decorates. `prefers-reduced-motion` gives crossfades.
- **Keyboard.** `X` toggles X-ray (ignored while typing), space plays, ←/→ step.

---

## 10. How AI builds it, and where you review

**Guardrails for the AI build:**
- Work happens on feature branches with PRs; **nothing is pushed to `main`** without your merge.
- Never edit `vendor/` or `~/ResaleClassifier`.
- Commits carry an AI co-author trailer.
- You may want to add a Claude Code deny rule for `~/ResaleClassifier/**` yourself. AI won't change your settings.

**Your review gates (about 1 hour each):**

| Gate | When | You review |
|---|---|---|
| R0 | after M0 | engine-room prototype in a browser (desktop + phone), Pyodide spike numbers |
| R1 | after M2 | accuracy numbers, caveat wording, confidence wording |
| R2 | after M4 | grade card, example chips, input UX, copy |
| R3 | after M5 | X-ray views, narration text, draft explanations |
| R4 | before launch | your README copy swapped in, credits line, `/data` page |

**Interview prep.** You present this as "my data structures, wrapped in an AI-built showcase". Know these cold:
- your structures and their complexities;
- why the index beats a linear scan, and when it doesn't;
- why `dict` is faster than your `HashMap`;
- what the X-ray is actually showing.

The grader internals are a bonus, not a claim.

---

## 11. Milestones

| Dates | Milestone | Done when |
|---|---|---|
| Dec 8–10 | **You (≤ 1 h):** decisions 1–5 in §13; read the Kaggle rules; confirm the submission deadline; decide on HashMap fixes. | DECISIONS.md has 1–5 |
| Dec 11–17 | **Finals: nothing required from you.** AI work only if you approve it, against a gitignored scratch copy, with no vendoring. | n/a |
| after submission is final | **You:** tag the submission. | the tag exists |
| Dec 18–20 | **M0.** Scaffold, vendor + guard, shim, CI, Pyodide spike (load/build time in a worker on desktop and phone), engine-room prototype. **R0.** | CI green; spike numbers recorded; go/no-go on Pyodide |
| Dec 21–23 | **M1.** Grader + tests + `rca grade` CLI on the 100k subset | golden cases pass; sample listings grade sensibly |
| Dec 24–26 | Christmas, off | n/a |
| Dec 27–30 | **M2.** Split, baselines, tuning on validation, pre-register, one test run. **R1.** | `eval_report.json` exists; results reported honestly, even if the grader loses to a baseline |
| Dec 30–Jan 2 | **M3.** Tracer, equivalence tests, demo market, hero/example traces, worker API | traced = untraced; Pyodide = CPython on golden cases |
| Jan 2–5 | **M4.** Product UI: hero, input, grade card, waterfall, what-if, strip plot. **R2.** | a grade within 5 s of landing on desktop and phone |
| Jan 5–8 | **M5.** X-ray: rail + player, views 4–8, minimal `/accuracy`, draft explanations. **R3.** | every view steps, narrates, has a table view and reduced motion |
| Jan 9–10 | **M6.** Accessibility pass, `/data`, unlisted `noindex` deploy | Lighthouse a11y ≥ 95 |
| after grades post + README written | **Launch.** `sync_readme`, **R4**, repo public, portfolio window, real-data screenshots | no `draft-from-code` topics left |

FlexTracker's TestFlight date (Jan 11) overlaps M5–M6, but your part here is the review gates. If January gets tight, the unlisted deploy moves, not the review quality.

**Cut order** (cut from the top first when behind):
1. P1/P2 views
2. eBay/Poshmark/Depop presets (keep Mercari + Custom)
3. Resize replay
4. Live Pyodide (fall back to precomputed examples only)

The grade card, the hash/probe and intersection X-ray, benchmarks, and the eval are never cut.

---

## 12. Risks

| Risk | Mitigation |
|---|---|
| Kaggle licence unknown | No rows ship by default; synthetic demo market, clearly labelled; you read the rules before anything real ships; no ads or commercial ties |
| Publishing before grades post | Private repo + `noindex` until grades are posted; check course policy |
| Synthetic estimates look fake | "Demo market" chip; credibility comes from `/accuracy` and real-data screenshots |
| Pyodide too slow on phones | Spike in M0; precomputed hero and examples; load when idle; precomputed fallback |
| Traces drift from your code | SHA-pinned vendor, equivalence tests, `--check` on traces in CI |
| Draft explanations put words in your mouth | Drafts describe only what the code does; launch gate requires your README text or approval |
| AI agents overreach | Branch + PR only, vendor hash guard, CLAUDE.md rules, your review gates |
| Stale fees and 2017–18 prices | "As of" dates, source links, Poshmark/Depop verified before launch, price-era caveat |

---

## 13. Open decisions

None of these are made yet. Defaults are suggestions only.

1. **Submission deadline and pin.** When is it due, and what tag? *Default:* tag `v1.0-submitted` once it's final.
2. **HashMap bugs (§1b).** Fix by hand before submitting, or leave them? *Default:* your call. The app works either way.
3. **Engine.** Pyodide (your code runs) / TS port / API server. *Default:* Pyodide, gated on the M0 spike.
4. **Public data.** Synthetic only / + real aggregates / real 100k subset. *Default:* synthetic until you've read the rules.
5. ~~**Visual style.**~~ **Decided 2026-12-08: engine room** (§9).
6. **Domain.** `resale.zanenaz.com` or a path on the portfolio. *Default:* subdomain.
7. **Repo visibility.** Private until grades post? *Default:* yes.
8. **Price caveat wording.** "Asking prices" (your proposal) vs. "prices Mercari recorded for items sold through its app, 2017–18" (Mercari's own description). *Default:* the latter, after you check the Kaggle data page.
9. **HashMap quirks in public.** Show as "v1 lessons" / mention in notes / omit. *Default:* omit from the UI and mention in DECISIONS.md, unless you fix them, in which case "v1 → v2" is a good story.
10. **Example chips.** Which 4–6 listings? *Default:* Nike Air Max, Lululemon leggings, Funko Pop, iPhone 7, Pokémon cards bundle (bundle shows the multi-item caveat).
