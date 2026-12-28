from pathlib import Path

import arxiv
import yaml
from loguru import logger

from researchgraph.ingestion.arxiv_client import convert_to_metadata
from researchgraph.ingestion.models import (
    CollectionSettings,
    CuratedConfig,
    PaperMetadata,
)


def load_curated_config(path: Path) -> CuratedConfig:
    with path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file)

    return CuratedConfig.model_validate(data)


class CuratedCollector:
    def __init__(self, settings: CollectionSettings):
        self.client = arxiv.Client(
            page_size=settings.page_size,
            delay_seconds=settings.delay_seconds,
            num_retries=settings.num_retries,
        )

    def collect(
        self,
        config: CuratedConfig,
        existing: list[PaperMetadata],
    ) -> list[PaperMetadata]:
        topic_mapping: dict[str, set[str]] = {}

        for topic, paper_ids in config.topics.items():
            for paper_id in paper_ids:
                topic_mapping.setdefault(paper_id, set()).add(topic)

        papers = {
            paper.paper_id: paper
            for paper in existing
            if paper.paper_id in topic_mapping
        }

        missing_ids = [
            paper_id
            for paper_id in topic_mapping
            if paper_id not in papers
        ]

        logger.info("Existing papers: {}", len(papers))
        logger.info("Missing papers: {}", len(missing_ids))

        if missing_ids:
            search = arxiv.Search(
                id_list=missing_ids,
                max_results=len(missing_ids),
            )

            for result in self.client.results(search):
                paper = convert_to_metadata(result)

                if paper.paper_id in topic_mapping:
                    papers[paper.paper_id] = paper

        missing = set(topic_mapping) - set(papers)

        if missing:
            raise RuntimeError(
                f"Missing paper IDs: {sorted(missing)}"
            )

        for paper_id, paper in papers.items():
            topics = topic_mapping[paper_id]

            paper.collection_topics = sorted(topics)
            paper.collection_topic = sorted(topics)[0]

        return [
            papers[paper_id]
            for paper_id in topic_mapping
        ]