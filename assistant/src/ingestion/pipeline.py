from collections.abc import Sequence

from qdrant_client import QdrantClient

from src.ingestion.catalog import build_document
from src.ingestion.embeddings import Embedder
from src.ingestion.store import ensure_collection, stored_hashes, upsert_documents


def ingest(client: QdrantClient, embedder: Embedder,
           alarms: Sequence[dict[str, object]], collection: str) -> dict[str, int]:
    """Indexa el catálogo en Qdrant y vectoriza solo las fichas nuevas o modificadas."""
    documents = [build_document(alarm) for alarm in alarms]
    existing = stored_hashes(client, collection)
    pending = [
        document for document in documents
        if existing.get(document.point_id) != document.payload["content_hash"]
    ]
    created = sum(1 for document in pending if document.point_id not in existing)
    if pending:
        vectors = embedder([document.text for document in pending])
        ensure_collection(client, collection, vector_size=len(vectors[0]))
        upsert_documents(client, collection, pending, vectors)
    return {
        "alarms": len(documents),
        "created": created,
        "updated": len(pending) - created,
        "unchanged": len(documents) - len(pending),
        "points_in_collection": client.count(collection).count,
    }
