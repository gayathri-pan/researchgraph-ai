import json
from pathlib import Path

from researchgraph.ingestion.collector import load_metadata
from researchgraph.ingestion.downloader import PDFDownloader


def main() -> None:
    papers = load_metadata(Path("data/raw/curated_metadata.jsonl"))

    if len(papers) != 50 or len({p.paper_id for p in papers}) != 50:
        raise ValueError("Expected 50 unique papers")

    manifest = []

    for paper in papers:
        if (
            paper.download_status not in {"downloaded", "duplicate"}
            or not paper.local_pdf_path
            or not paper.file_hash
        ):
            raise ValueError(f"Incomplete paper: {paper.paper_id}")

        path = Path(paper.local_pdf_path)

        if not path.is_file():
            raise ValueError(f"Missing PDF: {paper.paper_id}")

        if PDFDownloader.calculate_hash(path) != paper.file_hash:
            raise ValueError(f"Hash mismatch: {paper.paper_id}")

        manifest.append(
            {
                "paper_id": paper.paper_id,
                "versioned_id": paper.versioned_id,
                "title": paper.title,
                "topics": paper.collection_topics,
                "sha256": paper.file_hash,
                "page_count": paper.page_count,
            }
        )

    manifest.sort(key=lambda paper: paper["paper_id"])

    output = Path("configs/dataset_manifest_v1.json")

    with output.open("x", encoding="utf-8") as file:
        json.dump(manifest, file, indent=2, ensure_ascii=False)

    print("Dataset manifest created successfully")


if __name__ == "__main__":
    main()
