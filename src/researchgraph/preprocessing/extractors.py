from pathlib import Path

import pdfplumber
import pymupdf


def extract_pymupdf_plain(pdf_path: Path) -> list[str]:
    with pymupdf.open(pdf_path) as document:
        return [page.get_text("text") for page in document]


def extract_pymupdf_sorted(pdf_path: Path) -> list[str]:
    with pymupdf.open(pdf_path) as document:
        return [page.get_text("text", sort=True) for page in document]


def extract_pymupdf_blocks(pdf_path: Path) -> list[str]:
    pages = []

    with pymupdf.open(pdf_path) as document:
        for page in document:
            blocks = page.get_text("blocks", sort=True)

            text_blocks = [
                block[4].strip() for block in blocks if block[6] == 0 and block[4].strip()
            ]

            pages.append("\n\n".join(text_blocks))
    return pages


def extract_pdfplumber(pdf_path: Path) -> list[str]:
    with pdfplumber.open(pdf_path) as document:
        return [page.extract_text() or "" for page in document.pages]
