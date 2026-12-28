import argparse
from pathlib import Path

from loguru import logger

from researchgraph.core.logger import setup_logger
from researchgraph.ingestion.collector import (
    load_collection_config,
    load_metadata,
)
from researchgraph.ingestion.deduplicator import deduplicate_papers
from researchgraph.ingestion.download_manager import DownloadManager


def main() -> None:
    setup_logger()

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of metadata records to process",
    )

    parser.add_argument(
        "--curated",
        action="store_true",
        help="Download the curated research corpus",
    )

    args = parser.parse_args()

    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be greater than zero")

    config = load_collection_config(Path("configs/paper_collection.yaml"))

    if args.curated:
        config.collection.output_path = "data/raw/curated_metadata.jsonl"

    metadata_path = Path(config.collection.output_path)

    papers = load_metadata(metadata_path)

    unique_papers = deduplicate_papers(papers)

    logger.info("Original records: {}", len(papers))
    logger.info("Unique revisions: {}", len(unique_papers))
    logger.info(
        "Duplicate records removed: {}",
        len(papers) - len(unique_papers),
    )

    manager = DownloadManager(config)

    summary = manager.run(
        unique_papers,
        limit=args.limit,
    )

    logger.info("Ingestion Summary")

    for status, count in summary.items():
        logger.info("{}: {}", status, count)

    if summary["failed"]:
        logger.warning("Ingestion completed with failures")
    else:
        logger.success("Ingestion completed successfully")


if __name__ == "__main__":
    main()
