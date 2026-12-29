"""Emails a digest with Amazon SES."""

import boto3
from markdown_it import MarkdownIt

# Raw HTML and images are off, so nothing from a web page can be slipped into
# the email or the website.
_markdown = MarkdownIt("commonmark", {"html": False}).disable("image")

_PAGE = """\
<!DOCTYPE html>
<html><body style="margin:0 auto;max-width:640px;padding:16px;\
font-family:Arial,sans-serif;font-size:16px;line-height:1.5;color:#1c2430">
{body}
</body></html>"""


def render(markdown: str) -> str:
    return _markdown.render(markdown)


def to_html(markdown: str) -> str:
    return _PAGE.format(body=render(markdown))


def send_digest(address: str, day: str, markdown: str, client=None) -> None:
    """Send the digest from an address to itself. SES must have verified it."""
    client = client or boto3.client("sesv2")
    client.send_email(
        FromEmailAddress=f"Daily Digest <{address}>",
        Destination={"ToAddresses": [address]},
        Content={
            "Simple": {
                "Subject": {"Data": f"Your AI digest for {day}", "Charset": "UTF-8"},
                "Body": {
                    "Text": {"Data": markdown, "Charset": "UTF-8"},
                    "Html": {"Data": to_html(markdown), "Charset": "UTF-8"},
                },
            }
        },
    )
