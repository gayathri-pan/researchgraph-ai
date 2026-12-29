from researchgraph.ingestion.deduplicator import deduplicate_papers


def test_duplicate_paper(sample_paper):
    duplicate = sample_paper.model_copy(deep=True)

    result = deduplicate_papers([sample_paper, duplicate])

    assert len(result) == 1


def test_multiple_topics(sample_paper):
    second = sample_paper.model_copy(deep=True)
    second.collection_topic = "large_language_models"

    result = deduplicate_papers([sample_paper, second])

    assert len(result) == 1

    assert set(result[0].collection_topics) == {
        "fine_tuning",
        "large_language_models",
    }


def test_different_versions(sample_paper):
    second = sample_paper.model_copy(deep=True)
    second.versioned_id = "2106.09685v3"

    result = deduplicate_papers([sample_paper, second])

    assert len(result) == 2


def test_preserve_downloaded_metadata(sample_paper):
    second = sample_paper.model_copy(deep=True)
    second.local_pdf_path = "data/raw/pdfs/sample.pdf"

    result = deduplicate_papers([sample_paper, second])

    assert result[0].local_pdf_path == second.local_pdf_path


def test_empty_collection():
    assert deduplicate_papers([]) == []
