from unittest.mock import Mock, patch

import pytest

from researchgraph.ingestion.curated_collector import (
    CuratedCollector,
)
from researchgraph.ingestion.models import CuratedConfig


@pytest.fixture
def curated_config():
    return CuratedConfig.model_validate(
        {
            "dataset": {
                "name": "test-dataset",
                "version": "1.0",
                "expected_count": 1,
            },
            "topics": {
                "fine_tuning": ["2106.09685"],
                "large_language_models": ["2106.09685"],
            },
        }
    )


def test_reuse_existing_paper(
    collection_settings,
    curated_config,
    sample_paper,
):
    collector = CuratedCollector(collection_settings)

    collector.client.results = Mock()

    papers = collector.collect(
        curated_config,
        existing=[sample_paper],
    )

    assert len(papers) == 1

    collector.client.results.assert_not_called()


def test_multiple_topic_mapping(
    collection_settings,
    curated_config,
    sample_paper,
):
    collector = CuratedCollector(collection_settings)

    papers = collector.collect(
        curated_config,
        existing=[sample_paper],
    )

    assert set(papers[0].collection_topics) == {
        "fine_tuning",
        "large_language_models",
    }


def test_fetch_missing_papers(
    collection_settings,
    curated_config,
    sample_paper,
):
    collector = CuratedCollector(collection_settings)

    collector.client.results = Mock(return_value=[Mock()])

    with patch(
        "researchgraph.ingestion.curated_collector.convert_to_metadata",
        return_value=sample_paper,
    ):
        papers = collector.collect(
            curated_config,
            existing=[],
        )

    assert len(papers) == 1
    assert papers[0].paper_id == "2106.09685"

    collector.client.results.assert_called_once()


def test_missing_paper_error(
    collection_settings,
    curated_config,
):
    collector = CuratedCollector(collection_settings)

    collector.client.results = Mock(return_value=[])

    with pytest.raises(RuntimeError, match="Missing paper IDs"):
        collector.collect(
            curated_config,
            existing=[],
        )
