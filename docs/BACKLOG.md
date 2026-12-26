# Backlog y Reparto del Equipo — FactorIA

> **Propósito:** Desglose de trabajo en tareas pequeñas y verificables para los 3 integrantes del equipo de ingeniería (**Daniel Aguilera, Luis Torres y Nitin Babani**), manteniendo la trazabilidad clara de autoría por módulo.

---

## 1. Mapa de Responsabilidades del Equipo

| Integrante | Rol / Foco Principal | Módulos de Responsabilidad |
| :--- | :--- | :--- |
| **Daniel Aguilera** | **Arquitecto de Software & Orquestación IA + HMI** | ADRs (`ADR-001`..`ADR-005`), contratos HTTP/Pydantic, `assistant-api` (grafo **LangGraph** híbrido + **guardrail HITL** + **streaming SSE**), `frontend/` (React + TS + Tailwind), revisión de PRs e integración en AWS. |
| **Luis Torres** | **Core de Planta, Persistencia & Base Vectorial (Qdrant)** | Incorporación del catálogo rico JSON/CSV en `factorIA`, migración Alembic para campos operativos/seguridad, ampliación de `AlarmDefinition` y endpoints de `plant-api`, servicio `migrator` desacoplado en Compose, servicio `qdrant` y pipeline de ingesta idempotente (`UUIDv5` + `payload indexes`). |
| **Nitin Babani** | **CI/Calidad, Observabilidad, Testing E2E & Evaluación Empírica** | CI con Ruff (`feature/ci-ruff` + limpieza), observabilidad/logging JSON (`assistant-api`), suite de integración E2E (`plant-api` + `qdrant` + `assistant-api`), batería de evaluación RAG/guardrails (recall, MRR, latencia, costes) y apoyo en Frontend/AWS. |

> *Nota:* En `frontend/` (Sprint 2B) se coordinarán componentes entre los tres según disponibilidad tras la integración backend del `22 Dic`.

---

## 2. Backlog por Sprints

### Sprint 1 — Arquitectura, Higiene y CI (`2026-11-26 → 2026-12-01` · Hito 1)

| ID | Tarea | Owner | Rama sugerida | Criterios de Aceptación | Estado |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `JUP-01` | Cerrar `ADR-001`..`ADR-005`, `ARQUITECTURA.md`, `ROADMAP.md` y `BACKLOG.md` dentro de `factorIA/docs/`. | Daniel | `docs/arquitectura-objetivo-adrs` | Los 5 ADRs figuran como `Aceptado`; diagramas SVG y contratos listos antes del `01 Dic`. | Completado |
| `JUP-02` | Limpiar archivos locales *untracked* (`monitoring_log.json` a `.gitignore`, versionar `__init__.py` de `src/api`). | Daniel | `docs/arquitectura-objetivo-adrs` | `git status` limpio y `34/34` tests pasando. | Completado |
| `JUP-03` | Revisar y mergear PR `origin/feature/ci-ruff` (Nitin) + añadir `ruff==0.17.3` en `pyproject.toml` + limpiar los 27 avisos de `main`. | Nitin / Daniel | `feature/ci-ruff` → `fix/ruff-cleanup` | `uv run ruff check .` devuelve `0` errores y CI puede quitar `--exit-zero`. | Completado |

---

### Sprint 2A — Datos Ricos, Qdrant y Núcleo LangGraph (`2026-12-02 → 2026-12-22`)

