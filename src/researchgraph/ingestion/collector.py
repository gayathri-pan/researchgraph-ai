from pathlib import Path

import yaml
from loguru import logger

from researchgraph.ingestion.arxiv_client import ArxivClient
from researchgraph.ingestion.models import CollectionConfig, PaperMetadata


def load_collection_config(config_path: Path) -> CollectionConfig:
    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    return CollectionConfig.model_validate(config)


def load_metadata(file_path: Path) -> list[PaperMetadata]:
    papers = []

    with file_path.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                papers.append(PaperMetadata.model_validate_json(line))

    return papers


class PaperCollector:
    def __init__(self, config: CollectionConfig):
        self.config = config
        self.client = ArxivClient(config.collection)

    def collect(self) -> list[PaperMetadata]:
        papers = []

        for topic in self.config.topics:
            results = self.client.search(topic)
            papers.extend(results)

        logger.info("Total papers collected: {}", len(papers))

        return papers

    def save_metadata(self, papers: list[PaperMetadata]) -> None:
        output_path = Path(self.config.collection.output_path)

        output_path.parent.mkdir(parents=True, exist_ok=True)

        temporary_path = output_path.with_suffix(".jsonl.tmp")

        with temporary_path.open("w", encoding="utf-8") as file:
            for paper in papers:
                file.write(paper.model_dump_json() + "\n")

        temporary_path.replace(output_path)

        logger.success("Metadata saved to {}", output_path)
