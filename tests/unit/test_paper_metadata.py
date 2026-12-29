from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from researchgraph.ingestion.models import PaperMetadata


@pytest.fixture
def paper_data():
    return {
        "paper_id": "2106.09685",
        "versioned_id": "2106.09685v2",
        "title": "LoRA",
        "authors": ["Edward J. Hu"],
        "abstract": "Low-rank adaptation of language models.",
        "categories": ["cs.CL"],
        "primary_category": "cs.CL",
        "published_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
        "source_url": "https://arxiv.org/abs/2106.09685v2",
        "pdf_url": "https://arxiv.org/pdf/2106.09685v2",
    }


def test_valid_metdata(paper_data):
    paper = PaperMetadata(**paper_data)
    assert paper.paper_id == "2106.09685"
    assert paper.source == "arxiv"
    assert paper.local_pdf_path is None


def test_empty_title(paper_data):
    paper_data["title"] = ""
    with pytest.raises(ValidationError):
        PaperMetadata(**paper_data)


def test_invalid_url(paper_data):
    paper_data["pdf_url"] = "invalid-url"
    with pytest.raises(ValidationError):
        PaperMetadata(**paper_data)


def test_empty_authors(paper_data):
    paper_data["authors"] = []
    with pytest.raises(ValidationError):
        PaperMetadata(**paper_data)


def test_json_serialization(paper_data):
    paper = PaperMetadata(**paper_data)

    serialized = paper.model_dump_json()

    restored = PaperMetadata.model_validate_json(serialized)

    assert restored == paper
