from researchgraph.ingestion.models import PaperMetadata


def deduplicate_papers(papers: list[PaperMetadata]) -> list[PaperMetadata]:
    unique_papers: dict[str, PaperMetadata] = {}

    for paper in papers:
        key = paper.versioned_id
        topics = set(paper.collection_topics)
        if paper.collection_topic:
            topics.add(paper.collection_topic)
        if key not in unique_papers:
            paper.collection_topics = sorted(topics)
            unique_papers[key] = paper
            continue
        existing = unique_papers[key]
        topics.update(existing.collection_topics)

        if paper.local_pdf_path and not existing.local_pdf_path:
            existing = paper
            unique_papers[key] = existing
    return list(unique_papers.values())
