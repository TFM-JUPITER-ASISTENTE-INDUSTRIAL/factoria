# ADR-002: Motor de Base de Datos Vectorial y Modelo de Conocimiento

- **ID:** `ADR-002`
- **Estado:** `Aceptado`
- **Fecha:** `2026-11-26`
- **Autores / Participantes:** Daniel Aguilera (Arquitecto), Luis Torres, Nitin Babani
- **Relacionado con:** [ADR-001](ADR-001-arquitectura-integracion-ia.md), [ARQUITECTURA.md](../ARQUITECTURA.md)

---

## 1. Contexto y Problema

Los 5 CSV actuales de `factorIA/data/alarm_catalogs/` contienen 165 definiciones, pero en la documentación compartida del proyecto (`Documentación Alarmas/` en Google Drive del equipo) existen las **fichas técnicas ricas completas** en `.json` y `.md` que añaden: `description`, `trigger_condition`, `production_impact`, `product_quality_impact`, `probable_causes`, `immediate_safety_actions`, `resolution_steps`, `reset_conditions`, `restart_validation`, `required_profile`, `loto_required`, `estimated_downtime_minutes`, `escalation_required`, `related_tags`, `keywords` y `rag_search_query`.

> **Nota (`2026-11-28`):** los nombres de campo de este ADR se alinearon con los del catálogo versionado en `data/alarm_catalogs/catalogo_completo_alarmas.json` (por ejemplo, `loto_required` en lugar de `requires_loto`). La decisión no cambia.

Además, la arquitectura objetivo requiere una **Base de Datos Vectorial** dedicada para habilitar búsqueda semántica de calidad sobre incidencias y manuales técnicos. Necesitamos decidir el motor vectorial, la partición de datos entre PostgreSQL y la BD Vectorial, y la estrategia de ingesta/filtrado.

## 2. Drivers Arquitectónicos y Restricciones

1. **Cero alucinaciones en códigos exactos (no usar RAG cuando ya hay código):** Cuando una alarma salta en planta o el usuario consulta un `alarm_code` concreto (ej. `DEN-0002`), la ficha se recupera de forma **determinista por clave en PostgreSQL** (`plant-api`). No tiene sentido hacer búsqueda vectorial sobre un código exacto.
2. **Recuperación semántica solo donde SQL no llega:** Cuando un operario describe un síntoma en lenguaje natural sin conocer el código —por ejemplo, *"hay un ruido raro en la empacadora"* (donde `LIKE` en SQL falla porque dice *"empacadora"* en vez de `ENCAJADORA-01` o usa lenguaje coloquial)—, el sistema enruta la consulta hacia **RAG en Qdrant** filtrando por máquina, perfil o severidad.
3. **Buenas prácticas de BBDD Vectoriales:** Uso de SDK nativo para control real de filtros y scores, pre-filtrado con índices de payload, idempotencia mediante UUIDv5 y evitar sobrearquitectura para 165 documentos.
4. **Observabilidad operativa del espacio vectorial:** Disponer de una interfaz directa (`:6333/dashboard`) para inspeccionar colecciones, índices de payload y resultados filtrados durante el desarrollo, la depuración y la operación del servicio.

## 3. Opciones Evaluadas

