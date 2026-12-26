# Roadmap y Plan de Entregas — FactorIA

---

## 1. Hitos de Entrega del Proyecto (`Nov 2026 – Feb 2027`)

| Fecha | Hito | Estado | Objetivo / Entregable de Seguimiento |
| :--- | :--- | :---: | :--- |
| `2026-11-05` | Hito 0 — Base de Planta | Completado | Revisión inicial tras PR #4 (`factorIA` base + catálogo de 165 alarmas). |
| `2026-12-01` | **Hito 1 — Arquitectura & Calidad** | Completado (`2026-11-28`) | **Sprint 1:** 5 ADRs cerrados (`ADR-001`..`ADR-005`), `ARQUITECTURA.md` (diagramas SVG y contratos), `BACKLOG.md` repartido entre los 3, PR `feature/ci-ruff` revisado, Ruff en 0 errores e higiene Git. |
| `2027-01-19` | **Hito 2 — MVP Integrado + AWS** | Planificado | Postgres enriquecido + Qdrant (165 fichas ricas) + `assistant-api` (LangGraph Híbrido + HITL en `CRITICAL_ERROR`) + Frontend HMI React/TS/Tailwind (SSE) + despliegue en AWS. |
| `2027-02-09` | **Hito 3 — Code Freeze & Validación E2E** | Planificado | Evaluación empírica (RAG, guardrails, latencia, coste), observabilidad, cumplimiento AI Act / seguridad industrial y demo ensayada. |
| `2027-02-16` | **Release v1.0 — Presentación de Producto** | Objetivo final | Entrega completa de código, contenedores Docker, documentación técnica consolidada y demostración ejecutiva en vivo. |

![Cronograma de tareas pendientes](diagrams/cronograma-tareas-pendientes.svg)

---

## 2. Requisitos y Entregables Técnicos del Producto

- **Capacidades IA y Datos:** Integración de modelos fundacionales de IA Generativa vía API + **Base de Datos Vectorial dedicada (Qdrant)** para recuperación semántica sobre síntomas y manuales.
- **Operación y Seguridad:** MVP completamente funcional en **Modo Híbrido** (Copiloto Humano + Simulación Autónoma) con control humano obligatorio (*Human-in-the-Loop*) sobre acciones críticas (`CRITICAL_ERROR` y bloqueo LOTO).
- **Ingeniería y DevOps:**
  - Repositorio Git limpio bajo flujo de ramas/PRs con pruebas unitarias e integración E2E y CI/CD automatizado (`pytest` + `ruff`).
  - Contenedores Docker funcionales para todos los servicios en `docker-compose.yml` + despliegue reproducible en AWS.
  - Monitorización y registro estructurado (*logging* JSON de trazas, latencias y consumo).
- **Entregables documentales:**
  1. Código fuente, migraciones y suite de pruebas en el repositorio.
  2. Imágenes Docker, `Dockerfile`s y guías/scripts de despliegue.
  3. Documentación viva en `docs/` (*Docs-as-Code*, [ADR-005](adr/ADR-005-documentacion-y-seguimiento-en-codigo.md)) y documento técnico ejecutivo (`≤ 20 páginas`) detallando arquitectura, evaluación y contribución por módulo.
  4. Vídeo demostración del sistema en funcionamiento (`5–10 min`).

---

## 3. Fases del Proyecto en Detalle

Cada fase resuelve un bloque completo de dependencias antes de pasar al siguiente, manteniendo el alcance del MVP centrado en **Máquinas y Averías** (dejando Producción/MES y Almacén/SAP documentados como *Trabajo Futuro*).

### Fase 0 — Planta Simulada Base (`factorIA`) · *Completada (`main` `0517f98`)*
- **Objetivo:** Disponer de una planta industrial simulada persistente y observable que genere averías realistas y exponga su estado mediante API REST.
- **Dependencia:** Base fundacional del proyecto (sin dependencias previas).
- **Qué se construye:** Dominio Clean Architecture + DDD (`src/domain`, `src/services`), esquema PostgreSQL 16 con Alembic (`e83b6a912d04`), importador idempotente para los 5 CSV maestros (`5` máquinas, `5` PLCs, `81` sensores agrupados, `165` definiciones de alarma), simulador cada 10s, FastAPI `v1.1.0` (`plant-api`), Docker Compose y CI con `pytest`.
- **Resultado verificable:** Stack `db` + `simulator` + `plant-api` operativo con `34/34` tests unitarios en verde.

