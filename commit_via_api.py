#!/usr/bin/env python3
"""Create a *verified* commit on the current branch via GitHub's GraphQL
``createCommitOnBranch`` mutation.

Commits created this way are signed by GitHub with the web-flow key and show up
as "Verified", so they satisfy the repository's "Require signed commits" ruleset.
A plain ``git commit`` from ``github-actions[bot]`` cannot be signed (the bot is
not a real account and has no GPG key), which is why the old push was rejected
with GH013.

Usage:
    commit_via_api.py <commit-message> <path> [<path> ...]

Paths are staged with ``git add -A`` (so deletions are included) and the whole
staged diff becomes one commit on the target branch. The target branch is
``COMMIT_BRANCH`` if set, else ``GITHUB_REF_NAME``, else ``main``; it must
already exist on the remote (create it pointing at an existing signed commit
first, e.g. ``git push origin HEAD:refs/heads/<branch>``). If nothing is
staged, it exits cleanly without committing.

Environment (all provided automatically by GitHub Actions unless noted):
    GITHUB_TOKEN        token with ``contents: write``
    GITHUB_REPOSITORY   "owner/repo"
    GITHUB_GRAPHQL_URL  GraphQL endpoint (falls back to github.com)
    GITHUB_OUTPUT       optional Actions output file; receives ``commit_oid``
    COMMIT_BRANCH       optional explicit target branch (overrides GITHUB_REF_NAME)
    GITHUB_REF_NAME     branch name to commit onto (falls back to "main")
"""

import base64
import json
import os
import subprocess
import sys
import urllib.request


def sh(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def write_commit_oid(oid: str) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as output:
            output.write(f"commit_oid={oid}\n")


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit("usage: commit_via_api.py <message> <path> [<path> ...]")
    message = sys.argv[1]
    paths = sys.argv[2:]

    # Stage requested paths including removals, then read what actually changed.
    sh("git", "add", "-A", "--", *paths)
    # Treat renames as deletion plus addition, and preserve tabs/newlines in paths.
    name_status = sh("git", "diff", "--cached", "--name-status", "--no-renames", "-z")

    additions: list[dict[str, str]] = []
    deletions: list[dict[str, str]] = []
    changes = name_status.split("\0")[:-1]
    for index in range(0, len(changes), 2):
        status, path = changes[index:index + 2]
        if status == "D":
            deletions.append({"path": path})
        else:
            with open(path, "rb") as fh:
                additions.append(
                    {"path": path, "contents": base64.b64encode(fh.read()).decode()}
                )

    if not additions and not deletions:
        print("No staged changes. Nothing to commit.")
        write_commit_oid(sh("git", "rev-parse", "HEAD").strip())
        return

    head_oid = sh("git", "rev-parse", "HEAD").strip()
    branch = os.environ.get("COMMIT_BRANCH") or os.environ.get("GITHUB_REF_NAME") or "main"
    repo = os.environ["GITHUB_REPOSITORY"]

    mutation = """
    mutation($input: CreateCommitOnBranchInput!) {
      createCommitOnBranch(input: $input) { commit { oid url } }
    }"""
    variables = {
        "input": {
            "branch": {"repositoryNameWithOwner": repo, "branchName": branch},
            "message": {"headline": message},
            "expectedHeadOid": head_oid,
            "fileChanges": {"additions": additions, "deletions": deletions},
        }
    }

    endpoint = os.environ.get("GITHUB_GRAPHQL_URL", "https://api.github.com/graphql")
    req = urllib.request.Request(
        endpoint,
        data=json.dumps({"query": mutation, "variables": variables}).encode(),
        headers={
            "Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req) as resp:
        result = json.load(resp)

    if result.get("errors"):
        sys.exit(f"GraphQL error: {json.dumps(result['errors'])}")
    commit = result["data"]["createCommitOnBranch"]["commit"]
    print(f"Created verified commit {commit['oid']} -> {commit['url']}")
    write_commit_oid(commit["oid"])


if __name__ == "__main__":
    main()
