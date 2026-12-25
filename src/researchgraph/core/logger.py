import sys

from loguru import logger

from researchgraph.core.config import settings


def setup_logger() -> None:
    """
    Set up the logger configuration based on the settings.
    """
    # Remove the default logger
    logger.remove()

    # Add a new logger with the specified log level and format
    logger.add(
        sys.stderr,
        level=settings.log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
        diagnose=False,
    )

    logger.add(
        "logs/researchgraph.log",
        rotation="10 MB",
        retention="7 days",
        level=settings.log_level,
        diagnose=False,
    )
