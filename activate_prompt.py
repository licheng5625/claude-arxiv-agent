#!/usr/bin/env python3
"""Activate a branch-specific prompt in the Claude and Codex instruction slots."""

import argparse
import os
from pathlib import Path


REVIEW_INSTRUCTIONS = """

## GitHub review language

Write scope decision reasons, keyword rationale, noise risk, and reasons for
kept papers without new keywords in formal English. These fields are used in a
GitHub pull request. Preserve every scope rule and KEEP/DROP decision requirement
above. This review-language requirement overrides language choices for these
review fields only; it does not change the language of generated paper comics.
"""


def prepare_prompt(text: str, output_dir: str | None = None, review: bool = False) -> str:
    if output_dir:
        text = text.replace("/tmp/", output_dir.rstrip("/") + "/")
    if review:
        text += REVIEW_INSTRUCTIONS
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", type=Path)
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args()
    text = prepare_prompt(args.prompt.read_text(encoding="utf-8"),
                          os.environ.get("WEEKLY_OUT_DIR"), args.review)
    for slot in ("CLAUDE.md", "AGENTS.md"):
        Path(slot).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
