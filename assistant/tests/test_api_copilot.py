import json

from fastapi.testclient import TestClient

from src.api.main import create_app
from src.config.settings import AssistantSettings
from src.graph.copilot import CopilotService
from src.retrieval.models import KnowledgeHit, PlantAlarmDefinition, PlantMachine
from tests.test_graph_copilot import FakeChatGenerator, FakePlantClient, FakeRetriever


def _parse_sse(body: str) -> list[tuple[str, dict[str, object]]]:
    events: list[tuple[str, dict[str, object]]] = []
    for block in body.strip().split("\n\n"):
        lines = block.splitlines()
        event_name = lines[0].removeprefix("event: ").strip()
        payload = json.loads(lines[1].removeprefix("data: ").strip())
        events.append((event_name, payload))
    return events


def test_chat_stream_returns_sse_events_with_dynamic_machine_lookup() -> None:
    plant = FakePlantClient(
        definitions={
            "DEN-0002": PlantAlarmDefinition(
                definition_id=1,
                machine_id=1,
                external_alarm_id="ALM-DEN-0002",
                alarm_code="DEN-0002",
                alarm_name="Atasco de bandeja",
                severity="CRITICAL_ERROR",
                loto_required=True,
                required_profile="MAINTENANCE",
                estimated_downtime_minutes=20,
            )
        },
        machines=[
            PlantMachine(
                machine_id=2,
                external_id="ENCAJADORA-01",
                name="Encajadora",
                status="RUNNING",
            )
        ],
    )
    retriever = FakeRetriever(
        [
            KnowledgeHit(
                external_alarm_id="ALM-ENC-0004",
                alarm_code="ENC-0004",
                alarm_name="Vibracion anomala",
                severity="ERROR",
                machine_id="ENCAJADORA-01",
                required_profile="MAINTENANCE",
                loto_required=False,
                score=0.91,
            )
        ]
    )
    service = CopilotService(
        plant_client=plant,
        knowledge_retriever=retriever,
        generator=FakeChatGenerator(),
    )
    client = TestClient(create_app(copilot_service=service))

    # Ruta SQL por código exacto
    sql_response = client.post("/assistant/chat/stream", json={"message": "Ayuda con DEN-0002"})
    assert sql_response.status_code == 200
    assert sql_response.headers["content-type"].startswith("text/event-stream")
    sql_events = _parse_sse(sql_response.text)
    assert [name for name, _ in sql_events] == ["metadata", "token", "token", "token", "done"]
    assert sql_events[0][1]["route"] == "sql"
    assert sql_events[0][1]["loto_required"] is True
    assert sql_events[-1][1]["requires_confirmation"] is True

    # Ruta RAG usando el nombre oficial cargado dinámicamente desde plant-api (/machines)
    rag_response = client.post(
        "/assistant/chat/stream",
        json={"message": "vibracion en la Encajadora"},
    )
    assert rag_response.status_code == 200
    rag_events = _parse_sse(rag_response.text)
    assert rag_events[0][1]["route"] == "rag"
    assert rag_events[0][1]["machine_id"] == "ENCAJADORA-01"
    assert rag_events[0][1]["sources"] == ["ALM-ENC-0004 (ENC-0004)"]


def test_chat_stream_validates_payload_and_missing_api_key() -> None:
    app = create_app(settings=AssistantSettings(openai_api_key=""))
    client = TestClient(app)

    assert client.get("/health").status_code == 200
    assert client.post("/assistant/chat/stream", json={"message": ""}).status_code == 422

    missing_key_response = client.post("/assistant/chat/stream", json={"message": "DEN-0002"})
    assert missing_key_response.status_code == 503
    assert "OPENAI_API_KEY" in missing_key_response.json()["detail"]
