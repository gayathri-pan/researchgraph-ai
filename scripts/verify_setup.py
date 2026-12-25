from loguru import logger

from researchgraph.core.config import settings
from researchgraph.core.logger import setup_logger


def main() -> None:
    """
    Main function to verify the setup of the ResearchGraph AI application.
    """
    # Set up the logger
    setup_logger()

    # Log the current settings for verification
    logger.info(f"Application Name: {settings.app_name}")
    logger.info(f"Environment: {settings.app_env}")
    logger.info(f"Debug Mode: {settings.debug}")
    logger.info(f"Log Level: {settings.log_level}")
    logger.info(f"Data Directory: {settings.data_dir}")
    logger.info(f"Experiments Directory: {settings.experiments_dir}")

    logger.success("Environment setup successful")


if __name__ == "__main__":
    main()
