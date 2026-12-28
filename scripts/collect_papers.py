from pathlib import Path

from loguru import logger

from researchgraph.core.logger import setup_logger
from researchgraph.ingestion.collector import (
    PaperCollector,
    load_collection_config,
    load_metadata,
)
from researchgraph.ingestion.deduplicator import deduplicate_papers


def main() -> None:
    setup_logger()

    config_path = Path("configs/paper_collection.yaml")

    config = load_collection_config(config_path)

    collector = PaperCollector(config)

    metadata_path = Path(config.collection.output_path)

    existing_papers = load_metadata(metadata_path) if metadata_path.exists() else []

    new_papers = collector.collect()

    papers = deduplicate_papers(existing_papers + new_papers)

    if not papers:
        raise RuntimeError("No research papers collected")

    collector.save_metadata(papers)

    unique_ids = {paper.paper_id for paper in papers}

    logger.info("Collection Summary")
    logger.info("Total topics: {}", len(config.topics))
    logger.info("Total papers: {}", len(papers))
    logger.info("Unique papers: {}", len(unique_ids))
    logger.info("Duplicates: {}", len(papers) - len(unique_ids))

    logger.success("Paper collection completed")


if __name__ == "__main__":
    main()
