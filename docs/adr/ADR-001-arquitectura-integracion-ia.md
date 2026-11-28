# ADR-001: Arquitectura de Integración entre la Capa de IA y `factorIA`

- **ID:** `ADR-001`
- **Estado:** `Aceptado`
- **Fecha:** `2026-11-26`
- **Autores / Participantes:** Daniel Aguilera (Arquitecto), Luis Torres, Nitin Babani
- **Relacionado con:** [ARQUITECTURA.md](../ARQUITECTURA.md), [ADR-002](ADR-002-bd-vectorial-y-modelo-conocimiento.md), [ADR-003](ADR-003-agente-herramientas-y-seguridad-hitl.md)

---

## 1. Contexto y Problema

El repositorio oficial `factorIA` implementa hoy el núcleo de planta simulada (`src/domain`, `src/services`, `src/storage`, `src/api`) bajo Clean Architecture + DDD, con PostgreSQL 16, Alembic, un simulador cada 10s y una API REST (`v1.1.0`) respaldada por 34 tests unitarios y CI en GitHub Actions. Falta definir dónde vive y cómo se integra toda la capa nueva de IA (Qdrant, ingesta RAG, orquestador agéntico LangGraph, API del asistente y frontend React).

## 2. Drivers Arquitectónicos y Restricciones

1. **Entrega operativa unificada:** Un repositorio limpio y un único `docker compose up` funcional con todos los servicios implicados.
2. **Equipo de 3 ingenieros:** Necesidad de aislar responsabilidades y dependencias para evitar conflictos de merge y poder desarrollar en paralelo (core planta vs BD vectorial/evaluación vs orquestador IA/frontend).
3. **Estabilidad de lo ya construido:** Los `34` tests actuales de `factorIA` y el dominio de planta no deben romperse ni mezclarse con SDKs de LLMs o prompts.

## 3. Opciones Evaluadas

| Criterio | A: Monolito modular (`src/ai/`) | B: Monorepo multi-servicio (`factorIA`) | C: Dos repositorios separados |
| :--- | :---: | :---: | :---: |
| Acoplamiento planta ↔ IA | Medio (mismo proceso y `pyproject.toml`) | **Bajo** (contratos HTTP/API explícitos) | Muy bajo |
| Complejidad Docker/CI | Baja | Media-baja (**1 repo, 1 Compose, 1 CI**) | Alta (2 repos, 2 CIs, sync manual) |
| Trabajo en paralelo (3 personas) | Media | **Alta** (`src/` vs `assistant/` vs `frontend/`) | Alta con fricción de contratos |
| Mantenibilidad y despliegue unificado | Alto | **Muy alto** | Medio |

## 4. Decisión

Se aprueba la **Opción B — Monorepo en `factorIA` con servicios desacoplados** orquestados desde un único `docker-compose.yml`:
- `src/` y `tests/` permanecen como el núcleo **Planta/Simulador (`plant-api` + `simulator` + `migrator`)**.
- `assistant/` alojará el servicio desacoplado **`assistant-api`** (ingesta Qdrant, RAG, grafo LangGraph y streaming SSE), con su propio entorno/dependencias (`pyproject.toml` y `Dockerfile`), comunicándose con `plant-api` exclusivamente mediante contratos HTTP/API.
- `frontend/` alojará la SPA **React + TypeScript + Tailwind (Vite)**.
- `docs/` vive versionado en la raíz de `factorIA/`.

## 5. Consecuencias

- **Positivas:** Despliegue reproducible con un solo `docker compose up --build`; aislamiento total de dependencias Python (planta ligera vs `langgraph`/`qdrant-client`/SDKs LLM); fronteras limpias entre las contribuciones individuales de Daniel, Luis y Nitin.
- **Negativas / Deuda asumida:** Requiere definir y mantener contratos explícitos HTTP/Pydantic entre `plant-api` y `assistant-api` y configurar más servicios en `docker-compose.yml` y CI.
- **Mitigación:** Documentar los contratos en [ARQUITECTURA.md](../ARQUITECTURA.md) antes de codificar y mantener jobs separados en GitHub Actions para `plant` (`src/`), `assistant/` y `frontend/`.

## 6. Contratos y Tareas Derivadas

- Definir el esquema completo de `docker-compose.yml` y el job `migrator` desacoplado (`JUP-04` en [BACKLOG.md](../BACKLOG.md)).
- Mantener la comunicación `assistant-api → plant-api` sobre HTTP REST interno de red Docker (`http://plant-api:8000`).

## 7. Referencias

- `docs/ARQUITECTURA.md` — Diagrama de contenedores y contratos entre servicios.
- `docs/adr/ADR-005-documentacion-y-seguimiento-en-codigo.md` — Estrategia *Docs-as-Code* del repositorio.
