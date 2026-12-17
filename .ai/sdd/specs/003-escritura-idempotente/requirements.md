# Feature: Escritura idempotente y rápida en BD

> Status: Draft
> Source: plan de optimización del scraper (paso 3), aprobado en conversación

## Overview

Cada chunk inserta con `to_sql(append)` sin tamaño de lote ni modo bulk, sin transacción por chunk y sin protección contra duplicados: reejecutar un rango duplica filas en staging. Este spec define una escritura atómica, rápida e idempotente.

## Business Context

Reejecutar rangos es rutinario (reintentos, backfills, correcciones). Si cada reejecución contamina staging con duplicados, los agregados aguas abajo dejan de ser confiables y hay que limpiar a mano.

## User Stories

### US-001: Reejecución sin duplicados

**As a** operador del scraper
**I want to** reejecutar un rango ya cargado sin crear filas duplicadas en staging
**So that** los reintentos y backfills sean seguros

**Acceptance Criteria:**
- [ ] Dos corridas idénticas del mismo rango dejan el mismo número de filas
- [ ] La clave natural de cada tabla (p. ej. `gamePk`, `gamePk+atBatIndex`, `id`) no se repite

### US-002: Inserts por chunk rápidos

**As a** operador del scraper
**I want to** inserciones por lote con parámetros bulk donde el motor lo soporte
**So that** los chunks grandes no se eternicen en la escritura

**Acceptance Criteria:**
- [ ] Un chunk de referencia inserta más rápido que con el `to_sql` por defecto
- [ ] El comportamiento es compatible con SQLite y PostgreSQL vía SQLAlchemy

### US-003: Chunk atómico

**As a** operador del scraper
**I want to** que la inserción de un chunk sea todo o nada
**So that** un fallo a mitad no deje tablas a medias

**Acceptance Criteria:**
- [ ] Si falla una tabla del chunk, ninguna tabla del chunk conserva filas parciales
- [ ] Los datasets vacíos no intentan insertar

## Functional Requirements

### FR-001: Inserción atómica por chunk — Must Have

WHEN se insertan los datasets de un chunk
THE SYSTEM SHALL hacerlo en una transacción (todo o nada)
SO THAT no queden tablas a medias

### FR-002: Sin duplicados al reejecutar — Must Have

WHEN se reejecuta un rango ya cargado
THE SYSTEM SHALL no crear filas duplicadas según la clave natural de cada tabla
SO THAT reintentos y backfills sean seguros

### FR-003: Saltar datasets vacíos — Must Have

WHEN un dataset llega vacío
THE SYSTEM SHALL omitir su inserción
SO THAT no se emitan writes inútiles ni errores evitables

### FR-004: Escritura por lotes eficiente — Should Have

THE SYSTEM SHALL usar tamaño de lote y modo bulk (`chunksize`, `method`) donde el motor lo soporte
SO THAT los chunks grandes inserten más rápido

### FR-005: Validación de alineación — Should Have

THE SYSTEM SHALL mantener la validación de longitudes por columna antes de insertar
SO THAT un dataset desalineado falle con mensaje claro en vez de corromper

## Non-Functional Requirements

### NFR-001: Rendimiento

- La inserción por chunk debe mejorar frente al `to_sql` por defecto en un chunk de referencia documentado.

### NFR-002: Compatibilidad de motores

- SQLite para desarrollo y PostgreSQL declarado compatible; sin SQL específico de un motor.

## Out of Scope

- Reintentos HTTP (spec 001) y paralelismo del pipeline (spec 002).
- Parsing defensivo por dominio (spec 004).
- Transformaciones `procedures.sql` aguas abajo, salvo la decisión de frontera (Q-001).

## Decisions

Sin decisiones cerradas: la estrategia de idempotencia está en Q-001.

## Questions

### Q-001: ¿Dónde se garantiza la idempotencia?

**Status:** open
**Why it matters:** Define si el scraper borra/reemplaza antes de insertar, si hace dedup en memoria, o si staging acepta duplicados y la dedup vive en `procedures.sql`. Cambia el diseño por completo.
**Recommended:** Opción A — dedup en el scraper por clave natural, porque mantiene staging limpio para todos los consumidores.

| Option | Answer | Choose this if... | Impact |
|--------|--------|-------------------|--------|
| A | Dedup en el scraper por clave natural | staging debe quedar limpio siempre | FR-002 se implementa en `db/writer.py` |
| B | Staging permite duplicados, dedup en `procedures.sql` | se prefiere carga rápida y la limpieza aguas abajo | FR-002 se mueve fuera de este spec |
| Custom | [User-defined answer] | None of the options fit | Update requirements accordingly |

## Glossary

- **Clave natural:** columnas que identifican una fila (p. ej. `gamePk`, `gamePk+atBatIndex`).
- **Idempotente:** reejecutar produce el mismo estado que ejecutar una vez.
- **Bulk:** inserción por lotes en una sola operación en vez de fila por fila.