| Motor | Encaje para `165` fichas con filtros estrictos | Pros clave | Contras / Por qué se descarta o elige |
| :--- | :---: | :--- | :--- |
| **Qdrant** *(Elegido)* | **Óptimo** | 1 contenedor Docker ligero (Rust); **pre-filtrado real sobre HNSW mediante `payload indexes`**; payload JSON rico; **Dashboard web nativo (`:6333/dashboard`)** muy útil para inspección operativa y depuración; SDK nativo limpio. | Añade 1 contenedor en Compose; en producción/AWS requiere configurar autenticación propia mediante clave (`QDRANT__SERVICE__API_KEY`, gratuita en la edición Open Source). |
| **Chroma** | Bueno | Curva mínima de integración y experiencia previa en proyectos del equipo. | Sin dashboard visual; menor potencia de filtrado; cambia de HNSW a SPANN en Cloud. |
| **Weaviate** | Bueno | Esquema tipado + búsqueda híbrida BM25 + vectorial. | Mayor complejidad operativa (HTTP + gRPC `:50051`) para 165 documentos. |
| **Pinecone** | Medio | Serverless sin contenedores propios. | Dependencia externa/cuotas, consistencia eventual y opacidad interna del índice. |
| **Milvus** | Excesivo | Máxima escala y variedad de índices ANN. | **Sobrearquitectura** (Standalone levanta Milvus + etcd + MinIO). |
| **pgvector** | Medio | Reutiliza el PostgreSQL 16 existente con ACID. | Menor separación conceptual y ausencia de observabilidad dedicada frente a Qdrant. |

## 4. Decisión

1. **Motor vectorial:** Se adopta **Qdrant** en `docker-compose.yml` utilizando el **SDK oficial `qdrant-client`** (sin ocultar administración ni filtros tras abstracciones genéricas).
2. **Partición de la verdad (PostgreSQL vs Qdrant):**
   - **PostgreSQL (`factorIA`):** Es la fuente de verdad transaccional y determinista. Enriqueceremos `alarm_definitions` (vía migración Alembic e importador actualizado) para persistir también los campos operativos críticos (`description`, `probable_causes`, `immediate_safety_actions`, `resolution_steps`, `reset_conditions`, `restart_validation`, `required_profile`, `loto_required`, `estimated_downtime_minutes`) y exponerlos en la API REST.
   - **Qdrant (colección `factoria_alarms_kb`):** Indexará la representación semántica rica de las **165 fichas** (combinando nombre, descripción, síntomas/causas, componente, sinónimos y procedimiento) junto al payload completo y **índices de payload (`PayloadSchemaType.KEYWORD` / `BOOL`)** sobre `machine_id`, `alarm_code`, `sensor_type`, `severity`, `required_profile` y `loto_required`.
3. **Regla de enrutamiento (Router SQL vs RAG):**
   - **Ruta determinista (PostgreSQL):** 100% de las alarmas automáticas del simulador y consultas por `alarm_code` / alarma activa seleccionada en la HMI.
   - **Ruta semántica (Qdrant):** consultas abiertas en lenguaje natural por síntomas, sinónimos coloquiales (*"empacadora"* → `ENCAJADORA-01`) o futuros manuales técnicos PDF no estructurados.
4. **Idempotencia:** Cada punto se identificará con **UUIDv5 determinista** derivado de `external_alarm_id` (ej. `ALM-DEN-0001`), permitiendo re-ejecutar la ingesta (`upsert`) sin duplicados.

## 5. Consecuencias

- **Positivas:** Búsqueda exacta infalible por código en PostgreSQL + búsqueda semántica pre-filtrada en Qdrant; demostración visual inmediata en `:6333/dashboard`; ingesta 100% idempotente.
- **Negativas / Deuda asumida:** Dos almacenes a mantener sincronizados cuando cambie el catálogo de alarmas.
- **Mitigación:** Un comando único de ingesta que lea la fuente canónica del catálogo en el repo (`data/alarm_catalogs/`) y realice `upsert` idempotente en Qdrant.

## 6. Contratos y Tareas Derivadas

- Copiar/incorporar la fuente rica JSON consolidada en `factorIA/data/alarm_catalogs/` (`JUP-05`).
- Migración Alembic + ampliación de `AlarmDefinition` y `/alarm-definitions` (`JUP-06`).
- Servicio `qdrant` en Compose + pipeline de ingesta UUIDv5 con `payload indexes` (`JUP-07`).

## 7. Referencias

- Documentación oficial de Qdrant (`payload indexes`, HNSW filtrado, UUIDv5).
- `docs/ARQUITECTURA.md` — Esquema de partición entre PostgreSQL y Qdrant.
