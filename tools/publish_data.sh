#!/usr/bin/env bash
# Panelin okudugu verileri 'data' dalina yazar (tek commit, eski videolar birikmez).
# Kullanim: bash tools/publish_data.sh kaynak:hedef [kaynak:hedef ...]
set -euo pipefail
REPO_URL="${REPO_URL:-https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git}"
WORK="$(mktemp -d)"
mkdir -p "$WORK/data"
if git ls-remote --exit-code "$REPO_URL" data >/dev/null 2>&1; then
  git clone -q --depth 1 --branch data "$REPO_URL" "$WORK/old"
  rm -rf "$WORK/old/.git"
  cp -a "$WORK/old/." "$WORK/data/"
fi
for pair in "$@"; do
  src="${pair%%:*}"; dst="${pair##*:}"
  if [ -f "$src" ]; then cp "$src" "$WORK/data/$dst"; fi
done
cd "$WORK/data"
git init -q
git checkout -q -b data
git add -A
git -c user.name="brain-glitch-bot" -c user.email="brain-glitch-bot@users.noreply.github.com" \
  commit -qm "panel data $(date -u +%Y-%m-%dT%H:%M:%SZ)"
git push -qf "$REPO_URL" data
echo "data dali guncellendi"
