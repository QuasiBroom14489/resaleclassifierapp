# resaleclassifierapp

A grader and "X-ray" web app built around Zane's CSE 20312 submission. See PLAN.md.

## Hard rules
- **Never edit, run anything inside, or push to `~/ResaleClassifier`.** The only allowed command against it is `git show <ref>:<path>` (via `tools/vendor_submission.py`).
- **Never edit `vendor/`.** It's Zane's hand-written code, hash-locked by `vendor/MANIFEST.json`. To change it, re-vendor from a new ref. `tools/check_vendor.py` must pass.
- The vendored `HashMap` has known quirks (see PLAN.md §1b). Work around them in `grader/`, never by patching: never call `delete()`, coerce condition to `int`, compute load as live/capacity, treat `get()` lists as read-only.
- The Mercari data (`data/`) is never committed. The public site ships titles/brand/category/condition/price/shipping only, with no descriptions.
- Work on feature branches. Don't push to `main` without Zane's merge.
- Explanation copy in `web/src/content/explain/` marked `status: draft-from-code` describes only what the code does. Never invent Zane's reasons.

## Commands
- `uv run pytest` runs the app tests and the vendored submission tests
- `uv run python tools/check_vendor.py`
- `uv run rca grade --title ... --brand ... --category ... --condition 3 --price 25`
- `cd web && pnpm dev`
