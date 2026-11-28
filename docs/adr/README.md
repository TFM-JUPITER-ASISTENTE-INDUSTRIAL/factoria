# Architecture Decision Records (ADRs) — FactorIA

Aquí se registran todas las decisiones de arquitectura relevantes de **FactorIA**, sus alternativas y sus *trade-offs*, sirviendo como contrato técnico de ingeniería para el equipo (**Daniel Aguilera, Luis Torres y Nitin Babani**).

## Convenciones

- **Nombre de archivo:** `ADR-NNN-slug-descriptivo.md`
- **Plantilla:** [0000-template.md](0000-template.md)
- **Ciclo de vida:** `Borrador` → `Propuesto` → `Aceptado` *(o `Reemplazado` / `Descartado`)*

---

## Índice de ADRs

| ID | Título | Estado | Fecha | Decisión Resumida |
| :--- | :--- | :---: | :--- | :--- |
| [ADR-001](ADR-001-arquitectura-integracion-ia.md) | Arquitectura de integración entre la capa de IA y `factorIA` | ✅ `Aceptado` | `2026-11-26` | Monorepo en `factorIA` con servicios desacoplados en un único `docker-compose.yml`. |
| [ADR-002](ADR-002-bd-vectorial-y-modelo-conocimiento.md) | Motor de Base de Datos Vectorial y partición de conocimiento | ✅ `Aceptado` | `2026-11-26` | **Qdrant** en Docker Compose (SDK nativo + `payload indexes` + UUIDv5) + Router SQL vs RAG. |
| [ADR-003](ADR-003-agente-herramientas-y-seguridad-hitl.md) | Diseño agéntico, modelos y seguridad (*Human-in-the-Loop*) | ✅ `Aceptado` | `2026-11-26` | Modelo Híbrido con **LangGraph** + LLM/Embeddings por API; HITL obligatorio en Copiloto y en `CRITICAL_ERROR` autónomo. |
| [ADR-004](ADR-004-hmi-interfaz-y-tiempo-real.md) | Estrategia de interfaz HMI/Copiloto y tiempo real | ✅ `Aceptado` | `2026-11-26` | **React + TypeScript + Tailwind (Vite)** con estética FactorIA, panel de planta + subagentes + chat **SSE**. |
| [ADR-005](ADR-005-documentacion-y-seguimiento-en-codigo.md) | Documentación viva y seguimiento en el propio código (*Docs-as-Code*) | ✅ `Aceptado` | `2026-11-26` | Arquitectura, ADRs, roadmap, backlog, estado y diagramas SVG versionados en `factorIA/docs/`. |
