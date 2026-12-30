#!/usr/bin/env bash
set -euo pipefail
test "$GITHUB_REPOSITORY" = Achi1984/meridian
test "$GITHUB_REF" = refs/heads/main
script=$(realpath scripts/exit-monitor/run.mjs)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
branch=meridian-exit-monitor
git init -q -b "$branch"
git remote add origin "https://github.com/${GITHUB_REPOSITORY}.git"
git config credential.helper '!gh auth git-credential'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
git config user.name 'github-actions[bot]'
# An API error must never silently erase the ledger. Only create a new orphan
# when the listing succeeded and confirmed the dedicated branch is absent.
ref=$(git ls-remote --heads origin "refs/heads/$branch")
if [[ -n "$ref" ]]; then
  git fetch -q --depth=1 origin "refs/heads/$branch"
  git reset -q --soft FETCH_HEAD
  git show HEAD:decisions.json > previous.json
else
  printf '[]\n' > previous.json
fi
read_public(){
  local path=$1 name=$2
  if ! curl --max-time 25 --retry 2 --fail --silent --show-error --max-filesize 8000000 \
    "https://raw.githubusercontent.com/$GITHUB_REPOSITORY/$path/$name" -o "$name"; then
    rm -f "$name"
  fi
}
read_public paper-dashboard-data btc-compound-paper.json
read_public paper-dashboard-data wld-breakout-forward.json
read_public v12-market126 barometer.json
env -u GH_TOKEN node "$script"
git add -- report.json decisions.json
git commit -qm 'Record hourly public simulation status'
git push origin "HEAD:refs/heads/$branch"
