from datetime import UTC, datetime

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
