"""Where AWS Lambda starts the agent."""

import os
from dataclasses import asdict
from datetime import UTC, datetime

from .agent import run_agent
from .config import load_config
from .storage import S3Storage


def handler(event, context) -> dict:
    today = datetime.now(UTC).date().isoformat()
    result = run_agent(load_config(), S3Storage(os.environ["DIGEST_BUCKET"]), today)
    print(result)
    if result.saved_to is None:
        raise RuntimeError(f"No digest was saved ({result.stop_reason})")
    return asdict(result)
