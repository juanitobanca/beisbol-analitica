# Feature: Robustez del parsing por dominio

> Status: Draft
> Source: plan de optimización del scraper (paso 4), aprobado en conversación

## Overview

Los scrapers de dominio (boxscore, play-by-play, contexto, people, transacciones) asumen claves presentes (`officials`, `teams`, `allPlays`, `playEvents`, `runners`): una clave ausente pierde el juego entero, y un fallo a mitad de un juego puede dejar datasets desalineados. Este spec define parsing defensivo con fallo aislado por juego.

## Business Context

La API no garantiza forma estable en todos los juegos (dobles carteleras, juegos raros de ligas menores, respuestas parciales). Un solo juego con forma inesperada no debe tumbar su chunk ni corromper datos silenciosamente.

## User Stories

### US-001: Juego parcial no se pierde entero

**As a** operador del scraper
**I want to** que un juego con secciones ausentes aporte lo que tenga en vez de perderse completo
**So that** un campo nuevo o ausente de la API no cueste juegos

**Acceptance Criteria:**
- [ ] Un juego sin clave `officials` igual aporta boxscore y contexto
- [ ] Un juego sin `playEvents` en un turno registra el turno sin eventos

### US-002: Fallo aislado por juego

**As a** operador del scraper
**I want to** que el error de un juego no contamine ni tumbe su chunk
**So that** el resto de juegos del chunk se procesa con normalidad

**Acceptance Criteria:**
- [ ] Un juego con JSON roto aparece en `failed_game_pks` y el chunk continúa
- [ ] Ningún dataset acumula filas a medias del juego fallido

## Functional Requirements

### FR-001: Accesos defensivos — Must Have

WHEN una clave opcional de la respuesta falta o llega con forma inesperada
THE SYSTEM SHALL usar valor por defecto en vez de lanzar excepción
SO THAT el juego aporte sus secciones presentes

### FR-002: Aislamiento de error por juego — Must Have

WHEN el parsing de un juego falla de forma irrecuperable
THE SYSTEM SHALL descartar solo ese juego, reportarlo y continuar el chunk
SO THAT un juego roto no cueste el chunk

### FR-003: Alineación garantizada o descarte — Must Have

THE SYSTEM SHALL insertar un juego solo si todos sus datasets quedan alineados; si no, lo descarta completo con log
SO THAT nunca se escriban filas a medias

### FR-004: Transacciones concurrentes por equipo — Should Have

THE SYSTEM SHALL obtener transacciones de equipos en paralelo con el mismo techo del pipeline
SO THAT las ligas con muchos equipos no serialicen esta fase

### FR-005: Sin tragar errores en silencio — Should Have

WHEN se descarta una sección o un juego
THE SYSTEM SHALL registrar qué juego y qué sección, a nivel warning o superior
SO THAT lo descartado sea auditable

## Non-Functional Requirements

### NFR-001: Fiabilidad

- Ningún juego con forma inesperada tumba su chunk; todo descarte queda en el log con su motivo.

### NFR-002: Sin nuevas dependencias

- Solo librería estándar más lo ya declarado en `scraper/pyproject.toml`.

## Out of Scope

- Reintentos HTTP (spec 001) y fan-out del pipeline (spec 002).
- Idempotencia de escritura (spec 003) y operación por ligas (spec 005).
- Nuevos dominios de datos; solo endurecer los existentes.

## Decisions

### D-001: Todo o nada por juego se mantiene

**Decision:** Un juego se fusiona solo si sus endpoints/datasets quedan completos y alineados.
**Reason:** Evita filas a medias, que son peores que un juego reportado como fallido y reintentable.
**Source:** plan de optimización aprobado en conversación.
**Impacts:** FR-002, FR-003

## Questions

Sin preguntas abiertas: el comportamiento quedó definido en el plan aprobado.

## Glossary

- **Dataset alineado:** todas sus columnas tienen la misma longitud (una fila completa por índice).
- **Clave opcional:** campo de la respuesta que puede faltar según el juego.
