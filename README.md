# FactorIA 🏭

FactorIA es una plataforma industrial en Python que simula una planta de producción, persiste su estado en PostgreSQL y ofrece una API REST con FastAPI para consultar máquinas, sensores, catálogo de fallos y ocurrencias de alarma.

El proyecto sigue una separación por capas inspirada en Clean Architecture y DDD:

- `domain`: máquinas, PLC, sensores y alarmas sin dependencias de HTTP.
- `services`: casos de uso, como activar o resolver una alarma.
- `storage`: modelos SQLAlchemy, repositorios, importadores y seed.
- `api`: rutas FastAPI y schemas Pydantic.
- `alembic`: evolución versionada del esquema PostgreSQL.

## Estado actual

Los cinco CSV versionados en `data/alarm_catalogs/` producen:

| Recurso | Cantidad |
| --- | ---: |
| Máquinas | 5 |
| PLC | 5 |
| Sensores agrupados | 81 |
| Definiciones de alarma | 165 |

La misma carpeta contiene `catalogo_completo_alarmas.json`, el catálogo rico con las 165 fichas técnicas completas: descripción, condición de disparo, causas probables, impacto, acciones de seguridad, LOTO, pasos de resolución, reset, validación, tiempo estimado de parada y palabras clave de búsqueda. Coincide campo a campo con los cinco CSV y es la fuente para ampliar PostgreSQL y alimentar Qdrant.

El seed lee los CSV y, si existe el JSON, toma de él nueve campos de cada ficha por `alarm_id` y los guarda en `alarm_definitions`: `description`, `probable_causes`, `immediate_safety_actions`, `resolution_steps`, `reset_conditions`, `restart_validation`, `required_profile`, `loto_required` y `estimated_downtime_minutes`. Si el JSON y los CSV no contienen exactamente las mismas alarmas, el seed se detiene sin escribir nada.

El simulador genera una nueva ocurrencia válida cada 10 segundos. Para ello vuelve a leer el estado de PostgreSQL, elige un sensor con fallos disponibles y selecciona una de sus definiciones no activas. La API permite consultar y resolver las ocurrencias.

## Sensores obtenidos del catálogo

Los sensores ya no se clasifican mediante una lista manual de tipos neumáticos, eléctricos o software. El importador obtiene `sensor_type` del penúltimo segmento de `tag_id`:

```python
sensor_type = tag_id.split(".")[-2]
```

Ejemplos:

| `tag_id` | `sensor_type` |
| --- | --- |
| `PONTIA.LACO01.DENE01.STACK.LEVEL_LOW` | `STACK` |
| `PONTIA.LACO01.DENE01.STACK.EMPTY` | `STACK` |
| `PONTIA.LACO01.DENE01.AXIS_Z.SERVO_FAULT` | `AXIS_Z` |
| `PONTIA.LACO01.ENCA01.ROBOT.COLLISION_DETECTED` | `ROBOT` |

`sensor_id` es la clave numérica asignada por PostgreSQL. Un mismo tipo en máquinas diferentes tiene IDs distintos porque la agrupación se realiza por `PLC + sensor_type`.

Por ejemplo, el sensor `STACK` de Denester tiene un único `sensor_id` y estas definiciones:

- `DEN-0004`: `STACK.LEVEL_LOW`.
- `DEN-0005`: `STACK.EMPTY`.
- `DEN-0021`: `STACK.CHAIN_WEAR_DETECTED`.

El número de sensores por máquina es:

| Máquina | ID externo | Sensores | Definiciones |
| --- | --- | ---: | ---: |
| Denester | `DENESTER-01` | 15 | 30 |
| Encajadora | `ENCAJADORA-01` | 16 | 30 |
| Estuchadora | `ESTUCHADORA-01` | 19 | 35 |
| Serializadora | `SERIALIZADORA-01` | 14 | 35 |
| Termoformadora | `TERMOFORMADORA-01` | 17 | 35 |
| **Total** |  | **81** | **165** |

## Flujo de una alarma

```text
CSV
 ↓
Machine → PLC → Sensor agrupado → AlarmDefinition
                                  ↓
App selecciona un fallo disponible cada 10 s
                                  ↓
AlarmEventService valida máquina, sensor, código y tag
                                  ↓
Alarm ACTIVE guardada en PostgreSQL
                                  ↓
API consulta o resuelve mediante PATCH
```

