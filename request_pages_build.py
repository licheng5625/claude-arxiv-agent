#!/usr/bin/env python3
"""Request and verify a branch-based GitHub Pages build for a published commit."""

import json
import os
import sys
import time
import urllib.error
import urllib.request


def main():
    commit = sys.argv[1]
    repository = os.environ['GITHUB_REPOSITORY']
    endpoint = f"{os.environ['GITHUB_API_URL'].rstrip('/')}/repos/{repository}/pages"
    token = os.environ['GH_TOKEN']
    deadline = time.monotonic() + 600

    def request(path, method='GET'):
        req = urllib.request.Request(
            endpoint + path,
            data=b'{}' if method == 'POST' else None,
            method=method,
            headers={
                'Authorization': f'Bearer {token}',
                'Accept': 'application/vnd.github+json',
                'Content-Type': 'application/json',
                'X-GitHub-Api-Version': '2022-11-28',
            },
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.load(response)

    site = request('')
    if site.get('build_type') != 'legacy' or site.get('source') != {'branch': 'gh-pages', 'path': '/'}:
        raise RuntimeError('Pages must be configured to publish gh-pages from its root')

    submitted = False
    last_status = None
    while time.monotonic() < deadline:
        if not submitted:
            try:
                result = request('/builds', 'POST')
                print(f"Pages build requested: {result.get('status', 'queued')}", flush=True)
                submitted = True
            except urllib.error.HTTPError as exc:
                # A human push may already have triggered a build. Wait for it
                # instead of treating the single-concurrent-build limit as fatal.
                if exc.code not in (409, 429):
                    raise
        try:
            build = request('/builds/latest')
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                raise
            time.sleep(5)
            continue
        status = (build.get('commit'), build.get('status'))
        if status != last_status:
            print(f"Pages build: commit={status[0]} status={status[1]}", flush=True)
            last_status = status
        if build.get('commit') == commit:
            if build.get('status') == 'built':
                page_url = site['html_url']
                output_path = os.environ.get('GITHUB_OUTPUT')
                if output_path:
                    with open(output_path, 'a', encoding='utf-8') as output:
                        output.write(f'page_url={page_url}\n')
                print(f'Pages deployment succeeded: {page_url}', flush=True)
                return
            if build.get('status') == 'errored':
                raise RuntimeError(f"Pages build failed: {build.get('error', {}).get('message')}")
        time.sleep(5)
    raise TimeoutError(f'Pages did not publish commit {commit} within 10 minutes')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'::error::{exc}', file=sys.stderr)
        sys.exit(1)
