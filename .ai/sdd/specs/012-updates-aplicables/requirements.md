# Feature: UPDATEs aplicables por tabla en atributos

> Status: Draft
> Source: caza de bugs en `database/` (bug 2: 21 UPDATEs a columnas inexistentes)

## Overview

El generador de `update_table_attributes.sql` emite sus 48 `UPDATE` en bloque para las 8 tablas, pero 21 apuntan a columnas que el DDL no tiene (p. ej. `teamName` en splits, `playerName` en park factors). Solo el modo `--execute` los traga en silencio; por la vía `procedures.sql` escupen error, y como el archivo no contiene `ROLLBACK TO`, cualquier runner que aborte al primer error lo deja aplicado a medias. Regenerar no lo arregla: la salida fresca trae los mismos 21.

## Business Context

Un archivo que falla a medias según quién lo ejecute no es confiable: en CLI deja ruido de errores, en otro runner deja tablas actualizadas a medias. Y cada regeneración propaga el problema en vez de resolverlo.

## User Stories

### US-001: Corrida sin errores de columna

**As a** operador de la base
**I want to** que `procedures.sql` complete el paso de atributos sin errores de columna inexistente
**So that** el log de una corrida limpia no tenga 21 errores conocidos

**Acceptance Criteria:**
- [ ] Una corrida completa sobre el esquema actual reporta cero errores de columna en ese paso
- [ ] El comportamiento no depende del runner (CLI, script Python u otro)

### US-002: Generados sin UPDATEs imposibles

**As a** desarrollador
**I want to** que la salida del generador solo contenga `UPDATE` aplicables al esquema
**So that** regenerar nunca reintroduzca el problema

**Acceptance Criteria:**
- [ ] Un chequeo esquema-vs-generado (tipo PRAGMA por tabla) reporta cero UPDATEs inaplicables
- [ ] Regenerar tras un cambio de DDL mantiene ese cero sin edición manual

## Functional Requirements

### FR-001: Sin referencias rotas — Must Have

THE SYSTEM SHALL no incluir `UPDATE` a columnas inexistentes en el esquema actual
SO THAT el archivo corra igual en cualquier runner

### FR-002: Aplicabilidad por tabla — Must Have

WHEN una tabla no tiene una columna de atributo
THE SYSTEM SHALL omitir ese `UPDATE` para esa tabla en vez de emitirlo y fallar
SO THAT cada tabla reciba solo lo que puede aplicar

### FR-003: Chequeo de sincronía esquema-generado — Should Have

THE SYSTEM SHALL ofrecer una comprobación de que ningún `UPDATE` comprometido apunta a columnas inexistentes
SO THAT una regresión se detecte antes de correr `procedures.sql`

## Non-Functional Requirements

### NFR-001: Independencia del runner

- El mismo archivo produce el mismo resultado en CLI SQLite y en ejecución por script.

## Out of Scope

- Unión correcta de `opposingTeamName` (spec 011).
- Trazabilidad general de generados (spec 010).
- Agregar columnas nuevas al DDL salvo que Q-001 lo decida.

## Decisions

Sin decisiones cerradas: la dirección del fix está en Q-001.

## Questions

### Q-001: ¿Recortar el generador o ensanchar el DDL?

**Status:** open
**Why it matters:** Hay dos formas de eliminar los 21 UPDATEs imposibles: no emitirlos, o crear las columnas. Cambia DDL, generador y el ancho de las tablas split/park factors.
**Recommended:** Opción A — recortar el generador, porque las tablas split no necesitan nombres denormalizados y el cambio es mínimo y reversible.

| Option | Answer | Choose this if... | Impact |
|--------|--------|-------------------|--------|
| A | El generador omite UPDATEs inaplicables por tabla | se prefiere el cambio mínimo | FR-002 filtra por esquema |
| B | Se agregan las columnas faltantes al DDL | esos nombres aportan valor en esas tablas | FR-002 se cumple ensanchando tablas |
| Custom | [User-defined answer] | None of the options fit | Update requirements accordingly |

## Glossary

- **UPDATE inaplicable:** sentencia que referencia una columna inexistente en su tabla destino.
- **Runner:** herramienta que ejecuta el `.sql` (CLI SQLite, script Python, GUI).