`alarm_definitions` y `alarms` representan conceptos diferentes:

- `alarm_definitions` es el catálogo de fallos posibles.
- `alarms` es el histórico de las veces que esos fallos ocurrieron.

Una definición puede tener muchas ocurrencias históricas, pero PostgreSQL impide que existan dos ocurrencias activas simultáneas de la misma definición. Al resolver una alarma se conserva el registro con estado `SOLVED` y `resolved_at`; la misma definición puede volver a ocurrir más adelante con otro `alarm_id`.

## Modelo de datos

```mermaid
erDiagram
    machines ||--|| plcs : tiene
    plcs ||--o{ sensors : contiene
    machines ||--o{ alarm_definitions : cataloga
    sensors ||--o{ alarm_definitions : agrupa
    alarm_definitions ||--o{ alarms : origina
    machines ||--o{ alarms : registra
    sensors ||--o{ alarms : detecta

    machines {
        integer id PK
        string external_id UK
        string name UK
    }
    plcs {
        integer id PK
        integer owner_id FK
    }
    sensors {
        integer id PK
        integer owner_id FK
        string name
        string sensor_type
        string tag_id "compatibilidad"
        varchar_array error_codes
        float failure_probability
    }
    alarm_definitions {
        integer id PK
        string external_alarm_id UK
        integer machine_id FK
        integer sensor_id FK
        string alarm_code
        string alarm_name
        string tag_id
        string component
        string severity
        text description
        varchar_array probable_causes
        varchar_array immediate_safety_actions
        varchar_array resolution_steps
        varchar_array reset_conditions
        varchar_array restart_validation
        string required_profile
        boolean loto_required
        integer estimated_downtime_minutes
    }
    alarms {
        integer id PK
        integer machine_id FK
        integer sensor_id FK
        integer alarm_definition_id FK
        string error_code
        string status
        timestamp triggered_at
        timestamp resolved_at
        jsonb raw_payload
    }
```

La restricción `UNIQUE(owner_id, sensor_type)` garantiza un solo grupo del mismo tipo dentro de cada PLC. La identidad de negocio de una definición se protege con `UNIQUE(machine_id, alarm_code)` y `external_alarm_id` también es único.

## API REST

Con el proyecto arrancado:

- Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)

| Método | Endpoint | Descripción |
| --- | --- | --- |
| `GET` | `/status` | Contadores globales de máquinas y alarmas activas. |
| `GET` | `/machines` | Máquinas con PLC, sensores, definiciones y errores activos. |
| `GET` | `/machines/{machine_id}` | Detalle de una máquina por su ID interno. |
| `GET` | `/alarm-definitions` | Catálogo con la ficha técnica enriquecida (seguridad, LOTO, resolución, reset, validación, perfil y tiempo estimado); admite `machine_id` y `sensor_id`. |
| `GET` | `/alarms` | Ocurrencias; admite `status` y `machine_id`. |
| `GET` | `/alarms/{alarm_id}` | Detalle enriquecido de una ocurrencia. |
| `PATCH` | `/alarms/{alarm_id}/resolve` | Cambia una ocurrencia a `SOLVED`. |

Las respuestas de alarmas incluyen máquina, sensor, `sensor_type`, definición, código, nombre, tag, componente, severidad y fechas.

Si Docker se ejecuta en una máquina remota mediante SSH, `localhost` en el navegador apunta al equipo local. En ese caso utiliza el hostname o IP del servidor, por ejemplo `http://luis-hp:8000/docs`, o reenvía el puerto 8000 desde la pestaña **Ports** de VS Code.

## Arranque con Docker Compose

### 1. Configuración

```bash
cp .env.example .env
```

