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

## Deploy to AWS

`template.yaml` creates a Lambda function that runs every day at 7:00 AM Pacific, a private S3 bucket
for digests, permission to email them to you, read-only access for GitHub to publish them, a log group,
and a monthly budget alert.

The package is large, so the easiest place to deploy from is
[AWS CloudShell](https://console.aws.amazon.com/cloudshell/), in the US West (Oregon) region:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH" UV_CACHE_DIR=/tmp/uv-cache
rm -rf /tmp/digest && git clone https://github.com/rdsannicolas/rdsannicolas.github.io.git /tmp/digest
cd /tmp/digest/daily-digest-agent
./build.sh
sam deploy --stack-name daily-digest-agent --region us-west-2 \
  --resolve-s3 --capabilities CAPABILITY_IAM --confirm-changeset \
  --parameter-overrides AlertEmail=YOUR_EMAIL
```

AWS then emails you a link to confirm the address. Digests can't be sent until you click it.

To run it now, use the names printed at the end of the deployment:

```bash
aws lambda invoke --function-name FUNCTION_NAME --invocation-type Event /dev/null
aws logs tail LOG_GROUP_NAME --follow
aws s3 cp s3://BUCKET_NAME/digests/ digests/ --recursive
```

- **Pause it:** deploy again with `Schedule=DISABLED` added after your email address.
- **Change the time:** add `"DigestTime='cron(30 6 * * ? *)'"` for 6:30 AM, for example.
- **Remove it:** run `sam delete --stack-name daily-digest-agent --region us-west-2`. The bucket is
  kept so you don't lose your digests.

To change the model:

1. Change `model_id` in `config.toml` and `ModelId` in `template.yaml`, then push.
2. In CloudShell, use the new model once. The first use turns it on for your AWS account, which the
   Lambda function isn't allowed to do:

   ```bash
   aws bedrock-runtime converse --region us-west-2 --model-id us.anthropic.claude-haiku-4-5-20251001-v1:0 \
     --messages '[{"role":"user","content":[{"text":"Say hello"}]}]'
   ```

   If AWS says the model "is not available for this account", choose another one. AWS limits some
   newer models to certain accounts.
3. Deploy again with `ModelId=anthropic.claude-haiku-4-5-20251001-v1:0` added after your email address.
   Without it, AWS keeps the old model's permission and the agent fails.

## Publish to the website

Each morning a GitHub Action reads the digests from S3, turns them into pages and publishes the whole
site. It runs at 7:23 AM Pacific, with backups at 8:23 and 10:23 in case GitHub skips a run, and on
every push to `main`. **Digests go public without anyone checking them**, and
each page says so.

One-time setup, after deploying to AWS:

1. In the repository on GitHub, open **Settings > Secrets and variables > Actions > Variables**. Add
   `DIGEST_BUCKET` and `PUBLISHER_ROLE_ARN`, pasting the values shown for `BucketName` and
   `PublisherRoleArn` at the end of the deployment, with no extra spaces.
2. Open **Settings > Pages** and set **Source** to **GitHub Actions**.
3. Open **Actions > Publish site** and choose **Run workflow**.

- **Remove a digest:** delete its file from the bucket's `digests/` folder, then run the workflow again.
- **Stop publishing:** disable the workflow on the Actions page. Pages already published stay up.
- GitHub turns off scheduled workflows after 60 days without activity in the repository. If that
  happens, turn it back on from the Actions page.

To preview the pages from your local digests: `uv run python -m digest_agent.site digests digests/site`

## Where things are

- `config.toml`: topics, news sources, sites to skip, model and limits
- `digest_agent/agent.py`: the agent's instructions and setup
- `digest_agent/tools.py`: the four tools and their safety rules
- `digest_agent/sources.py`: finding stories and reading articles
- `digest_agent/storage.py`: saving digests, locally or in S3
- `digest_agent/mailer.py`: emailing digests
- `digest_agent/site.py`: turning digests into web pages
- `digest_agent/lambda_handler.py`: where Lambda starts the agent
- `template.yaml`, `build.sh`: the AWS setup and the Lambda package
- `../.github/workflows/publish-site.yml`: publishing the site

## Roadmap

- [x] Stage 1: run locally
- [x] Stage 2: AWS Lambda and S3
- [x] Stage 3: daily schedule and email
- [x] Stage 4: publish digests on this site
