# Paper Comic Daily

Daily arXiv research curation for Agent and RAG topics, with ranked explanations,
paper-figure SVG diagrams, a runners-up shortlist, and weekly Hugging Face checks.

- [English edition](https://licheng5625.github.io/claude-arxiv-agent/en/)
- [Chinese edition](https://licheng5625.github.io/claude-arxiv-agent/zh/)

The site root redirects to the English edition. Each edition retains its paper
history and can select different papers.

## Publication

Generation, scheduled jobs, and publication automation run in the private
[`licheng5625/claude-arxiv-agent-pipeline`](https://github.com/licheng5625/claude-arxiv-agent-pipeline)
repository. This public repository stores the resulting static snapshots and
publishes the assembled site through GitHub Pages from the root of `gh-pages`.

Custom GitHub Actions workflows have been removed from this repository.
GitHub Pages system build and deployment records remain visible publicly.

## Repository branches

| Branch | Contents |
| --- | --- |
| `main` | Shared scripts, tests, documentation, and existing source history |
| `zh` | Chinese content, prompts, data, and generated site snapshots |
| `en` | English content, prompts, data, and generated site snapshots |
| `gh-pages` | Assembled static site deployed by GitHub Pages |

The shared scripts and repository history remain available for reference and
local use. Automation changes and production generation are managed in the
private pipeline repository.
