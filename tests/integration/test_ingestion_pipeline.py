from pathlib import Path
from unittest.mock import Mock

import httpx

from researchgraph.ingestion.collector import load_metadata
from researchgraph.ingestion.download_manager import DownloadManager


def test_successful_download(
    collection_config,
    sample_paper,
    valid_pdf,
):
    manager = DownloadManager(collection_config)

    def handler(request):
        return httpx.Response(
            200,
            headers={"content-type": "application/pdf"},
            content=valid_pdf.read_bytes(),
        )

    transport = httpx.MockTransport(handler)

    with httpx.Client(transport=transport) as client:
        status = manager.process_paper(sample_paper, client)

    assert status == "downloaded"
    assert sample_paper.download_status == "downloaded"
    assert sample_paper.file_hash is not None
    assert sample_paper.page_count == 1
    assert Path(sample_paper.local_pdf_path).exists()


def test_idempotent_download(
    collection_config,
    sample_paper,
    valid_pdf,
):
    manager = DownloadManager(collection_config)

    sample_paper.local_pdf_path = str(valid_pdf)
    sample_paper.file_hash = manager.downloader.calculate_hash(valid_pdf)

    client = Mock()

    status = manager.process_paper(sample_paper, client)

    assert status == "skipped"
    client.stream.assert_not_called()  # It verifies that our application never attempted another download.


def test_failed_download(
    collection_config,
    sample_paper,
):
    manager = DownloadManager(collection_config)

    def handler(request):
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)

    with httpx.Client(transport=transport) as client:
        status = manager.process_paper(sample_paper, client)

    assert status == "failed"
    assert sample_paper.download_attempts == 1
    assert sample_paper.download_error is not None


def test_invalid_content_type(
    collection_config,
    sample_paper,
):
    manager = DownloadManager(collection_config)

    def handler(request):
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            content=b"<html>Access denied</html>",
        )

    transport = httpx.MockTransport(handler)

    with httpx.Client(transport=transport) as client:
        status = manager.process_paper(sample_paper, client)

    assert status == "failed"
    assert sample_paper.local_pdf_path is None

    pdf_dir = Path(collection_config.collection.pdf_directory)

    assert not list(pdf_dir.glob("*.part"))


def test_duplicate_content(
    collection_config,
    sample_paper,
    valid_pdf,
):
    manager = DownloadManager(collection_config)

    second = sample_paper.model_copy(deep=True)
    second.paper_id = "2305.14314"
    second.versioned_id = "2305.14314v1"

    def handler(request):
        return httpx.Response(
            200,
            headers={"content-type": "application/pdf"},
            content=valid_pdf.read_bytes(),
        )

    transport = httpx.MockTransport(handler)

    with httpx.Client(transport=transport) as client:
        first_status = manager.process_paper(sample_paper, client)

        second_status = manager.process_paper(second, client)

    assert first_status == "downloaded"
    assert second_status == "duplicate"
    assert second.file_hash == sample_paper.file_hash
    assert second.local_pdf_path == sample_paper.local_pdf_path
    assert second.duplicate_of == sample_paper.versioned_id


def test_checkpoint_recovery(
    collection_config,
    sample_paper,
    valid_pdf,
    monkeypatch,
):
    manager = DownloadManager(collection_config)

    def handler(request):
        return httpx.Response(
            200,
            headers={"content-type": "application/pdf"},
            content=valid_pdf.read_bytes(),
        )

    real_client = httpx.Client

    def mock_client(**kwargs):
        return real_client(transport=httpx.MockTransport(handler))

    monkeypatch.setattr(httpx, "Client", mock_client)

    first_run = manager.run([sample_paper])

    metadata_path = Path(collection_config.collection.output_path)

    restored_papers = load_metadata(metadata_path)

    new_manager = DownloadManager(collection_config)

    second_run = new_manager.run(restored_papers)

    assert first_run["downloaded"] == 1
    assert second_run["skipped"] == 1
    assert second_run["downloaded"] == 0
