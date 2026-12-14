#!/bin/sh
# After a push: waits for the GitHub Actions runs of the pushed commit and
# reports how each ended.
#   tools/ci-watch.sh [commit]      (default HEAD)
# Waits up to a minute for the runs to appear. Runs GitHub starts on its own
# (event "dynamic": CodeQL's default setup, named "Push on main") are listed
# but not waited for. Exits 1 if a run failed or none appeared. Needs gh.
set -eu
# gh matches the full commit id only: a short one lists nothing.
sha=$(git rev-parse "${1:-HEAD}")
list() { gh run list --commit "$sha" --json databaseId,event,name --jq ".[] | select(.event $1 \"dynamic\") | \"\(.databaseId) \(.name)\""; }
runs="" tries=0
while [ -z "$runs" ] && [ "$tries" -lt 30 ]; do
  runs=$(list '!=')
  [ -n "$runs" ] || { tries=$((tries + 1)); sleep 2; }
done
[ -n "$runs" ] || { echo "ci-watch: no runs for $sha after a minute"; exit 1; }
list '==' | while read -r id name; do echo "$name: GitHub's own, not waited for"; done
failed=0
# One run per line; read from a here-document so that failed= stays in this shell.
while read -r id name; do
  if gh run watch "$id" --exit-status >/dev/null 2>&1; then echo "$name: success"
  else echo "$name: FAILED (gh run view $id --log-failed)"; failed=1; fi
done <<EOF
$runs
EOF
exit "$failed"
