# Arquitectura Objetivo — FactorIA

> **Estado:** Aprobada en Fase 1 (`2026-11-26`) según [ADR-001](adr/ADR-001-arquitectura-integracion-ia.md), [ADR-002](adr/ADR-002-bd-vectorial-y-modelo-conocimiento.md), [ADR-003](adr/ADR-003-agente-herramientas-y-seguridad-hitl.md), [ADR-004](adr/ADR-004-hmi-interfaz-y-tiempo-real.md) y [ADR-005](adr/ADR-005-documentacion-y-seguimiento-en-codigo.md).

---

## 1. Visión y Alcance del Sistema

**FactorIA** es un **Asistente Industrial Inteligente Híbrido** para la línea simulada de acondicionamiento farmacéutico (`5` máquinas en serie, `81` sensores lógicos y `165` definiciones de avería):

- **Alcance de datos MVP:** **Máquinas, sensores y averías** (estado en tiempo real en PostgreSQL + 165 fichas técnicas ricas con causas, medidas de seguridad/bloqueo físico **LOTO**, pasos de reparación, condiciones de reset y perfil requerido). Los sistemas de gestión de producción (**MES**) y de almacén/pedidos (**SAP**) quedan fuera del MVP como *Trabajo Futuro*.
- **Modo Híbrido de Operación:**
  1. **Modo Copiloto Humano:** el operario o técnico consulta en lenguaje natural (síntomas abiertos vía RAG en Qdrant) o sobre una alarma activa (lookup exacto en PostgreSQL), recibe diagnóstico fundamentado con pasos de seguridad primero y confirma explícitamente antes de cerrar cualquier alarma.
  2. **Modo Simulación Autónoma (Multiagente):** el orquestador vigila alarmas activas, recupera su ficha exacta por `machine_id + alarm_code` en PostgreSQL y despacha órdenes de trabajo a subagentes simulados por perfil (`OPERATOR`, `MAINTENANCE`, `AUTOMATION`, `QUALITY`, `IT_SERIALIZATION`). Auto-resuelve fallos normales (`ERROR`) y **bloquea cualquier fallo grave (`CRITICAL_ERROR`) esperando aprobación humana (*Human-in-the-Loop*)**.

### Glosario de Siglas de Dominio

| Sigla | Significado | Qué es en FactorIA |
| :--- | :--- | :--- |
| **LOTO** | *Lockout / Tagout* (Bloqueo y Consignación) | Protocolo físico de seguridad que exige cortar, bloquear con candado y etiquetar las fuentes de energía (eléctrica, neumática o hidráulica) antes de intervenir en una máquina. |
| **HMI** | *Human-Machine Interface* (Interfaz Hombre-Máquina) | Panel web operativo desde el que el operario o técnico visualiza en vivo el estado de las máquinas, atiende alarmas, dialoga con el Copiloto y aprueba acciones críticas. |
| **MES** | *Manufacturing Execution System* | Sistema de ejecución y control de producción en planta (órdenes de fabricación, unidades buenas, *scrap* o defectos, tiempos de parada y OEE). *Fuera del MVP (Trabajo Futuro).* |
| **SAP** | ERP Empresarial (*Enterprise Resource Planning*) | Sistema corporativo de gestión logística y de materiales (stock de materias primas, datos maestros de producto y pedidos). *Fuera del MVP (Trabajo Futuro).* |

---

## 2. Arquitectura de Contenedores y Dependencias

![Arquitectura de Contenedores y Servicios de FactorIA](diagrams/arquitectura-contenedores.svg)

### Responsabilidad de cada servicio

