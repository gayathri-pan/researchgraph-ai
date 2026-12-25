import time
from pathlib import Path

import httpx
import pymupdf
from loguru import logger

from researchgraph.core.logger import setup_logger
from researchgraph.ingestion.collector import (
    PaperCollector,
    load_collection_config,
    load_metadata,
)
from researchgraph.ingestion.downloader import PDFDownloader


def main() -> None:
    setup_logger()

    config = load_collection_config(Path("configs/paper_collection.yaml"))

    metadata_path = Path(config.collection.output_path)

    papers = load_metadata(metadata_path)

    downloader = PDFDownloader(config.collection)
    collector = PaperCollector(config)

    successful = 0
    failed = 0

    # Download only three papers for initial testing.
    selected_papers = papers[:3]

    with httpx.Client(
        follow_redirects=True,
        trust_env=True,
        headers={"User-Agent": "ResearchGraphAI/0.1"},
    ) as client:
        for index, paper in enumerate(selected_papers, start=1):
            logger.info(
                "Processing {}/{}",
                index,
                len(selected_papers),
            )

            try:
                downloader.download(paper, client)
                successful += 1

            except (
                httpx.HTTPError,
                ValueError,
                OSError,
                pymupdf.FileDataError,
            ) as error:
                logger.error(
                    "Download failed for {}: {}",
                    paper.paper_id,
                    error,
                )
                failed += 1

            collector.save_metadata(papers)

            if index < len(selected_papers):
                time.sleep(config.collection.delay_seconds)

    logger.info("Download Summary")
    logger.info("Total attempted: {}", len(selected_papers))
    logger.info("Successful: {}", successful)
    logger.info("Failed: {}", failed)


if __name__ == "__main__":
    main()
