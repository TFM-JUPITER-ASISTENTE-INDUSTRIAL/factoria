from qdrant_client import QdrantClient, models

from src.ingestion.embeddings import Embedder
from src.retrieval.models import KnowledgeHit


def _build_filter(
    *,
    machine_id: str | None,
    severity: str | None,
    required_profile: str | None,
    loto_required: bool | None,
) -> models.Filter | None:
    """Construye un filtro Qdrant sobre los payload indexes definidos en ADR-002."""
    conditions: list[models.Condition] = []
    filters: list[tuple[str, str | bool | None]] = [
        ("machine_id", machine_id),
        ("severity", severity),
        ("required_profile", required_profile),
        ("loto_required", loto_required),
    ]
    for field, value in filters:
        if value is not None:
            conditions.append(
                models.FieldCondition(key=field, match=models.MatchValue(value=value))
            )
    return models.Filter(must=conditions) if conditions else None


class QdrantKnowledgeRetriever:
    """Recuperador semántico sobre Qdrant usando el SDK nativo qdrant-client."""

    def __init__(
        self,
        client: QdrantClient,
        embedder: Embedder,
        collection: str,
    ) -> None:
        self._client = client
        self._embedder = embedder
        self._collection = collection

    def search(
        self,
        query: str,
        *,
        machine_id: str | None = None,
        severity: str | None = None,
        required_profile: str | None = None,
        loto_required: bool | None = None,
        limit: int = 5,
    ) -> list[KnowledgeHit]:
        normalized = query.strip()
        if not normalized:
            raise ValueError("La consulta de búsqueda semántica no puede estar vacía.")

        query_vector = self._embedder([normalized])[0]
        query_filter = _build_filter(
            machine_id=machine_id,
            severity=severity,
            required_profile=required_profile,
            loto_required=loto_required,
        )
        points = self._client.query_points(
            collection_name=self._collection,
            query=query_vector,
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        ).points

        hits: list[KnowledgeHit] = []
        for point in points:
            payload = point.payload or {}
            hits.append(
                KnowledgeHit(
                    external_alarm_id=str(payload.get("alarm_id", "")),
                    alarm_code=str(payload.get("alarm_code", "")),
                    alarm_name=str(payload.get("alarm_name", "")),
                    severity=str(payload.get("severity", "")),
                    sensor_type=payload.get("sensor_type"),
                    tag_id=payload.get("tag_id"),
                    component=payload.get("component"),
                    description=payload.get("description"),
                    probable_causes=list(payload.get("probable_causes") or []),
                    immediate_safety_actions=list(
                        payload.get("immediate_safety_actions") or []
                    ),
                    resolution_steps=list(payload.get("resolution_steps") or []),
                    reset_conditions=list(payload.get("reset_conditions") or []),
                    restart_validation=list(payload.get("restart_validation") or []),
                    required_profile=payload.get("required_profile"),
                    loto_required=bool(payload.get("loto_required", False)),
                    estimated_downtime_minutes=payload.get("estimated_downtime_minutes"),
                    machine_id=str(payload.get("machine_id", "")),
                    machine_name=payload.get("machine_name"),
                    score=float(point.score),
                )
            )
        return hits
