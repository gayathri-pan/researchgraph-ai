import pytest

from researchgraph.ingestion.downloader import PDFDownloader


def test_valid_pdf(valid_pdf):
    page_count = PDFDownloader.validate_pdf(valid_pdf)

    assert page_count == 1


def test_invalid_pdf(tmp_path):
    invalid_pdf = tmp_path / "invalid.pdf"

    invalid_pdf.write_bytes(b"Invalid PDF content")

    with pytest.raises(ValueError):
        PDFDownloader.validate_pdf(invalid_pdf)


def test_empty_pdf(tmp_path):
    empty_pdf = tmp_path / "empty.pdf"

    empty_pdf.write_bytes(b"")

    with pytest.raises(ValueError):
        PDFDownloader.validate_pdf(empty_pdf)


def test_hash_length(valid_pdf):
    file_hash = PDFDownloader.calculate_hash(valid_pdf)

    assert len(file_hash) == 64


def test_hash_consistency(valid_pdf):
    first_hash = PDFDownloader.calculate_hash(valid_pdf)
    second_hash = PDFDownloader.calculate_hash(valid_pdf)

    assert first_hash == second_hash


def test_modified_file_hash(valid_pdf):
    original_hash = PDFDownloader.calculate_hash(valid_pdf)

    valid_pdf.write_bytes(b"Modified content")

    modified_hash = PDFDownloader.calculate_hash(valid_pdf)

    assert original_hash != modified_hash


def test_missing_download(sample_paper, collection_settings):
    downloader = PDFDownloader(collection_settings)

    assert downloader.is_download_valid(sample_paper) is False


def test_existing_valid_download(
    sample_paper,
    collection_settings,
    valid_pdf,
):
    downloader = PDFDownloader(collection_settings)

    sample_paper.local_pdf_path = str(valid_pdf)
    sample_paper.file_hash = downloader.calculate_hash(valid_pdf)

    assert downloader.is_download_valid(sample_paper) is True


def test_corrupted_download(
    sample_paper,
    collection_settings,
    valid_pdf,
):
    downloader = PDFDownloader(collection_settings)

    sample_paper.local_pdf_path = str(valid_pdf)
    sample_paper.file_hash = downloader.calculate_hash(valid_pdf)

    valid_pdf.write_bytes(b"Corrupted PDF")

    assert downloader.is_download_valid(sample_paper) is False
