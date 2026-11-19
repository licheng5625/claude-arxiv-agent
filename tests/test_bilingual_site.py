"""Verify language isolation, site validation, and committed branch assembly."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import textwrap

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from activate_prompt import prepare_prompt
from assemble_site import assemble_site


ROOT = Path(__file__).resolve().parents[1]


def make_site(root: Path, language: str) -> Path:
    site = root / "site"
    (site / "assets").mkdir(parents=True)
    (site / "papers/day").mkdir(parents=True)
    (site / "index.html").write_text(f'<html lang="{language}">{language}</html>')
    (site / "assets/app.js").write_text("fetch('papers/manifest.json')")
    (site / "assets/style.css").write_text("body { color: black; }")
    (site / "assets/image.png").write_bytes(b"\x00\xff" + language.encode())
    paper = {"arxiv_id": "2611.12345", "date": "2026-11-19", "language": language}
    (site / "papers/index.json").write_text(json.dumps([paper]))
    (site / "papers/shortlist.json").write_text("[]")
    (site / "papers/day/2026-11-19.json").write_text(json.dumps({
        "date": "2026-11-19", "papers": [paper], "shortlist": [],
        "rank_model": "rank-test", "draw_model": "draw-test",
    }))
    (site / "papers/manifest.json").write_text(json.dumps({
        "dates": ["2026-11-19"], "days": {"2026-11-19": {"papers": 1, "shortlist": 0}},
        "locate": {"2611.12345": "2026-11-19"},
    }))
    return site


class BilingualSiteTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.zh = make_site(self.root / "zh", "zh")
        self.en = make_site(self.root / "en", "en")
        self.output = self.root / "output"

    def test_both_languages_and_binary_assets_remain_independent(self):
        assemble_site(self.zh, self.en, self.output, {"zh": "a" * 40, "en": "b" * 40})
        for language, source in [("zh", self.zh), ("en", self.en)]:
            for path in source.rglob("*"):
                if path.is_file():
                    self.assertEqual(path.read_bytes(),
                                     (self.output / language / path.relative_to(source)).read_bytes())
        self.assertTrue((self.output / ".nojekyll").exists())
        landing = (self.output / "index.html").read_text()
        self.assertIn('content="0; url=en/"', landing)
        self.assertIn("location.replace('en/' + location.search + location.hash)", landing)
        self.assertNotIn('<a ', landing)
        self.assertNotIn('<nav', landing)
        self.assertEqual(json.loads((self.output / "sources.json").read_text())["en"], "b" * 40)

    def test_missing_language_shard_prevents_partial_output(self):
        (self.en / "papers/day/2026-11-19.json").unlink()
        with self.assertRaises(FileNotFoundError):
            assemble_site(self.zh, self.en, self.output)
        self.assertFalse(self.output.exists())

    def test_invalid_date_prevents_path_traversal(self):
        manifest = {"dates": ["../../outside"], "locate": {}}
        (self.en / "papers/manifest.json").write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "Invalid shard date"):
            assemble_site(self.zh, self.en, self.output)
        self.assertFalse(self.output.exists())

    def test_output_refuses_to_overwrite_existing_site(self):
        self.output.mkdir()
        preserved = self.output / "preserved.txt"
        preserved.write_text("Keep this")
        with self.assertRaisesRegex(ValueError, "empty directory"):
            assemble_site(self.zh, self.en, self.output)
        self.assertEqual(preserved.read_text(), "Keep this")

    def test_prompt_paths_and_review_language_do_not_change_scope_rules(self):
        prompt = "KEEP frozen-model systems. Read /tmp/candidates.json. Comics use Chinese."
        prepared = prepare_prompt(prompt, "/runner temp/weekly-en", review=True)
        self.assertIn("KEEP frozen-model systems.", prepared)
        self.assertIn("Comics use Chinese.", prepared)
        self.assertIn("/runner temp/weekly-en/candidates.json", prepared)
        self.assertIn("formal English", prepared)
        self.assertEqual(prepare_prompt(prompt), prompt)


class CommittedPublishingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.remote = self.root / "server/owner/repo.git"
        self.remote.parent.mkdir(parents=True)
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.git(self.root, "init", "--quiet", "--bare", str(self.remote))
        self.git(self.repo, "init", "--quiet")
        self.git(self.repo, "config", "user.name", "Test User")
        self.git(self.repo, "config", "user.email", "test@example.com")
        self.git(self.repo, "config", "commit.gpgsign", "false")
        self.git(self.repo, "checkout", "--quiet", "-b", "main")
        make_site(self.repo, "zh")
        for name in ["publish_pages.sh", "assemble_site.py", "commit_via_api.py"]:
            shutil.copyfile(ROOT / name, self.repo / name)
        self.git(self.repo, "add", ".")
        self.git(self.repo, "commit", "--quiet", "-m", "Chinese fixture")
        self.zh_oid = self.git(self.repo, "rev-parse", "HEAD")
        self.git(self.repo, "push", "--quiet", str(self.remote), "main")
        self.git(self.repo, "checkout", "--quiet", "-b", "en")
        shutil.rmtree(self.repo / "site")
        make_site(self.repo, "en")
        self.git(self.repo, "add", ".")
        self.git(self.repo, "commit", "--quiet", "-m", "English fixture")
        self.en_oid = self.git(self.repo, "rev-parse", "HEAD")
        self.git(self.repo, "push", "--quiet", str(self.remote), "en")
        self.git(self.repo, "checkout", "--quiet", "main")
        self.temp_parent = self.root / "temp"
        self.temp_parent.mkdir()
        self.env = dict(os.environ, GH_TOKEN="test-token", GITHUB_REPOSITORY="owner/repo",
                        GITHUB_SERVER_URL=f"file://{self.root}/server",
                        GITHUB_API_URL="https://github.example/api/v3",
                        PAGES_ZH_BRANCH="main",
                        PAGES_PREVIEW_DIR=str(self.root / "preview"), TMPDIR=str(self.temp_parent))

    def git(self, cwd, *args):
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

    def test_preview_uses_remote_commits_and_does_not_create_pages_branch(self):
        (self.repo / "site/index.html").write_text("Uncommitted content must not be published")
        result = subprocess.run(["bash", str(self.repo / "publish_pages.sh")], cwd=self.repo,
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        preview = Path(self.env["PAGES_PREVIEW_DIR"])
        self.assertIn("zh", (preview / "zh/index.html").read_text())
        self.assertNotIn("Uncommitted", (preview / "zh/index.html").read_text())
        self.assertIn("en", (preview / "en/index.html").read_text())
        self.assertEqual(json.loads((preview / "sources.json").read_text()),
                         {"zh": self.zh_oid, "en": self.en_oid})
        self.assertEqual(self.git(self.root, "--git-dir", str(self.remote), "for-each-ref",
                                 "--format=%(refname)", "refs/heads/gh-pages"), "")
        self.assertEqual(list(self.temp_parent.iterdir()), [])

    def test_missing_english_branch_stops_before_output_or_publication(self):
        self.git(self.root, "--git-dir", str(self.remote), "update-ref", "-d", "refs/heads/en")
        result = subprocess.run(["bash", str(self.repo / "publish_pages.sh")], cwd=self.repo,
                                env=self.env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(Path(self.env["PAGES_PREVIEW_DIR"]).exists())
        self.assertEqual(list(self.temp_parent.iterdir()), [])

    def test_signed_publication_replaces_old_tree_and_builds_api_commit(self):
        self.git(self.repo, "checkout", "--quiet", "--orphan", "gh-pages")
        (self.repo / "obsolete.html").write_text("Old root site")
        self.git(self.repo, "add", ".")
        self.git(self.repo, "commit", "--quiet", "-m", "Published fixture")
        self.git(self.repo, "push", "--quiet", str(self.remote), "gh-pages")
        self.git(self.repo, "checkout", "--quiet", "main")
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        executable = bin_dir / "python3"
        executable.write_text(f"#!{sys.executable}\n" + textwrap.dedent('''\
            import io
            import json
            import os
            from pathlib import Path
            import runpy
            import sys
            from unittest.mock import patch
            script = Path(sys.argv[1])
            sys.argv = sys.argv[1:]
            log = Path(os.environ['TEST_LOG'])
            if script.name == 'commit_via_api.py':
                def urlopen(request):
                    (log / 'payload.json').write_bytes(request.data)
                    response = {'data': {'createCommitOnBranch': {'commit': {
                        'oid': 'a' * 40, 'url': 'https://github.example/commit'
                    }}}}
                    return io.BytesIO(json.dumps(response).encode())
                with patch('urllib.request.urlopen', urlopen):
                    runpy.run_path(str(script), run_name='__main__')
            elif script.name == 'request_pages_build.py':
                (log / 'build-sha').write_text(sys.argv[1])
            else:
                runpy.run_path(str(script), run_name='__main__')
            '''))
        executable.chmod(0o755)
        env = dict(self.env, PATH=f"{bin_dir}:{os.environ['PATH']}", TEST_LOG=str(self.root))
        env.pop("PAGES_PREVIEW_DIR")
        result = subprocess.run(["bash", str(self.repo / "publish_pages.sh")], cwd=self.repo,
                                env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads((self.root / "payload.json").read_text())["variables"]["input"]
        self.assertEqual(payload["branch"]["branchName"], "gh-pages")
        changes = payload["fileChanges"]
        additions = {item["path"] for item in changes["additions"]}
        self.assertTrue({"zh/index.html", "en/index.html", "index.html", "sources.json"} <= additions)
        self.assertIn({"path": "obsolete.html"}, changes["deletions"])
        self.assertFalse(any("commit-output" in path for path in additions))
        self.assertEqual((self.root / "build-sha").read_text(), "a" * 40)
        self.assertEqual(list(self.temp_parent.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
