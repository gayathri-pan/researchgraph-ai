import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

import httpx
import pymupdf
from loguru import logger

from researchgraph.ingestion.models import CollectionSettings, PaperMetadata


class PDFDownloader:
    def __init__(self, settings: CollectionSettings):
        self.pdf_directory = Path(settings.pdf_directory)
        self.timeout = settings.download_timeout
        self.max_file_size = settings.max_file_size_mb * 1024 * 1024

        self.pdf_directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def calculate_hash(file_path: Path) -> str:
        with file_path.open("rb") as file:
            return hashlib.file_digest(file, "sha256").hexdigest()

    @staticmethod
    def validate_pdf(file_path: Path) -> int:
        with file_path.open("rb") as file:
            if file.read(5) != b"%PDF-":
                raise ValueError("Invalid PDF header")

        with pymupdf.open(file_path, filetype="pdf") as document:
            if document.needs_pass:
                raise ValueError("Password-protected PDF")

            if document.page_count == 0:
                raise ValueError("PDF contains no pages")

            if document.is_repaired:
                raise ValueError("PDF structure required repair")

            for page_number in range(document.page_count):
                document.load_page(page_number)

            return document.page_count

    def download(
        self,
        paper: PaperMetadata,
        client: httpx.Client,
    ) -> PaperMetadata:
        safe_id = re.sub(r"[^a-zA-Z0-9._-]", "_", paper.versioned_id)

        pdf_path = self.pdf_directory / f"{safe_id}.pdf"
        temp_path = pdf_path.with_suffix(".part")

        encoded_id = quote(paper.versioned_id, safe="/")
        pdf_url = f"https://arxiv.org/pdf/{encoded_id}"

        logger.info("Downloading: {}", paper.title)

        try:
            with client.stream(
                "GET",
                pdf_url,
                timeout=self.timeout,
            ) as response:
                response.raise_for_status()

                content_type = response.headers.get("content-type", "")

                if "application/pdf" not in content_type.lower():
                    raise ValueError(f"Unexpected content type: {content_type}")

                downloaded_size = 0

                with temp_path.open("wb") as file:
                    for chunk in response.iter_bytes(chunk_size=65536):
                        downloaded_size += len(chunk)

                        if downloaded_size > self.max_file_size:
                            raise ValueError("PDF exceeds maximum file size")

                        file.write(chunk)

            page_count = self.validate_pdf(temp_path)
            file_hash = self.calculate_hash(temp_path)

            temp_path.replace(pdf_path)

            paper.local_pdf_path = pdf_path.as_posix()
            paper.file_hash = file_hash
            paper.file_size_bytes = downloaded_size
            paper.page_count = page_count
            paper.downloaded_at = datetime.now(UTC)

            logger.success(
                "Downloaded {} | Pages: {} | Size: {:.2f} MB",
                paper.versioned_id,
                page_count,
                downloaded_size / (1024 * 1024),
            )

            return paper

        finally:
            temp_path.unlink(missing_ok=True)

    def is_download_valid(self, paper: PaperMetadata) -> bool:
        if not paper.local_pdf_path or not paper.file_hash:
            return False
        file_path = Path(paper.local_pdf_path)

        if not file_path.is_file():
            return False

        try:
            current_hash = self.calculate_hash(file_path)
            return current_hash == paper.file_hash

        except OSError as error:
            logger.warning(
                "Unable to verify {}: {}",
                paper.paper_id,
                error,
            )
            return False
