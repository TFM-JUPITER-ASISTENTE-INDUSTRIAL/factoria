# ADR-005: Documentación Viva y Seguimiento del Proyecto en el Propio Código (*Docs-as-Code*)

- **ID:** `ADR-005`
- **Estado:** `Aceptado`
- **Fecha:** `2026-11-26`
- **Autores / Participantes:** Daniel Aguilera (Arquitecto), Luis Torres, Nitin Babani
- **Relacionado con:** [ARQUITECTURA.md](../ARQUITECTURA.md), [BACKLOG.md](../BACKLOG.md), [ROADMAP.md](../ROADMAP.md)

---

## 1. Contexto y Problema

En proyectos de ingeniería con varios componentes desacoplados (planta simulada, base relacional, base vectorial, orquestador IA e interfaz HMI) y un equipo de tres personas, mantener la arquitectura, las decisiones técnicas y el seguimiento operativo en documentos sueltos externos provoca rápidamente tres problemas:
1. **Divergencia entre diseño y código:** la documentación queda obsoleta respecto a lo implementado en `main`.
2. **Pérdida del porqué:** se recuerda qué se programó, pero no qué alternativas se descartaron ni qué *trade-offs* se aceptaron.
3. **Falta de trazabilidad en revisiones:** los cambios de alcance o contratos no pasan por revisión de pares junto al código.

## 2. Drivers Arquitectónicos y Restricciones

1. **Fuente única de verdad:** Cualquier integrante del equipo debe poder abrir el repositorio y saber al instante en qué fase está el proyecto, qué decisiones están cerradas y qué contratos deben respetar los servicios.
2. **Flujo de trabajo unificado en Git:** Las decisiones arquitectónicas y el backlog evolucionan en ramas y Pull Requests igual que el código fuente.
3. **Portabilidad y cero dependencias externas:** Los diagramas y documentos deben renderizarse directamente en GitHub y editores Markdown locales sin depender de servidores externos ni sintaxis propietarias frágiles.

## 3. Opciones Evaluadas

| Criterio | A: Documentos/wikis externos al repo | B: *Docs-as-Code* en `factorIA/docs/` | C: Un único `README.md` monolítico |
| :--- | :---: | :---: | :---: |
| Sincronización con el código | Baja (fácil desfase) | **Alta** (misma rama/PR que el código) | Media (archivo inmanejable al crecer) |
| Trazabilidad de decisiones | Dispersa | **Completa en `git log`** (ADRs + bitácora) | Pobre |
| Revisión por pares (PRs) | No integrada | **Nativa en GitHub** | Parcial |
| Carga de mantenimiento | Baja | Baja-Media (disciplina de cierre por hito) | Alta |

## 4. Decisión

Se adopta el enfoque ***Docs-as-Code* dentro de `factorIA/docs/`** como fuente única de verdad técnica y operativa del proyecto:

1. **Estructura fija y versionada en Git:**
   - `docs/STATUS.md`: fotografía ejecutiva del estado actual, ramas, tests y acciones inmediatas.
   - `docs/ARQUITECTURA.md`: visión del sistema, glosario de dominio, diagramas de contenedores/flujos y contratos explícitos entre servicios.
   - `docs/adr/ADR-NNN-*.md`: registro formal de cada decisión estructural con alternativas, *trade-offs* y consecuencias.
   - `docs/ROADMAP.md` y `docs/BACKLOG.md`: plan de entregas por hitos, reparto de módulos y tareas verificables (`JUP-XX`).
   - `docs/BITACORA.md`: registro cronológico inverso de hitos y cambios relevantes.
2. **Diagramas en SVG nativo (`docs/diagrams/*.svg`):** Todos los diagramas de arquitectura se crean como archivos SVG versionados e incrustados en Markdown, evitando bloques Mermaid para garantizar fidelidad visual en cualquier visor.
3. **Separación de binarios pesados:** Los catálogos brutos originales, presentaciones y vídeos permanecen fuera del repositorio Git en la carpeta compartida del equipo en Google Drive.
4. **Regla de sincronización post-merge (sin ramas exclusivas de estado):** No se crean ramas ni PRs separadas únicamente para actualizar el estado tras un merge a `main`. Al arrancar la siguiente tarea (`JUP-XX`) desde `main` actualizado, el primer paso dentro de la propia rama de la nueva *feature* es sincronizar `STATUS.md`, `BACKLOG.md`, `ROADMAP.md` y `docs/diagrams/backlog-estado-proyecto.svg` con la PR recién integrada.

## 5. Consecuencias

- **Positivas:** Historial auditable completo de arquitectura y progreso; cualquier nuevo cambio de contrato o diseño se discute en Pull Request; eliminación de dispersión documental.
- **Negativas / Deuda asumida:** Exige disciplina del equipo para actualizar `STATUS.md`, `BITACORA.md` y el ADR afectado al cerrar cada hito o cambiar un contrato.
- **Mitigación:** Mantener documentos breves, con enlaces cruzados claros y una revisión rápida de `STATUS.md` al inicio de cada sprint.

## 6. Contratos y Tareas Derivadas

- Consolidar `docs/` completo en la rama `docs/arquitectura-objetivo-adrs` (`JUP-01` en [BACKLOG.md](../BACKLOG.md)).
- Exigir actualización de `docs/ARQUITECTURA.md` y un nuevo ADR cuando algún sprint modifique contratos entre `plant-api`, `qdrant`, `assistant-api` o `frontend`.

## 7. Referencias

- [docs/README.md](../README.md) — Índice general de documentación del repositorio.
- [docs/adr/0000-template.md](0000-template.md) — Plantilla oficial de ADR del proyecto.
