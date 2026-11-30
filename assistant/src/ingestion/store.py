from collections.abc import Sequence

from qdrant_client import QdrantClient, models

from src.ingestion.catalog import AlarmDocument

# Campos de la ficha por los que se podrá filtrar en las búsquedas (ADR-002).
PAYLOAD_INDEXES = {
    "machine_id": models.PayloadSchemaType.KEYWORD,
    "alarm_code": models.PayloadSchemaType.KEYWORD,
    "sensor_type": models.PayloadSchemaType.KEYWORD,
    "severity": models.PayloadSchemaType.KEYWORD,
    "required_profile": models.PayloadSchemaType.KEYWORD,
    "loto_required": models.PayloadSchemaType.BOOL,
}


def ensure_collection(client: QdrantClient, collection: str, vector_size: int) -> None:
    """Crea la colección si no existe y asegura los índices de payload."""
    if not client.collection_exists(collection):
        client.create_collection(
            collection_name=collection,
            vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
        )
    for field, schema in PAYLOAD_INDEXES.items():
        client.create_payload_index(
            collection_name=collection, field_name=field, field_schema=schema,
        )


def stored_hashes(client: QdrantClient, collection: str) -> dict[str, str]:
    """Devuelve la huella guardada de cada punto, indexada por su identificador."""
    if not client.collection_exists(collection):
        return {}
    hashes = {}
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection, limit=256, offset=offset,
            with_payload=["content_hash"], with_vectors=False,
        )
        for point in points:
            hashes[str(point.id)] = point.payload.get("content_hash")
        if offset is None:
            return hashes


def upsert_documents(client: QdrantClient, collection: str,
                     documents: Sequence[AlarmDocument],
                     vectors: Sequence[list[float]]) -> None:
    """Inserta o sobrescribe los puntos: el mismo identificador nunca se duplica."""
    client.upsert(
        collection_name=collection,
        points=[
            models.PointStruct(id=document.point_id, vector=vector, payload=document.payload)
            for document, vector in zip(documents, vectors, strict=True)
        ],
    )
