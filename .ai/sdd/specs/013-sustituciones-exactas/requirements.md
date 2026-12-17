# Feature: Sustituciones defensivas exactas

> Status: Draft
> Source: caza de nits en `database/` (bug latente en `defensive_substitutions.sql`)

## Overview

El procedimiento localiza la sustitución siguiente con `MIN(atBatIndex + playIndex * .1)` y lo parte con `SUBSTR`/`Instr` asumiendo un solo decimal. Con `playIndex >= 10` (turnos de 10+ eventos, reales en béisbol) el parseo apunta a otra fila: `(5,12)` → `6.2` → atBat 6, play 2. Es un bug latente de fila equivocada, no un error visible.

## Business Context

Las sustituciones defensivas alimentan posiciones y splits por juego. Una fila mal apuntada corrompe silenciosamente quién jugó dónde, y nada falla para avisar.

## User Stories

### US-001: Sustitución siguiente exacta

**As a** analista
**I want to** que la sustitución resuelta sea la correcta para cualquier índice de evento
**So that** las posiciones por juego sean confiables

**Acceptance Criteria:**
- [ ] Un caso con `playIndex >= 10` resuelve `(atBatIndex, playIndex)` exactos
- [ ] Ningún cálculo intermedio usa floats para empaquetar índices

## Functional Requirements

### FR-001: Exactitud sin límite de dígitos — Must Have

WHEN se busca la sustitución siguiente a un evento
THE SYSTEM SHALL resolver `(atBatIndex, playIndex)` exactos sin importar el tamaño de `playIndex`
SO THAT turnos largos no desvíen la referencia

### FR-002: Sin floats en el parseo — Must Have

THE SYSTEM SHALL no empaquetar índices en números reales para luego partirlos como texto
SO THAT desaparezca la clase de bug de precisión/formato

### FR-003: Idempotencia del procedimiento — Should Have

THE SYSTEM SHALL mantener el comportamiento re-ejecutable actual del procedimiento
SO THAT el fix no rompa la promoción

## Non-Functional Requirements

### NFR-001: Exactitud

- Cero filas apuntadas a un evento distinto del que corresponde.

## Out of Scope

- Lógica de qué cuenta como sustitución (eventos considerados).
- Tipos y claves (specs 008, 009).
- Resto de `actions`/sustituciones más allá del cálculo del índice.

## Decisions

Sin decisiones cerradas: el método exacto (empaquetado entero, `ROW_NUMBER`, join directo) se define en diseño.

## Questions

Sin preguntas abiertas: cualquier método exacto sirve; el diseño elige.

## Glossary

- **playIndex:** índice secuencial del evento dentro del turno al bate.
- **Sustitución siguiente:** primer evento de sustitución posterior al evento actual, mismo juego/equipo/posición.
