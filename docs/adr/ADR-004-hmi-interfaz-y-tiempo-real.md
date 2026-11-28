# ADR-004: Estrategia de Interfaz HMI/Copiloto y Comunicación en Tiempo Real

- **ID:** `ADR-004`
- **Estado:** `Aceptado`
- **Fecha:** `2026-11-26`
- **Autores / Participantes:** Daniel Aguilera (Arquitecto), Luis Torres, Nitin Babani
- **Relacionado con:** [ADR-001](ADR-001-arquitectura-integracion-ia.md), [ADR-003](ADR-003-agente-herramientas-y-seguridad-hitl.md), [ARQUITECTURA.md](../ARQUITECTURA.md)

---

## 1. Contexto y Problema

Actualmente `factorIA` solo ofrece endpoints REST (`/docs`). Para el **Hito 2 (`2027-01-19`)** y la **Release v1.0 (`2027-02-16`)** necesitamos una interfaz operativa (**HMI — *Human-Machine Interface***) que unifique:
- El estado en vivo de la línea de 5 máquinas y sus alarmas activas.
- El panel del **Modo Simulación Autónoma** mostrando subagentes despachados y órdenes de trabajo.
- El **Copiloto conversacional** con respuestas progresivas y fuentes citadas.
- Los controles de **aprobación humana (*Human-in-the-Loop*)** para alarmas en Copiloto y para cualquier `CRITICAL_ERROR`.

Además, el equipo ya diseñó una identidad visual oficial para **FactorIA** en `04_Web_Comerciales` (`#0B1220`, `#1463FF`, `#00D4FF`, `#FF8A00`).

## 2. Drivers Arquitectónicos y Restricciones

1. **Coherencia de marca:** Reutilizar la paleta, tipografía y estética industrial de `factoria-web`.
2. **Experiencia en tiempo real:** El chat del asistente y el flujo de alarmas/subagentes deben actualizarse sin recargas manuales.
3. **Mantenibilidad en Docker Compose:** Compilar limpio a estáticos servidos con Nginx (o proxy único) dentro del mismo Compose.

## 3. Opciones Evaluadas

| Criterio | A: React + TypeScript + Tailwind (Vite) | B: Streamlit | C: Phaser.js / Canvas 2D |
| :--- | :---: | :---: | :---: |
| Coherencia con `factoria-web` | **Total** | Baja | Media |
| Streaming SSE y control de estado HITL | **Nativo y fluido** | Limitado (re-renders completos) | Bueno pero complejo |
| Productividad vs esfuerzo UI | Media-alta | Muy alta | Baja (mucho código gráfico) |

## 4. Decisión

Se adopta **React + TypeScript + Tailwind CSS (Vite)** en `frontend/` con estética oficial FactorIA:
- **Layout principal en 3 zonas:**
  1. **Línea de Planta en Vivo:** las 5 máquinas en orden de proceso (`DENESTER-01 → TERMOFORMADORA-01 → ESTUCHADORA-01 → SERIALIZADORA-01 → ENCAJADORA-01`) con estado (`ONLINE` / `ERROR` / `CRITICAL_ERROR`), alarmas activas y detalle de sensores.
  2. **Centro de Orquestación y Subagentes:** selector de modo (`Copiloto` vs `Simulación Autónoma`), tarjeta de subagentes por perfil (`OPERATOR`, `MAINTENANCE`, `AUTOMATION`, `QUALITY`) y bandeja de **Órdenes de Trabajo con botón de Aprobación Humana** para pausas HITL.
  3. **Copiloto Conversacional (SSE):** chat en lenguaje natural conectado por **Server-Sent Events (`SSE`)** a `assistant-api`, mostrando citas del procedimiento, medidas inmediatas de seguridad y botón de confirmación cuando proceda resolver una alarma.
- **Transporte en tiempo real:** **SSE** para streaming de tokens del chat y feed de eventos de orquestación + polling ligero o stream de eventos para el estado de planta desde `plant-api`.

## 5. Consecuencias

- **Positivas:** Interfaz profesional alineada con la web comercial ya existente; experiencia fluida en streaming y flujos HITL; separación limpia frontend/backend vía OpenAPI.
- **Negativas / Deuda asumida:** Requiere build Node/Vite en CI y Dockerfile multi-stage para servir la SPA en producción/AWS.
- **Mitigación:** Mantener componentes desacoplados y empezar el frontend en Sprint 2B cuando `plant-api` y `assistant-api` ya tengan sus contratos estables y probados.

## 6. Contratos y Tareas Derivadas

- Definir endpoints REST/SSE consumidos por `frontend/` en [ARQUITECTURA.md](../ARQUITECTURA.md).
- Scaffold de `frontend/` con Vite + React + TS + Tailwind (`JUP-11`) e integración de vistas (`JUP-12`, `JUP-13`).

## 7. Referencias

- Identidad visual de FactorIA (`#0B1220`, `#1463FF`, `#00D4FF`, `#FF8A00`).
- `docs/ARQUITECTURA.md` — Endpoints REST/SSE consumidos por el frontend.
