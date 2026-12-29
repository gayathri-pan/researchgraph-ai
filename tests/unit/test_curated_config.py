from pathlib import Path

import pytest
from pydantic import ValidationError

from researchgraph.ingestion.curated_collector import load_curated_config
from researchgraph.ingestion.models import CuratedConfig


def test_curated_dataset_count():
    config = load_curated_config(Path("configs/curated_papers.yaml"))

    unique_ids = {paper_id for ids in config.topics.values() for paper_id in ids}

    assert len(unique_ids) == 50


def test_topic_count():
    config = load_curated_config(Path("configs/curated_papers.yaml"))

    assert len(config.topics) == 8


def test_foundational_papers():
    config = load_curated_config(Path("configs/curated_papers.yaml"))

    assert "2106.09685" in config.topics["fine_tuning"]
    assert "2305.14314" in config.topics["fine_tuning"]
    assert "2005.11401" in config.topics["rag"]


def test_invalid_dataset_count():
    data = {
        "dataset": {
            "name": "test",
            "version": "1.0",
            "expected_count": 50,
        },
        "topics": {
            "rag": ["2005.11401"],
        },
    }

    with pytest.raises(ValidationError):
        CuratedConfig.model_validate(data)
