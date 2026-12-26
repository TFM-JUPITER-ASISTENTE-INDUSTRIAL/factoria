# Documentación Técnica — FactorIA (Proyecto Júpiter)

Documentación de arquitectura, decisiones técnicas, estado del proyecto y planificación del equipo para el repositorio **FactorIA**.

## Índice de Documentos

- **[STATUS.md](STATUS.md)** — Estado actual del proyecto, ramas activas, estado de pruebas y próximos pasos.
- **[ARQUITECTURA.md](ARQUITECTURA.md)** — Arquitectura objetivo del sistema (diagramas de contenedores, flujos de operación, estructura del repositorio y contratos de datos).
- **[BACKLOG.md](BACKLOG.md)** — Reparto de responsabilidades del equipo (Daniel, Luis y Nitin) y backlog detallado por sprints.
- **[ROADMAP.md](ROADMAP.md)** — Plan de entregas, requisitos técnicos del producto y fases de desarrollo en detalle.
- **[BITACORA.md](BITACORA.md)** — Registro cronológico de hitos, decisiones técnicas y revisiones del equipo.
- **[adr/README.md](adr/README.md)** — Registro de Decisiones de Arquitectura (**ADRs**).

---

## Mantenimiento de la Documentación

Para evitar ramas y PRs dedicadas únicamente a sincronizar documentación tras cada merge a `main`:

1. **Al iniciar cualquier nueva tarea `JUP-XX` tras un merge a `main`**, el **primer paso dentro de la propia rama de la feature** es actualizar [STATUS.md](STATUS.md), [BACKLOG.md](BACKLOG.md), [ROADMAP.md](ROADMAP.md) y [backlog-estado-proyecto.svg](diagrams/backlog-estado-proyecto.svg) reflejando el estado real de `main`.
2. **Al cerrar un hito técnico o completar la tarea en la PR**, registrar los avances relevantes en [BITACORA.md](BITACORA.md) (orden cronológico inverso) y marcar la tarea correspondiente en la misma rama antes de abrir la PR.
3. Mantener actualizados [adr/README.md](adr/README.md), [ARQUITECTURA.md](ARQUITECTURA.md) y el `README.md` raíz cuando cambie algún contrato, servicio o comando.
