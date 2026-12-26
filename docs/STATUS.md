# Estado Actual del Proyecto (`STATUS.md`)

> **Última actualización:** `2026-12-26`  
> **Fase activa:** **Fase 4 (Sprint 2B — Frontend HMI, Integración E2E y AWS)** en paralelo con cierre de Sprint 2A  
> **Rama base `main`:** `f714856` (PR #16 mergeada; `JUP-09` completada)
> **Próximo hito:** **Martes `2027-01-19`** — Hito 2: MVP Integrado + AWS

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

| Aspecto | Estado Verificado (`2026-12-26`) |
| :--- | :--- |
| **Repositorio remoto** | `git@github.com:TFM-JUPITER-ASISTENTE-INDUSTRIAL/factoria.git` |
| **Rama base `main`** | `f714856` (*Merge PR #16 `feat/assistant-autonomous-hitl`*) |
| **Tests unitarios** | **43/43 pasando** en raíz + **29/29 pasando** en `assistant/` + **7/7 pasando** en `frontend/` (Vitest) |
| **Calidad / CI** | Ruff `0` errores en raíz y `assistant/`; CI activo con jobs `tests`, `assistant-tests`, `lint` y `frontend-build`. |
| **Esquema BD / Alembic** | PostgreSQL 16 + SQLAlchemy 2.0, head `66497a22d88f` (ficha técnica enriquecida en `alarm_definitions`), aplicado por el servicio `migrator` |
| **Datos maestros actuales** | 5 máquinas, 5 PLCs, 81 sensores y 165 definiciones con la ficha técnica enriquecida (seguridad, LOTO, resolución, reset, validación, perfil y tiempo estimado), expuesta en `GET /alarm-definitions` |
| **Base vectorial (Qdrant)** | `qdrant/qdrant:v1.20.2` en Compose con healthcheck y volumen persistente. Colección `factoria_alarms_kb` con las 165 fichas (UUIDv5, 1536 dimensiones, coseno) e índices de payload sobre `machine_id`, `alarm_code`, `sensor_type`, `severity`, `required_profile` y `loto_required`, cargada por el servicio `ingestor` (`JUP-07`). |
| **Servicio `assistant-api`** | Servicio `assistant-api` (`:8001`) integrado en Compose, con capa de recuperación (`HttpPlantClient` + `QdrantKnowledgeRetriever`), Router SQL/RAG agnóstico, prompts en `assistant/src/prompts/`, grafo LangGraph Copiloto SSE (`JUP-08`) y flujo Simulación Autónoma HITL con `MemorySaver`/`interrupt()` (`JUP-09`; mejora futura: migrar a checkpointer persistente). |
| **Servicio `frontend` (HMI)** | SPA en React + TypeScript + Tailwind CSS (Vite) servida con Nginx multi-stage en `:3000` (`JUP-11`). Proxy inverso `/api/plant/` y `/api/assistant/` (sin buffering SSE). Zona 1 operativa con línea de 5 máquinas en vivo, estado derivado `CRITICAL_ERROR` y panel de detalle; slots listos para `JUP-12` y `JUP-13`. |
| **Higiene del repositorio** | `monitoring_log.json` eliminado e ignorado en `.gitignore`; `src/api/__init__.py` y `src/api/routes/__init__.py` versionados. |

---

## 3. Documentación Compartida de Referencia (Google Drive del Equipo)

- Carpeta compartida de activos pesados y catálogos originales: contiene `Documento_MVP_Asistente_Industrial_GenAI_v2.pdf`, `Júpiter_Agentic_Orchestration.pdf` y los catálogos enriquecidos `.json`/`.md` de las 165 alarmas en `Documentación Alarmas/`.

---

## 4. Siguientes Acciones Inmediatas

1. **`JUP-08` (Daniel — completada, PR #15):** Capa de recuperación, Router SQL/RAG, prompts desacoplados y Copiloto SSE integrados en `main` (`bc78d48`).
2. **`JUP-09` (Daniel — completada, PR #16):** Grafo LangGraph de Simulación Autónoma con subagentes por perfil e `interrupt()` obligatorio en `CRITICAL_ERROR`, integrado en `main` (`f714856`).
3. **`JUP-11` (Daniel — implementada en `feat/frontend-hmi-base`, PR #17):** Scaffold de `frontend/` (React + TS + Tailwind + Vite + Nginx multi-stage), línea de 5 máquinas en vivo con `plant-api`, Vitest y job `frontend-build` en CI.
4. **`JUP-10` (Nitin / Daniel — pendiente):** Logging estructurado JSON (`trace_id`, `mode`, `alarm_code`, `latency_ms`, `token_usage`) en `assistant-api` y banco de casos para `JUP-16`.
5. **`JUP-12` y `JUP-13` (Sprint 2B):** Sustituir los placeholders de Zona 2 (Centro de Orquestación / HITL) y Zona 3 (Chat Copiloto SSE) tras integrar las PR #16 y #17.

> **Vista gráfica del backlog:** [backlog-estado-proyecto.svg](diagrams/backlog-estado-proyecto.svg)  
> **Cronograma de tareas pendientes:** [cronograma-tareas-pendientes.svg](diagrams/cronograma-tareas-pendientes.svg)
