# For Zane to review before Fri Dec 11, 3:00 PM

You said you'd review the text and UI/UX choices. This is everything that needs your eyes, in priority order.

## 0. New on Dec 10: "who built what" (review before the exam)
- **X-ray owner tags.** Every rail stage and panel now says whose code ran (gold "Zane", solid) and who drew the view (lavender "AI", dashed). Check the labels read right to you.
- **Explanations now quote you.** Your `README.md` + `docs/analysis.md` landed at `ce48b60` (code there is byte-identical to the vendored `dd6e936`, so no re-vendor). 8 of 9 X-ray explanations now quote `docs/analysis.md` word for word, tagged "in his words"; djb2 stays an AI summary because your docs don't cover it. The Big-O table now quotes your §5 table, plus one AI row (the heap).
- **"Whose code ran" panel.** Each grade is re-run under `sys.setprofile` and every call is sorted by file. Numbers are calls, not time; the panel says so.
- **New `/built` page** ("Who built what" in the nav and footer): your README's scope quote, a lines-of-code split, the 14 of your 17 functions the app calls, the sha256 lock table, and who decided what. It also shows your README's AI note verbatim ("I used AI during development for explanation and documentation."). Remove that line if you'd rather not repeat it on the site.
- **Your README lists `docs/` as "Technical analysis and AI disclosure"**, but `ce48b60` has no disclosure file in `docs/` (only `PROPOSAL.md` and `analysis.md`). Worth fixing in your repo by hand before you submit.
- **Deploy note:** `.gitignore`'s unanchored `data/` also ignores `web/public/data/`, so `examples.json`, `report.json`, `bench.json`, `catalog.json` and `provenance.json` aren't in git. A Vercel build from the repo would miss them. Anchoring it to `/data/` is your call (market.json would stay ignored by its own line).

## 1. Copy that speaks for you
- **Hero line** (`web/src/components/App.tsx`): "Then turn on X-ray to watch the hash map and indexes **I** built for CSE 20312…" It's first person, as if you wrote it. Keep it, or switch to "Zane built"?
- **Credits footer** (`web/src/layouts/Base.astro`) and **"Whose code is whose"** (`web/src/pages/data.astro`): check that the split between your code and the AI-built parts is accurate.
- **Explanation drafts** (`web/src/content/explain.ts`): every entry is `draft-from-code`. They describe only what the code does, never your reasons. Replace them with your README text when it's written; dev builds show a yellow "draft" badge until then.

## 2. Things in your submission worth knowing (nothing was changed there)
- **Intersection cost.** Your notes say smallest-first intersection costs about the size of the smallest list. In CPython, `set.intersection_update(list)` walks the whole list it's given, so the real cost is O(Σ list lengths). Starting from the smallest list keeps the working set small, but it doesn't skip reading the bigger lists. The Big-O table on the site says O(Σ list lengths). Worth knowing for the oral exam.
- **HashMap quirks** (PLAN.md §1b) are worked around in `grader/`, never patched. If you fix any of them in the submission, re-vendor with `tools/vendor_submission.py` and the site picks up the fix.
- **Fun fact for your README:** "7r" and "90" have the *same* djb2 hash (33·55+114 = 33·57+48), so in the Nike example the lookup for "90" probes past "7r" and "7s" before finding its slot. The X-ray shows this.

## 3. UI decisions you might want to change
- The grade card's **band line** ("Could land anywhere from B to A…") hides when both ends of the range give the same letter.
- **Example chips** run A to F under the frozen settings: Funko Pop $8 (A), Kate Spade wallet $32 (B), PINK hoodie $18 (C), Nike Air Max 90 $30 (D), Air Jordan 11 $120 (F). Funko is the default. The Nike ask moved from $25 to $30 to make it the D.
- **X-ray** opens below the results, with `X` as the shortcut and `?xray=1` as a shareable link.
- **Hash view** opens on the lookup with the most probes, so an example with a collision (Nike's "90") shows it first. The default Funko example has none.
- **Nav** link "The data structures ↗" goes to your public submission repo. It's hidden on phones.

## 4. What the backtest decided (done, test set now spent)
- **Tuning** (4,000 validation listings) picked **digit matching off**: 29.5% median error vs 30.0% with it on, and it grades more listings. `thresh_03` scored lower (28.6%) but graded only 89%, below the 95% floor, so it was excluded. The settings were frozen in `eval/preregistered/test_v1.json` before the test ran.
- **Test** (20,000 unseen listings, run once): 29% median error, vs 37% for your search + `priceStats`, 42% for a category median and 47% for a global median. Error falls by confidence: High 21%, Medium 31%, Low 40%. Range coverage was 49% against 44% expected. All three pre-registered expectations held.
- **Caveat on the page:** 31% of test listings have a near-identical relist in the index. Without them the error is 31%.
- **Trade-off:** with digits off, an "iPhone 7" title can match iPhone 6 listings. The site now grades with the frozen settings, so `/accuracy` describes exactly what runs. To turn digits back on, log it as a v2; don't change it silently.

## 5. Before it goes live (needs you)
- Live at https://quasibroom14489.github.io/resaleclassifierapp (GitHub Pages, `gh-pages` branch; redeploy with `cd web && pnpm deploy:pages`). zanenaz.com/resale (Vercel project `resale-grader`, proxied by the portfolio) is paused with the whole Vercel team until Jan 9, 2027: the Hobby plan's 4 h Fluid Active CPU limit was used up by other projects. When it's back, redeploy from web/: `vercel build --prod && vercel deploy --prebuilt --prod`.
- Log in to Vercel (authorize the Vercel connector via `/mcp`, or run `vercel login`) and choose the domain (`resale.zanenaz.com`?).
- Merge `build/v1` into `main` yourself.
