import arxiv

from researchgraph.ingestion.models import PaperMetadata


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
