import argparse
import json
from pathlib import Path

from researchgraph.ingestion.collector import load_metadata

OUTPUT_DIR = Path("data/evaluation/extraction")


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument("--paper-id", required=True)
    parser.add_argument("--page", type=int, required=True)

    parser.add_argument(
        "--split",
        choices=["development", "heldout"],
        default="development",
    )

    parser.add_argument(
        "--category",
        choices=[
            "paragraph",
            "complex_layout",
            "equation",
            "table",
            "figure",
        ],
        required=True,
    )

    args = parser.parse_args()

    papers = load_metadata(Path("data/raw/curated_metadata.jsonl"))

    paper = next(
        (p for p in papers if p.paper_id == args.paper_id),
        None,
    )

    if paper is None:
        raise ValueError("Paper not found")

    if not paper.page_count or not 1 <= args.page <= paper.page_count:
        raise ValueError("Invalid page number")

    if not paper.file_hash:
        raise ValueError("Missing file hash")

    template = {
        "paper_id": paper.paper_id,
        "versioned_id": paper.versioned_id,
        "file_hash": paper.file_hash,
        "page_number": args.page,
        "split": args.split,
        "layout_type": "",
        "primary_category": args.category,
        "reference_text": "",
        "elements": [],
        "annotation_status": "draft",
    }

    output_dir = OUTPUT_DIR / args.split
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{paper.versioned_id}_page_{args.page:03d}.json"

    output_path = output_dir / filename

    with output_path.open("x", encoding="utf-8") as file:
        json.dump(template, file, indent=2, ensure_ascii=False)

    print(f"Annotation template created: {output_path}")


if __name__ == "__main__":
    main()