Variables necesarias:

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=factoria
OPENAI_API_KEY=<clave de OpenAI>
```

`OPENAI_API_KEY` solo la necesita el servicio `ingestor` para vectorizar el catálogo. Sin ella, la planta arranca igualmente y solo `ingestor` termina con error.

No subas `.env` al repositorio.

### 2. Arrancar todo

```bash
docker compose up --build -d
```

Servicios:

- `db` (`factoria_db`): PostgreSQL 16 con volumen persistente y healthcheck.
- `migrator` (`factoria_migrator`): servicio de ejecución única que aplica las migraciones, ejecuta el seed y termina con código `0`.
- `simulator` (`factoria_app`): inicia la simulación.
- `api` (`factoria_api`): expone FastAPI en el puerto 8000.
- `qdrant` (`factoria_qdrant`): base de datos vectorial Qdrant `v1.20.2` con volumen persistente, healthcheck y dashboard en el puerto 6333.
- `ingestor` (`factoria_ingestor`): servicio de ejecución única que vectoriza el catálogo rico e indexa las 165 fichas en la colección `factoria_alarms_kb`.
- `assistant-api` (`factoria_assistant_api`): servicio FastAPI + LangGraph en el puerto `8001` (Router SQL/RAG, Copiloto SSE en `POST /assistant/chat/stream` y flujo autónomo HITL en `/assistant/diagnose/{alarm_id}`, `/assistant/work-orders`, `/assistant/work-orders/{id}/approve` y `/assistant/autonomy/tick`).

Orden de arranque:

```text
db (healthy)
     ↓
migrator: alembic upgrade head → python -m src.storage.seed.seed → exit 0
     ↓
simulator (python main.py)  y  api (uvicorn)

qdrant (healthy)
     ↓
ingestor: python -m src.ingestion → exit 0
```

`simulator` y `api` solo arrancan cuando `migrator` ha terminado correctamente (`service_completed_successfully`). Si la migración o el seed fallan, ninguno de los dos se inicia. Ningún servicio depende de `ingestor`: si falla, la planta sigue funcionando.

### 3. Comprobar servicios y logs

```bash
docker compose ps -a
docker compose logs migrator
docker compose logs ingestor
docker compose logs --tail=100 simulator
docker compose logs -f api
docker compose logs -f simulator
```

En `docker compose ps -a`, `factoria_migrator` y `factoria_ingestor` deben aparecer como `Exited (0)` y `factoria_qdrant` como `Up (healthy)`.

Un seed repetido y sin cambios debe mostrar:

```text
machines_created: 0
sensors_created: 0
definitions_created: 0
definitions_updated: 0
definitions_unchanged: 165
```

### 4. Detener conservando PostgreSQL

```bash
docker compose down
```

Para eliminar también el volumen y reconstruir desde cero:

```bash
docker compose down -v
```

> `down -v` elimina todo el contenido de PostgreSQL. Úsalo únicamente cuando quieras borrar deliberadamente los datos.

## Base de conocimiento vectorial (Qdrant)

El servicio `ingestor` ejecuta `assistant/src/ingestion/`:

1. Lee `data/alarm_catalogs/catalogo_completo_alarmas.json`.
2. Compone para cada ficha un texto con nombre, máquina, componente, descripción, causas probables, palabras clave y pasos de resolución.
3. Lo vectoriza con el modelo de embeddings configurado (`text-embedding-3-small`, 1536 dimensiones, distancia coseno).
4. Guarda cada ficha como un punto de `factoria_alarms_kb`, con la ficha completa, `sensor_type` y `content_hash` en el payload.

Cada punto usa un identificador UUIDv5 derivado de `alarm_id`, así que repetir la ingesta nunca duplica puntos. Además, solo se vectorizan las fichas nuevas o cuyo `content_hash` ha cambiado: una segunda ejecución sin cambios no llama a OpenAI y muestra:

```text
'created': 0, 'updated': 0, 'unchanged': 165, 'points_in_collection': 165
```

Índices de payload para búsquedas filtradas: `machine_id`, `alarm_code`, `sensor_type`, `severity` y `required_profile` (`keyword`), y `loto_required` (`bool`).

- Dashboard: [http://localhost:6333/dashboard](http://localhost:6333/dashboard).
- Ingesta manual desde el host, con Qdrant arrancado:

```bash
cd assistant
QDRANT_URL=http://localhost:6333 PYTHONPATH=. uv run python -m src.ingestion
```

## Comprobación funcional mediante la API

```bash
curl http://127.0.0.1:8000/status
curl http://127.0.0.1:8000/machines
curl http://127.0.0.1:8000/alarm-definitions
curl "http://127.0.0.1:8000/alarms?status=ACTIVE"
```

Para resolver una ocurrencia, utiliza el `alarm_id` obtenido en `/alarms`:

```bash
curl -X PATCH http://127.0.0.1:8000/alarms/20/resolve
```

Después vuelve a consultar la máquina y `/status`. El código resuelto debe desaparecer de `current_errors`; la máquina solo estará `ONLINE` si no tiene ninguna otra alarma activa.

## Migraciones y seed manuales

El `head` actual de Alembic es `66497a22d88f` (columnas de la ficha técnica enriquecida en `alarm_definitions`).

```bash
docker compose run --rm migrator uv run alembic current
docker compose run --rm migrator uv run alembic upgrade head
docker compose run --rm migrator uv run python -m src.storage.seed.seed
```

Validar el catálogo sin conservar cambios:

```bash
docker compose run --rm migrator \
  uv run python -m src.storage.importers.alarm_catalog_importer \
  data/alarm_catalogs --dry-run
