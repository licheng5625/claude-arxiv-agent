# Paper Comic Daily

Daily arXiv research curation for Agent and RAG topics, with ranked explanations,
paper-figure SVG diagrams, a runners-up shortlist, and weekly Hugging Face checks.

## Branch ownership

| Branch | Responsibility | Published path |
| --- | --- | --- |
| `main` | Shared Python and shell scripts, workflows, tests, and documentation | Root redirects to English |
| `zh` | Chinese prompts, skill/style instructions, keywords, data, and localized site | `/yrdy/claude-arxiv-agent/zh/` |
| `en` | English prompts, skill/style instructions, keywords, data, and localized site | `/yrdy/claude-arxiv-agent/en/` |

The language branches contain no shared Python or shell implementation. Each owns
its candidate history, explanations, SVGs, shortlist, HF cache, indexes, and dated
shards. The editions can select different papers and use different scope policies.
Repository visibility, Issues, secrets, and permissions apply to all branches.

A worker checks out `main` into `code/` and its language branch into `edition/`.
`prepare_edition.py` validates the edition and copies shared scripts into that
language working directory as Git-ignored runtime files. Existing prompt commands
such as `python3 build_site.py` and imports between scripts continue to work;
script-relative data paths resolve inside the selected edition. Commits explicitly
target `zh` or `en` and include only the allowed content paths. Shared scripts are
never committed to a language branch. A tracked script is rejected before it can
be overwritten. Updating a script on `main` applies to both editions on their next run.

The only language-branch workflow is a small `content.yml` entry point. GitHub
reads push workflows from the pushed branch, so this entry point forwards relevant
human content changes to `deploy-pages.yml` on `main` using `workflow_dispatch`.
It also validates content PRs with `prepare_edition.py` from `main`. Generation,
rebuild, publication, and scheduling logic remain on `main`.

## Automation

All schedules are defined on the default branch, `main`. Set the repository
variable `BILINGUAL_ENABLED=true` after all migration PRs have merged. Until then,
scheduled generation and language-branch forwarding are disabled. Manual previews
remain available without activating production workflows.

| Workflow | Chinese schedule (UTC) | English schedule (UTC) | Manual inputs |
| --- | --- | --- | --- |
| Daily Paper Comic | 06:00 daily | 08:00 daily | `language`: `zh`, `en`, or `all`; optional `date` |
| Weekly HF Sync | Sunday 05:30 | Sunday 06:00 | `language`, optional `week_end`, `upvote_threshold` |
| Rebuild & Deploy Pages | Relevant code/content changes | Same | `language`; read-only `preview` inputs |
| Weekly Paper Digest | Not scheduled | Sunday 09:00 | Manual English digest |

Trigger manual workflows from `main`; `language` selects the content branch.
Daily generation retains search, ranking, comic/SVG generation, shortlist, output
validation, historical date reruns, and the model fallback chain. HF synchronization
retains the default window ending four days ago, its eight-day span, the upvote
threshold of 50, KEEP/DROP triage, optional keyword proposals, additive headline
injection, recent-200 upvote refresh, and promotion of under-ranked papers.

HF changes remain subject to human PR review. Weekly branches use
`weekly-hf-sync/zh/<date>` or `weekly-hf-sync/en/<date>`, with base `zh` or `en` and
labels `hf-sync` and `lang-zh`/`lang-en`. GitHub review and Issue text is English;
site content follows its language. The English weekly digest reads `en`, retains
Top-10 curation and optional collaborator assignment, and creates Issues in this
repository with `digest` and `lang-en` labels.

Generation, HF synchronization, and rebuild jobs share `content-<branch>`
concurrency groups. Editions can run independently while writes to one edition
are serialized by Actions. API commits check the expected remote HEAD; a racing
human commit can reject generation rather than being overwritten. Actions can
replace a pending job when another run joins the same group; this is not a durable
queue. Model steps restore tracked Claude/Codex instruction slots after a reported
model failure; abrupt process termination remains outside that restoration path.

## Pages publication

