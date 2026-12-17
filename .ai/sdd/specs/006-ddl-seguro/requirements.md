# Feature: DDL seguro y re-ejecutable

> Status: Draft
> Source: revisión de `database/` (sección 1), aprobada en conversación

## Overview

Los 59 archivos de tablas empiezan con `DROP TABLE IF EXISTS`, así que `setup/tables.sql` sobre una base con datos la vacía entera, y 10 archivos mezclan convenciones (`CREATE TABLE` sin `IF NOT EXISTS`). No existe un modo "asegurar esquema".

## Business Context

Cualquier operador que ejecute el setup para "crear lo que falta" pierde staging, base y agregados sin aviso. El setup debe ser seguro por defecto y destructivo solo bajo orden explícita.

## User Stories

### US-001: Setup seguro por defecto

**As a** operador de la base
**I want to** aplicar el DDL sobre una base con datos sin perder ni una fila
**So that** inicializar o completar el esquema nunca sea una operación de riesgo

**Acceptance Criteria:**
- [ ] Aplicar el setup dos veces seguidas deja los mismos datos (la segunda es no-op)
- [ ] Ningún archivo de tablas del modo seguro contiene `DROP TABLE`

### US-002: Rebuild explícito y documentado

**As a** operador de la base
**I want to** un script separado de reconstrucción total, marcado como destructivo
**So that** empezar de cero siga siendo posible pero consciente

**Acceptance Criteria:**
- [ ] El rebuild exige confirmación o flag explícito y avisa que borra datos
- [ ] El setup normal y el rebuild no comparten archivos de tablas

## Functional Requirements

### FR-001: Setup no destructivo — Must Have

WHEN se aplica el DDL sobre una base con datos
THE SYSTEM SHALL conservar todas las filas existentes
SO THAT el setup sea seguro por defecto

### FR-002: Convención única — Must Have

THE SYSTEM SHALL usar `CREATE TABLE IF NOT EXISTS` (e índices equivalentes) en todo DDL del modo seguro
SO THAT no haya archivos con convención mixta

### FR-003: Rebuild separado — Should Have

THE SYSTEM SHALL ofrecer la reconstrucción total como script aparte, documentado como destructivo
SO THAT empezar de cero siga disponible sin contaminar el setup normal

## Non-Functional Requirements

### NFR-001: Seguridad operativa

- No existe un camino de un solo comando que borre datos sin aviso explícito.

## Out of Scope

- Cambios de columnas, tipos o claves (specs 008, 009).
- Datos y procedimientos de carga (spec 007).
- Migración de bases ya existentes con DDL mixto (se documenta, no se automatiza aquí).

## Decisions

### D-001: Rebuild como script aparte

**Decision:** El `DROP` vive solo en un script de reconstrucción explícito, no en los DDL normales.
**Reason:** Separa el caso raro y peligroso del camino diario y seguro.
**Source:** revisión de `database/` aprobada en conversación.
**Impacts:** FR-001, FR-003

## Questions

Sin preguntas abiertas: el comportamiento quedó definido en la revisión aprobada.

## Glossary

- **Modo seguro:** aplicar DDL sin borrar datos existentes.
- **Rebuild:** reconstrucción total desde cero, destructiva por diseño.
