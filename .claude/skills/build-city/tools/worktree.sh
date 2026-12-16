#!/bin/sh
# worktree.sh <city> <port>: a worktree beside the repository, ../atlas-cities/<city>, on a new branch <city> from
# origin/main, with the web app served on <port>. All worktrees use the repository's own data folder.
set -eu
repo=$(cd "$(git -C "$(dirname "$0")" rev-parse --path-format=absolute --git-common-dir)/.." && pwd)
tree=$(dirname "$repo")/atlas-cities/$1
git -C "$repo" fetch -q origin
git -C "$repo" worktree add -q -b "$1" "$tree" origin/main
(cd "$tree/web" && pnpm install --frozen-lockfile --prefer-offline >/dev/null)
(cd "$tree/pipeline" && uv sync -q)
mkdir -p "$tree-pictures"
cd "$tree/web"
ATLAS_DATA_DIR=$repo/data nohup npx vite --port "$2" --strictPort >"$tree-vite.log" 2>&1 &
sleep 4
curl -s -o /dev/null -w "$tree on port $2: %{http_code}\n" "http://localhost:$2/"
echo "export ATLAS_DATA_DIR=$repo/data PORT=$2"
