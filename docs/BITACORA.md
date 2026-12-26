# Bitácora del Proyecto — FactorIA

> Registro cronológico inverso (lo más reciente arriba).

---

## `2026-12-26` — Scaffold del Frontend HMI con React, TypeScript, Tailwind y Nginx (`JUP-11`)

### Resumen de trabajo realizado
1. **Base de `frontend/` (`React 19`, `TypeScript`, `Tailwind v4`, `Vite 6`, `Vitest`):**
   - Creada la estructura desacoplada `types/` → `api/` → `hooks/` → `utils/` → `components/` con paleta oficial FactorIA (`#0B1220`, `#0F172A`, `#1463FF`, `#00D4FF`, `#FF8A00`).
   - Implementados los contratos espejo de `plant-api` (`AlarmStatus = "ACTIVE" | "SOLVED"`), `plantClient.ts` y `usePlantLive.ts` (refresco en paralelo cada `5s` con `AbortController`, pausa/reanudación, recarga manual y degradación elegante si `plant-api` no responde).
   - Añadida lógica pura en `src/utils/plantStatus.ts` para ordenar las 5 máquinas según el flujo físico de línea y derivar el estado visual `CRITICAL_ERROR` a partir de las alarmas activas.
2. **Layout HMI en 3 zonas con navegación por Topbar (`ADR-004`):**
   - `HeaderBar` compacta con KPIs de `/status`, estado de enlace, controles y pestañas para cambiar entre **Planta en Vivo**, **Orquestación · HITL** (`JUP-12`) y **Copiloto IA** (`JUP-13`) sin scroll global en desktop (`lg:h-screen lg:overflow-hidden`).
   - **Planta en Vivo:** `ProductionLine` (5 estaciones en serie) y `MachineDetailPanel` ocupando el alto restante con scroll interno para alarmas activas (priorizando críticas) y tabla de sensores.
   - **Orquestación y Copiloto:** placeholders desacoplados listos para `JUP-12` y `JUP-13`.
3. **Contenedor multi-stage, Nginx proxy y CI:**
   - `frontend/Dockerfile` (`node:22-alpine` → `nginx:1.27-alpine`) y `frontend/nginx.conf` con proxy inverso `/api/plant/` → `api:8000` y `/api/assistant/` → `assistant-api:8001` (`proxy_buffering off` para SSE), reflejado en `vite.config.ts` para desarrollo local.
   - Servicio `frontend` (`3000:80`) integrado en `docker-compose.yml` y job `frontend-build` (`npm ci`, `typecheck`, `test`, `build`) añadido en `.github/workflows/ci.yml`.
4. **Verificación:**
   - `npm run typecheck`, `npm test` (`7/7` tests en Vitest) y `npm run build` en verde; `pytest` raíz (`43/43`) y `ruff check .` sin regresiones.

## `2026-12-08` — Simulación Autónoma LangGraph y Guardrail HITL en `assistant-api` (`JUP-09`)

### Resumen de trabajo realizado
1. **Grafo autónomo con `MemorySaver` e `interrupt()` (`assistant/src/graph/autonomous.py`):**
   - Implementado `AutonomousOrchestrator` sobre `StateGraph` con checkpointer `MemorySaver` y almacén `InMemoryWorkOrderStore` (`WorkOrderStore` Protocol).
   - Nodos deterministas: `fetch_alarm_context` (lookup exacto vía `plant-api` sin RAG), `dispatch_subagent` (asignación de perfil técnico, pasos LOTO y plan de acción desde la ficha de PostgreSQL), `safety_gate_hitl` (guardrail en código que auto-resuelve `ERROR` en modo `AUTONOMOUS` y pausa con `interrupt()` en `CRITICAL_ERROR` o modo `COPILOT`), `execute_resolution` (`PATCH /alarms/{id}/resolve`) y `reject_work_order`.
