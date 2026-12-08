# ADR-003: Diseño Agéntico, Modelos y Seguridad (*Human-in-the-Loop*)

- **ID:** `ADR-003`
- **Estado:** `Aceptado`
- **Fecha:** `2026-11-26`
- **Autores / Participantes:** Daniel Aguilera (Arquitecto), Luis Torres, Nitin Babani
- **Relacionado con:** [ADR-001](ADR-001-arquitectura-integracion-ia.md), [ADR-002](ADR-002-bd-vectorial-y-modelo-conocimiento.md), [ARQUITECTURA.md](../ARQUITECTURA.md)

---

## 1. Contexto y Problema

El asistente de FactorIA debe cubrir **dos modos de operación** sobre las 5 máquinas y 165 averías:
1. **Modo Copiloto Humano:** responder consultas en lenguaje natural, diagnosticar alarmas activas citando procedimientos reales y asistir al operario/técnico en la resolución segura.
2. **Modo Simulación Autónoma (Multiagente):** demostrar un orquestador que detecta fallos en la planta, diagnostica con RAG y despacha órdenes de trabajo estructuradas a subagentes especializados según el perfil requerido (`OPERATOR`, `MAINTENANCE`, `AUTOMATION`, `QUALITY`).

En un entorno industrial con `103` alarmas `CRITICAL_ERROR` y requisitos de bloqueo físico (LOTO), un agente no puede cerrar alarmas críticas a ciegas.

## 2. Drivers Arquitectónicos y Restricciones

1. **Seguridad y cumplimiento ético/legal (AI Act + LOTO):** Ninguna alarma crítica (`CRITICAL_ERROR`) puede cerrarse sin validación humana explícita (*Human-in-the-Loop*).
2. **Ligereza de contenedores y portabilidad:** Mantener imágenes Docker pequeñas y coste controlado en desarrollo y AWS.
3. **Observabilidad y auditoría operativa:** Registrar trazas estructuradas de decisiones, llamadas a herramientas, latencias y consumo de tokens.
4. **Robustez frente a bucles libres:** El patrón clásico **ReAct (*Reason + Act*)** consiste en dejar que el modelo decida en un bucle abierto qué pensar, qué herramienta llamar y cuándo parar (*razona → actúa → observa → repite*). Aunque es flexible para consultas exploratorias, carece de transiciones garantizadas y de pausas nativas persistentes; para un entorno industrial crítico necesitamos una máquina de estados explícita con *checkpoints* e interrupciones deterministas (**LangGraph**).

## 3. Opciones Evaluadas

| Dimensión | Opciones consideradas | Elección |
| :--- | :--- | :--- |
| **Motor de orquestación** | **LangGraph** (grafo de estados determinista con `interrupt` HITL) vs bucle **ReAct** clásico (*Reason + Act* libre sin máquina de estados) | **LangGraph** |
| **LLM y Embeddings** | API externa configurable por `.env` (OpenAI / Gemini) vs embeddings locales en contenedor (`multilingual-e5-small`) | **LLM + Embeddings por API (`.env`)** |
| **Regla de autonomía** | Siempre manual vs siempre autónomo vs autónomo solo en `ERROR` con freno en `CRITICAL_ERROR` | **Autónomo en `ERROR` / Bloqueo HITL en `CRITICAL_ERROR`** |

## 4. Decisión

1. **Orquestación con LangGraph (`assistant/`):**
   - Grafo de estados explícito con **checkpointer persistente** para soportar pausas y reanudación humana (*Human-in-the-Loop* mediante `interrupt()`).
   - **Nodos principales del grafo:** `detectar_o_recibir_consulta` → `consultar_planta (plant-api)` → `enrutar_recuperacion (Router: SQL exacto vs RAG Qdrant)` → `generar_diagnostico_y_orden_trabajo` → `gate_seguridad_hitl` → `ejecutar_resolucion (PATCH /alarms/{id}/resolve)`.
   - **Criterio del Router:** si la entrada incluye un `alarm_code` conocido o proviene de una alarma emitida por el simulador, recupera la ficha de forma **determinista desde PostgreSQL (`plant-api`)** sin pasar por búsqueda vectorial; **Qdrant (RAG)** se reserva para consultas abiertas por síntomas en lenguaje natural (ej. *"hay un ruido raro en la empacadora"*).
