# Feature: Pipeline y memoria del scraper

> Status: Draft
> Source: plan de optimización del scraper (paso 2), aprobado en conversación

## Overview

Cada juego dispara 3 llamadas HTTP secuenciales (boxscore, play-by-play, contexto), el orden de juegos no es determinista, las fechas llegan a la API en formato crudo, solo se rastrean equipos locales y no hay forma de reintentar solo los juegos fallidos. Este spec define un pipeline paralelo con techo, determinista y reanudable.

## Business Context

En rangos de meses (miles de juegos), la latencia secuencial 3x y la falta de checkpoint convierten cualquier corte en una recarga completa. El operador necesita corridas reproducibles y reintentos baratos.

## User Stories

### US-001: Tres endpoints en paralelo con techo

**As a** operador del scraper
**I want to** que las 3 llamadas de un juego corran en paralelo sin superar nunca `max_workers` hilos
**So that** baje la latencia sin riesgo de ban por exceso de concurrencia

**Acceptance Criteria:**
- [x] La latencia por juego sano tiende a la del endpoint más lento, no a la suma de los tres
- [x] La concurrencia total nunca supera `max_workers`

### US-002: Corrida determinista

**As a** operador del scraper
**I want to** orden de juegos estable y fechas normalizadas a `YYYY-MM-DD`
**So that** dos corridas del mismo rango hagan lo mismo

**Acceptance Criteria:**
- [ ] `get_schedule` devuelve PKs ordenados y sin duplicados
- [ ] `YYYY_MM_DD` y `YYYY-MM-DD` producen la misma consulta

### US-003: Checkpoint de fallidos

**As a** operador del scraper
**I want to** guardar los juegos fallidos y reintentar solo esos
**So that** un corte no obligue a rescrapear todo

**Acceptance Criteria:**
- [ ] Los fallidos quedan en un JSON al terminar con errores
- [ ] `--retry-file` reprocesa solo esos juegos sin consultar el schedule

## Functional Requirements

### FR-001: Fan-out por (juego, endpoint) — Must Have

WHEN se scrapea un chunk
THE SYSTEM SHALL avanzar los 3 endpoints de cada juego en paralelo sin que la concurrencia total supere `max_workers`
SO THAT baje la latencia con un techo global de concurrencia

### FR-002: Fusión todo o nada por juego — Must Have

WHEN un endpoint de un juego falla
THE SYSTEM SHALL excluir el juego completo de la fusión y reportarlo en `failed_game_pks` ordenados
SO THAT no queden datasets a medias

### FR-003: Schedule ordenado y tolerante — Must Have

THE SYSTEM SHALL devolver game PKs ordenados y deduplicados, y tratar `dates` vacío o ausente como cero juegos
SO THAT el pipeline sea determinista y no reviente

### FR-004: Fechas normalizadas y validadas — Must Have

WHEN el CLI recibe `YYYY_MM_DD` o `YYYY-MM-DD`
THE SYSTEM SHALL normalizar a `YYYY-MM-DD` y rechazar otros formatos con error claro
SO THAT la API siempre reciba fechas válidas

### FR-005: Equipos locales y visitantes — Must Have

THE SYSTEM SHALL rastrear `homeId` y `awayId` para las transacciones
SO THAT ningún equipo visto quede sin transacciones

### FR-006: Rango efectivo de transacciones — Must Have

WHEN solo se da `--date`
THE SYSTEM SHALL usar esa fecha como inicio y fin de transacciones, nunca el literal `None`
SO THAT el endpoint de transacciones reciba siempre un rango válido

### FR-007: Validación del CLI — Should Have

THE SYSTEM SHALL rechazar `--lg` desconocido y `batch`/`workers` no positivos con mensaje de uso
SO THAT los errores de invocación fallen al inicio, no a mitad del chunk

## Non-Functional Requirements

### NFR-001: Rendimiento

- La latencia por juego sano tiende al endpoint más lento, no a la suma de los tres.

### NFR-002: Sin nuevas dependencias

- Solo librería estándar más lo ya declarado en `scraper/pyproject.toml`.

## Out of Scope

- Reintentos y backoff HTTP (spec 001).
- Escritura e idempotencia en BD (spec 003).
- Parsing defensivo por dominio (spec 004).
- `orchestrator.sh` y suite de tests (spec 005).

## Decisions

### D-001: Un solo pool con techo max_workers

**Decision:** Las tareas de un juego comparten el techo global de concurrencia; sin concurrencia adicional por juego.
**Reason:** Paraleliza sin multiplicar la concurrencia máxima.
**Source:** plan de optimización aprobado en conversación.
**Impacts:** FR-001

### D-002: Fallback de fechas a --date

**Decision:** Sin rango explícito, las transacciones usan la fecha única.
**Reason:** Evita `startDate=None` y cubre el caso más común (juegos de ayer).
**Source:** plan de optimización aprobado en conversación.
**Impacts:** FR-006

## Questions

Sin preguntas abiertas: el comportamiento quedó definido en el plan aprobado.

## Glossary

- **Chunk:** lote de juegos que se scrapea y luego se inserta en BD.
- **Fan-out:** una tarea por cada combinación (juego, endpoint).
- **Checkpoint:** archivo JSON con los game PKs fallidos para reintentarlos.
