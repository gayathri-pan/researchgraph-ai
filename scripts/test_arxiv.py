import arxiv
from loguru import logger

from researchgraph.core.logger import setup_logger
from researchgraph.ingestion.arxiv_client import convert_to_metadata


def main() -> None:
    setup_logger()

    client = arxiv.Client(
        page_size=10,
        delay_seconds=3.0,
        num_retries=3,
    )

    search = arxiv.Search(
        id_list=[
            "2106.09685",
            "2305.14314",
        ]
    )

    papers = []

    for result in client.results(search):
        metadata = convert_to_metadata(result)

        papers.append(metadata)

        logger.info("Validated paper: {}", metadata.title)

        print(metadata.model_dump_json(indent=2))

    if len(papers) != 2:
        raise RuntimeError("Expected two research papers")

    logger.success("Successfully validated {} papers", len(papers))


if __name__ == "__main__":
    main()
