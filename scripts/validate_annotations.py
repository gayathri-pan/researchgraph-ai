import argparse
import json
from pathlib import Path

from loguru import logger
from pydantic import ValidationError

from researchgraph.core.logger import setup_logger
from researchgraph.evaluation.extraction.models import PageAnnotation

ANNOTATION_DIR = Path("data/evaluation/extraction")
MANIFEST_PATH = Path("configs/dataset_manifest_v1.json")


def load_manifest() -> dict:
    with MANIFEST_PATH.open("r", encoding="utf-8") as file:
        records = json.load(file)

    manifest = {record["paper_id"]: record for record in records}

    if len(manifest) != len(records):
        raise ValueError("Duplicate paper IDs in dataset manifest")

    return manifest


def validate_against_manifest(
    annotation: PageAnnotation,
    manifest: dict,
) -> None:
    paper = manifest.get(annotation.paper_id)

    if paper is None:
        raise ValueError(f"Unknown paper ID: {annotation.paper_id}")

    if annotation.versioned_id != paper["versioned_id"]:
        raise ValueError("Paper version mismatch")

    if annotation.file_hash != paper["sha256"]:
        raise ValueError("File hash mismatch")

    if not paper.get("page_count"):
        raise ValueError("Missing page count in manifest")

    if annotation.page_number > paper["page_count"]:
        raise ValueError(f"Invalid page number: {annotation.page_number}")


def validate_annotation(
    file_path: Path,
    manifest: dict,
) -> PageAnnotation:
    content = file_path.read_text(encoding="utf-8")

    annotation = PageAnnotation.model_validate_json(content)

    validate_against_manifest(annotation, manifest)

    if annotation.split != file_path.parent.name:
        raise ValueError("Annotation split does not match directory")

    expected_filename = f"{annotation.versioned_id}_page_{annotation.page_number:03d}.json"

    if file_path.name != expected_filename:
        raise ValueError(f"Expected filename: {expected_filename}")

    return annotation


def main() -> None:
    setup_logger()

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--strict",
        action="store_true",
        help="Reject draft annotations",
    )

    args = parser.parse_args()

    manifest = load_manifest()

    files = sorted(ANNOTATION_DIR.rglob("*.json"))

    if not files:
        raise SystemExit("No annotation files found")

    seen_pages = {}

    valid = 0
    failed = 0
    drafts = 0
    verified = 0
    total_elements = 0
    total_equations = 0
    total_figures = 0
    total_tables = 0

    for file_path in files:
        try:
            annotation = validate_annotation(
                file_path,
                manifest,
            )

            page_key = (
                annotation.versioned_id,
                annotation.page_number,
            )

            if page_key in seen_pages:
                raise ValueError(f"Duplicate page found in {seen_pages[page_key]}")

            seen_pages[page_key] = file_path

            if annotation.annotation_status == "draft":
                drafts += 1

                if args.strict:
                    raise ValueError("Annotation is still a draft")

                logger.warning(
                    "Manual verification pending: {}",
                    file_path.name,
                )

            else:
                verified += 1

            total_elements += len(annotation.elements)

            total_equations += sum(
                element.element_type == "equation" for element in annotation.elements
            )

            total_figures += sum(
                element.element_type == "figure" for element in annotation.elements
            )

            total_tables += sum(element.element_type == "table" for element in annotation.elements)

            valid += 1

            logger.success("Valid: {}", file_path.name)

        except (ValidationError, ValueError, OSError) as error:
            failed += 1

            logger.error(
                "Invalid annotation: {} | {}",
                file_path.name,
                error,
            )

    logger.info("Annotation Validation Summary")
    logger.info("Total files: {}", len(files))
    logger.info("Valid files: {}", valid)
    logger.info("Failed files: {}", failed)
    logger.info("Draft annotations: {}", drafts)
    logger.info("Verified annotations: {}", verified)
    logger.info("Total elements: {}", total_elements)
    logger.info("Total equations: {}", total_equations)
    logger.info("Total figures: {}", total_figures)
    logger.info("Total tables: {}", total_tables)

    if failed:
        raise SystemExit(1)

    logger.success("Annotation validation completed")


if __name__ == "__main__":
    main()
