"""Saves and loads digests, in a local folder or in S3. Both have the same methods."""

from pathlib import Path

import boto3


class LocalStorage:
    def __init__(self, folder: Path):
        self.folder = folder

    def save(self, day: str, markdown: str) -> str:
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / f"{day}.md"
        path.write_text(markdown, encoding="utf-8")
        return str(path)

    def recent(self, before: str, count: int = 3) -> dict[str, str]:
        """The latest digests from before the given day, newest first."""
        paths = sorted(self.folder.glob("????-??-??.md"), reverse=True)
        earlier = [path for path in paths if path.stem < before][:count]
        return {path.stem: path.read_text(encoding="utf-8") for path in earlier}


class S3Storage:
    PREFIX = "digests/"

    def __init__(self, bucket: str, client=None):
        self.bucket = bucket
        self.client = client or boto3.client("s3")

    def save(self, day: str, markdown: str) -> str:
        key = f"{self.PREFIX}{day}.md"
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=markdown.encode("utf-8"),
            ContentType="text/markdown; charset=utf-8",
        )
        return f"s3://{self.bucket}/{key}"

    def recent(self, before: str, count: int = 3) -> dict[str, str]:
        """The latest digests from before the given day, newest first."""
        pages = self.client.get_paginator("list_objects_v2").paginate(
            Bucket=self.bucket, Prefix=self.PREFIX
        )
        days = [
            item["Key"].removeprefix(self.PREFIX).removesuffix(".md")
            for page in pages
            for item in page.get("Contents", [])
        ]
        earlier = sorted((day for day in days if day < before), reverse=True)[:count]
        return {day: self._read(day) for day in earlier}

    def _read(self, day: str) -> str:
        reply = self.client.get_object(Bucket=self.bucket, Key=f"{self.PREFIX}{day}.md")
        return reply["Body"].read().decode("utf-8")
