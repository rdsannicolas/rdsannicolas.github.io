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

The code, not the AI, enforces the limits. The agent can only open links its search found. A digest is
saved only if every link is a story the agent opened, under its original headline. A run stops when it
reaches the limits in `config.toml`.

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

## Deploy to AWS (stage 2, draft)

`template.yaml` creates a Lambda function, a private S3 bucket for digests, a log group, and a
monthly budget alert. Nothing runs until you invoke it.

```bash
./build.sh
uvx --from aws-sam-cli sam deploy --guided --stack-name daily-digest-agent \
  --region us-west-2 --capabilities CAPABILITY_IAM
```

It asks for an email address for budget alerts and shows the changes before making them. Your answers
are saved in `samconfig.toml`, which Git ignores.

To run it, use the names printed at the end of the deployment:

```bash
aws lambda invoke --function-name FUNCTION_NAME --invocation-type Event /dev/null
aws logs tail LOG_GROUP_NAME --follow
aws s3 cp s3://BUCKET_NAME/digests/ digests/ --recursive
```

To remove it, run `uvx --from aws-sam-cli sam delete --stack-name daily-digest-agent`. The bucket is
kept so you don't lose your digests.

If you change the model in `config.toml`, change `ModelId` in `template.yaml` too.

## Where things are

- `config.toml`: topics, news sources, model and limits
- `digest_agent/agent.py`: the agent's instructions and setup
- `digest_agent/tools.py`: the four tools and their safety rules
- `digest_agent/sources.py`: finding stories and reading articles
- `digest_agent/storage.py`: saving digests, locally or in S3
- `digest_agent/lambda_handler.py`: where Lambda starts the agent
- `template.yaml`, `build.sh`: the AWS setup and the Lambda package

## Roadmap

- [x] Stage 1: run locally
- [ ] Stage 2: AWS Lambda and S3 (drafted, not deployed)
- [ ] Stage 3: daily schedule and email
- [ ] Stage 4: publish digests on this site
