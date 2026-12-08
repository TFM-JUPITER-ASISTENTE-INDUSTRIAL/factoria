import logging
from pathlib import Path

from qdrant_client import QdrantClient

from src.config.settings import get_settings
from src.ingestion.catalog import load_catalog
from src.ingestion.embeddings import openai_embedder
from src.ingestion.pipeline import ingest

logger = logging.getLogger(__name__)


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    )
    alarms = load_catalog(Path(settings.alarm_catalog_path))
    client = QdrantClient(url=settings.qdrant_url)
    result = ingest(client, openai_embedder(settings), alarms, settings.qdrant_collection)
    logger.info("Ingesta completada en %s: %s", settings.qdrant_collection, result)


if __name__ == "__main__":
    main()
