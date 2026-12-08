import hashlib
from pathlib import Path

import httpx
import pytest
from qdrant_client import QdrantClient

from src.ingestion.catalog import load_catalog
from src.ingestion.pipeline import ingest
from src.retrieval.plant_client import HttpPlantClient, PlantClientError
from src.retrieval.qdrant_retriever import QdrantKnowledgeRetriever

pytestmark = pytest.mark.filterwarnings("ignore:Payload indexes have no effect")

CATALOG = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "alarm_catalogs"
    / "catalogo_completo_alarmas.json"
)
COLLECTION = "test_alarms_retrieval"


class FakeEmbedder:
    """Vectorizador determinista sin llamadas externas a OpenAI."""

    def __call__(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            vectors.append([byte / 255 + 0.01 for byte in digest[:8]])
        return vectors


def _build_mock_plant_client(handler) -> HttpPlantClient:
    transport = httpx.MockTransport(handler)
    client = httpx.Client(base_url="http://plant-api.test", transport=transport)
    return HttpPlantClient("http://plant-api.test", client=client)


def test_plant_client_reads_machines_alarms_and_resolves() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET" and request.url.path == "/machines":
            return httpx.Response(
                200,
                json=[
                    {
                        "machine_id": 1,
                        "external_id": "DENESTER-01",
                        "name": "Desapiladora",
                        "status": "RUNNING",
                    }
                ],
            )
        if request.method == "GET" and request.url.path == "/alarms":
            assert request.url.params["status"] == "ACTIVE"
            return httpx.Response(
                200,
                json=[
                    {
                        "alarm_id": 42,
                        "machine_id": 1,
                        "machine_external_id": "DENESTER-01",
                        "error_code": "DEN-0002",
                        "status": "ACTIVE",
                        "severity": "CRITICAL_ERROR",
                        "triggered_at": "2026-12-08T08:00:00Z",
                    }
                ],
            )
        if request.method == "GET" and request.url.path == "/alarms/42":
            return httpx.Response(
                200,
                json={
                    "alarm_id": 42,
                    "machine_id": 1,
                    "machine_external_id": "DENESTER-01",
                    "error_code": "DEN-0002",
                    "status": "ACTIVE",
                    "severity": "CRITICAL_ERROR",
                    "triggered_at": "2026-12-08T08:00:00Z",
                },
            )
        if request.method == "GET" and request.url.path == "/alarms/999":
            return httpx.Response(404, json={"detail": "Not found"})
        if request.method == "PATCH" and request.url.path == "/alarms/42/resolve":
            return httpx.Response(
                200,
                json={
                    "alarm_id": 42,
                    "machine_id": 1,
                    "machine_external_id": "DENESTER-01",
                    "error_code": "DEN-0002",
                    "status": "RESOLVED",
                    "severity": "CRITICAL_ERROR",
                    "triggered_at": "2026-12-08T08:00:00Z",
                    "resolved_at": "2026-12-08T08:05:00Z",
                },
            )
        raise AssertionError(f"Ruta inesperada: {request.method} {request.url}")

    client = _build_mock_plant_client(handler)
    machines = client.list_machines()
    assert len(machines) == 1
    assert machines[0].external_id == "DENESTER-01"

    alarms = client.list_alarms(status="ACTIVE")
    assert len(alarms) == 1
    assert alarms[0].error_code == "DEN-0002"

    assert client.get_alarm(42) is not None
    assert client.get_alarm(999) is None

    resolved = client.resolve_alarm(42)
    assert resolved.status == "RESOLVED"


def test_plant_client_lookup_definition_by_code_and_machine() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/machines":
            return httpx.Response(
                200,
                json=[
                    {
                        "machine_id": 2,
                        "external_id": "ENCAJADORA-01",
                        "name": "Encajadora",
                        "status": "RUNNING",
                    }
                ],
            )
        if request.url.path == "/alarm-definitions":
            assert request.url.params.get("machine_id") == "2"
            return httpx.Response(
                200,
                json=[
                    {
                        "definition_id": 10,
                        "external_alarm_id": "ALM-ENC-0001",
                        "machine_id": 2,
                        "alarm_code": "ENC-0001",
                        "alarm_name": "Atasco en salida",
                        "tag_id": "ENC.EXIT.JAM",
                        "severity": "CRITICAL_ERROR",
                        "loto_required": True,
                        "required_profile": "MAINTENANCE",
                        "estimated_downtime_minutes": 15,
                    }
                ],
            )
        raise AssertionError(f"Ruta inesperada: {request.method} {request.url}")

    client = _build_mock_plant_client(handler)
    definition = client.get_alarm_definition_by_code(
        "enc-0001",
        machine_external_id="ENCAJADORA-01",
    )
    assert definition is not None
    assert definition.alarm_code == "ENC-0001"
    assert definition.loto_required is True
    assert client.get_alarm_definition_by_code("NO-EXISTE", machine_external_id="ENCAJADORA-01") is None


def test_plant_client_raises_on_server_error() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="Internal Server Error")

    client = _build_mock_plant_client(handler)
    with pytest.raises(PlantClientError, match="500"):
        client.list_alarms()


def test_qdrant_retriever_searches_and_applies_filters() -> None:
    alarms = load_catalog(CATALOG)
    client = QdrantClient(":memory:")
    embedder = FakeEmbedder()
    ingest(client, embedder, alarms, COLLECTION)

    retriever = QdrantKnowledgeRetriever(client=client, embedder=embedder, collection=COLLECTION)

    general_hits = retriever.search("hay un ruido raro en la empacadora", limit=3)
    assert len(general_hits) == 3
    assert all(hit.alarm_code for hit in general_hits)

    filtered_hits = retriever.search(
        "ruido raro",
        machine_id="ENCAJADORA-01",
        loto_required=True,
        limit=50,
    )
    assert len(filtered_hits) > 0
    assert all(hit.machine_id == "ENCAJADORA-01" for hit in filtered_hits)
    assert all(hit.loto_required is True for hit in filtered_hits)


def test_qdrant_retriever_rejects_empty_query() -> None:
    retriever = QdrantKnowledgeRetriever(
        client=QdrantClient(":memory:"),
        embedder=FakeEmbedder(),
        collection=COLLECTION,
    )
    with pytest.raises(ValueError, match="vacía"):
        retriever.search("   ")
