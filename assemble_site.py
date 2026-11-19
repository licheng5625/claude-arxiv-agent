#!/usr/bin/env python3
"""Validate and assemble two committed language sites into one Pages tree."""

import argparse
import json
from pathlib import Path
import re
import shutil


LANDING_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Paper Comic Daily</title>
  <style>
    body { font: 18px system-ui, sans-serif; margin: 0; background: #f8fafc;
           color: #172033; display: grid; min-height: 100vh; place-items: center; }
    main { padding: 2rem; text-align: center; }
    nav { display: flex; justify-content: center; gap: 1rem; margin-top: 2rem; }
    a { color: #1557b0; background: white; padding: 1rem 2rem; border-radius: 12px;
        border: 1px solid #dbe3ef; text-decoration: none; }
    a:hover, a:focus { border-color: #1557b0; }
  </style>
</head>
<body>
  <main>
    <h1>Paper Comic Daily</h1>
    <p>Agent &amp; RAG research, explained visually.</p>
    <nav aria-label="Language">
      <a href="zh/" lang="zh-CN">中文</a>
      <a href="en/" lang="en">English</a>
    </nav>
  </main>
  <script>
    // Preserve previously shared Chinese paper links from the site root.
    if (location.hash.startsWith('#paper-')) {
      location.replace('zh/' + location.search + location.hash);
    }
  </script>
</body>
</html>
"""


def validate_site(site: Path) -> None:
    for relative in ("index.html", "assets/app.js", "assets/style.css", "papers/index.json",
                     "papers/shortlist.json", "papers/manifest.json"):
        if not (site / relative).is_file():
            raise ValueError(f"Missing site file: {site / relative}")
    manifest = json.loads((site / "papers/manifest.json").read_text(encoding="utf-8"))
    dates = manifest.get("dates")
    if not isinstance(dates, list) or not isinstance(manifest.get("locate"), dict):
        raise ValueError(f"Invalid manifest: {site}")
    for date in dates:
        if not isinstance(date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            raise ValueError(f"Invalid shard date: {date!r}")
        shard_path = site / "papers/day" / f"{date}.json"
        shard = json.loads(shard_path.read_text(encoding="utf-8"))
        if shard.get("date") != date or not isinstance(shard.get("papers"), list):
            raise ValueError(f"Invalid day shard: {shard_path}")
        if not isinstance(shard.get("shortlist"), list):
            raise ValueError(f"Invalid shortlist shard: {shard_path}")


def assemble_site(zh: Path, en: Path, output: Path, sources: dict | None = None) -> None:
    # Validate both snapshots before writing output; a missing language is fatal.
    validate_site(zh)
    validate_site(en)
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError(f"Output must be an empty directory: {output}")
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(zh, output / "zh")
    shutil.copytree(en, output / "en")
    (output / "index.html").write_text(LANDING_PAGE, encoding="utf-8")
    (output / ".nojekyll").touch()
    if sources is not None:
        (output / "sources.json").write_text(
            json.dumps(sources, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zh", type=Path)
    parser.add_argument("en", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--zh-oid")
    parser.add_argument("--en-oid")
    args = parser.parse_args()
    sources = {"zh": args.zh_oid, "en": args.en_oid} if args.zh_oid and args.en_oid else None
    assemble_site(args.zh, args.en, args.output, sources)
    print(f"Bilingual site assembled: {args.output}")


if __name__ == "__main__":
    main()