### Fase 1 — Arquitectura Objetivo, ADRs e Higiene del Repositorio · *Sprint 1 (`26 Nov – 01 Dic 2026`)*
- **Objetivo:** Cerrar las decisiones técnicas de la capa de IA y dejar el repositorio limpio y con calidad automatizada antes de implementar código nuevo.
- **Dependencia:** Parte de la Fase 0 (`factorIA` base); es requisito previo para que Daniel, Luis y Nitin trabajen en paralelo sin conflictos de diseño ni de archivos.
- **Qué se construye:**
  - *Fase 1A (`JUP-01`, Daniel — completada):* Los 5 ADRs aceptados (`ADR-001`..`ADR-005`), diagramas SVG y contratos en [ARQUITECTURA.md](ARQUITECTURA.md) y reparto de tareas en [BACKLOG.md](BACKLOG.md).
  - *Fase 1B (`JUP-02`, `JUP-03`, Nitin y Daniel — completada):* Limpieza de archivos locales pendientes (`monitoring_log.json` a `.gitignore`, `__init__.py` en `src/api/`), revisión/merge de `origin/feature/ci-ruff`, fijación de `ruff==0.17.3` en `pyproject.toml` y corrección de los 27 avisos en `main`.
- **Resultado verificable (`2026-12-01` — Hito 1):** Arquitectura aprobada, `ruff check .` con `0` errores, `43/43` tests raíz + `2/2` en `assistant/` en verde y reparto individual acordado para el trimestre.

### Fase 2 — Enriquecimiento de Datos y Base de Conocimiento Vectorial · *Sprint 2A (`02 – 22 Dic 2026`)*
- **Objetivo:** Dotar al sistema del conocimiento técnico completo de las 165 averías tanto para consulta exacta (PostgreSQL) como para búsqueda semántica por síntomas (Qdrant).
- **Dependencia:** Requiere los contratos definidos en Fase 1 (`ADR-001` y `ADR-002`) y el repositorio limpio con Ruff en verde.
- **Qué se construye:**
  - *Core de Planta y Base Vectorial (`JUP-04`..`JUP-07`, Luis):* Desacoplar el servicio `migrator` (*one-shot*) en `docker-compose.yml`, incorporar la fuente rica consolidada (`catalogo_completo_alarmas.json`) en `data/alarm_catalogs/`, ampliar `AlarmDefinition` vía Alembic para persistir causas probables, seguridad/LOTO, pasos de resolución, reset, validación, tiempo estimado y `required_profile`, y exponerlos en `plant-api`. Sobre esa misma fuente canónica y el esqueleto `assistant/` inicializado por Daniel en Fase 3, levantar `qdrant` en Docker Compose e implementar `assistant/src/ingestion/` (pipeline idempotente con `UUIDv5` y `payload indexes` sobre `machine_id`, `alarm_code`, `sensor_type`, `severity`, `required_profile`, `loto_required`) usando el SDK nativo `qdrant-client`.
- **Resultado verificable:** `docker compose up` inicializa Postgres y carga las 165 fichas en Qdrant (`:6333/dashboard`) sin duplicados en re-ejecuciones, con búsquedas filtradas verificadas sobre síntomas coloquiales (ej. *"hay un ruido raro en la empacadora"*).

### Fase 3 — Motor Agéntico LangGraph, Router SQL/RAG y Guardrails HITL · *Sprint 2A/2B (`02 Dic 2026 – 08 Ene 2027`)*
- **Objetivo:** Construir el cerebro inteligente (`assistant-api`) en **Modo Híbrido** (Copiloto Humano + Simulación Autónoma) garantizando seguridad determinista (*Human-in-the-Loop*).
- **Dependencia (trabajo en paralelo desde el `02 Dic`):** Al trabajar con arquitectura desacoplada (*Contract-First*) sobre los contratos JSON/REST ya cerrados en [ARQUITECTURA.md](ARQUITECTURA.md), Fase 3 arranca en paralelo con Fase 2 desde el **`02 Dic`**. Daniel crea el esqueleto inicial de `assistant/` y desarrolla el grafo LangGraph, el Router y los guardrails HITL contra dobles/mocks de `plant-api` y Qdrant; el **`22 Dic`** actúa como **hito de integración real** al conectar con los servicios de Postgres enriquecido y Qdrant entregados por Luis.
- **Qué se construye:**
  - *Esqueleto `assistant/`, Copiloto y Router (`JUP-08`, Daniel — completada):* Inicializar `assistant/` (`Dockerfile`, `pyproject.toml`, contratos Pydantic `WorkOrder` e interfaces `PlantClient` / `KnowledgeRetriever`), levantar FastAPI `assistant-api` (`:8001`) con cliente LLM/Embeddings configurable vía `.env`, **Router explícito SQL vs RAG** (lookup determinista en PostgreSQL cuando hay `alarm_code` exacto; Qdrant cuando hay síntoma abierto) y streaming **SSE** con citas de seguridad y confirmación humana previa al cierre.
  - *Simulación Autónoma + HITL (`JUP-09`, Daniel — completada):* Grafo de estados en **LangGraph** con `MemorySaver` (`interrupt()` obligatorio en `CRITICAL_ERROR`; mejora futura: checkpointer persistente) que emite órdenes `WorkOrder` por perfil (`OPERATOR`, `MAINTENANCE`, `AUTOMATION`, `QUALITY`, `IT_SERIALIZATION`): auto-resuelve `ERROR` normales y bloquea `CRITICAL_ERROR` (`PENDING_APPROVAL`) hasta `POST /assistant/work-orders/{id}/approve`.
  - *Observabilidad y Banco de Evaluación (`JUP-10` y preparación de `JUP-16`, Nitin y Daniel):* Logging JSON estructurado (`trace_id`, `mode`, `alarm_code`, `retrieved_ids`, `hitl_triggered`, `latency_ms`, `token_usage`) y preparación paralela del banco de consultas coloquiales y casos límite durante Sprint 2A.
