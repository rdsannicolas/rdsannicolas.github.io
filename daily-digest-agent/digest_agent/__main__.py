"""Command line: uv run python -m digest_agent [--stories]"""

import argparse
import logging
import sys
from datetime import date

from botocore.exceptions import BotoCoreError, ClientError

from .agent import run_agent
from .config import PROJECT_DIR, load_config
from .sources import find_stories
from .storage import LocalStorage


def main() -> int:
    parser = argparse.ArgumentParser(prog="digest_agent", description="Write today's digest.")
    parser.add_argument(
        "--stories",
        action="store_true",
        help="only list the stories found; uses no AI and costs nothing",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    config = load_config()

    if args.stories:
        for topic in config.topics:
            stories, _ = find_stories(topic, config.lookback_days, config.skip_sites)
            print(f"\n{topic.name}: {len(stories)} stories")
            for story in stories:
                print(f"  {story.published}  {story.title}  [{story.source}]\n    {story.url}")
        return 0

    try:
        result = run_agent(config, LocalStorage(PROJECT_DIR / "digests"), date.today().isoformat())
    except (BotoCoreError, ClientError) as error:
        print(f"\nAWS error: {error}", file=sys.stderr)
        if "AccessDenied" in str(error):
            print(
                f"Your account or role can't use {config.model_id}. "
                "Try another model_id in config.toml.",
                file=sys.stderr,
            )
        else:
            print("If your session has expired, run `aws login` and try again.", file=sys.stderr)
        return 1

    print(
        f"\n\nStopped: {result.stop_reason} | articles opened: {result.articles_opened} | "
        f"tokens: {result.input_tokens} in, {result.output_tokens} out"
    )
    if result.saved_to is None:
        print("No digest was saved.", file=sys.stderr)
        return 1
    print(f"Digest: {result.saved_to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
