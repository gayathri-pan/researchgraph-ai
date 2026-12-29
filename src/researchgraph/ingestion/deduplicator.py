from researchgraph.ingestion.models import PaperMetadata


def deduplicate_papers(
    papers: list[PaperMetadata],
) -> list[PaperMetadata]:

    unique_papers: dict[str, PaperMetadata] = {}

    for paper in papers:
        key = paper.versioned_id

        current_topics = set(paper.collection_topics)

        if paper.collection_topic:
            current_topics.add(paper.collection_topic)

        if key not in unique_papers:
            paper.collection_topics = sorted(current_topics)
            unique_papers[key] = paper
            continue

        existing = unique_papers[key]

        existing_topics = set(existing.collection_topics)

        if existing.collection_topic:
            existing_topics.add(existing.collection_topic)

        # Merge topics from both records
        merged_topics = existing_topics.union(current_topics)

        # Preserve downloaded metadata
        if paper.local_pdf_path and not existing.local_pdf_path:
            unique_papers[key] = paper

        # Update the final retained record
        unique_papers[key].collection_topics = sorted(merged_topics)

    return list(unique_papers.values())