- **Resultado verificable:** Flujo completo validable por API/SSE: auto-resolución auditada en `ERROR`, congelación real de `CRITICAL_ERROR` hasta `POST /assistant/work-orders/{id}/approve`, y diagnóstico preciso tanto por código como por lenguaje natural.

### Fase 4 — Frontend HMI, Integración E2E y Despliegue Cloud (AWS) · *Sprint 2B (`23 Dic 2026 – 19 Ene 2027`)*
- **Objetivo:** Entregar la interfaz operativa HMI unificada con todo el stack desplegado en AWS y validado de extremo a extremo.
- **Dependencia (trabajo en paralelo desde el `23 Dic`):** A partir del `23 Dic` ya están integrados `plant-api` y Qdrant (Fase 2 cerrada) y los contratos de `assistant-api`, por lo que el scaffold de `frontend/` y la vista de las 5 máquinas arrancan en paralelo mientras se cierran los últimos detalles de HITL y observabilidad de la Fase 3.
- **Qué se construye:**
  - *Frontend HMI (`JUP-11`..`JUP-13`, Daniel con apoyo de Luis y Nitin):* SPA en **React + TypeScript + Tailwind (Vite)** con la paleta oficial FactorIA (`#0B1220`, `#1463FF`, `#00D4FF`, `#FF8A00`), estado en vivo de las 5 máquinas en serie (`JUP-11` implementada en `feat/frontend-hmi-base`), selector `Copiloto / Simulación Autónoma`, tarjetas de subagentes, bandeja de aprobación HITL para `CRITICAL_ERROR` y chat Copiloto en streaming SSE.
  - *Integración E2E y Cloud (`JUP-14`..`JUP-15`, todo el equipo):* Suite de pruebas E2E (`plant-api` + `qdrant` + `assistant-api`) cubriendo Copiloto, auto-resolución `ERROR` y bloqueo `CRITICAL_ERROR`, y despliegue reproducible en **AWS**.
- **Resultado verificable (`2027-01-19` — Hito 2):** MVP completo funcionando en vivo en AWS: línea de 5 máquinas, subagentes resolviendo averías `ERROR`, bloqueo visual con alerta LOTO en `CRITICAL_ERROR` hasta pulsar **Aprobar**, y chat Copiloto consultando síntomas libres en tiempo real.

### Fase 5 — Evaluación Empírica, Documentación Consolidada y Release v1.0 · *Sprint 3 (`20 Ene – 16 Feb 2027`)*
- **Objetivo:** Demostrar con métricas objetivas la calidad y seguridad del sistema, consolidar la documentación ejecutiva y preparar el lanzamiento y demo de producto.
- **Dependencia:** Requiere el MVP integrado y estable de la Fase 4.
- **Qué se construye:**
  - *Evaluación (`JUP-16`, Nitin):* Batería reproducible midiendo *Recall@K / MRR* en Qdrant sobre consultas coloquiales, precisión del Router SQL vs RAG, cumplimiento `100%` del bloqueo HITL en `CRITICAL_ERROR`, latencia p95 y coste estimado por incidencia.
  - *Documentación y Release (`JUP-17`..`JUP-18`, Daniel, Luis y Nitin):* Documento técnico consolidado (`≤ 20 páginas`), análisis de cumplimiento AI Act / supervisión humana, vídeo demo (`5–10 min`) y ensayo de presentación ejecutiva (`10–20 min`).
- **Resultado verificable:** Code Freeze y ensayo general el **`2027-02-09`**; entrega oficial y Release `v1.0` el **`2027-02-16`**.