2. **Contratos y API (`assistant/src/schemas/contracts.py` y `assistant/src/api/main.py`):**
   - Ampliado `WorkOrder` con `subagent_trace`, `reviewer_note` y `resolved_at`, y añadido `AutonomyTickResponse`.
   - Implementados `POST /assistant/diagnose/{alarm_id}`, `GET /assistant/work-orders` (con filtro `?status=`), `POST /assistant/work-orders/{work_order_id}/approve` y `POST /assistant/autonomy/tick`.
3. **Verificación:**
   - 8 tests nuevos (`test_graph_autonomous.py` y `test_api_autonomous.py`) cubriendo auto-resolución, pausa/reanudación HITL, rechazo sin cierre en planta, modo `COPILOT` y barrido `/autonomy/tick`; la suite de `assistant/` pasa a `29/29` con `ruff check .` en `0` errores.
4. **Mejora futura anotada:**
   - Migrar el checkpointer `MemorySaver` y `InMemoryWorkOrderStore` a una alternativa persistente (`PostgresSaver` o `SqliteSaver` + tabla de órdenes en PostgreSQL) para conservar hilos HITL pausados tras reinicios de `assistant-api`.
---

## `2026-12-08` — Capa de recuperación, Router SQL/RAG y Copiloto SSE en `assistant-api` (`JUP-08`)

### Resumen de trabajo realizado
1. **Capa `assistant/src/retrieval/`:**
   - Implementados los puertos `PlantClient` y `KnowledgeRetriever`, el cliente HTTP `HttpPlantClient` (`httpx`) contra `plant-api` (`/machines`, `/alarms`, `/alarm-definitions`, `/alarms/{id}/resolve`) y el recuperador `QdrantKnowledgeRetriever` sobre `qdrant-client` con pre-filtrado por `machine_id`, `severity`, `required_profile` y `loto_required`.
2. **Router SQL/RAG y prompts desacoplados (`assistant/src/graph/` y `assistant/src/prompts/`):**
   - `router.py`: enrutamiento determinista a `sql` cuando detecta un patrón estructural de código de alarma (`[A-Z]{2,6}-\d{3,6}`) y a `rag` para síntomas abiertos, sin prefijos ni nombres de máquina hardcodeados.
   - `prompts/copilot.py`: capa dedicada `CopilotPromptSet` para aislar los prompts del grafo LangGraph.
   - `copilot.py`: grafo `StateGraph` en LangGraph (`route` → `fetch_sql` | `search_rag` → `build_prompt` → `generate`) con carga dinámica y cacheada de alias desde `GET /machines` fusionada con `MACHINE_ALIASES` en configuración.
3. **API SSE y Docker Compose:**
   - Implementado `POST /assistant/chat/stream` en `assistant/src/api/main.py` emitiendo eventos SSE (`metadata`, `token`, `done`) con inicialización *lazy* de dependencias.
   - Añadido el servicio `assistant-api` (`:8001`) en `docker-compose.yml`.
4. **Verificación e integración:**
   - 13 tests nuevos (`test_retrieval.py`, `test_graph_copilot.py`, `test_api_copilot.py`) usando `httpx.MockTransport`, `QdrantClient(":memory:")` y dobles de LLM; la suite de `assistant/` pasa a `21/21` con `ruff check .` en `0` errores.
   - Incorporada la colección Postman (`postman/`) para pruebas manuales de `plant-api`, Qdrant y `assistant-api`; PR #15 validada y mergeada en `main` (`bc78d48`).

---

## `2026-11-30` — Base vectorial Qdrant e ingesta idempotente del catálogo (`JUP-07`)

### Resumen de trabajo realizado
1. **Infraestructura (`docker-compose.yml`):**
   - Servicio `qdrant` (`qdrant/qdrant:v1.20.2`, misma serie que `qdrant-client` 1.20) con volumen `qdrant_data`, puerto `6333` (API y dashboard) y healthcheck por TCP con `bash`, ya que la imagen no incluye `curl` ni `wget`.
   - Servicio `ingestor` de ejecución única, construido desde `assistant/`, que espera a `qdrant` (`service_healthy`), monta `data/alarm_catalogs/` en solo lectura y recibe `OPENAI_API_KEY` desde `.env`. Ningún servicio depende de él.
