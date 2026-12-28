"""Saves and loads digests. Stage 2 will add an S3 version with the same methods."""

from pathlib import Path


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
