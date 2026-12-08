# FactorIA Assistant (`assistant-api`)

Servicio desacoplado de inteligencia artificial para **FactorIA**:

- `src/config/`: configuración tipada desde variables de entorno (`.env`).
- `src/schemas/`: contratos Pydantic compartidos (`WorkOrder`, modos de operación, peticiones/respuestas HTTP).
- `src/prompts/`: capa dedicada de plantillas y formateo de contexto para el Copiloto.
- `src/ingestion/`: pipeline de carga e indexación idempotente en Qdrant (`UUIDv5` + `payload indexes`).
- `src/retrieval/`: cliente HTTP hacia `plant-api` (`HttpPlantClient`) y retriever nativo de Qdrant (`QdrantKnowledgeRetriever`).
- `src/graph/`: Router determinista SQL/RAG (`router.py`) y grafo LangGraph del Copiloto con streaming SSE (`copilot.py`).
- `src/api/`: aplicación FastAPI (`:8001`) con `POST /assistant/chat/stream` (SSE), `/health` y conmutación de modo.

## Ingesta del catálogo en Qdrant

`src/ingestion/` indexa `catalogo_completo_alarmas.json` en la colección `factoria_alarms_kb`:

- `catalog.py`: lee el catálogo y construye, por ficha, el texto que se vectoriza, el payload (ficha completa, `sensor_type` y `content_hash`) y el identificador UUIDv5 derivado de `alarm_id`.
- `embeddings.py`: vectorizador de OpenAI (`EMBEDDING_MODEL`, `OPENAI_API_KEY`). Las pruebas usan un vectorizador sustituto con la misma firma.
- `store.py`: crea la colección (distancia coseno), los índices de payload y hace `upsert` de los puntos.
- `pipeline.py`: vectoriza solo las fichas nuevas o con `content_hash` distinto y devuelve el resumen `created` / `updated` / `unchanged`.
- `__main__.py`: punto de entrada (`python -m src.ingestion`).

En Docker Compose la ejecuta el servicio `ingestor`. Desde el host:

```bash
cd assistant
QDRANT_URL=http://localhost:6333 PYTHONPATH=. uv run python -m src.ingestion
```

La configuración se lee de las variables de entorno y de `../.env` y `.env`, en ese orden. `ALARM_CATALOG_PATH` permite cambiar la ruta del catálogo; por defecto es `../data/alarm_catalogs/catalogo_completo_alarmas.json`.

## Ejecución local de pruebas

```bash
cd assistant
uv sync
PYTHONPATH=. uv run pytest -q
```
