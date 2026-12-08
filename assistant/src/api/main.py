from collections.abc import Iterator

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import StreamingResponse
from qdrant_client import QdrantClient

from src.config.settings import AssistantSettings, get_settings
from src.graph.copilot import CopilotService, CopilotStreamEvent, OpenAIChatGenerator
from src.ingestion.embeddings import openai_embedder
from src.retrieval.plant_client import HttpPlantClient
from src.retrieval.qdrant_retriever import QdrantKnowledgeRetriever
from src.schemas.contracts import (
    AutonomyModeRequest,
    AutonomyModeResponse,
    ChatStreamRequest,
    HealthResponse,
    OperationMode,
    WorkOrder,
    WorkOrderApprovalRequest,
)


def _format_sse(event: CopilotStreamEvent) -> str:
    return f"event: {event.event}\ndata: {event.model_dump_json()}\n\n"


def _build_default_copilot(settings: AssistantSettings) -> CopilotService:
    embedder = openai_embedder(settings)
    generator = OpenAIChatGenerator(settings)
    plant_client = HttpPlantClient(settings.plant_api_url)
    qdrant_client = QdrantClient(url=settings.qdrant_url)
    retriever = QdrantKnowledgeRetriever(
        client=qdrant_client,
        embedder=embedder,
        collection=settings.qdrant_collection,
    )
    return CopilotService(
        plant_client=plant_client,
        knowledge_retriever=retriever,
        generator=generator,
        machine_aliases=settings.machine_aliases,
    )


def create_app(
    *,
    copilot_service: CopilotService | None = None,
    settings: AssistantSettings | None = None,
) -> FastAPI:
    """Construye la aplicación FastAPI de assistant-api."""
    resolved_settings = settings or get_settings()
    app = FastAPI(
        title="FactorIA Assistant API",
        version="0.1.0",
        description="Motor RAG, orquestación LangGraph y gestión HITL para FactorIA.",
    )
    app.state.operation_mode = OperationMode.COPILOT
    app.state.copilot_service = copilot_service

    def get_copilot_service() -> CopilotService:
        if app.state.copilot_service is None:
            try:
                app.state.copilot_service = _build_default_copilot(resolved_settings)
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=str(exc),
                ) from exc
        return app.state.copilot_service

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service=resolved_settings.service_name,
            mode=app.state.operation_mode,
            plant_api_url=resolved_settings.plant_api_url,
            qdrant_url=resolved_settings.qdrant_url,
        )

    @app.get("/assistant/autonomy/mode", response_model=AutonomyModeResponse, tags=["autonomy"])
    def get_autonomy_mode() -> AutonomyModeResponse:
        return AutonomyModeResponse(mode=app.state.operation_mode)

    @app.patch("/assistant/autonomy/mode", response_model=AutonomyModeResponse, tags=["autonomy"])
    def set_autonomy_mode(payload: AutonomyModeRequest) -> AutonomyModeResponse:
        app.state.operation_mode = payload.mode
        return AutonomyModeResponse(mode=app.state.operation_mode)

    @app.post("/assistant/chat/stream", tags=["copilot"])
    def chat_stream(payload: ChatStreamRequest) -> StreamingResponse:
        service = get_copilot_service()

        def event_iterator() -> Iterator[str]:
            for event in service.stream(payload):
                yield _format_sse(event)

        return StreamingResponse(
            event_iterator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    @app.post("/assistant/diagnose/{alarm_id}", response_model=WorkOrder, tags=["diagnosis"])
    def diagnose_alarm(_alarm_id: int) -> WorkOrder:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Endpoint pendiente de implementación en el grafo de diagnóstico.",
        )

    @app.get("/assistant/work-orders", response_model=list[WorkOrder], tags=["work-orders"])
    def list_work_orders() -> list[WorkOrder]:
        return []

    @app.post(
        "/assistant/work-orders/{work_order_id}/approve",
        response_model=WorkOrder,
        tags=["work-orders"],
    )
    def approve_work_order(
        _work_order_id: str,
        _payload: WorkOrderApprovalRequest,
    ) -> WorkOrder:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Endpoint pendiente de implementación HITL.",
        )

    return app


app = create_app()
