import json
from pathlib import Path

import pytest

from researchgraph.ingestion.collector import load_metadata
from researchgraph.ingestion.downloader import PDFDownloader

METADATA_PATH = Path("data/raw/curated_metadata.jsonl")
MANIFEST_PATH = Path("configs/dataset_manifest_v1.json")


@pytest.fixture(scope="module")
def dataset():
    if not METADATA_PATH.exists():
        pytest.skip("Local research dataset is unavailable")

    return load_metadata(METADATA_PATH)


def test_manifest_contains_50_unique_papers():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    assert len(manifest) == 50
    assert len({p["paper_id"] for p in manifest}) == 50


def test_dataset_size(dataset):
    assert len(dataset) == 50


def test_unique_paper_ids(dataset):
    ids = {paper.paper_id for paper in dataset}

    assert len(ids) == 50


def test_all_downloads_completed(dataset):
    for paper in dataset:
        assert paper.download_status in {
            "downloaded",
            "duplicate",
        }, paper.paper_id


def test_all_files_exist(dataset):
    for paper in dataset:
        assert paper.local_pdf_path is not None
        assert Path(paper.local_pdf_path).is_file()


def test_all_hashes_valid(dataset):
    for paper in dataset:
        file_path = Path(paper.local_pdf_path)

        actual_hash = PDFDownloader.calculate_hash(file_path)

        assert actual_hash == paper.file_hash, paper.paper_id


def test_valid_page_counts(dataset):
    for paper in dataset:
        assert paper.page_count is not None
        assert paper.page_count > 0


def test_manifest_matches_dataset(dataset):
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    expected = {item["versioned_id"]: item["sha256"] for item in manifest}

    actual = {paper.versioned_id: paper.file_hash for paper in dataset}

    assert expected == actual
