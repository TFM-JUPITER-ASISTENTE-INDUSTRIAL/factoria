from fastapi import FastAPI, HTTPException, status

from src.config.settings import get_settings
from src.schemas.contracts import (
    AutonomyModeRequest,
    AutonomyModeResponse,
    ChatStreamRequest,
    HealthResponse,
    OperationMode,
    WorkOrder,
    WorkOrderApprovalRequest,
)


def create_app() -> FastAPI:
    """Construye la aplicación FastAPI de assistant-api."""
    settings = get_settings()
    app = FastAPI(
        title="FactorIA Assistant API",
        version="0.1.0",
        description="Motor RAG, orquestación LangGraph y gestión HITL para FactorIA.",
    )
    app.state.operation_mode = OperationMode.COPILOT

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service=settings.service_name,
            mode=app.state.operation_mode,
            plant_api_url=settings.plant_api_url,
            qdrant_url=settings.qdrant_url,
        )

    @app.get("/assistant/autonomy/mode", response_model=AutonomyModeResponse, tags=["autonomy"])
    def get_autonomy_mode() -> AutonomyModeResponse:
        return AutonomyModeResponse(mode=app.state.operation_mode)

    @app.patch("/assistant/autonomy/mode", response_model=AutonomyModeResponse, tags=["autonomy"])
    def set_autonomy_mode(payload: AutonomyModeRequest) -> AutonomyModeResponse:
        app.state.operation_mode = payload.mode
        return AutonomyModeResponse(mode=app.state.operation_mode)

    @app.post("/assistant/chat/stream", tags=["copilot"])
    def chat_stream(_payload: ChatStreamRequest) -> None:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Endpoint pendiente de implementación en el flujo Copiloto SSE.",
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

    @app.post("/assistant/work-orders/{work_order_id}/approve", response_model=WorkOrder, tags=["work-orders"])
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
