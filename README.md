# English Paper Comic Edition

This `en` branch owns its language-specific prompts, paper-comic skill,
keywords, candidate history, Hugging Face cache, and localized site with full
historical data. It is published at
[https://licheng5625.github.io/claude-arxiv-agent/en/](https://licheng5625.github.io/claude-arxiv-agent/en/).

Shared Python and shell scripts, generation workflows, tests, and publication
logic are maintained only on `main`. Run manual workflows from `main` with
`language=en`. The branch workflow forwards human content changes to the
shared rebuild workflow; it contains no generation or publication implementation.

For local development, check out `main` separately and run:

```bash
bash /path/to/main/local.sh /path/to/en
```

The launcher materializes ignored runtime scripts from `main` into this checkout
so existing prompt commands such as `python3 build_site.py` remain usable. Do not
commit runtime scripts here or merge `main` wholesale into a language branch.
See the [main documentation](https://github.com/licheng5625/claude-arxiv-agent/blob/main/README.md)
for schedules, setup, previews, and publication instructions.
