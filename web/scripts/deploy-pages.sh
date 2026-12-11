#!/usr/bin/env bash
# Publish the built site to GitHub Pages (the gh-pages branch), served at
# https://quasibroom14489.github.io/resaleclassifierapp. Runs locally because public/data isn't in git.
set -euo pipefail
cd "$(dirname "$0")/.."

SITE=https://quasibroom14489.github.io BASE_PATH=/resaleclassifierapp pnpm build

rev=$(git rev-parse --short HEAD)
remote=$(git remote get-url origin)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
cp -R dist/. "$out"/
touch "$out/.nojekyll"   # without it, Jekyll drops _astro/ (leading underscore)

cd "$out"
git init -q -b gh-pages
git add -A
git commit -q -m "Deploy site from $rev"
git push -q -f "$remote" gh-pages
echo "pushed gh-pages from $rev"
