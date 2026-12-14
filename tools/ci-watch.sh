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
failed=0 seen=" "
# Workflows start a few seconds apart, so after watching the runs there are,
# look again: done once a look 10 s later finds no run not yet watched. Runs
# are read from here-documents, one per line, so that failed= and seen= stay
# in this shell.
while :; do
  new=""
  while read -r id name; do
    case "$seen" in *" $id "*) ;; *) new="$new$id $name
" ;; esac
  done <<EOF
$runs
EOF
  [ -n "$new" ] || break
  while read -r id name; do
    [ -n "$id" ] || continue
    seen="$seen$id "
    if gh run watch "$id" --exit-status >/dev/null 2>&1; then echo "$name: success"
    else echo "$name: FAILED (gh run view $id --log-failed)"; failed=1; fi
  done <<EOF
$new
EOF
  sleep 10
  runs=$(list '!=')
done
exit "$failed"
