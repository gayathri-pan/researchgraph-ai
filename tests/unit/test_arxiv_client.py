from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from researchgraph.ingestion.arxiv_client import (
    ArxivClient,
    convert_to_metadata,
)
from researchgraph.ingestion.models import TopicConfig


@pytest.fixture
def mock_arxiv_result():
    paper = Mock()

    paper.get_short_id.return_value = "2106.09685v2"
    paper.title = "LoRA"
    paper.summary = "Low-rank adaptation of language models."
    paper.categories = ["cs.CL"]
    paper.primary_category = "cs.CL"
    paper.published = datetime.now(UTC)
    paper.updated = datetime.now(UTC)
    paper.entry_id = "https://arxiv.org/abs/2106.09685v2"
    paper.pdf_url = "https://arxiv.org/pdf/2106.09685v2"
    paper.doi = None

    author = Mock()
    author.name = "Edward J. Hu"

    paper.authors = [author]

    return paper


def test_metadata_conversion(mock_arxiv_result):
    metadata = convert_to_metadata(mock_arxiv_result)

    assert metadata.paper_id == "2106.09685"
    assert metadata.versioned_id == "2106.09685v2"
    assert metadata.title == "LoRA"
    assert metadata.authors == ["Edward J. Hu"]


def test_missing_pdf_url(mock_arxiv_result):
    mock_arxiv_result.pdf_url = None

    with pytest.raises(ValueError):
        convert_to_metadata(mock_arxiv_result)


def test_arxiv_search(collection_settings, mock_arxiv_result):
    client = ArxivClient(collection_settings)

    client.client.results = Mock(return_value=[mock_arxiv_result])

    topic = TopicConfig(
        name="fine_tuning",
        query='ti:"LoRA"',
        max_results=5,
    )

    results = client.search(topic)

    assert len(results) == 1
    assert results[0].collection_topic == "fine_tuning"
    assert results[0].paper_id == "2106.09685"

    client.client.results.assert_called_once()


def test_empty_search(collection_settings):
    client = ArxivClient(collection_settings)

    client.client.results = Mock(return_value=[])

    topic = TopicConfig(
        name="unknown",
        query="nonexistent",
        max_results=5,
    )

    results = client.search(topic)

    assert results == []
