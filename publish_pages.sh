#!/usr/bin/env bash
# Assemble committed language branches and publish one signed GitHub Pages tree.
set -euo pipefail

: "${GH_TOKEN:?GH_TOKEN is required}"
: "${GITHUB_REPOSITORY:?GITHUB_REPOSITORY is required}"
: "${GITHUB_SERVER_URL:?GITHUB_SERVER_URL is required}"
: "${GITHUB_API_URL:?GITHUB_API_URL is required}"

source_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
publish_root="$(mktemp -d)"
trap 'rm -rf "$publish_root"' EXIT
publish_dir="$publish_root/checkout"
commit_output="$publish_root/commit-output"
zh_branch="${PAGES_ZH_BRANCH:-zh}"
en_branch="${PAGES_EN_BRANCH:-en}"
git check-ref-format "refs/heads/$zh_branch"
git check-ref-format "refs/heads/$en_branch"

# Keep authentication in the Git process environment rather than branch files.
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0="http.${GITHUB_SERVER_URL}/.extraheader"
export GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$GH_TOKEN" | base64 | tr -d '\n')"
git init --quiet "$publish_dir"
git -C "$publish_dir" remote add origin "${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}.git"
git -C "$publish_dir" fetch --quiet --depth=1 origin \
  "refs/heads/$zh_branch:refs/remotes/origin/zh-site" \
  "refs/heads/$en_branch:refs/remotes/origin/en-site"
zh_oid="$(git -C "$publish_dir" rev-parse refs/remotes/origin/zh-site)"
en_oid="$(git -C "$publish_dir" rev-parse refs/remotes/origin/en-site)"

# Each archive is an immutable snapshot; neither branch's working files are used.
mkdir "$publish_root/zh" "$publish_root/en"
git -C "$publish_dir" archive "$zh_oid" site | tar -x -C "$publish_root/zh"
git -C "$publish_dir" archive "$en_oid" site | tar -x -C "$publish_root/en"
assembled_dir="${PAGES_PREVIEW_DIR:-$publish_root/site}"
python3 "$source_dir/assemble_site.py" \
  "$publish_root/zh/site" "$publish_root/en/site" "$assembled_dir" \
  --zh-oid "$zh_oid" --en-oid "$en_oid"

if [ -n "${PAGES_PREVIEW_DIR:-}" ]; then
  printf 'Preview assembled from zh=%s en=%s: %s\n' "$zh_oid" "$en_oid" "$assembled_dir"
  exit 0
fi

branch_ref="$(git -C "$publish_dir" ls-remote --heads origin refs/heads/gh-pages)"
if [ -z "$branch_ref" ]; then
  GH_HOST="${GITHUB_SERVER_URL#*://}" GH_ENTERPRISE_TOKEN="$GH_TOKEN" gh api --method POST \
    "repos/${GITHUB_REPOSITORY}/git/refs" \
    -f ref=refs/heads/gh-pages -f sha="$zh_oid" > /dev/null
fi
git -C "$publish_dir" fetch --quiet --depth=1 origin gh-pages
git -C "$publish_dir" checkout --quiet -b gh-pages FETCH_HEAD
git -C "$publish_dir" rm --quiet -r --ignore-unmatch .
cp -R "$assembled_dir/." "$publish_dir/"
(
  cd "$publish_dir"
  GITHUB_TOKEN="$GH_TOKEN" COMMIT_BRANCH=gh-pages GITHUB_OUTPUT="$commit_output" \
    python3 "$source_dir/commit_via_api.py" \
    "chore: publish bilingual site from zh=${zh_oid} en=${en_oid}" .
)
published_commit="$(sed -n 's/^commit_oid=//p' "$commit_output")"
: "${published_commit:?The commit helper did not return a published commit}"
printf 'Bilingual site published to gh-pages: %s\n' "$published_commit"
python3 "$source_dir/request_pages_build.py" "$published_commit"
