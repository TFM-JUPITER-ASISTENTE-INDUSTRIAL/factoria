# FactorIA Assistant (`assistant-api`)

Servicio desacoplado de inteligencia artificial para **FactorIA**:

- `src/config/`: configuración tipada desde variables de entorno (`.env`).
- `src/schemas/`: contratos Pydantic compartidos (`WorkOrder`, modos de operación, peticiones/respuestas HTTP).
- `src/ingestion/`: pipeline de carga e indexación idempotente en Qdrant (`UUIDv5` + `payload indexes`).
- `src/retrieval/`: cliente HTTP hacia `plant-api` y retriever nativo de Qdrant.
- `src/graph/`: grafo LangGraph híbrido (Copiloto y Simulación Autónoma con bloqueo HITL).
- `src/api/`: aplicación FastAPI (`:8001`) con streaming SSE, diagnóstico y aprobación de órdenes de trabajo.

## Ejecución local de pruebas

```bash
cd assistant
uv sync
PYTHONPATH=. uv run pytest -q
```