Configure GHES Pages to build from the root of `gh-pages` (`legacy` build type).
The shared publish job runs on `main`, using one `github-pages` environment and
one `pages` concurrency group. The environment must permit `main` and `gh-pages`.
Language push forwarding runs the publishing workflow on `main`, so deployments
do not depend on allowing the language branch as an environment deployment ref.

After acquiring the Pages lock, `publish_pages.sh` fetches the latest committed
`zh` and `en` branches and extracts immutable site snapshots. `assemble_site.py`
checks required files and dated shards, writes the snapshots under `zh/` and `en/`,
and adds the root English redirect and `sources.json` with both source commit IDs.
The publisher creates one GitHub-signed `gh-pages` commit, then explicitly requests
and verifies its Pages build. A missing branch or incomplete edition stops before
changing `gh-pages`. A failed generation leaves its last committed site available.

`GITHUB_TOKEN` commits do not trigger another push workflow. Daily workers invoke
the shared publisher explicitly; human changes and merged HF PRs use the thin
language entry point. Main code changes rebuild both editions after activation.

The root redirects to `/en/`, preserving query parameters and paper anchors.
Neither edition displays language-switch links. Chinese remains available directly
at `/zh/`. A root paper anchor absent from English falls back to its latest day.

For a local preview:

```bash
python3 assemble_site.py /path/to/zh/site /path/to/en/site /tmp/paper-comic-preview
python3 -m http.server --directory /tmp/paper-comic-preview 8765
```

For a read-only Actions preview before merging the migration PRs:

```bash
gh workflow run deploy-pages.yml --repo github.tools.sap/yrdy/claude-arxiv-agent \
  --ref feat/bilingual-branches \
  -f preview=true \
  -f preview_zh_branch=feat/chinese-language-content \
  -f preview_en_branch=feat/import-english-edition
```

The preview runs behavior/syntax checks, materializes the same scripts into both
content checkouts, exercises isolated rebuilds, and assembles the committed remote
snapshots. Its token is read-only; it skips rebuild commits and production Pages.
`publish_pages.sh` also supports `PAGES_PREVIEW_DIR`, `PAGES_ZH_BRANCH`, and
`PAGES_EN_BRANCH` for committed-snapshot previews with the usual repository/API
environment and `GH_TOKEN`.

## Migration order

1. Merge the Chinese content PR into `zh` and the English import PR into `en`.
   Both destination branches start from an existing signed `main` commit to keep
   the PRs reviewable. Their forwarding entry points stay disabled until activation.
2. Merge the shared implementation PR into `main`. This removes Chinese content
   from `main` only after it has been preserved on `zh`.
3. Confirm Pages publishes `gh-pages` and the environment permits `main` and
   `gh-pages`. Set `BILINGUAL_ENABLED=true`, then run `Rebuild & Deploy Pages` from
   `main` with `language=all`. Verify both paths, history, anchors, and model/upvote fields.
4. After successful live validation, disable the old vTen daily/HF/digest schedules.
   An old English Pages URL redirect and old-repository schedule cutover are separate
   changes. The migration PRs do not publish production Pages or disable those tasks.

English Git history remains in the original repository; its complete content
snapshot is imported from the recorded source revision. Do not merge `main`
wholesale into a language branch or merge language branches into each other.
Code fixes belong on `main`; prompts and content fixes belong on the edition branch.

## Local development

Keep separate checkouts for `main`, `zh`, and `en`. Configure `ANTHROPIC_API_KEY`
and `ANTHROPIC_BASE_URL` as repository Actions secrets or local environment values.
The existing fallback models and timeout settings remain available.

```bash
# Run from the main code checkout.
python3 -m unittest discover -s tests -v
python3 prepare_edition.py /path/to/zh --language zh
python3 prepare_edition.py /path/to/en --language en
bash local.sh /path/to/zh
bash local.sh /path/to/en

# Use individual shared tools after preparation.
cd /path/to/en
python3 search.py
python3 build_site.py
cd site && python3 -m http.server 8765
```

`activate_prompt.py` fills Claude and Codex instruction slots from the selected
edition, maps weekly paths into the run's isolated temporary directory, and requires
English review fields without changing the comic language or edition scope policy.
The local launcher restores instruction slots and does not push to GitHub.