| Servicio | Puerto | Tecnología | Responsabilidad Única |
| :--- | :---: | :--- | :--- |
| **`db`** | `5432` | PostgreSQL 16 | Fuente de verdad transaccional: máquinas, PLCs, sensores, catálogo completo de definiciones e histórico de ocurrencias de alarmas. |
| **`migrator`** | — | Python + Alembic | Servicio *one-shot* (`restart: "no"`) que aplica migraciones, ejecuta el `seed` relacional idempotente. |
| **`simulator`** | — | Python (`src/app.py`) | Genera una ocurrencia válida no activa cada 10s sobre las 5 máquinas. |
| **`plant-api`** | `8000` | FastAPI (`src/api/`) | Expone y muta el estado operativo de la planta (máquinas, sensores, definiciones enriquecidas, alarmas y `PATCH /alarms/{id}/resolve`). |
| **`qdrant`** | `6333` | Qdrant | Base de datos vectorial con HNSW + `payload indexes` (`machine_id`, `alarm_code`, `sensor_type`, `severity`, `required_profile`, `loto_required`) y dashboard visual `:6333/dashboard`. |
| **`ingestor`** | — | Python (`assistant/src/ingestion/`) | Servicio *one-shot* (`restart: "no"`) que espera a `qdrant` (`service_healthy`) e indexa las 165 fichas en `factoria_alarms_kb` con UUIDv5; solo vectoriza las fichas nuevas o modificadas (`content_hash`). |
| **`assistant-api`** | `8001` | FastAPI + LangGraph | Motor RAG, grafo de estados híbrido, despacho de órdenes de trabajo, guardado de checkpoints HITL, guardrail de seguridad y streaming SSE. |
| **`frontend`** | `5173` / `80` | React + TS + Tailwind | Interfaz Hombre-Máquina (**HMI**) en vivo de las 5 máquinas, monitor de subagentes, chat SSE y panel de aprobación humana para `CRITICAL_ERROR`. |

---

## 3. Flujos Principales, Enrutamiento (SQL vs RAG) y Seguridad (*Human-in-the-Loop*)

> **Regla de Enrutamiento (Router SQL vs RAG):** No se utiliza búsqueda vectorial para lo que SQL resuelve de forma exacta. Cuando existe un `alarm_code` conocido (todas las alarmas disparadas por el simulador o seleccionadas en la HMI), la ficha se obtiene de **PostgreSQL (`plant-api`)**. **Qdrant (RAG)** actúa cuando el usuario formula síntomas coloquiales o consultas abiertas sin código exacto —por ejemplo, *"hay un ruido raro en la empacadora"* (donde SQL `LIKE` fallaría al buscar `ENCAJADORA-01`)— o para consultar manuales no estructurados.

### 3.1. Flujo A — Modo Copiloto Humano

![Flujo Modo Copiloto Humano con Confirmación HITL](diagrams/flujo-copiloto-hitl.svg)

### 3.2. Flujo B — Modo Simulación Autónoma Multiagente

![Flujo Modo Simulación Autónoma Multiagente con Guardrail HITL](diagrams/flujo-autonomo-hitl.svg)

---

## 4. Estructura Objetivo del Monorepo `factorIA/`

Se respeta al 100% la estructura actual de `src/` y `tests/` (sin romper la suite existente) y se añaden las nuevas carpetas desacopladas:

```text
factorIA/
├── .github/workflows/ci.yml        # CI unitario + lint Ruff + futuros jobs assistant/frontend
├── docker-compose.yml              # db + qdrant + migrator + ingestor + simulator + plant-api + assistant-api + frontend
├── docs/                           # Documentacion tecnica, ADRs, ARQUITECTURA.md, BACKLOG.md y diagrams/*.svg
├── data/alarm_catalogs/            # 5 CSV + fuente rica JSON consolidada (165 fichas)
├── alembic/                        # Migraciones PostgreSQL (plant)
├── src/                            # Core de planta existente (domain, services, storage, api)
├── tests/                          # Tests unitarios e integracion del core de planta
├── assistant/                      # [NUEVO] Servicio IA independiente (pyproject.toml + Dockerfile)
│   ├── src/
│   │   ├── config/                 # Settings .env (LLM, Embeddings, Qdrant, plant-api URL)
│   │   ├── ingestion/              # Loader + UUIDv5 + upsert idempotente en Qdrant
│   │   ├── retrieval/              # Cliente SDK nativo Qdrant + cliente HTTP plant-api
│   │   ├── graph/                  # Grafo LangGraph (nodos, estado, guardrails HITL, subagentes)
│   │   └── api/                    # FastAPI assistant-api (SSE, diagnose, work-orders, mode)
│   └── tests/                      # Tests unitarios RAG, grafo HITL y evaluacion
└── frontend/                       # [NUEVO] SPA React + TypeScript + Tailwind (Vite)
```

---

## 5. Contratos Explícitos entre Capas

### 5.1. Partición de Datos de las 165 Fichas Ricas