2. **Ingesta (`assistant/src/ingestion/`):**
   - `catalog.py` compone el texto que se vectoriza (nombre, máquina, componente, descripción, causas, `keywords` y pasos), el payload (ficha completa, `sensor_type` y `content_hash`) y el identificador UUIDv5 derivado de `alarm_id`.
   - `embeddings.py` encapsula el vectorizador de OpenAI (`text-embedding-3-small`, 1536 dimensiones); `store.py` crea la colección (coseno), los seis índices de payload y hace `upsert`; `pipeline.py` vectoriza solo las fichas nuevas o con `content_hash` distinto.
   - Configuración: `alarm_catalog_path` y lectura de `../.env` además de `.env` en `AssistantSettings`.
3. **Verificación:**
   - Primera ingesta: `created: 165`, `points_in_collection: 165`. Segunda ingesta, desde el host o desde el contenedor `ingestor`: `unchanged: 165` y ninguna llamada a OpenAI.
   - Búsqueda de *"hay un ruido raro en la empacadora"*: tres de los cuatro primeros resultados son de `ENCAJADORA-01`. Con filtro `machine_id = ENCAJADORA-01` y `loto_required = true` se devuelven solo esas alarmas (14 en total).
   - 6 pruebas nuevas en `assistant/tests/test_ingestion.py` con Qdrant en memoria y un vectorizador de prueba; `assistant/` pasa a 8 pruebas.
4. **Observaciones:**
   - Las puntuaciones de similitud ante consultas cortas están muy próximas entre sí; la calidad de recuperación se medirá en `JUP-16`.
   - El `Dockerfile` de `assistant/` no copia `uv.lock`, por lo que la imagen resuelve las dependencias en cada construcción. Se propone usar `uv sync --frozen --no-dev`.

---

## `2026-11-28` — Alineación de contratos en `assistant/` y cierre documental de Hito 1 (`JUP-03`, `JUP-06`, `JUP-08`)

### Resumen de trabajo realizado
1. **Contratos de `assistant-api` (`assistant/src/schemas/contracts.py`):**
   - Añadido el quinto perfil `IT_SERIALIZATION` a `TechnicalProfile` para cubrir las 20 alarmas del sistema de serialización presentes en `catalogo_completo_alarmas.json`.
   - Unificados los nombres de `WorkOrder` con el catálogo y PostgreSQL (`loto_required` y `estimated_downtime_minutes` en lugar de `requires_loto` y `estimated_downtime_min`), junto con su verificación en `assistant/tests/test_contracts.py`.
