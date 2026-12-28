from datetime import UTC, datetime
from typing import Literal
from pydantic import model_validator
from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class PaperMetadata(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra="forbid",
    )

    # Identification
    paper_id: str = Field(min_length=1)
    versioned_id: str = Field(min_length=1)
    title: str = Field(min_length=1)

    # Research information
    authors: list[str] = Field(min_length=1)
    abstract: str = Field(min_length=1)
    categories: list[str] = Field(min_length=1)
    primary_category: str

    # Publication information
    published_at: datetime
    updated_at: datetime

    # Source information
    source: str = "arxiv"
    source_url: HttpUrl
    pdf_url: HttpUrl
    doi: str | None = None

    # Local storage
    local_pdf_path: str | None = None
    file_hash: str | None = None

    # Collection information
    collected_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    collection_topic: str | None = None
    file_size_bytes: int | None = Field(default=None, ge=0)
    page_count: int | None = Field(default=None, gt=0)
    downloaded_at: datetime | None = None

    download_status: Literal[
        "pending",
        "downloaded",
        "failed",
        "duplicate",
    ] = "pending"

    download_error: str | None = None
    download_attempts: int = Field(default=0, ge=0)
    duplicate_of: str | None = None
    collection_topics: list[str] = Field(default_factory=list)


class TopicConfig(BaseModel):
    name: str = Field(min_length=1)
    query: str = Field(min_length=1)
    max_results: int = Field(gt=0)


class CollectionSettings(BaseModel):
    source: str = "arxiv"
    page_size: int = Field(default=50, gt=0)
    delay_seconds: float = Field(default=3.0, ge=3.0)
    num_retries: int = Field(default=3, ge=0)
    output_path: str = Field(min_length=1)
    pdf_directory: str = "data/raw/pdfs"
    download_timeout: int = Field(default=60, gt=0)
    max_file_size_mb: int = Field(default=50, gt=0)


class CollectionConfig(BaseModel):
    collection: CollectionSettings
    topics: list[TopicConfig] = Field(min_length=1)

class DatasetInfo(BaseModel):
    name: str
    version: str
    expected_count: int = Field(gt=0)

class CuratedConfig(BaseModel):
    dataset: DatasetInfo
    topics: dict[str, list[str]]

    @model_validator(mode="after")
    def validate_paper_count(self):
        unique_ids = {
            paper_id
            for ids in self.topics.values()
            for paper_id in ids
        }

        if len(unique_ids) != self.dataset.expected_count:
            raise ValueError(
                f"Expected {self.dataset.expected_count} unique papers, "
                f"found {len(unique_ids)}"
            )

        return self