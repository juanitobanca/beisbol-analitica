# Feature: Staging muerto y dimensión de equipos

> Status: Draft
> Source: caza de nits en `database/` (columnas staging sin referencia)

## Overview

`stg_box_team` trae metadatos (`shortName`, `locationName`, `parentOrgId`, `firstYearOfPlay`, `active`…) sin ninguna referencia en procedimientos, y no existe tabla base de equipos: esos datos se scrapean y mueren en staging. Lo mismo aplica a variantes de display (`boxscoreName`, `nameSlug`, etc.) en players/officials.

## Business Context

Se paga scraping, almacenamiento y escaneos `NOT IN` por datos que ningún procedimiento consume. O tienen valor analítico (y deben vivir en una tabla consultable) o son lastre que recortar.

## User Stories

### US-001: Cada columna se usa o se va

**As a** operador de la base
**I want to** que cada columna de staging esté referenciada por algún procedimiento o en una lista documentada de excepciones
**So that** staging no acumule peso muerto

**Acceptance Criteria:**
- [ ] Existe un inventario columna→consumidor para staging
- [ ] Las columnas sin consumidor tienen decisión registrada (dimensión o recorte)

## Functional Requirements

### FR-001: Inventario y decisión por columna — Must Have

THE SYSTEM SHALL registrar para cada columna de staging sin uso si se conserva (con motivo) o se elimina
SO THAT no haya peso muerto por defecto

### FR-002: Metadatos de equipo consultables o fuera — Must Have

THE SYSTEM SHALL ubicar los metadatos de equipo con valor (`locationName`, `parentOrgId`, `firstYearOfPlay`…) en una tabla consultable o dejar de almacenarlos
SO THAT lo que se scrapea sirva o no se pague

## Non-Functional Requirements

### NFR-001: Coste de staging

- El volumen de staging por juego no debe incluir columnas que nada consume.

## Out of Scope

- Flujo de limpieza (spec 007) y tipos (spec 009).
- Claves de la posible tabla nueva (spec 008 como referencia).
- Cambios en el scraper salvo dejar de extraer lo recortado.

## Decisions

Sin decisiones cerradas: dimensión nueva vs recorte está en Q-001.

## Questions

### Q-001: ¿Dimensión de equipos o recorte?

**Status:** open
**Why it matters:** Define si se crea una tabla de equipos o se eliminan las columnas. Cambia DDL, un procedimiento y quizá el scraper.
**Recommended:** Opción A — dimensión de equipos, porque el scrapeo ya está pagado y `parentOrgId`/`firstYearOfPlay` aportan análisis entre ligas.

| Option | Answer | Choose this if... | Impact |
|--------|--------|-------------------|--------|
| A | Tabla base de equipos con los metadatos | los metadatos aportan análisis | FR-002 crea la dimensión |
| B | Recortar las columnas sin uso | se prefiere staging mínimo | FR-002 elimina las columnas |
| Custom | [User-defined answer] | None of the options fit | Update requirements accordingly |

## Glossary

- **Dimensión:** tabla de catálogo (equipos) referenciada por las tablas de hechos.
- **Peso muerto:** columnas almacenadas que ningún procedimiento consume.
