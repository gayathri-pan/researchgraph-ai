import time
from pathlib import Path

import httpx
import pymupdf
from loguru import logger

from researchgraph.ingestion.collector import PaperCollector
from researchgraph.ingestion.downloader import PDFDownloader
from researchgraph.ingestion.models import CollectionConfig, PaperMetadata
from researchgraph.ingestion.retry import build_retry_policy


class DownloadManager:
    def __init__(self, config: CollectionConfig):
        self.config = config
        self.downloader = PDFDownloader(config.collection)
        self.collector = PaperCollector(config)

        self.hash_index: dict[str, PaperMetadata] = {}

    def build_hash_index(self, papers: list[PaperMetadata]) -> None:
        self.hash_index.clear()

        for paper in papers:
            if (
                paper.file_hash
                and paper.duplicate_of is None
                and self.downloader.is_download_valid(paper)
            ):
                self.hash_index.setdefault(paper.file_hash, paper)

    def handle_duplicate(self, paper: PaperMetadata) -> bool:
        if not paper.file_hash or not paper.local_pdf_path:
            return False

        existing = self.hash_index.get(paper.file_hash)

        if (
            existing is None
            or existing.versioned_id == paper.versioned_id
            or not self.downloader.is_download_valid(existing)
        ):
            self.hash_index[paper.file_hash] = paper
            return False

        if not existing.local_pdf_path:
            return False

        current_path = Path(paper.local_pdf_path)
        existing_path = Path(existing.local_pdf_path)

        if current_path.resolve() != existing_path.resolve():
            if current_path.resolve().is_relative_to(self.downloader.pdf_directory.resolve()):
                current_path.unlink(missing_ok=True)

        paper.local_pdf_path = existing.local_pdf_path
        paper.duplicate_of = existing.versioned_id
        paper.download_status = "duplicate"

        logger.info(
            "Duplicate content: {} matches {}",
            paper.versioned_id,
            existing.versioned_id,
        )

        return True

    def process_paper(
        self,
        paper: PaperMetadata,
        client: httpx.Client,
    ) -> str:
        if self.downloader.is_download_valid(paper):
            if self.handle_duplicate(paper):
                paper.download_error = None
                return "duplicate"

            paper.download_status = "downloaded"
            paper.download_error = None
            paper.duplicate_of = None

            logger.info("Skipping verified PDF: {}", paper.versioned_id)

            return "skipped"

        paper.duplicate_of = None
        paper.download_status = "pending"

        retry_policy = build_retry_policy(self.config.collection.num_retries)

        try:
            for attempt in retry_policy:
                with attempt:
                    paper.download_attempts += 1

                    self.downloader.download(paper, client)

            paper.download_error = None

            if self.handle_duplicate(paper):
                return "duplicate"

            paper.download_status = "downloaded"

            return "downloaded"

        except (
            httpx.HTTPError,
            OSError,
            ValueError,
            pymupdf.FileDataError,
            pymupdf.EmptyFileError,
        ) as error:
            paper.download_status = "failed"
            paper.download_error = str(error)

            logger.error(
                "Failed to download {}: {}",
                paper.versioned_id,
                error,
            )

            return "failed"

    def run(
        self,
        papers: list[PaperMetadata],
        limit: int | None = None,
    ) -> dict[str, int]:
        self.build_hash_index(papers)

        summary = {
            "downloaded": 0,
            "skipped": 0,
            "duplicate": 0,
            "failed": 0,
        }

        selected_papers = papers[:limit]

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

                previous_attempts = paper.download_attempts

                status = self.process_paper(paper, client)

                summary[status] += 1

                # Save checkpoint after every paper.
                self.collector.save_metadata(papers)

                if paper.download_attempts > previous_attempts and index < len(selected_papers):
                    time.sleep(self.config.collection.delay_seconds)

        return summary