2. **Política estricta de seguridad (Guardrail determinista en código, no solo en prompt):**
   - **Modo Copiloto:** El cierre de cualquier alarma (`ERROR` o `CRITICAL_ERROR`) requiere siempre confirmación explícita del humano.
   - **Modo Simulación Autónoma:**
     - Diagnostica la alarma activa mediante **lookup determinista en PostgreSQL** (Qdrant queda solo como apoyo opcional si se incorporan manuales extensos no estructurados).
     - Si `severity == "ERROR"`: el subagente del perfil correspondiente (`OPERATOR`/`MAINTENANCE`/`AUTOMATION`/`QUALITY`) simula el tiempo de reparación/validación y ejecuta `PATCH /alarms/{id}/resolve`, dejando traza auditada.
     - Si `severity == "CRITICAL_ERROR"`: el agente diagnostica, muestra las `immediate_safety_actions` y el bloqueo físico (LOTO) requerido, emite la orden de trabajo en estado **`PENDING_APPROVAL`** y **pausa el grafo** hasta que un humano apruebe explícitamente en la interfaz.
3. **Proveedores por API configurables vía `.env`:** Interfaz de cliente LLM y Embeddings desacoplada por configuración (`OPENAI_API_KEY` / `GEMINI_API_KEY`, por defecto `gpt-4o-mini` + `text-embedding-3-small`), con modo *fallback* claro de error/degradación si falta clave.
4. **Observabilidad:** Cada ejecución de nodo y herramienta registra `trace_id`, `alarm_id`, `mode`, `profile`, `tool_calls`, `latency_ms` y tokens consumidos en logs JSON estructurados.

## 5. Consecuencias

- **Positivas:** El guardrail de seguridad vive en la transición determinista del grafo (imposible de saltarse por *prompt injection*); la demo en vivo muestra tanto automatización multiagente como control humano estricto; las imágenes Docker se mantienen ligeras sin PyTorch/CUDA.
- **Negativas / Deuda asumida:** Dependencia de conectividad a API externa para inferencia/embeddings y gestión de estado de hilos (*threads*) del checkpointer de LangGraph.
- **Mitigación:** Encapsular la capa LLM/Embeddings tras interfaces simples y persistir los checkpoints de LangGraph en PostgreSQL (o SQLite en dev) para sobrevivir reinicios.
- **Mejora futura (`JUP-09`):** La primera iteración (`JUP-09`) utiliza `MemorySaver` y `InMemoryWorkOrderStore` en memoria del proceso `assistant-api` para mantener el servicio ligero y sin dependencias adicionales. Queda planificado migrar el checkpointer y el almacén de `WorkOrder` a una opción persistente (`PostgresSaver` / `SqliteSaver` + tabla en PostgreSQL) para tolerar reinicios de contenedor y escalado horizontal con múltiples *workers*.

## 6. Contratos y Tareas Derivadas

- Definir contrato Pydantic `WorkOrder` y endpoints de `assistant-api` en [ARQUITECTURA.md](../ARQUITECTURA.md).
- Implementar pipeline RAG + LangGraph Copiloto (`JUP-08`) y bucle de Simulación Autónoma con `interrupt()` HITL (`JUP-09`).
- Implementar suite de evaluación de guardrails y RAG (`JUP-14`).

## 7. Referencias

- Documentación de LangGraph (*Human-in-the-Loop*, `interrupt()` y persistencia de checkpoints).
- `docs/ARQUITECTURA.md` — Flujos Copiloto, Simulación Autónoma y contrato `WorkOrder`.
