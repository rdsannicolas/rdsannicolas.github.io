"""Turns saved digests into web pages: python -m digest_agent.site DIGESTS_FOLDER OUTPUT_FOLDER"""

import sys
from datetime import date
from pathlib import Path

from .mailer import render

_PAGE = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{description}">
  <title>{title} | Roland D. San Nicolas</title>
  <style>
    :root {{ --accent: #4da3ff; --text: #f2f4f8; --muted: #9aa5b1; --bg: #000; }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      line-height: 1.6;
      color: var(--text);
      background: var(--bg);
      padding: 2rem 1.25rem 4rem;
    }}
    main {{ max-width: 720px; margin: 0 auto; overflow-wrap: break-word; }}
    a {{ color: var(--accent); }}
    h1 {{ margin: 2rem 0 1rem; font-size: clamp(1.75rem, 5vw, 2.5rem); line-height: 1.2; }}
    h2 {{ margin: 2.5rem 0 .75rem; font-size: 1.4rem; }}
    h3 {{ margin: 2rem 0 .5rem; font-size: 1.1rem; line-height: 1.4; }}
    hr {{ margin: 2rem 0; border: 0; border-top: 1px solid #333; }}
    li {{ margin-bottom: .5rem; }}
    .note {{ padding: .75rem 1rem; color: var(--muted); border: 1px solid #333; border-radius: 10px; }}
  </style>
</head>
<body>
  <main>
{body}
  </main>
</body>
</html>
"""

_NOTE = (
    '<p class="note">Written by an AI agent and published automatically. Nobody has checked it, '
    "so it may contain mistakes. Follow the links to read the original stories.</p>"
)


def build_site(source: Path, output: Path) -> int:
    """Write one page per digest, plus a list of them all. Returns the number of digests."""
    days = sorted((path.stem for path in source.glob("????-??-??.md")), reverse=True)
    if not days:
        raise RuntimeError(f"No digests found in {source}")
    output.mkdir(parents=True, exist_ok=True)

    items = []
    for day in days:
        when = date.fromisoformat(day)
        name = f"{when:%B} {when.day}, {when.year}"
        digest = render((source / f"{day}.md").read_text(encoding="utf-8"))
        page = _PAGE.format(
            title=f"AI digest for {name}",
            description=f"AI costs and AI security news for {name}, written by an AI agent.",
            body=f'<a href="./">All digests</a>\n{_NOTE}\n{digest}',
        )
        (output / f"{day}.html").write_text(page, encoding="utf-8")
        items.append(f'<li><a href="{day}.html">{name}</a></li>')

    index = _PAGE.format(
        title="Daily digests",
        description="Daily AI costs and AI security news, written by an AI agent.",
        body='<a href="../">Daily Digest Agent</a>\n<h1>Daily digests</h1>\n'
        + f"{_NOTE}\n<ul>\n" + "\n".join(items) + "\n</ul>",
    )
    (output / "index.html").write_text(index, encoding="utf-8")
    return len(days)


if __name__ == "__main__":
    print(f"Built {build_site(Path(sys.argv[1]), Path(sys.argv[2]))} digests")
