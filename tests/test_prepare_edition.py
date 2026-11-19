"""Exercise one shared implementation against separate content-only Git checkouts."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare_edition import prepare_edition
from test_bilingual_site import make_site


class PrepareEditionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.code = self.root / "shared code"
        self.code.mkdir()
        (self.code / "build_site.py").write_text("VERSION = 'new shared implementation'\n")
        self.editions = {}
        for language in ["zh", "en"]:
            edition = self.root / language
            make_site(edition, "zh-CN" if language == "zh" else "en")
            for name in ["rank", "comic", "shortlist", "scope_triage", "hf_headline_comic", "digest"]:
                path = edition / "prompts" / (name + ".md")
                path.parent.mkdir(exist_ok=True)
                path.write_text(language + " instructions")
            skill = edition / "skills/paper-comic/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(language + " style")
            (edition / "search_keywords.txt").write_text(language + " keyword")
            (edition / "CLAUDE.md").write_text(language + " placeholder")
            (edition / "data").mkdir()
            (edition / "data/papers_history.json").write_text("[]")
            self.git(edition, "init", "--quiet")
            self.git(edition, "add", ".")
            self.editions[language] = edition

    def git(self, edition, *args):
        return subprocess.run(["git", *args], cwd=edition, check=True,
                              capture_output=True, text=True).stdout

    def test_runtime_uses_shared_code_and_preserves_language_files(self):
        snapshots = {lang: {p.relative_to(root): p.read_bytes() for p in root.rglob("*")
                            if p.is_file() and ".git" not in p.parts}
                     for lang, root in self.editions.items()}
        for language, edition in self.editions.items():
            prepare_edition(self.code, edition, language)
            self.assertEqual((edition / "build_site.py").read_bytes(),
                             (self.code / "build_site.py").read_bytes())
            self.assertEqual(self.git(edition, "check-ignore", "build_site.py").strip(), "build_site.py")
            self.assertEqual(self.git(edition, "diff", "--cached", "--name-only", "--", "*.py"), "")
            for name, original in snapshots[language].items():
                self.assertEqual((edition / name).read_bytes(), original)
        (self.code / "build_site.py").write_text("VERSION = 'updated once for both languages'\n")
        for language, edition in self.editions.items():
            prepare_edition(self.code, edition, language)
            self.assertIn("updated once", (edition / "build_site.py").read_text())

    def test_tracked_script_is_rejected_before_overwriting(self):
        edition = self.editions["en"]
        (edition / "build_site.py").write_text("old tracked implementation")
        self.git(edition, "add", "build_site.py")
        with self.assertRaisesRegex(ValueError, "must not track shared scripts"):
            prepare_edition(self.code, edition, "en")
        self.assertEqual((edition / "build_site.py").read_text(), "old tracked implementation")

    def test_language_mismatch_is_rejected_before_materializing_code(self):
        with self.assertRaisesRegex(ValueError, "Site language does not match"):
            prepare_edition(self.code, self.editions["zh"], "en")
        self.assertFalse((self.editions["zh"] / "build_site.py").exists())

    def test_shared_builder_writes_only_to_its_language_checkout(self):
        source = Path(__file__).resolve().parents[1]
        self.code.joinpath("build_site.py").write_bytes((source / "build_site.py").read_bytes())
        for language, edition in self.editions.items():
            prepare_edition(self.code, edition, language)
            original = (edition / "site/papers/index.json").read_bytes()
            subprocess.run([sys.executable, "build_site.py", "--reshard-only"], cwd=edition,
                           check=True, capture_output=True)
            self.assertEqual((edition / "site/papers/index.json").read_bytes(), original)
        self.assertFalse((self.code / "site").exists())
        self.assertFalse((self.code / "data").exists())


if __name__ == "__main__":
    unittest.main()
