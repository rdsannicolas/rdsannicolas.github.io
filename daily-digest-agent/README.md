# Daily Digest Agent

An AI agent that researches **AI Costs** and **AI Security** and writes a short daily digest.
A beginner project for learning agentic AI, Claude Code and AWS.

## How it works

Claude gets a goal and four tools, and decides for itself which to use and when:

| Tool | What it does |
|---|---|
| `search_stories` | Finds recent stories from Hacker News and RSS feeds |
| `read_article` | Opens a story that looks important |
| `get_past_digests` | Checks earlier digests to avoid repeats |
| `save_digest` | Saves the finished digest |

The code, not the AI, enforces the limits: the agent can only open links its search found, can't save
a digest containing any other link, and stops when it reaches the limits in `config.toml`.

## Run it

You need [uv](https://docs.astral.sh/uv/), and an AWS account with access to Claude on Amazon Bedrock.

```bash
uv sync
uv run python -m digest_agent --stories   # list stories only: no AI, no cost
aws login
uv run python -m digest_agent             # run the agent: Bedrock charges apply
uv run pytest                             # tests: offline, no cost
```

Digests are saved in `digests/`, which Git ignores.

## Where things are

- `config.toml`: topics, news sources, model and limits
- `digest_agent/agent.py`: the agent's instructions and setup
- `digest_agent/tools.py`: the four tools and their safety rules
- `digest_agent/sources.py`: finding stories and reading articles
- `digest_agent/storage.py`: saving digests

## Roadmap

- [x] Stage 1: run locally
- [ ] Stage 2: AWS Lambda and S3
- [ ] Stage 3: daily schedule and email
- [ ] Stage 4: publish digests on this site
