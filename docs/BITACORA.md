# Bitácora del Proyecto — FactorIA

> Registro cronológico inverso (lo más reciente arriba).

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