| ID | Tarea | Owner | Rama sugerida | Criterios de Aceptación | Estado |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `JUP-04` | Desacoplar servicio `migrator` en `docker-compose.yml` para que `simulator` no ejecute DDL/seed. | Luis | `feat/compose-migrator` | `docker compose up` ejecuta `migrator` (`exit 0`) antes de arrancar `simulator` y `plant-api`. | Completado |
| `JUP-05` | Versionar el catálogo rico de las 165 fichas en `data/alarm_catalogs/` (desde el catálogo JSON consolidado en Google Drive del equipo: `catalogo_completo_alarmas.json`). | Luis | `feat/rich-alarm-catalog` | Archivo validado con 165 registros y 100% de correspondencia con los 5 CSV. | Completado |
| `JUP-06` | Migración Alembic + ampliación de `AlarmDefinition`, importador y endpoint `GET /alarm-definitions` con campos de seguridad, pasos, reset, validación, LOTO y perfil. | Luis | `feat/rich-alarm-definitions` | Nueva migración aplica limpia en Postgres; API devuelve todos los campos; tests unitarios ampliados y en verde. | Completado |
| `JUP-07` | Levantar servicio `qdrant` en `docker-compose.yml` + implementar `assistant/src/ingestion/` (ingesta idempotente UUIDv5 con `payload indexes`) sobre el esqueleto `assistant/` de `JUP-08`. | Luis | `feat/qdrant-ingestion` | `165` puntos indexados en colección `factoria_alarms_kb`, visibles en `:6333/dashboard`; segunda ejecución actualiza `0` duplicados; búsquedas filtradas probadas. | Completado |
| `JUP-08` | Inicializar esqueleto `assistant/` (`Dockerfile`, `pyproject.toml`, contratos Pydantic e interfaces para trabajar en paralelo desde el `02 Dic`) + `assistant-api` (FastAPI), cliente `plant-api`, retriever SDK nativo Qdrant, Router SQL/RAG y flujo **Copiloto (SSE)**. | Daniel | `feat/assistant-langgraph-copilot` | Arranque desde `02 Dic` con dobles; integración real el `22 Dic`; consulta libre devuelve stream SSE con diagnóstico, seguridad LOTO y confirmación previa a `PATCH /alarms/{id}/resolve`. | Completado |
| `JUP-09` | Implementar flujo **Simulación Autónoma (LangGraph)** con subagentes por perfil e `interrupt()` obligatorio para `CRITICAL_ERROR` (`WorkOrder` `PENDING_APPROVAL`). | Daniel | `feat/assistant-autonomous-hitl` | `ERROR` se auto-resuelve con traza; `CRITICAL_ERROR` pausa el grafo hasta `POST /assistant/work-orders/{id}/approve`. | En revisión |
| `JUP-10` | Añadir logging estructurado JSON (`trace_id`, `mode`, `alarm_code`, `latency_ms`, `token_usage`) en `assistant-api` en paralelo durante Sprint 2A junto a la preparación del banco de casos de `JUP-16`. | Nitin / Daniel | `feat/assistant-observability` | Logs legibles en Docker con trazabilidad completa por diagnóstico y orden de trabajo. | Pendiente |

---

### Sprint 2B — Frontend HMI, Integración E2E y Despliegue Cloud AWS (`2026-12-23 → 2027-01-19` · Hito 2)

| ID | Tarea | Owner | Rama sugerida | Criterios de Aceptación | Estado |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `JUP-11` | Scaffold de `frontend/` (React + TypeScript + Tailwind + Vite) con paleta FactorIA y Dockerfile multi-stage en Compose. | Daniel | `feat/frontend-hmi-base` | SPA levanta en Docker Compose y muestra estado real de las 5 máquinas desde `plant-api`. | Completado |
| `JUP-12` | Vista de **Centro de Orquestación**: selector `Copiloto / Simulación Autónoma`, tarjetas de subagentes despachados y bandeja HITL para aprobar/rechazar `CRITICAL_ERROR`. | Daniel / Luis | `feat/frontend-work-orders` | En vivo se ve auto-reparar un `ERROR` y frenar un `CRITICAL_ERROR` hasta pulsar **Aprobar**. | Pendiente |
| `JUP-13` | Panel de **Chat Copiloto SSE** con visualización de fuentes, perfil requerido y checklist de seguridad/reset. | Daniel / Nitin | `feat/frontend-copilot-chat` | Streaming fluido palabra por palabra en pantalla con citas y botón de confirmación. | Pendiente |
| `JUP-14` | Suite de pruebas E2E (`plant-api` + `qdrant` + `assistant-api`) validando flujo Copiloto, auto-resolución `ERROR` y bloqueo `CRITICAL_ERROR`. | Nitin / Luis | `test/e2e-integration` | Suite E2E reproducible en CI / local verificando los 3 escenarios principales. | Pendiente |
| `JUP-15` | Despliegue funcional del stack completo en **AWS** con scripts e infraestructura reproducible. | Daniel / Luis / Nitin | `infra/aws-deploy` | Entorno accesible en AWS con scripts/guía reproducible listos para el `19 Ene`. | Pendiente |

---

### Sprint 3 — Evaluación Empírica, Documentación Final y Release v1.0 (`2027-01-20 → 2027-02-16`)

| ID | Tarea | Owner | Rama sugerida | Criterios de Aceptación |
| :--- | :--- | :--- | :--- | :--- |
| `JUP-16` | Batería de evaluación empírica RAG + Guardrails (Recall@K, MRR, 0% fugas HITL en `CRITICAL_ERROR`, latencia p95 y coste por incidencia). | Nitin | `feat/eval-benchmark` | Reporte reproducible en `docs/` con métricas reales de calidad, seguridad y coste. |
| `JUP-17` | Redacción de documentación técnica consolidada del producto (`≤ 20 páginas`: negocio, arquitectura, IA, DevOps, evaluación y autoría por módulo). | Todos | `docs/memoria-arquitectura` | Documento cerrado antes del **Code Freeze (`09 Feb`)**. |
| `JUP-18` | Vídeo demo del producto (`5–10 min`) + preparación de presentación ejecutiva (`10–20 min` repartidos entre los 3). | Todos | — | Ensayo técnico validado el `09 Feb`; Release `v1.0` el **`16 Feb 2027`**. |
