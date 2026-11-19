"""Exercise API commit contents against a real Git index without network access."""

import base64
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import commit_via_api


class CommitViaApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        original_cwd = Path.cwd()
        os.chdir(self.repo)
        self.addCleanup(os.chdir, original_cwd)
        self.git("init", "--quiet")
        self.git("config", "user.name", "Test User")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "commit.gpgsign", "false")
        (self.repo / "old.html").write_bytes(b"Old page\n")
        (self.repo / "index.html").write_bytes(b"Initial index\n")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "Initial site")
        self.head = self.git("rev-parse", "HEAD").strip()
        self.output = self.root / "output"
        env = {
            "GITHUB_TOKEN": "test-token",
            "GITHUB_REPOSITORY": "owner/repo",
            "GITHUB_GRAPHQL_URL": "https://github.example/api/graphql",
            "COMMIT_BRANCH": "gh-pages",
            "GITHUB_REF_NAME": "main",
            "GITHUB_OUTPUT": str(self.output),
        }
        self.enterContext(patch.dict(os.environ, env))

    def git(self, *args):
        return subprocess.run(
            ["git", *args], check=True, capture_output=True, text=True
        ).stdout

    def invoke(self, result=None):
        if result is None:
            result = {
                "data": {
                    "createCommitOnBranch": {
                        "commit": {"oid": "a" * 40, "url": "https://github.example/commit"}
                    }
                }
            }
        with patch.object(sys, "argv", ["commit_via_api.py", "Publish site", "."]):
            with patch.object(
                commit_via_api.urllib.request,
                "urlopen",
                return_value=io.BytesIO(json.dumps(result).encode()),
            ) as request:
                with contextlib.redirect_stdout(io.StringIO()):
                    commit_via_api.main()
                return request

    def test_add_modify_delete_and_binary_contents(self):
        (self.repo / "old.html").unlink()
        (self.repo / "index.html").write_bytes(b"Updated index\n")
        contents = b"\x00\xff\r\n"
        (self.repo / "new.png").write_bytes(contents)
        request = self.invoke().call_args.args[0]
        self.assertEqual(request.full_url, os.environ["GITHUB_GRAPHQL_URL"])
        payload = json.loads(request.data)["variables"]["input"]
        self.assertEqual(payload["expectedHeadOid"], self.head)
        self.assertEqual(payload["branch"]["branchName"], "gh-pages")
        changes = payload["fileChanges"]
        actual = {
            item["path"]: base64.b64decode(item["contents"])
            for item in changes["additions"]
        }
        self.assertEqual(actual, {"index.html": b"Updated index\n", "new.png": contents})
        self.assertEqual(changes["deletions"], [{"path": "old.html"}])
        self.assertEqual(self.output.read_text(), f"commit_oid={'a' * 40}\n")
        # The local checkout still has the old HEAD; consumers need the API SHA.
        self.assertEqual(self.git("rev-parse", "HEAD").strip(), self.head)

    def test_rename_removes_old_path_and_preserves_special_characters(self):
        new_path = "renamed\tpage\né.html"
        (self.repo / "old.html").rename(self.repo / new_path)
        payload = json.loads(self.invoke().call_args.args[0].data)["variables"]["input"]
        changes = payload["fileChanges"]
        self.assertEqual(changes["deletions"], [{"path": "old.html"}])
        self.assertEqual(changes["additions"][0]["path"], new_path)
        self.assertEqual(base64.b64decode(changes["additions"][0]["contents"]), b"Old page\n")

    def test_unchanged_site_reports_existing_head_without_api_request(self):
        request = self.invoke()
        request.assert_not_called()
        self.assertEqual(self.output.read_text(), f"commit_oid={self.head}\n")

    def test_rejected_commit_does_not_report_success(self):
        (self.repo / "index.html").write_text("Updated")
        with self.assertRaisesRegex(SystemExit, "GraphQL error"):
            self.invoke({"errors": [{"message": "Branch head has advanced"}]})
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
