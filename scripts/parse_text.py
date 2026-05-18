"""Read a plain text or .url file.

For .url files: treats the file contents as a single URL (plain text, one URL per file)
and delegates to parse_url. Otherwise returns the file contents verbatim.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, TypedDict


class ParsedText(TypedDict):
    source_type: str
    source_url: Optional[str]
    title: Optional[str]
    body: str


def parse_text(path: Path) -> ParsedText:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    raw = path.read_text(encoding="utf-8", errors="replace").strip()
    if not raw:
        raise RuntimeError(f"File is empty: {path}")

    if path.suffix.lower() == ".url":
        url = raw.splitlines()[0].strip()
        if not (url.startswith("http://") or url.startswith("https://")):
            raise RuntimeError(f".url file must contain a single http(s) URL: {path}")
        from parse_url import parse_url  # local import to keep module independent
        return parse_url(url)

    return {
        "source_type": "text",
        "source_url": None,
        "title": path.stem,
        "body": raw,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse a .txt or .url file.")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        result = parse_text(args.path)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
