from pathlib import Path

from loguru import logger

from researchgraph.core.logger import setup_logger
from researchgraph.ingestion.collector import (
    PaperCollector,
    load_collection_config,
    load_metadata,
)
from researchgraph.ingestion.curated_collector import (
    CuratedCollector,
    load_curated_config,
)


def main() -> None:
    setup_logger()

    config = load_collection_config(Path("configs/paper_collection.yaml"))

    curated_config = load_curated_config(Path("configs/curated_papers.yaml"))

    original_path = Path(config.collection.output_path)
    curated_path = Path("data/raw/curated_metadata.jsonl")

    existing = []

    if original_path.exists():
        existing.extend(load_metadata(original_path))

    if curated_path.exists():
        existing.extend(load_metadata(curated_path))

    collector = CuratedCollector(config.collection)

    papers = collector.collect(curated_config, existing)

    config.collection.output_path = str(curated_path)

    PaperCollector(config).save_metadata(papers)

    logger.info("Dataset: {}", curated_config.dataset.name)
    logger.info("Version: {}", curated_config.dataset.version)
    logger.info("Unique papers: {}", len(papers))

    for topic in curated_config.topics:
        count = sum(topic in paper.collection_topics for paper in papers)

        logger.info("{}: {}", topic, count)

    logger.success("Curated metadata collection completed")


if __name__ == "__main__":
    main()