2. **Cierre de Hito 1 y sincronización documental:**
   - Actualizados `docs/STATUS.md`, `docs/BACKLOG.md` (`JUP-06` completada), `docs/ROADMAP.md` (Hito 1 y Fase 1B completados) y `docs/ARQUITECTURA.md` (perfil `IT_SERIALIZATION` y contrato `WorkOrder`).
   - Reflejada en la documentación la integración previa en `main` de Ruff en CI (`JUP-03`, PR #5 y PR #7) y del esqueleto inicial de `assistant/` (`JUP-08`, PR #8).

---

## `2026-11-28` — Ficha técnica enriquecida en PostgreSQL y `GET /alarm-definitions` (`JUP-06`)

### Resumen de trabajo realizado
1. **Esquema (`alarm_definitions`):**
   - Migración `66497a22d88f` (sobre `e83b6a912d04`) con nueve columnas opcionales: `description` (`text`), `probable_causes`, `immediate_safety_actions`, `resolution_steps`, `reset_conditions` y `restart_validation` (`varchar[]`), `required_profile` (`varchar`), `loto_required` (`boolean`) y `estimated_downtime_minutes` (`integer`). Se crean `nullable` para poder aplicarse sobre bases con definiciones ya existentes; el seed las rellena a continuación.
2. **Importador:**
   - Nueva función `load_rich_details`: lee `catalogo_completo_alarmas.json`, toma los nueve campos por `alarm_id` y detiene la importación si hay `alarm_id` duplicados o si el JSON y los CSV no contienen las mismas alarmas. Sin JSON, el importador conserva el comportamiento anterior.
   - `upsert_alarm_definition` incorpora esos campos a la comparación de cambios, de modo que la importación sigue siendo idempotente. El resumen del seed añade `rich_details`.
3. **API:** `AlarmDefinition`, `AlarmDefinitionRepository` y `AlarmDefinitionResponse` exponen los nueve campos en `GET /alarm-definitions`.
4. **Verificación:**
   - Base existente: `definitions_updated: 165` y `rich_details: 165`; segundo arranque con `definitions_unchanged: 165`.
   - Base vacía: aplica la cadena completa hasta `66497a22d88f` y crea las 165 definiciones ya enriquecidas; `downgrade` a `e83b6a912d04` sin errores.
   - En PostgreSQL, las 165 definiciones tienen descripción y dato de LOTO; 74 requieren LOTO y 20 el perfil `IT_SERIALIZATION`.
   - 5 pruebas nuevas (`tests/test_alarm_definition_rich_fields.py`); la suite pasa a `43`.
5. **Documentación:** `README.md`, `STATUS.md`, `ARQUITECTURA.md`, `ROADMAP.md` y `ADR-002` usan los nombres reales del catálogo (`loto_required`, `estimated_downtime_minutes`, `keywords`…). El contrato `WorkOrder` de `assistant-api` no cambia.

---

## `2026-11-28` — Catálogo rico de las 165 alarmas versionado (`JUP-05`)

### Resumen de trabajo realizado
1. **Catálogo rico en el repositorio:**
   - Añadido `data/alarm_catalogs/catalogo_completo_alarmas.json`, tomado de `Documentación Alarmas/Catalogo Línea Pontia/` en el Drive del equipo: 165 fichas con los 13 campos de los CSV y 17 campos adicionales (`description`, `trigger_condition`, `probable_causes`, impactos, `loto_required`, `escalation_required`, `estimated_downtime_minutes`, `keywords`, `rag_search_query`, entre otros).
   - El seed sigue leyendo solo `*.csv`; el JSON es la fuente para ampliar PostgreSQL (`JUP-06`) y para la ingesta en Qdrant (`JUP-07`).
2. **Validación automática (`tests/test_rich_alarm_catalog.py`):**
   - 4 pruebas: catálogo no vacío y sin `alarm_id` duplicados, mismas alarmas que los cinco CSV, coincidencia de los 13 campos comunes y presencia y tipo de los campos ricos. La suite pasa a `38` pruebas.
   - Resultado: 165 fichas, 100 % de correspondencia con los CSV y ningún campo vacío.
3. **Decisiones para `JUP-06`:**
   - Se persistirán en `alarm_definitions` nueve campos con los nombres del JSON: `description`, `probable_causes`, `immediate_safety_actions`, `resolution_steps`, `reset_conditions`, `restart_validation`, `required_profile`, `loto_required` y `estimated_downtime_minutes`. `keywords` y `rag_search_query` quedan para Qdrant.
   - El importador seguirá leyendo los CSV y tomará los campos ricos del JSON por `alarm_id`.
   - `required_profile` se guarda tal cual; 20 alarmas (11 de la serializadora, 6 de la estuchadora y 3 de la encajadora) requieren el perfil `IT_SERIALIZATION`, que se propone añadir a `TechnicalProfile` en `assistant/`.

---

## `2026-11-28` — Servicio `migrator` desacoplado en Docker Compose (`JUP-04`)

### Resumen de trabajo realizado
1. **Nuevo servicio `migrator` (`factoria_migrator`):**
   - Servicio de ejecución única (`restart: "no"`) que espera a `db` (`service_healthy`), ejecuta `alembic upgrade head` y el seed del catálogo, y termina con código `0`.
2. **`simulator` y `api` desacoplados de la inicialización:**
   - `simulator` ejecuta únicamente `main.py`; deja de aplicar migraciones y seed en cada arranque o reinicio (`restart: on-failure`).
   - Ambos servicios dependen de `migrator` con `service_completed_successfully`, eliminando la condición de carrera por la que `api` podía arrancar antes de que existiera el esquema. Si `migrator` falla, no se inician.
3. **Verificación en local:**
   - Arranque desde volumen vacío (`docker compose down -v && docker compose up --build -d`): `migrator` aplica las 7 migraciones hasta `e83b6a912d04`, importa `5` máquinas, `81` sensores y `165` definiciones, y termina en `Exited (0)` antes de que arranquen `simulator` y `api`.
   - Segundo arranque conservando el volumen: ninguna migración pendiente y seed con `definitions_unchanged: 165` (`0` creadas, `0` actualizadas).
4. **Documentación:** `README.md` actualizado (servicios, orden de arranque, logs y comandos manuales con `docker compose run --rm migrator`) y estado de `JUP-03` y `JUP-04` actualizado en `BACKLOG.md`.

---

## `2026-11-26` — Cierre de Arquitectura Objetivo, ADRs (`ADR-001`..`ADR-005`), Backlog y Revisión de CI Ruff

### Resumen de trabajo realizado
1. **Análisis de catálogos técnicos y documentación de referencia:**
   - Revisados `Documento_MVP_Asistente_Industrial_GenAI_v2.pdf`, `Júpiter_Agentic_Orchestration.pdf` y los catálogos enriquecidos `.json`/`.md` de `Documentación Alarmas/` (165 alarmas: 103 `CRITICAL_ERROR`, 62 `ERROR`, con causas probables, seguridad/LOTO, pasos de resolución, reset, validación, tiempo estimado y sinónimos).
2. **Definición de arquitectura objetivo (Fase 1):**
   - Acordado el **modelo híbrido** (Copiloto Humano + Simulación Autónoma Multiagente por perfil técnico) con alcance centrado en **Máquinas y Averías** (MES y SAP como *Trabajo Futuro*).
   - Establecida la política de seguridad *Human-in-the-Loop*: el Copiloto siempre pide confirmación antes de resolver; en Simulación Autónoma los subagentes resuelven `ERROR` normales y pausan `CRITICAL_ERROR` hasta aprobación humana.
   - Definido el **Router SQL vs RAG**: PostgreSQL para códigos exactos y alarmas del simulador; Qdrant exclusivamente para síntomas abiertos en lenguaje natural y manuales extensos.
   - Cerrados en `docs/adr/` los **5 ADRs fundacionales** (`ADR-001` a `ADR-005` en estado `Aceptado`): monorepo multi-servicio en `factorIA`, **Qdrant** (SDK nativo + `payload indexes` + UUIDv5) + campos clave en PostgreSQL, **LangGraph** + LLM/Embeddings por API, frontend **React + TypeScript + Tailwind (Vite)** con SSE, y **Docs-as-Code** en `factorIA/docs/` con diagramas SVG nativos.
   - Documentados los diagramas SVG (`docs/diagrams/*.svg`), glosario de siglas (`LOTO`, `HMI`, `MES`, `SAP`) y contratos en `docs/ARQUITECTURA.md`, además del reparto de trabajo en paralelo desde el `02 Dic` (`JUP-01` a `JUP-18`) en `docs/BACKLOG.md` y `docs/ROADMAP.md`.
3. **Revisión técnica de `factorIA` y rama `origin/feature/ci-ruff`:**
   - Verificada la suite actual sobre `main` (`0517f98`): **34/34 tests unitarios pasando (`0.34s`)**.
   - Validada localmente la configuración de `origin/feature/ci-ruff` (`d68fdf1`, `ruff==0.17.3`): detecta **27 avisos** sobre `main` (`16` `I001`, `3` `F401`, `2` `UP017`, `2` `UP045`, `1` `UP035` y `3` `B904`).
   - Revisados archivos locales pendientes: `monitoring_log.json` (log obsoleto de la v0) y `src/api/__init__.py` + `src/api/routes/__init__.py`.
4. **Planificación de hitos de producto:**
   - Fijados hitos de entrega: `2026-12-01` (Hito 1: Arquitectura y Calidad CI), `2027-01-19` (Hito 2: MVP integrado + AWS), `2027-02-09` (Hito 3: Code Freeze y validación E2E) y `2027-02-16` (Release `v1.0`).
