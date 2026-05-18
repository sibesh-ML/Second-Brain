"""Extract text from a PDF using pypdf. Text-extractable PDFs only (no OCR)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, TypedDict

from pypdf import PdfReader


class ParsedPDF(TypedDict):
    source_type: str
    source_url: Optional[str]
    title: Optional[str]
    body: str


def parse_pdf(path: Path) -> ParsedPDF:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    body = "\n\n".join(p.strip() for p in pages if p.strip())

    if not body:
        raise RuntimeError(
            f"No extractable text in PDF: {path}. "
            "It may be a scanned/image PDF — OCR is out of scope for Phase 1."
        )

    title: Optional[str] = None
    if reader.metadata and reader.metadata.title:
        title = str(reader.metadata.title).strip() or None
    if not title:
        title = path.stem

    return {
        "source_type": "pdf",
        "source_url": None,
        "title": title,
        "body": body,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse a PDF into clean text.")
    parser.add_argument("path", type=Path, help="Path to the PDF file.")
    args = parser.parse_args()
    try:
        result = parse_pdf(args.path)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
