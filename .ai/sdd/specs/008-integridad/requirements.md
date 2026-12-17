# Feature: Integridad referencial en base

> Status: Draft
> Source: revisión de `database/` (sección 3), aprobada en conversación

## Overview

Ningún DDL declara `FOREIGN KEY` y 12 de 22 tablas base no tienen `PRIMARY KEY` (`pitches`, `runners`, `transactions`, `actions`, `pickoffs` entre ellas). Las relaciones viven solo en el diagrama y en la disciplina de los `INSERT`: los huérfanos son posibles y nada los detecta.

## Business Context

Sin claves, un `gamePk` inexistente en `pitches`, un `playerId` fantasma en `runners` o un duplicado accidental pasan en silencio y contaminan agregados que nadie cuestiona porque "la base los aceptó".

## User Stories

### US-001: Claves primarias en base

**As a** analista
**I want to** que toda tabla base tenga clave primaria según su clave natural
**So that** los duplicados sean imposibles por construcción, no por suerte

**Acceptance Criteria:**
- [ ] Las 22 tablas base declaran `PRIMARY KEY`
- [ ] Un intento de duplicado falla con error de constraint, no con filas de más

### US-002: Foráneas activas, no decorativas

**As a** analista
**I want to** que las relaciones del ERD existan como `FOREIGN KEY` y se verifiquen en cada conexión
**So that** los huérfanos se rechacen al escribir, no se descubran al agregar

**Acceptance Criteria:**
- [ ] Las relaciones juego→jugadas, juego→jugadores y juego→equipos están declaradas
- [ ] Con enforcement activo, insertar un `gamePk` inexistente falla

## Functional Requirements

### FR-001: PK en toda tabla base — Must Have

THE SYSTEM SHALL declarar `PRIMARY KEY` en las 22 tablas base según su clave natural
SO THAT los duplicados sean imposibles por construcción

### FR-002: FK declaradas — Must Have

THE SYSTEM SHALL declarar como `FOREIGN KEY` las relaciones documentadas en el ERD
SO THAT el esquema refleje el modelo real

### FR-003: Enforcement en cada conexión — Must Have

WHEN cualquier cliente escribe (scraper, CLI, scripts)
THE SYSTEM SHALL operar con verificación de foráneas activa
SO THAT las claves se verifiquen siempre, no solo en teoría

### FR-004: Auditoría previa de huérfanos — Must Have

WHEN se activen las claves sobre datos existentes
THE SYSTEM SHALL exigir un reporte de huérfanos en cero o con plan de limpieza
SO THAT no se encienda enforcement sobre datos rotos

### FR-005: Índices para las foráneas — Should Have

THE SYSTEM SHALL indexar las columnas de join más usadas
SO THAT los joins no paguen la integridad con lentitud

## Non-Functional Requirements

### NFR-001: Integridad

- Tras el cambio, es imposible insertar una jugada de un juego inexistente.

### NFR-002: Rendimiento

- Los joins base habituales mantienen o mejoran su tiempo con los nuevos índices.

## Out of Scope

- Tipos de columnas (spec 009) y DDL seguro (spec 006, que lo habilita).
- Limpieza de staging y política de actualización (spec 007).
- Cambios en agregados.

## Decisions

### D-001: Enforcement por conexión

**Decision:** La verificación de foráneas se activa en cada conexión que escribe, no una sola vez en el archivo.
**Reason:** SQLite lo exige por conexión; activarlo en un solo punto deja al resto sin protección.
**Source:** revisión de `database/` aprobada en conversación.
**Impacts:** FR-003

## Questions

Sin preguntas abiertas: el comportamiento quedó definido en la revisión aprobada.

## Glossary

- **Huérfano:** fila que referencia una clave inexistente (p. ej. jugada sin juego).
- **Enforcement:** verificación activa de constraints al escribir.
