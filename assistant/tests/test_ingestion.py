import copy
import hashlib
from pathlib import Path

import pytest
from qdrant_client import QdrantClient, models

from src.config.settings import AssistantSettings
from src.ingestion.catalog import build_document, load_catalog, point_id_for
from src.ingestion.embeddings import openai_embedder
from src.ingestion.pipeline import ingest

# Qdrant en memoria no aplica índices de payload; el aviso es esperado en las pruebas.
pytestmark = pytest.mark.filterwarnings("ignore:Payload indexes have no effect")

CATALOG = (
    Path(__file__).resolve().parents[2]
    / "data" / "alarm_catalogs" / "catalogo_completo_alarmas.json"
)
COLLECTION = "test_alarms"


class FakeEmbedder:
    """Vectorizador de prueba: vectores deterministas sin llamar a OpenAI."""

    def __init__(self) -> None:
        self.calls: list[int] = []

    def __call__(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(len(texts))
        return [self._vector(text) for text in texts]

    @staticmethod
    def _vector(text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [byte / 255 + 0.01 for byte in digest[:8]]


@pytest.fixture
def alarms() -> list[dict[str, object]]:
    return load_catalog(CATALOG)


def test_document_has_stable_id_sensor_type_and_hash(alarms):
    tray_jam = next(alarm for alarm in alarms if alarm["alarm_id"] == "ALM-DEN-0002")

    document = build_document(tray_jam)

    assert document.point_id == point_id_for("ALM-DEN-0002") == build_document(tray_jam).point_id
    assert document.payload["sensor_type"] == "TRAY"
    assert document.payload["loto_required"] is True
    assert "atasco" in document.text
    changed = {**tray_jam, "severity": "ERROR"}
    assert build_document(changed).payload["content_hash"] != document.payload["content_hash"]


def test_load_catalog_rejects_duplicate_alarm_ids(tmp_path):
    path = tmp_path / "catalog.json"
    path.write_text('[{"alarm_id": "ALM-1"}, {"alarm_id": "ALM-1"}]', encoding="utf-8")

    with pytest.raises(ValueError, match="duplicados"):
        load_catalog(path)


def test_ingest_is_idempotent(alarms):
    client = QdrantClient(":memory:")
    embedder = FakeEmbedder()

    first = ingest(client, embedder, alarms, COLLECTION)
    second = ingest(client, embedder, alarms, COLLECTION)

    assert first == {
        "alarms": 165, "created": 165, "updated": 0, "unchanged": 0,
        "points_in_collection": 165,
    }
    assert second["unchanged"] == 165
    assert second["points_in_collection"] == 165
    assert embedder.calls == [165]


def test_ingest_only_reindexes_changed_alarms(alarms):
    client = QdrantClient(":memory:")
    embedder = FakeEmbedder()
    ingest(client, embedder, alarms, COLLECTION)
    changed = copy.deepcopy(alarms)
    changed[0]["description"] = "Descripcion revisada"

    result = ingest(client, embedder, changed, COLLECTION)

    assert result["updated"] == 1
    assert result["unchanged"] == 164
    assert result["points_in_collection"] == 165
    assert embedder.calls == [165, 1]


def test_filtered_search_only_returns_requested_machine(alarms):
    client = QdrantClient(":memory:")
    embedder = FakeEmbedder()
    ingest(client, embedder, alarms, COLLECTION)
    only_loto_encajadora = models.Filter(must=[
        models.FieldCondition(key="machine_id", match=models.MatchValue(value="ENCAJADORA-01")),
        models.FieldCondition(key="loto_required", match=models.MatchValue(value=True)),
    ])

    points = client.query_points(
        COLLECTION, query=embedder(["ruido raro"])[0],
        query_filter=only_loto_encajadora, limit=50,
    ).points

    expected = sum(
        1 for alarm in alarms
        if alarm["machine_id"] == "ENCAJADORA-01" and alarm["loto_required"]
    )
    assert len(points) == expected > 0
    assert all(point.payload["machine_id"] == "ENCAJADORA-01" for point in points)
    assert all(point.payload["loto_required"] is True for point in points)


def test_openai_embedder_requires_api_key():
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        openai_embedder(AssistantSettings(openai_api_key=""))
