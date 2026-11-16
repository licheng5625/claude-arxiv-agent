#!/usr/bin/env bash
# Publish the committed site through GHES branch-based Pages builds.
set -euo pipefail

: "${GH_TOKEN:?GH_TOKEN is required}"
: "${GITHUB_REPOSITORY:?GITHUB_REPOSITORY is required}"
: "${GITHUB_SERVER_URL:?GITHUB_SERVER_URL is required}"
: "${GITHUB_API_URL:?GITHUB_API_URL is required}"

source_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source_commit="$(git -C "$source_dir" rev-parse HEAD)"
remote_url="${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}.git"
publish_dir="$(mktemp -d)"
trap 'rm -rf "$publish_dir"' EXIT

# The separate publishing checkout needs its own authentication. Pass it through
# git's environment configuration, so no credential is stored in the branch.
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0="http.${GITHUB_SERVER_URL}/.extraheader"
export GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$GH_TOKEN" | base64 | tr -d '\n')"

git init --quiet "$publish_dir"
git -C "$publish_dir" remote add origin "$remote_url"
branch_ref="$(git -C "$publish_dir" ls-remote --heads origin refs/heads/gh-pages)"
if [ -n "$branch_ref" ]; then
  git -C "$publish_dir" fetch --quiet --depth=1 origin gh-pages
  git -C "$publish_dir" checkout --quiet -b gh-pages FETCH_HEAD
  git -C "$publish_dir" rm --quiet -r --ignore-unmatch .
else
  git -C "$publish_dir" checkout --quiet --orphan gh-pages
fi

cp -R "$source_dir/site/." "$publish_dir/"
touch "$publish_dir/.nojekyll"
git -C "$publish_dir" config user.name 'github-actions[bot]'
git -C "$publish_dir" config user.email 'github-actions[bot]@users.noreply.github.com'
git -C "$publish_dir" add --all
if ! git -C "$publish_dir" diff --cached --quiet; then
  git -C "$publish_dir" commit --quiet -m "chore: publish site from ${source_commit}"
  git -C "$publish_dir" push origin HEAD:refs/heads/gh-pages
fi
published_commit="$(git -C "$publish_dir" rev-parse HEAD)"
printf 'Site published to gh-pages: %s\n' "$published_commit"

# GITHUB_TOKEN pushes do not trigger a Pages build, so request one explicitly.
python3 "$source_dir/request_pages_build.py" "$published_commit"
