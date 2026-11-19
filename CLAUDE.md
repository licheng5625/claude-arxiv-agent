# Claude Code Instructions — Paper Comic Agent

> ⚠️ **This file is a runtime slot, not the source of truth.**
>
> Claude Code auto-loads `CLAUDE.md` on every invocation. To keep each CI step's
> instructions isolated (the comic step must not see the shortlist task and vice
> versa), each step **overwrites this file** with its own task prompt right before
> running Claude:
>
> - Rank step:      `cp prompts/rank.md CLAUDE.md`
> - Comic step:     `cp prompts/comic.md CLAUDE.md`
> - Shortlist step: `cp prompts/shortlist.md CLAUDE.md`
>
> Edit the real instructions in [`prompts/rank.md`](prompts/rank.md),
> [`prompts/comic.md`](prompts/comic.md) and
> [`prompts/shortlist.md`](prompts/shortlist.md) — **not here**. Whatever is committed
> here is just a placeholder; CI replaces it per step and restores it afterward via
> `git checkout -- CLAUDE.md`.

## Pipeline overview

1. `search.py` → `data/papers_raw.json` (keyword-matched candidates)
2. **Rank step** — curate + rank 3-8 papers → `data/papers_ranked.json` (metadata + rank + reason, no comic/SVG)
3. **Comic step** — generate comics for the ranked papers → `data/papers_comic.json`
4. **Shortlist step** — pick ~10 runners-up → `data/papers_shortlist.json`
5. `build_site.py` → `site/papers/index.json` + `site/papers/shortlist.json`
