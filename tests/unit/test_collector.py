from unittest.mock import Mock

import pytest
import yaml
from pydantic import ValidationError

from researchgraph.ingestion.collector import (
    PaperCollector,
    load_collection_config,
    load_metadata,
)


def test_load_collection_config(tmp_path):
    config_data = {
        "collection": {
            "output_path": "data/raw/test.jsonl",
        },
        "topics": [
            {
                "name": "rag",
                "query": "retrieval",
                "max_results": 5,
            }
        ],
    }

    config_path = tmp_path / "test.yaml"

    config_path.write_text(
        yaml.safe_dump(config_data),
        encoding="utf-8",
    )

    config = load_collection_config(config_path)

    assert len(config.topics) == 1
    assert config.topics[0].name == "rag"


def test_invalid_collection_config(tmp_path):
    config_path = tmp_path / "invalid.yaml"

    config_path.write_text("topics: []", encoding="utf-8")

    with pytest.raises(ValidationError):
        load_collection_config(config_path)


def test_collect_papers(collection_config, sample_paper):
    collector = PaperCollector(collection_config)
    collector.client.search = Mock(return_value=[sample_paper])
    papers = collector.collect()

    assert len(papers) == 1
    assert papers[0].paper_id == sample_paper.paper_id

    collector.client.search.assert_called_once()


def test_empty_collection_results(collection_config):

    collector = PaperCollector(collection_config)

    collector.client.search = Mock(return_value=[])

    papers = collector.collect()

    assert papers == []


def test_empty_metadata_file(tmp_path):

    metadata_path = tmp_path / "empty.jsonl"

    metadata_path.write_text("\n", encoding="utf-8")

    papers = load_metadata(metadata_path)

    assert papers == []
