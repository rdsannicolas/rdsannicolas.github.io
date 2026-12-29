"""Loads config.toml."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Topic:
    name: str
    searches: list[str]
    feeds: list[str]
    match: list[list[str]]


@dataclass(frozen=True)
class Config:
    model_id: str
    region: str
    lookback_days: int
    skip_sites: list[str]
    max_turns: int
    max_total_tokens: int
    max_articles: int
    topics: list[Topic]


def load_config(path: Path = PROJECT_DIR / "config.toml") -> Config:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return Config(
        model_id=data["agent"]["model_id"],
        region=data["agent"]["region"],
        lookback_days=data["agent"]["lookback_days"],
        skip_sites=data["agent"]["skip_sites"],
        max_turns=data["limits"]["turns"],
        max_total_tokens=data["limits"]["total_tokens"],
        max_articles=data["limits"]["articles"],
        topics=[Topic(**topic) for topic in data["topics"]],
    )
