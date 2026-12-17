# Feature: Booleanos con una sola convención

> Status: Draft
> Source: caza de nits en `database/` (flags Y/N vs 0/1)

## Overview

Los flags usan dos convenciones: `doubleHeader`, `tiebreaker` e `ifNecessary` son `TEXT` con `"Y"`/`"N"`, mientras `isTie` e `isComplete` son `INTEGER` 0/1. Cada filtro debe saber qué convención toca y cualquier agregación mezcla ambas.

## Business Context

Es fricción diaria y fuente de bugs tontos (`WHERE doubleHeader = 1` no matchea nada, sin error). Una sola convención elimina la clase entera.

## User Stories

### US-001: Una convención 0/1

**As a** analista
**I want to** todos los flags booleanos en `INTEGER` 0/1 en staging y base
**So that** filtrar y agregar no dependa de la columna

**Acceptance Criteria:**
- [ ] Ninguna columna booleana usa `"Y"`/`"N"`
- [ ] `WHERE doubleHeader = 1` y `WHERE isTie = 1` funcionan igual

## Functional Requirements

### FR-001: Migración de flags Y/N — Must Have

THE SYSTEM SHALL representar los flags actuales `"Y"`/`"N"` (`doubleHeader`, `tiebreaker`, `ifNecessary`) como `INTEGER` 0/1 en staging y base
SO THAT haya una sola convención booleana

### FR-002: Convención registrada — Should Have

THE SYSTEM SHALL documentar 0/1 como convención booleana del warehouse
SO THAT las columnas futuras la sigan

## Non-Functional Requirements

### NFR-001: Compatibilidad de motores

- `INTEGER` 0/1 funciona igual en SQLite y PostgreSQL.

## Out of Scope

- `dayNight` y otros textos con más de dos valores (no son booleanos).
- Tipos numéricos generales (spec 009); este spec solo unifica booleanos.
- Cambios en agregados salvo que lean estos flags.

## Decisions

### D-001: Convención 0/1

**Decision:** El estándar booleano es `INTEGER` 0/1, por mayoría existente (`isTie`, `isComplete`, `isStrike`…).
**Reason:** Cambiar 3 columnas es más barato que cambiar todas las demás.
**Source:** caza de nits en `database/`.
**Impacts:** FR-001

## Questions

Sin preguntas abiertas: el mapeo Y→1/N→0 es directo.

## Glossary

- **Flag:** columna booleana (verdadero/falso).
