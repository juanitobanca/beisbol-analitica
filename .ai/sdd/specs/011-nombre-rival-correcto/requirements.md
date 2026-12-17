# Feature: Nombre de rival correcto en agregados

> Status: Draft
> Source: caza de bugs en `database/` (bug 1: `opposingTeamName` mal unido)

## Overview

El `update_table_attributes.sql` que ejecuta `procedures.sql` resuelve `opposingTeamName` uniendo por el equipo propio (`teamId`) en vez del rival (`opposingTeamId`). El generador se corrigió en `e30b9ab` ("Updating opposingTeamID") pero el `.sql` nunca se regeneró, así que lo que corre en producción escribe el nombre equivocado sin ningún error en las tablas que tienen ambas columnas (`agg_batting_stats`, `agg_pitching_stats`, splits).

## Business Context

Es corrupción silenciosa: ningún error avisa y los agregados muestran el rival equivocado. Todo análisis de "vs. rival" sobre esas tablas queda invalidado hasta corregirse y re-ejecutarse.

## User Stories

### US-001: Rival bien resuelto

**As a** analista
**I want to** que `opposingTeamName` contenga el nombre del equipo rival según `games`
**So that** los análisis por rival sean confiables

**Acceptance Criteria:**
- [ ] Para una muestra de juegos, `opposingTeamName` coincide con el rival real en `games`
- [ ] Ninguna fila con rival conocido queda en NULL o con el nombre propio

### US-002: Generado y comprometido en sync

**As a** desarrollador
**I want to** que regenerar produzca byte a byte el `.sql` comprometido
**So that** lo que corre `procedures.sql` sea lo que el generador dice

**Acceptance Criteria:**
- [ ] Regenerar con el comando documentado produce cero diff contra el `.sql` del repo

## Functional Requirements

### FR-001: Unión por el rival — Must Have

WHEN se resuelve `opposingTeamName`
THE SYSTEM SHALL unir por la clave del equipo rival, no por la del propio
SO THAT el nombre escrito sea el del oponente

### FR-002: SQL regenerado — Must Have

THE SYSTEM SHALL ejecutar en `procedures.sql` un `.sql` idéntico a la salida actual del generador
SO THAT el fix del generador llegue a producción

### FR-003: Nombres ya escritos se corrigen — Should Have

WHEN se re-ejecuta el archivo corregido sobre datos existentes
THE SYSTEM SHALL dejar `opposingTeamName` correcto sin duplicar ni perder filas
SO THAT el histórico se repara con la misma operación

## Non-Functional Requirements

### NFR-001: Exactitud de datos

- Tras el fix, una auditoría `opposingTeamName` vs `games` no reporta discrepancias.

## Out of Scope

- UPDATEs a columnas inexistentes (spec 012).
- Trazabilidad general de generados (spec 010).
- Nuevos atributos o tablas.

## Decisions

### D-001: La fuente de verdad es el generador

**Decision:** El fix vive en el generador y el `.sql` se regenera; no se edita la salida a mano.
**Reason:** Evita que la próxima regeneración pise el arreglo (lo que causó este bug).
**Source:** caza de bugs en `database/`.
**Impacts:** FR-002

## Questions

### Q-001: ¿Backfill del histórico o solo hacia adelante?

**Status:** open
**Why it matters:** Define si se re-ejecutan los UPDATEs sobre datos ya cargados o solo corren para cargas nuevas.
**Recommended:** Opción A — re-ejecutar, porque estos `UPDATE` son idempotentes por naturaleza y reparan el histórico con la misma operación.

| Option | Answer | Choose this if... | Impact |
|--------|--------|-------------------|--------|
| A | Re-ejecutar el archivo corregido sobre todo | se quiere histórico consistente | FR-003 cubre la reparación |
| B | Solo hacia adelante | el histórico se congela con el error | FR-003 se elimina y se documenta el corte |
| Custom | [User-defined answer] | None of the options fit | Update requirements accordingly |

## Glossary

- **Backfill:** re-ejecutar una carga sobre datos históricos ya existentes.
- **En sync:** el `.sql` coincide byte a byte con la salida de su generador.
