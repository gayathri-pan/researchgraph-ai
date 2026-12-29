from datetime import UTC, datetime

import pymupdf
import pytest

from researchgraph.ingestion.models import (
    CollectionConfig,
    CollectionSettings,
    PaperMetadata,
    TopicConfig,
)


@pytest.fixture
def sample_paper():
    return PaperMetadata(
        paper_id="2106.09685",
        versioned_id="2106.09685v2",
        title="LoRA",
        authors=["Edward J. Hu"],
        abstract="Low-rank adaptation of language models.",
        categories=["cs.CL"],
        primary_category="cs.CL",
        published_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        source_url="https://arxiv.org/abs/2106.09685v2",
        pdf_url="https://arxiv.org/pdf/2106.09685v2",
        collection_topic="fine_tuning",
    )


@pytest.fixture
def collection_settings(tmp_path):
    return CollectionSettings(
        output_path=str(tmp_path / "metadata.jsonl"),
        pdf_directory=str(tmp_path / "pdfs"),
        num_retries=2,
    )


@pytest.fixture
def collection_config(collection_settings):
    return CollectionConfig(
        collection=collection_settings,
        topics=[
            TopicConfig(
                name="fine_tuning",
                query='ti:"LoRA"',
                max_results=5,
            )
        ],
    )


@pytest.fixture
def valid_pdf(tmp_path):
    file_path = tmp_path / "sample.pdf"

    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((72, 72), "ResearchGraph AI Test")
        document.save(file_path)

    return file_path
