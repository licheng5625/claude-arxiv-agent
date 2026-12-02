# Paper Comic Daily

Daily arXiv research curation for Agent and RAG topics, with ranked explanations,
paper-figure SVG diagrams, a runners-up shortlist, and weekly Hugging Face checks.

## Branch ownership

| Branch | Responsibility | Published path |
| --- | --- | --- |
| `main` | Shared Python and shell scripts, workflows, tests, and documentation | Root redirects to English |
| `zh` | Chinese prompts, skill/style instructions, keywords, data, and localized site | `/claude-arxiv-agent/zh/` |
| `en` | English prompts, skill/style instructions, keywords, data, and localized site | `/claude-arxiv-agent/en/` |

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

All schedules are defined on the default branch, `main`. Workflows run on GitHub-hosted `ubuntu-latest` runners. Set the repository
variable `BILINGUAL_ENABLED=true` after configuring and validating the model
secrets described below. Until then, scheduled generation and language-branch
forwarding are disabled. Manual previews and Pages rebuilds remain available.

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

Configure GitHub Pages to build from the root of `gh-pages` (`legacy` build type).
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

For a read-only Actions preview:

```bash
gh workflow run deploy-pages.yml --repo licheng5625/claude-arxiv-agent \
  --ref main -f preview=true
```

The preview runs behavior/syntax checks, materializes the same scripts into both
content checkouts, exercises isolated rebuilds, and assembles the committed remote
snapshots. Its token is read-only; it skips rebuild commits and production Pages.
`publish_pages.sh` also supports `PAGES_PREVIEW_DIR`, `PAGES_ZH_BRANCH`, and
`PAGES_EN_BRANCH` for committed-snapshot previews with the usual repository/API
environment and `GH_TOKEN`.

## Public GitHub setup

The public repository is [licheng5625/claude-arxiv-agent](https://github.com/licheng5625/claude-arxiv-agent).
The published site is [Paper Comic Daily](https://licheng5625.github.io/claude-arxiv-agent/).
The `main`, `zh`, `en`, and `gh-pages` branches retain the existing repository history.

1. Configure Actions secrets `ANTHROPIC_API_KEY` and `ANTHROPIC_BASE_URL`.
   The base URL must be reachable from a GitHub-hosted runner and provide both
   Anthropic Messages and OpenAI Responses endpoints for the configured models.
   A local `localhost` proxy cannot be used by hosted runners. GitHub does not
   export secret values from another repository; configure them separately.
2. Allow GitHub Actions to create pull requests. Weekly HF synchronization
   requests review from `licheng5625`.
3. Configure Pages to publish the root of `gh-pages` with the `legacy` build type.
   If the `github-pages` environment restricts deployment branches, permit
   `main` and `gh-pages`.
4. Run a read-only preview, then run `Rebuild & Deploy Pages` from `main` with
   `language=all`. These workflows do not require model secrets.
5. Validate model generation, then set `BILINGUAL_ENABLED=true` to activate
   the daily and weekly schedules and language-branch publication forwarding.

The source repository and its schedules are managed separately. Shared code fixes
belong on `main`; prompts and content fixes belong on the corresponding edition
branch. Do not merge `main` wholesale into a language branch or merge the language
branches into each other.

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
