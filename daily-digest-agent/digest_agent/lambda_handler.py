"""Where AWS Lambda starts the agent."""

import os
from dataclasses import asdict
from datetime import datetime
from zoneinfo import ZoneInfo

from .agent import run_agent
from .config import load_config
from .mailer import send_digest
from .storage import S3Storage


def handler(event, context) -> dict:
    today = datetime.now(ZoneInfo(os.environ["DIGEST_TIMEZONE"])).date().isoformat()
    storage = S3Storage(os.environ["DIGEST_BUCKET"])
    result = run_agent(load_config(), storage, today)
    print(result)
    if result.saved_to is None:
        raise RuntimeError(f"No digest was saved ({result.stop_reason})")
    # Saved first, so the digest is safe in S3 even if the email fails.
    send_digest(os.environ["DIGEST_EMAIL"], today, storage.read(today))
    print("Email sent")
    return asdict(result)
