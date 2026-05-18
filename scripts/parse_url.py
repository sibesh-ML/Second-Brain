"""Extract clean text + title from a URL using trafilatura."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, TypedDict

import trafilatura


class ParsedURL(TypedDict):
    source_type: str
    source_url: str
    title: Optional[str]
    body: str


def parse_url(url: str) -> ParsedURL:
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        raise RuntimeError(f"Failed to fetch URL: {url}")

    body = trafilatura.extract(
        downloaded,
        include_comments=False,
        include_tables=True,
        favor_recall=True,
    )
    if not body:
        raise RuntimeError(f"Failed to extract content from URL: {url}")

    metadata = trafilatura.extract_metadata(downloaded)
    title = metadata.title if metadata and metadata.title else None

    return {
        "source_type": "url",
        "source_url": url,
        "title": title,
        "body": body.strip(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse a URL into clean text.")
    parser.add_argument("url", help="The URL to fetch and parse.")
    args = parser.parse_args()
    try:
        result = parse_url(args.url)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
