#!/usr/bin/env python3
"""Materialize ignored shared scripts in a content-only language checkout."""

import argparse
from pathlib import Path
import shutil
import subprocess

from assemble_site import validate_site


def validate_edition(edition: Path, language: str) -> None:
    if language not in ("zh", "en"):
        raise ValueError(f"Unsupported language: {language}")
    for relative in ("search_keywords.txt", "CLAUDE.md", "data/papers_history.json",
                     "prompts/rank.md", "prompts/comic.md", "prompts/shortlist.md",
                     "prompts/scope_triage.md", "prompts/hf_headline_comic.md",
                     "skills/paper-comic/SKILL.md"):
        if not (edition / relative).is_file():
            raise ValueError(f"Missing edition file: {edition / relative}")
    validate_site(edition / "site")
    expected = 'lang="zh-CN"' if language == "zh" else 'lang="en"'
    if expected not in (edition / "site/index.html").read_text(encoding="utf-8"):
        raise ValueError(f"Site language does not match {language}: {edition}")
    if language == "en" and not (edition / "prompts/digest.md").is_file():
        raise ValueError(f"Missing English digest prompt: {edition}")


def prepare_edition(code: Path, edition: Path, language: str) -> list[str]:
    code, edition = code.resolve(), edition.resolve()
    if code == edition:
        raise ValueError("Code and edition checkouts must be separate")
    validate_edition(edition, language)
    scripts = sorted([*code.glob("*.py"), *code.glob("*.sh")])
    names = [script.name for script in scripts]
    tracked = subprocess.run(
        ["git", "ls-files", "-z", "--", *names], cwd=edition,
        check=True, capture_output=True, text=True,
    ).stdout
    if tracked:
        raise ValueError("Language branches must not track shared scripts: " +
                         ", ".join(tracked.strip("\0").split("\0")))
    for name in names:
        if (edition / name).is_symlink():
            raise ValueError(f"Runtime script target must not be a symlink: {name}")
    exclude = Path(subprocess.run(
        ["git", "rev-parse", "--git-path", "info/exclude"], cwd=edition,
        check=True, capture_output=True, text=True,
    ).stdout.strip())
    if not exclude.is_absolute():
        exclude = edition / exclude
    exclude.parent.mkdir(parents=True, exist_ok=True)
    existing = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
    ignored = subprocess.run(
        ["git", "check-ignore", "--stdin"], input="\n".join(names) + "\n", cwd=edition,
        capture_output=True, text=True,
    )
    if ignored.returncode not in (0, 1):
        raise RuntimeError(ignored.stderr)
    ignored_names = set(ignored.stdout.splitlines())
    patterns = ["/" + name for name in names if name not in ignored_names]
    missing = [pattern for pattern in patterns if pattern not in existing.splitlines()]
    if missing:
        with exclude.open("a", encoding="utf-8") as output:
            output.write("\n# Runtime scripts from the shared code checkout.\n")
            output.write("\n".join(missing) + "\n")
    for script in scripts:
        shutil.copy2(script, edition / script.name)
    return names


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", type=Path)
    parser.add_argument("--language", choices=("zh", "en"), required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    if args.validate_only:
        validate_edition(args.edition, args.language)
        print(f"Validated {args.language} content: {args.edition}")
    else:
        scripts = prepare_edition(Path(__file__).resolve().parent, args.edition, args.language)
        print(f"Prepared {args.language} content with {len(scripts)} ignored shared scripts")


if __name__ == "__main__":
    main()
