import arxiv
from loguru import logger

from researchgraph.ingestion.models import CollectionSettings, PaperMetadata, TopicConfig


def convert_to_metadata(paper: arxiv.Result) -> PaperMetadata:
    versioned_id = paper.get_short_id()
    paper_id = versioned_id.rsplit("v", 1)[0]

    if not paper.pdf_url:
        raise ValueError(f"Missing PDF URL for {versioned_id}")

    return PaperMetadata(
        paper_id=paper_id,
        versioned_id=versioned_id,
        title=paper.title,
        authors=[author.name for author in paper.authors],
        abstract=paper.summary,
        categories=paper.categories,
        primary_category=paper.primary_category,
        published_at=paper.published,
        updated_at=paper.updated,
        source_url=paper.entry_id,
        pdf_url=paper.pdf_url,
        doi=paper.doi,
    )


class ArxivClient:
    def __init__(self, settings: CollectionSettings):
        self.client = arxiv.Client(
            page_size=settings.page_size,
            delay_seconds=settings.delay_seconds,
            num_retries=settings.num_retries,
        )

    def search(self, topic: TopicConfig) -> list[PaperMetadata]:
        logger.info("Searching topic: {}", topic.name)

        search = arxiv.Search(
            query=topic.query,
            max_results=topic.max_results,
            sort_by=arxiv.SortCriterion.Relevance,
            sort_order=arxiv.SortOrder.Descending,
        )

        papers = []

        for result in self.client.results(search):
            metadata = convert_to_metadata(result)
            metadata.collection_topic = topic.name

            papers.append(metadata)

        logger.info(
            "Retrieved {} papers for {}",
            len(papers),
            topic.name,
        )

        return papers
