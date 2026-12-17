#!/bin/bash
# ci-merge.sh <branch> <commit> <pull request>: waits until CI has finished on <commit> (the first 8 characters of its hash)
# on <branch>, runs the failed jobs again once if any failed, and merges the pull request if CI then passes. Run it in the
# background; it prints the branch and CI's conclusion, then "merged". The pictures must have been looked at before.
set -u
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
branch=$1; commit=$2; pr=$3
until [ "$(gh run list --branch "$branch" --limit 1 --json headSha,status -q '.[0] | "\(.headSha[0:8]) \(.status)"')" = "$commit completed" ]; do sleep 30; done
run=$(gh run list --branch "$branch" --limit 1 --json databaseId -q '.[0].databaseId')
result=$(gh run view "$run" --json conclusion -q .conclusion)
if [ "$result" != success ]; then
  gh run view "$run" --json jobs -q '.jobs[] | "\(.name) \(.conclusion)"'
  gh run rerun "$run" --failed
  sleep 20
  until [ "$(gh run view "$run" --json status -q .status)" = completed ]; do sleep 30; done
  result=$(gh run view "$run" --json conclusion -q .conclusion)
fi
echo "$branch $result"
[ "$result" = success ] && gh pr merge "$pr" --merge && echo merged
