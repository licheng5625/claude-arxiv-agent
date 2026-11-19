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
publish_root="$(mktemp -d)"
publish_dir="$publish_root/checkout"
commit_output="$publish_root/commit-output"
trap 'rm -rf "$publish_root"' EXIT

# The separate publishing checkout needs its own authentication. Pass it through
# git's environment configuration, so no credential is stored in the branch.
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0="http.${GITHUB_SERVER_URL}/.extraheader"
export GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$GH_TOKEN" | base64 | tr -d '\n')"

git init --quiet "$publish_dir"
git -C "$publish_dir" remote add origin "$remote_url"
branch_ref="$(git -C "$publish_dir" ls-remote --heads origin refs/heads/gh-pages)"
if [ -z "$branch_ref" ]; then
  # Seed the branch with the existing signed source commit, without creating
  # an unsigned root commit. The API commit below replaces its tree with site/.
  GH_HOST="${GITHUB_SERVER_URL#*://}" gh api --method POST \
    "repos/${GITHUB_REPOSITORY}/git/refs" \
    -f ref=refs/heads/gh-pages -f sha="$source_commit" > /dev/null
fi
git -C "$publish_dir" fetch --quiet --depth=1 origin gh-pages
git -C "$publish_dir" checkout --quiet -b gh-pages FETCH_HEAD
git -C "$publish_dir" rm --quiet -r --ignore-unmatch .

cp -R "$source_dir/site/." "$publish_dir/"
touch "$publish_dir/.nojekyll"
# GitHub signs API-created commits, satisfying the all-branch signing ruleset.
# Keep the output file outside the checkout so it cannot become a site asset.
(
  cd "$publish_dir"
  GITHUB_TOKEN="$GH_TOKEN" COMMIT_BRANCH=gh-pages GITHUB_OUTPUT="$commit_output" \
    python3 "$source_dir/commit_via_api.py" "chore: publish site from ${source_commit}" .
)
published_commit="$(sed -n 's/^commit_oid=//p' "$commit_output")"
: "${published_commit:?The commit helper did not return a published commit}"
printf 'Site published to gh-pages: %s\n' "$published_commit"

# GITHUB_TOKEN pushes do not trigger a Pages build, so request one explicitly.
python3 "$source_dir/request_pages_build.py" "$published_commit"