```

El importador es transaccional e idempotente: valida todos los CSV antes de confirmar, crea los registros ausentes, actualiza los modificados y no duplica los existentes.

## Desarrollo local

Requisitos:

- Python 3.12 o superior.
- `uv`.
- PostgreSQL accesible mediante `DATABASE_URL`.

Con PostgreSQL de Docker activo:

```bash
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/factoria"
uv run alembic upgrade head
uv run python -m src.storage.seed.seed
uv run uvicorn src.api.main:app --reload --port 8000
```

En otra terminal, para ejecutar el simulador:

```bash
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/factoria"
uv run main.py
```

## Pruebas y CI

La suite contiene 43 pruebas unitarias y no necesita una DDBB. Comprueba:

- Contrato de los cinco CSV.
- Correspondencia del catálogo rico JSON con los cinco CSV y presencia de sus campos.
- Carga de la ficha enriquecida por el importador y rechazo de catálogos JSON inconsistentes.
- Exposición de los campos enriquecidos en la respuesta de `/alarm-definitions`.
- 165 definiciones y 81 grupos.
- Códigos `STACK` de Denester.
- Extracción y validación de `sensor_type`.
- Selección de fallos asociados y todavía no activos.
- Activación, deduplicación, validación y resolución.
- Intervalo del simulador sin esperas reales.
- Recarga del estado después de una resolución externa.
- Configuración de relaciones SQLAlchemy.

Ejecución equivalente al workflow de GitHub Actions:

```bash
uv run ruff check .
DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/factoria_test" \
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
PYTHONPATH=. \
uv run pytest -q
```

Para el servicio del asistente (`assistant/`), con 29 pruebas (contratos, ingesta en Qdrant en memoria, `HttpPlantClient` con `MockTransport`, Router SQL/RAG, grafo LangGraph del Copiloto, streaming SSE y flujo autónomo HITL con `MemorySaver`/`interrupt()`, sin OpenAI ni Docker):

```bash
cd assistant
uv run ruff check --config ../ruff.toml .
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=. uv run pytest -q
```

La URL es necesaria para construir el engine durante los imports. Las pruebas usan dobles y no intentan conectarse a ella. El workflow `.github/workflows/ci.yml` ejecuta las pruebas unitarias (`tests`, `assistant-tests`), el linter (`ruff.toml`) y el chequeo/build de `frontend/` (`frontend-build`) en cada pull request.

## Interfaz HMI (`frontend/`)

La interfaz operativa (`frontend/`) es una SPA en React + TypeScript + Tailwind CSS (Vite) con estética FactorIA:

- **Navegación por Topbar sin scroll vertical:** cabecera compacta con pestañas entre **Planta en Vivo** (operativa), **Orquestación · HITL** (`JUP-12`) y **Copiloto IA** (`JUP-13`).
- **Planta en Vivo:** línea de 5 máquinas en orden de proceso (`DENESTER-01 → TERMOFORMADORA-01 → ESTUCHADORA-01 → SERIALIZADORA-01 → ENCAJADORA-01`), refresco automático cada 5s (con pausa y actualización manual) y panel de detalle con scroll interno para alarmas activas y sensores.
- **Proxy inverso:** tanto Vite (`server.proxy` en desarrollo) como Nginx (`nginx.conf` en Docker) reenvían `/api/plant/` → `plant-api:8000` y `/api/assistant/` → `assistant-api:8001` (con `proxy_buffering off` para SSE). Así el navegador siempre llama al mismo origen sin CORS ni URLs fijas en el bundle.

### Con Docker Compose

```bash
docker compose up --build -d db migrator simulator api frontend
```

La interfaz queda accesible en `http://localhost:3000`.

