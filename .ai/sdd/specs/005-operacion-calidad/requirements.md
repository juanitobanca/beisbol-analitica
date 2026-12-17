# Feature: Operación por ligas y calidad del scraper

> Status: Draft
> Source: plan de optimización del scraper (paso 5), aprobado en conversación

## Overview

`orchestrator.sh` lanza las 11 ligas en paralelo sin `set -e`, con batches de hasta 50.000 juegos, un rango 2026 solapado y sin logs por liga; además el repo no tiene suite de tests y los gates (`ruff`, `mypy`) no están en verde. Este spec define una operación reproducible y gates de calidad ejecutables.

## Business Context

La carga histórica completa depende de ese script: si una liga falla en silencio, si dos rangos se solapan o si SQLite se bloquea por writes concurrentes, el resultado es staging incompleto o duplicado sin que nadie se entere hasta los agregados.

## User Stories

### US-001: Corrida multiga reproducible

**As a** operador del scraper
**I want to** un script que falle en voz alta, guarde log por liga y no solape rangos
**So that** una carga histórica sea auditable y repetible

**Acceptance Criteria:**
- [ ] Cualquier error detiene la liga afectada con código de salida distinto de cero
- [ ] Cada liga deja su propio log y no hay rangos de fechas solapados

### US-002: Gates de calidad ejecutables

**As a** desarrollador del scraper
**I want to** comandos documentados de lint, tipos y tests que pasen en limpio
**So that** cada cambio se verifique igual

**Acceptance Criteria:**
- [ ] `ruff check` y `mypy` pasan sobre el código tocado por los specs 001–004
- [ ] Existe una suite mínima que cubre reintentos, schedule, escritura y un scraper con JSON incompleto

## Functional Requirements

### FR-001: Script multiga robusto — Must Have

WHEN se ejecuta la carga histórica
THE SYSTEM SHALL fallar en voz alta ante errores, registrar un log por liga, usar batches razonables y rangos sin solape
SO THAT la carga sea auditable y repetible

### FR-002: SQLite sin writes concurrentes — Must Have

WHEN el motor es SQLite
THE SYSTEM SHALL correr las ligas de forma secuencial por defecto
SO THAT no haya bloqueos por escrituras concurrentes

### FR-003: Gates en verde — Must Have

THE SYSTEM SHALL mantener `ruff check` y `mypy` sin errores sobre el código de los specs 001–004, con los comandos documentados
SO THAT cada cambio tenga verificación estándar

### FR-004: Suite mínima — Must Have

THE SYSTEM SHALL incluir tests que cubran reintentos HTTP, schedule ordenado, alineación de datasets y un scraper con JSON incompleto
SO THAT una regresión en lo endurecido se detecte sola

### FR-005: Documentación de verificación — Should Have

THE SYSTEM SHALL documentar el comando de corrida de prueba (una fecha, una liga) y la query de cordura staging→base
SO THAT verificar no dependa de memoria tribal

## Non-Functional Requirements

### NFR-001: Coste operativo

- Una carga histórica completa debe poder reanudarse por liga sin empezar de cero (apoyado en el checkpoint del spec 002).

### NFR-002: Dependencias acotadas

- Solo `ruff` y `mypy` (ya declarados como dev) más el framework de tests que se elija en Q-001.

## Out of Scope

- Cambios funcionales de scraping o escritura (specs 001–004).
- CI en la nube o Docker (futuro, no este spec).

## Decisions

### D-001: Secuencial por defecto en SQLite

**Decision:** Las ligas corren en secuencia salvo motor que soporte concurrencia.
**Reason:** SQLite serializa escrituras; el paralelismo actual arriesga locks y corrupción aparente.
**Source:** plan de optimización aprobado en conversación.
**Impacts:** FR-001, FR-002

## Questions

### Q-001: ¿Con qué framework va la suite mínima?

**Status:** open
**Why it matters:** Define la única dependencia de tests del repo y dónde viven (`tests/` + comando).
**Recommended:** Opción A — `pytest`, por ser el estándar y expresar mejor los casos parametrizados.

| Option | Answer | Choose this if... | Impact |
|--------|--------|-------------------|--------|
| A | `pytest` como dependencia dev | se acepta una dependencia nueva de tests | FR-004 usa `pytest -q` |
| B | `unittest` de la librería estándar | se quiere cero dependencias nuevas | FR-004 usa `python -m unittest` |
| Custom | [User-defined answer] | None of the options fit | Update requirements accordingly |

## Glossary

- **Gate:** comando de verificación que debe pasar antes de dar por hecho un cambio.
- **Backfill:** carga de rangos históricos ya pasados.
