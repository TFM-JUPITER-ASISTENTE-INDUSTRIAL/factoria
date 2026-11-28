# Estado Actual del Proyecto (`STATUS.md`)

> **Última actualización:** `2026-11-28`  
> **Fase activa:** **Fase 1 — Arquitectura Objetivo, ADRs y Sprint Hito 1**  
> **Rama de trabajo:** `docs/arquitectura-objetivo-adrs` (sobre `main` `0517f98`)  
> **Próximo hito:** **Martes `2026-12-01`** — Cierre Hito 1 (Arquitectura, Calidad CI y Reparto)

---

## 1. Decisiones Arquitectónicas Aprobadas (`2026-11-26`)

Quedan aprobados los **5 ADRs fundacionales** y definida la arquitectura completa en [ARQUITECTURA.md](ARQUITECTURA.md) y [BACKLOG.md](BACKLOG.md):

1. **Producto Híbrido:** Copiloto Humano (chat/HMI con confirmación humana) + Modo Simulación Autónoma Multiagente (despacho de órdenes de trabajo según perfil `OPERATOR`, `MAINTENANCE`, `AUTOMATION`, `QUALITY`).
2. **Alcance de Datos MVP:** **Solo Máquinas y Averías** (5 máquinas, 81 sensores y las **165 fichas técnicas completas** del catálogo enriquecido). Producción (**MES**) y Almacén/Pedidos (**SAP**) quedan documentados como *Trabajo Futuro*.
3. **Seguridad (*Human-in-the-Loop*):** El modo Copiloto siempre exige confirmación humana antes de resolver. En Simulación Autónoma, los subagentes auto-resuelven `ERROR` normales, pero en **`CRITICAL_ERROR` bloquean el cierre y esperan aprobación humana**.
4. **Arquitectura ([ADR-001](adr/ADR-001-arquitectura-integracion-ia.md)):** Monorepo en `factorIA` con servicios desacoplados en un único `docker-compose.yml` (`db`, `qdrant`, `migrator`, `simulator`, `plant-api`, `assistant-api`, `frontend`).
5. **Base Vectorial ([ADR-002](adr/ADR-002-bd-vectorial-y-modelo-conocimiento.md)):** **Qdrant** en Docker Compose (SDK nativo, `payload indexes`, UUIDv5 idempotente, dashboard `:6333/dashboard`) + Router explícito **PostgreSQL (código exacto) vs Qdrant (síntoma libre)**.
6. **Modelos y Agentes ([ADR-003](adr/ADR-003-agente-herramientas-y-seguridad-hitl.md)):** **LLM + Embeddings por API** (`.env`) + **LangGraph** (grafo de estados con `interrupt` nativo para pausa HITL).
7. **Interfaz ([ADR-004](adr/ADR-004-hmi-interfaz-y-tiempo-real.md)):** **React + TypeScript + Tailwind (Vite)** con estética FactorIA (HMI en vivo de las 5 máquinas, subagentes, chat SSE y aprobación `CRITICAL_ERROR`).
8. **Seguimiento en Código ([ADR-005](adr/ADR-005-documentacion-y-seguimiento-en-codigo.md)):** Metodología *Docs-as-Code* versionando arquitectura, ADRs, roadmap, backlog, estado y diagramas SVG en `factorIA/docs/`.
9. **Objetivo Hito 1 (`01 Dic`):** Paquete documental/arquitectónico completo + limpieza del repositorio e integración del PR de Ruff (`origin/feature/ci-ruff`). La implementación de Qdrant y la capa de IA arranca en paralelo el `02 Dic`.

---

## 2. Estado Técnico Actual de `factorIA`

| Aspecto | Estado Verificado (`2026-11-26`) |
| :--- | :--- |
| **Repositorio remoto** | `git@github.com:TFM-JUPITER-ASISTENTE-INDUSTRIAL/factoria.git` |
| **Rama base `main`** | `0517f98` (`2026-10-20`, *Merge PR #4 `feature/introducir-datos-maestros`*) |
| **Tests unitarios** | **43/43 pasando** (`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=. uv run pytest -q`), verificado el `2026-11-28` |
| **Esquema BD / Alembic** | PostgreSQL 16 + SQLAlchemy 2.0, head `66497a22d88f` (ficha técnica enriquecida en `alarm_definitions`), aplicado por el servicio `migrator` |
| **Datos maestros actuales** | 5 máquinas, 5 PLCs, 81 sensores y 165 definiciones con la ficha técnica enriquecida (seguridad, LOTO, resolución, reset, validación, perfil y tiempo estimado), expuesta en `GET /alarm-definitions` |
| **Rama remota `origin/feature/ci-ruff`** | Revisada (`d68fdf1`, Nitin): añade job `lint` con `ruff==0.17.3 --exit-zero` y `ruff.toml`. Sobre `main` reporta **`27` avisos** (`24` auto-fixables + `3` `B904`). |
| **Higiene del repositorio** | `monitoring_log.json` eliminado e ignorado en `.gitignore`; `src/api/__init__.py` y `src/api/routes/__init__.py` versionados. |

---

## 3. Documentación Compartida de Referencia (Google Drive del Equipo)

- Carpeta compartida de activos pesados y catálogos originales: contiene `Documento_MVP_Asistente_Industrial_GenAI_v2.pdf`, `Júpiter_Agentic_Orchestration.pdf` y los catálogos enriquecidos `.json`/`.md` de las 165 alarmas en `Documentación Alarmas/`.

---

## 4. Siguientes Acciones Inmediatas (antes del `01 Dic`)

1. Mergear `docs/arquitectura-objetivo-adrs` a `main`.
2. Aprobar y mergear `origin/feature/ci-ruff` (añadiendo `ruff==0.17.3` a `[dependency-groups] dev` en `pyproject.toml`) y corregir los 27 avisos en un PR aparte.
3. Validar en equipo el reparto de tareas de [BACKLOG.md](BACKLOG.md) y arrancar Sprints 2A/3 el `02 Dic`.
