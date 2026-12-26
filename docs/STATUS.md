# Estado Actual del Proyecto (`STATUS.md`)

> **Última actualización:** `2026-12-08`  
> **Fase activa:** **Fase 2 y Fase 3 en paralelo (Sprint 2A — Datos Ricos, Qdrant y Núcleo LangGraph)**  
> **Rama base `main`:** `bc78d48` (PR #15 mergeada; `JUP-08` completada)  
> **Próximo hito:** **Martes `2026-12-22`** — Integración Backend (`plant-api` + Qdrant + `assistant-api`)

---

## 1. Decisiones Arquitectónicas Aprobadas (`2026-11-26`)

Quedan aprobados los **5 ADRs fundacionales** y definida la arquitectura completa en [ARQUITECTURA.md](ARQUITECTURA.md) y [BACKLOG.md](BACKLOG.md):

1. **Producto Híbrido:** Copiloto Humano (chat/HMI con confirmación humana) + Modo Simulación Autónoma Multiagente (despacho de órdenes de trabajo según perfil `OPERATOR`, `MAINTENANCE`, `AUTOMATION`, `QUALITY`, `IT_SERIALIZATION`).
2. **Alcance de Datos MVP:** **Solo Máquinas y Averías** (5 máquinas, 81 sensores y las **165 fichas técnicas completas** del catálogo enriquecido). Producción (**MES**) y Almacén/Pedidos (**SAP**) quedan documentados como *Trabajo Futuro*.
3. **Seguridad (*Human-in-the-Loop*):** El modo Copiloto siempre exige confirmación humana antes de resolver. En Simulación Autónoma, los subagentes auto-resuelven `ERROR` normales, pero en **`CRITICAL_ERROR` bloquean el cierre y esperan aprobación humana**.
4. **Arquitectura ([ADR-001](adr/ADR-001-arquitectura-integracion-ia.md)):** Monorepo en `factorIA` con servicios desacoplados en un único `docker-compose.yml` (`db`, `qdrant`, `migrator`, `simulator`, `plant-api`, `assistant-api`, `frontend`).
5. **Base Vectorial ([ADR-002](adr/ADR-002-bd-vectorial-y-modelo-conocimiento.md)):** **Qdrant** en Docker Compose (SDK nativo, `payload indexes`, UUIDv5 idempotente, dashboard `:6333/dashboard`) + Router explícito **PostgreSQL (código exacto) vs Qdrant (síntoma libre)**.
6. **Modelos y Agentes ([ADR-003](adr/ADR-003-agente-herramientas-y-seguridad-hitl.md)):** **LLM + Embeddings por API** (`.env`) + **LangGraph** (grafo de estados con `interrupt` nativo para pausa HITL).
7. **Interfaz ([ADR-004](adr/ADR-004-hmi-interfaz-y-tiempo-real.md)):** **React + TypeScript + Tailwind (Vite)** con estética FactorIA (HMI en vivo de las 5 máquinas, subagentes, chat SSE y aprobación `CRITICAL_ERROR`).
8. **Seguimiento en Código ([ADR-005](adr/ADR-005-documentacion-y-seguimiento-en-codigo.md)):** Metodología *Docs-as-Code* versionando arquitectura, ADRs, roadmap, backlog, estado y diagramas SVG en `factorIA/docs/`.
9. **Hito 1 (`01 Dic`, cerrado el `28 Nov`):** Paquete documental/arquitectónico completo, limpieza del repositorio, CI con Ruff en `0` errores, servicio `migrator`, catálogo rico en PostgreSQL (`JUP-04`..`JUP-06`) y esqueleto `assistant/` inicializado.

---

## 2. Estado Técnico Actual de `factorIA`

| Aspecto | Estado Verificado (`2026-12-08`) |
| :--- | :--- |
| **Repositorio remoto** | `git@github.com:TFM-JUPITER-ASISTENTE-INDUSTRIAL/factoria.git` |
| **Rama base `main`** | `bc78d48` (*Merge PR #15 `feat/assistant-langgraph-copilot`*) |
| **Tests unitarios** | **43/43 pasando** en raíz + **29/29 pasando** en `assistant/` (`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=. uv run pytest -q`) |
| **Calidad / CI** | Ruff `0` errores en raíz y `assistant/`; CI activo con jobs `tests`, `assistant-tests` y `lint` (PR #5 y PR #7). |
| **Esquema BD / Alembic** | PostgreSQL 16 + SQLAlchemy 2.0, head `66497a22d88f` (ficha técnica enriquecida en `alarm_definitions`), aplicado por el servicio `migrator` |
| **Datos maestros actuales** | 5 máquinas, 5 PLCs, 81 sensores y 165 definiciones con la ficha técnica enriquecida (seguridad, LOTO, resolución, reset, validación, perfil y tiempo estimado), expuesta en `GET /alarm-definitions` |
| **Base vectorial (Qdrant)** | `qdrant/qdrant:v1.20.2` en Compose con healthcheck y volumen persistente. Colección `factoria_alarms_kb` con las 165 fichas (UUIDv5, 1536 dimensiones, coseno) e índices de payload sobre `machine_id`, `alarm_code`, `sensor_type`, `severity`, `required_profile` y `loto_required`, cargada por el servicio `ingestor` (`JUP-07`). |
| **Servicio `assistant-api`** | Servicio `assistant-api` (`:8001`) integrado en Compose, con capa de recuperación (`HttpPlantClient` + `QdrantKnowledgeRetriever`), Router SQL/RAG agnóstico, prompts en `assistant/src/prompts/`, grafo LangGraph Copiloto SSE (`JUP-08`) y flujo Simulación Autónoma HITL con `MemorySaver`/`interrupt()` (`JUP-09`; mejora futura: migrar a checkpointer persistente). |
| **Higiene del repositorio** | `monitoring_log.json` eliminado e ignorado en `.gitignore`; `src/api/__init__.py` y `src/api/routes/__init__.py` versionados. |

---

## 3. Documentación Compartida de Referencia (Google Drive del Equipo)

- Carpeta compartida de activos pesados y catálogos originales: contiene `Documento_MVP_Asistente_Industrial_GenAI_v2.pdf`, `Júpiter_Agentic_Orchestration.pdf` y los catálogos enriquecidos `.json`/`.md` de las 165 alarmas en `Documentación Alarmas/`.

---

## 4. Siguientes Acciones Inmediatas (Sprint 2A)

1. **`JUP-07` (Luis — completada, PR #13):** Servicios `qdrant` e `ingestor` en Compose e ingesta idempotente en `assistant/src/ingestion/`; la colección `factoria_alarms_kb` queda disponible para el retriever de `JUP-08`.
2. **`JUP-08` (Daniel — completada, PR #15):** Cliente `plant-api`, retriever Qdrant, Router SQL/RAG, prompts desacoplados, Copiloto SSE y colección Postman integrados en `main`.
3. **`JUP-09` (Daniel — implementada en `feat/assistant-autonomous-hitl`):** Grafo LangGraph de Simulación Autónoma con subagentes por perfil, `interrupt()` obligatorio en `CRITICAL_ERROR` y endpoints `diagnose`, `work-orders`, `approve` y `autonomy/tick`.
4. **`JUP-10` (Nitin — siguiente):** Añadir logging estructurado JSON (`trace_id`, `mode`, `alarm_code`, `latency_ms`, `token_usage`) en `assistant-api` y preparar el banco de casos para `JUP-16`.

> **Vista gráfica del backlog:** [backlog-estado-proyecto.svg](diagrams/backlog-estado-proyecto.svg)  
> **Cronograma de tareas pendientes:** [cronograma-tareas-pendientes.svg](diagrams/cronograma-tareas-pendientes.svg)
