# Feature: Tipos numéricos reales en staging

> Status: Draft
> Source: revisión de `database/` (sección 4), aprobada en conversación

## Overview

Staging abusa de `TEXT`: solo `stg_play_pitch` tiene 41 columnas de texto contra 18 numéricas, incluyendo velocidades y coordenadas Statcast (`startSpeed`, `endSpeed`, `launchSpeed`, `pX`, `pZ`). Eso riega `CAST` por los procedimientos —hasta un `REPLACE(season, ".", "")` especial para LMB— y deja orden y aritmética a merced del formato.

## Business Context

Cada `CAST` regado es un lugar donde un formato inesperado rompe o, peor, ordena mal en silencio (`"100" < "99"` como texto). Los tipos correctos en origen eliminan toda una clase de bugs.

## User Stories

### US-001: Números como números

**As a** analista
**I want to** columnas `INTEGER`/`REAL` para los campos numéricos de la API
**So that** agregar, ordenar y filtrar no dependa de conversiones

**Acceptance Criteria:**
- [ ] Velocidades, coordenadas y conteos Statcast son columnas numéricas en staging
- [ ] Ningún procedimiento necesita `CAST` para aritmética u orden sobre esos campos

### US-002: Fechas con formato canónico

**As a** analista
**I want to** fechas en ISO (`YYYY-MM-DD`) documentado como único formato en staging
**So that** los filtros por rango no fallen por formatos mezclados

**Acceptance Criteria:**
- [ ] El formato de fecha en staging está documentado y es único
- [ ] El caso LMB (temporada con punto) está cubierto sin hacks regados

## Functional Requirements

### FR-001: Columnas numéricas — Must Have

THE SYSTEM SHALL declarar `INTEGER`/`REAL` para los campos numéricos de la API en staging
SO THAT la aritmética y el orden sean correctos por construcción

### FR-002: Sin CAST para lo numérico — Must Have

THE SYSTEM SHALL no requerir conversiones en procedimientos para operar esos campos
SO THAT desaparezca la clase de bugs de formato

### FR-003: Formato único de fecha — Should Have

THE SYSTEM SHALL documentar y usar un único formato de fecha en staging
SO THAT los rangos filtren siempre igual

## Non-Functional Requirements

### NFR-001: Compatibilidad de motores

- Los tipos elegidos funcionan igual en SQLite y en el PostgreSQL declarado compatible.

## Out of Scope

- Claves e índices (spec 008) y DDL seguro (spec 006, orden recomendado antes).
- Tipos en base y agregados (posterior, una vez staging quede fijo).
- Cambios en el scraper salvo coordinar los dtypes de inserción.

## Decisions

### D-001: TEXT solo para lo textual

**Decision:** `TEXT` queda para texto genuino y fechas ISO; todo lo numérico va en columna numérica.
**Reason:** Elimina conversiones y ordenamientos alfabéticos accidentales.
**Source:** revisión de `database/` aprobada en conversación.
**Impacts:** FR-001, FR-002

## Questions

Sin preguntas abiertas: el comportamiento quedó definido en la revisión aprobada.

## Glossary

- **Statcast:** sistema de tracking de MLB (velocidades, ángulos, coordenadas).
- **CAST:** conversión explícita de tipo en SQL.