### Desarrollo local (`frontend/`)

```bash
cd frontend
npm ci
npm run dev        # Servidor de desarrollo con proxy hacia :8000 y :8001
npm run typecheck  # Comprobación estricta TypeScript
npm test           # Pruebas unitarias (Vitest)
npm run build      # Compilación de producción en frontend/dist/
```

La comprobación de PostgreSQL se realiza funcionalmente arrancando Docker y consultando la API, separada del CI unitario.

## Documentación técnica y arquitectura

El detalle de arquitectura objetivo, decisiones de diseño y planificación vive en [`docs/`](docs/README.md):

- [Arquitectura objetivo](docs/ARQUITECTURA.md) y [ADRs](docs/adr/README.md) (`ADR-001`..`ADR-005`).
- [Estado actual](docs/STATUS.md), [Backlog del equipo](docs/BACKLOG.md), [Roadmap](docs/ROADMAP.md) y [Bitácora](docs/BITACORA.md).
- [Servicio asistente (`assistant-api`)](assistant/README.md).

## Estructura principal

```text
factoria/
├── .github/workflows/ci.yml
├── alembic/versions/
├── assistant/                      # Servicio IA (FastAPI + LangGraph + Qdrant)
│   ├── src/
│   │   ├── api/
│   │   ├── config/
│   │   ├── graph/                  # Router SQL/RAG y grafo LangGraph del Copiloto
│   │   ├── ingestion/              # Ingesta idempotente del catálogo en Qdrant
│   │   ├── prompts/                # Plantillas y formateo de prompts desacoplados
│   │   ├── retrieval/              # Cliente HTTP plant-api y retriever Qdrant
│   │   └── schemas/
│   ├── tests/
│   ├── Dockerfile
│   └── pyproject.toml
├── data/alarm_catalogs/            # 5 CSV del seed + catálogo rico JSON (165 fichas)
├── docs/                           # Arquitectura, ADRs, backlog, roadmap y diagramas SVG
├── frontend/                       # HMI React + TypeScript + Tailwind (Vite + Nginx)
│   ├── src/
│   │   ├── api/                    # Cliente HTTP tipado contra /api/plant
│   │   ├── components/             # Header KPIs, línea de 5 máquinas, detalle y slots JUP-12/13
│   │   ├── hooks/                  # Polling cada 5s con AbortController y pausa
│   │   ├── types/                  # Contratos TypeScript espejo de Pydantic
│   │   └── utils/                  # Orden físico de línea, estado derivado y tests Vitest
│   ├── Dockerfile                  # Build multi-stage Node 22 -> Nginx 1.27
│   ├── nginx.conf                  # SPA fallback y proxy inverso /api/plant y /api/assistant
│   ├── package.json
│   └── vite.config.ts
├── src/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── alarm_definitions.py
│   │   │   ├── alarms.py
│   │   │   ├── machines.py
│   │   │   └── status.py
│   │   └── schemas/
│   ├── domain/
│   │   ├── alarm.py
│   │   ├── alarm_definition.py
│   │   ├── machine.py
│   │   ├── plc.py
│   │   └── sensor.py
│   ├── services/alarm_event_service.py
│   ├── storage/
│   │   ├── connectors/postgresql.py
│   │   ├── entities/
│   │   ├── importers/alarm_catalog_importer.py
│   │   ├── repositories/
│   │   └── seed/seed.py
│   └── app.py
├── tests/
├── docker-compose.yml
├── Dockerfile
├── main.py
├── pyproject.toml
└── ruff.toml
```

## Limitaciones actuales

- La ingesta en Qdrant no elimina los puntos de alarmas retiradas del catálogo, igual que el seed con las definiciones.
- La ingesta necesita `OPENAI_API_KEY` aunque no haya fichas pendientes de vectorizar.
- El simulador representa señales lógicas y no se comunica todavía con un PLC, MQTT u OPC-UA real.
- Solo se admiten las severidades `ERROR` y `CRITICAL_ERROR` definidas por el importador.
- El seed no elimina ni desactiva automáticamente una definición retirada de un CSV.
- La API no tiene autenticación ni autorización.
