import csv
import re
from pathlib import Path
from time import perf_counter

from loguru import logger

from researchgraph.core.logger import setup_logger
from researchgraph.ingestion.collector import load_metadata
from researchgraph.preprocessing.extractors import (
    extract_pdfplumber,
    extract_pymupdf_blocks,
    extract_pymupdf_plain,
    extract_pymupdf_sorted,
)

PAPER_IDS = {
    "1706.03762": "transformer",
    "2106.09685": "lora",
    "2305.14314": "qlora",
    "2005.11401": "rag",
    "2404.16130": "graphrag",
}

EXTRACTORS = {
    "pymupdf_plain": extract_pymupdf_plain,
    "pymupdf_sorted": extract_pymupdf_sorted,
    "pymupdf_blocks": extract_pymupdf_blocks,
    "pdfplumber": extract_pdfplumber,
}

OUTPUT_DIR = Path("experiments/results/extraction")


def calculate_metrics(pages: list[str]) -> dict:
    text = "\n".join(pages)

    return {
        "page_count": len(pages),
        "character_count": len(text),
        "word_count": len(text.split()),
        "empty_pages": sum(not page.strip() for page in pages),
        "replacement_characters": text.count("\ufffd"),
        "unresolved_cid": len(re.findall(r"\(cid:\d+\)", text)),
        "long_words": len(re.findall(r"\b[a-zA-Z]{30,}\b", text)),
        "excessive_spaces": len(re.findall(r" {5,}", text)),
        "ligatures": len(re.findall(r"[ﬀﬁﬂﬃﬄﬅﬆ]", text)),
        "line_break_hyphens": len(re.findall(r"\w-\n\w", text)),
    }


def save_extracted_text(
    pages: list[str],
    paper_name: str,
    method: str,
) -> None:
    paper_dir = OUTPUT_DIR / paper_name

    paper_dir.mkdir(parents=True, exist_ok=True)

    output_path = paper_dir / f"{method}.txt"

    with output_path.open("w", encoding="utf-8") as file:
        for page_number, text in enumerate(pages, start=1):
            file.write(f"\n===== PAGE {page_number} =====\n")
            file.write(text)
            file.write("\n")


def main() -> None:
    setup_logger()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    papers = load_metadata(Path("data/raw/curated_metadata.jsonl"))

    selected = {paper.paper_id: paper for paper in papers if paper.paper_id in PAPER_IDS}

    missing = set(PAPER_IDS) - set(selected)

    if missing:
        raise ValueError(f"Missing papers: {missing}")

    results = []

    for paper_id, paper in selected.items():
        paper_name = PAPER_IDS[paper_id]

        if not paper.local_pdf_path:
            raise ValueError(f"Missing PDF path: {paper_id}")

        pdf_path = Path(paper.local_pdf_path)

        if not pdf_path.is_file():
            raise FileNotFoundError(pdf_path)

        logger.info("Processing: {}", paper_name)

        for method, extractor in EXTRACTORS.items():
            logger.info("Extraction method: {}", method)

            start = perf_counter()

            pages = extractor(pdf_path)

            elapsed = perf_counter() - start

            metrics = calculate_metrics(pages)

            save_extracted_text(
                pages,
                paper_name,
                method,
            )

            results.append(
                {
                    "paper": paper_name,
                    "versioned_id": paper.versioned_id,
                    "method": method,
                    "time_seconds": round(elapsed, 4),
                    **metrics,
                }
            )

            logger.success(
                "{} | {:.3f}s | {} words",
                method,
                elapsed,
                metrics["word_count"],
            )

    output_path = OUTPUT_DIR / "benchmark_results.csv"

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys(),
        )

        writer.writeheader()
        writer.writerows(results)

    logger.success("Benchmark completed: {} runs", len(results))
    logger.info("Results saved to {}", output_path)


if __name__ == "__main__":
    main()
