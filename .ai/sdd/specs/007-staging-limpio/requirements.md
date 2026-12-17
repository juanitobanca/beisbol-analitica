# Feature: Staging acotado y estrategia de actualización

> Status: Draft
> Source: revisión de `database/` (sección 2), aprobada en conversación

## Overview

`clean_staging_tables.sql` trae 21 `DELETE` para 22 tablas (falta `stg_transactions`) y nadie lo invoca, así que staging crece sin límite y cada re-corrida paga escaneos `NOT IN` más caros. Además los procedimientos base son SCD0: un dato corregido aguas arriba nunca se actualiza porque el `NOT IN` lo filtra.

## Business Context

Staging sin cota degrada cada carga y `stg_transactions` acumula para siempre. Y sin política de actualización, una corrección (un juego que pasa de Preview a Final) queda congelada en base para siempre sin que nadie lo note.

## User Stories

### US-001: Limpieza completa e integrada

**As a** operador de la base
**I want to** una limpieza que cubra las 22 tablas y corra en el punto definido del flujo
**So that** staging no crezca sin límite

**Acceptance Criteria:**
- [ ] La limpieza nombra las 22 tablas `stg_*` incluida `stg_transactions`
- [ ] Tras una corrida completa, staging no conserva juegos ya promovidos a base

### US-002: Correcciones que se propagan o se declaran

**As a** operador de la base
**I want to** que un dato corregido se actualice en base, o que exista una política escrita de no-actualización
**So that** no haya silencios: o se propaga o se sabe que no

**Acceptance Criteria:**
- [ ] Re-correr con un juego corregido refleja el cambio en base, o la política SCD0 queda documentada por tabla
- [ ] Ningún caso queda en "se ignora sin decirlo"

## Functional Requirements

### FR-001: Limpieza total — Must Have

THE SYSTEM SHALL limpiar las 22 tablas `stg_*`, incluida `stg_transactions`
SO THAT ninguna tabla acumule para siempre

### FR-002: Limpieza integrada al flujo — Must Have

WHEN termina la promoción staging → base
THE SYSTEM SHALL ejecutar la limpieza en el punto definido del flujo
SO THAT staging quede acotado tras cada corrida

### FR-003: Re-corrida estable — Must Have

WHEN se re-ejecuta la promoción sobre staging ya procesado
THE SYSTEM SHALL comportarse como no-op en base
SO THAT re-correr sea seguro y barato

### FR-004: Política de actualización — Should Have

WHEN un dato ya cargado cambia aguas arriba
THE SYSTEM SHALL actualizarlo o dejar constancia documentada de que no se actualiza
SO THAT no existan congelamientos silenciosos

## Non-Functional Requirements

### NFR-001: Rendimiento

- El coste de una re-corrida no debe crecer con el histórico acumulado en staging.

## Out of Scope

- Dónde vive la dedup del scraper (spec 003, Q-001 relacionada).
- Tipos de columnas (spec 009) y claves (spec 008).
- Nuevos dominios o agregados.

## Decisions

Sin decisiones cerradas: la estrategia de actualización está en Q-001.

## Questions

### Q-001: ¿Upsert o SCD0 declarado?

**Status:** open
**Why it matters:** Define si base actualiza filas existentes, las reemplaza por rango, o congela por política. Cambia los 22 procedimientos. Relacionada con 003/Q-001 (frontera scraper vs `procedures.sql`).
**Recommended:** Opción A — upsert por clave natural, porque las correcciones de la API son reales (estados de juego, biografías).

| Option | Answer | Choose this if... | Impact |
|--------|--------|-------------------|--------|
| A | Upsert por clave natural en base | las correcciones deben propagarse | FR-004 actualiza filas existentes |
| B | SCD0 documentado por tabla | se prefiere inmutabilidad histórica | FR-004 se cumple con política escrita |
| Custom | [User-defined answer] | None of the options fit | Update requirements accordingly |

## Glossary

- **SCD0:** dimensión que nunca actualiza: lo cargado queda congelado.
- **Upsert:** inserta si no existe, actualiza si existe.
- **Promoción:** paso staging → base.