| Capa | Qué almacena | Para qué se usa |
| :--- | :--- | :--- |
| **PostgreSQL (`alarm_definitions`)** | Campos base actuales + `description`, `probable_causes`, `immediate_safety_actions`, `resolution_steps`, `reset_conditions`, `restart_validation`, `required_profile`, `loto_required`, `estimated_downtime_minutes` (nombres del catálogo `catalogo_completo_alarmas.json`). | Verdad transaccional, lookup exacto por `machine_id + alarm_code` (ej. `DEN-0002` o alarmas del simulador), validación determinista de perfil/LOTO en guardrails y visualización en HMI. |
| **Qdrant (`factoria_alarms_kb`)** | ID determinista (`UUIDv5(NAMESPACE, external_alarm_id)`), vector del texto técnico combinado (`alarm_name + description + component + probable_causes + keywords + resolution_steps`) + payload completo + índices sobre `machine_id`, `alarm_code`, `sensor_type`, `severity`, `required_profile`, `loto_required`. | Búsqueda semántica pre-filtrada ante consultas en lenguaje natural sin código exacto (ej. *"hay un ruido raro en la empacadora"*), sinónimos coloquiales y manuales técnicos extensos. |

### 5.2. Contrato de Orden de Trabajo (`WorkOrder`)

```json
{
  "work_order_id": "wo-uuid",
  "alarm_id": 42,
  "machine_external_id": "DENESTER-01",
  "alarm_code": "DEN-0002",
  "severity": "CRITICAL_ERROR",
  "mode": "AUTONOMOUS",
  "assigned_profile": "MAINTENANCE",
  "loto_required": true,
  "safety_actions": [
    "Pulsar parada de emergencia si existe riesgo para el operario",
    "Aplicar bloqueo y consignacion (LOTO) antes de acceder a la zona de atasco"
  ],
  "action_plan": [
    "Confirmar parada segura y consignacion",
    "Retirar manualmente la bandeja atascada"
  ],
  "estimated_downtime_minutes": 20,
  "status": "PENDING_APPROVAL",
  "hitl_required": true,
  "sources": ["ALM-DEN-0002 (DEN-0002)"],
  "created_at": "2026-12-10T10:15:00Z"
}
```

### 5.3. API Planificada de `assistant-api` (`:8001`)

| Método | Endpoint | Propósito |
| :--- | :--- | :--- |
| `GET` | `/health` | Salud de `assistant-api`, conectividad con `plant-api` y `qdrant`. |
| `POST` | `/assistant/chat/stream` | Chat Copiloto con streaming **SSE** y trazabilidad de fuentes/acciones. |
| `POST` | `/assistant/diagnose/{alarm_id}` | Diagnóstico RAG estructurado + generación de `WorkOrder` para una alarma activa. |
| `GET` | `/assistant/work-orders` | Listado de órdenes despachadas y pendientes de aprobación humana (`PENDING_APPROVAL`). |
| `POST` | `/assistant/work-orders/{work_order_id}/approve` | Reanuda el grafo LangGraph pausado (HITL) y resuelve la alarma en `plant-api` (o rechaza). |
| `GET`/`PATCH` | `/assistant/autonomy/mode` | Consulta o conmuta entre modo `COPILOT` y `AUTONOMOUS`. |
| `POST` | `/assistant/autonomy/tick` | Ejecuta un barrido sobre alarmas `ACTIVE` sin orden asociada en modo `AUTONOMOUS`. |

---

## 6. Observabilidad, Evaluación y Camino a AWS / AI Act

- **Logging estructurado (JSON):** Todo turno de conversación y toda orden autónoma registrará `trace_id`, `mode`, `machine_id`, `alarm_code`, `retrieved_ids`, `hitl_triggered`, `latency_ms` y `token_usage` para auditoría operativa y análisis de rendimiento.
- **Supervisión humana (*AI Act*):** El bloqueo en `CRITICAL_ERROR` y la confirmación en modo Copiloto implementan el principio de supervisión humana en código determinista.
- **Evaluación reproducible (Sprint 3):** Banco de preguntas reales e incidencias simuladas midiendo *Retrieval Recall@K / MRR* en Qdrant, cumplimiento `100%` del bloqueo HITL en `CRITICAL_ERROR`, latencia p95 y coste por diagnóstico.
- **Mejora futura (persistencia de checkpoints HITL):** El orquestador autónomo (`JUP-09`) arranca con `MemorySaver` y `InMemoryWorkOrderStore` encapsulados tras puertos; en una iteración posterior se sustituirán por un checkpointer persistente (`PostgresSaver` / `SqliteSaver`) y almacenamiento de `WorkOrder` en PostgreSQL para conservar hilos pausados ante reinicios de `assistant-api`.
