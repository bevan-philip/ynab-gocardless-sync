import logging


def configure_logging(level: int) -> None:
    """Log to stderr at the given level."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        force=True,  # basicConfig otherwise does nothing the second time
    )
