# Feature: Higiene de scripts y fuentes únicas SQL

> Status: Draft
> Source: revisión de `database/` (sección 5), aprobada en conversación

## Overview

Los scripts arrastran cabeceras falsas (`master_procedure.sql`, `your_databasebase.db`, "mismo directorio" cuando las rutas son `./database/...`), los `.sql` generados conviven con sus `.py` generadores sin candado de sincronía, y quedan fósiles de MySQL (`CALL`, `CONTINUE HANDLER`) donde ya todo es SQLite.

## Business Context

Una cabecera que miente manda al operador al camino equivocado en plena carga histórica, y un `.sql` editado a mano que diverge de su generador convierte la siguiente regeneración en un sobreescritura silenciosa o en un diff eterno.

## User Stories

### US-001: Cabeceras que dicen la verdad

**As a** operador de la base
**I want to** que cada script indique su comando real de ejecución con rutas reales
**So that** seguir la cabecera funcione a la primera

**Acceptance Criteria:**
- [ ] Seguir al pie de la letra la cabecera de `procedures.sql` y de `update_table_attributes.sql` ejecuta sin ajustes
- [ ] No quedan referencias a archivos que no existen

### US-002: Generado trazable a su generador

**As a** desarrollador
**I want to** que cada `.sql` generado cite generador y comando de regeneración, con forma de comprobar sincronía
**So that** nunca se dude cuál es la fuente de verdad

**Acceptance Criteria:**
- [ ] Todo `.sql` generado tiene cabecera con generador y comando
- [ ] Existe una comprobación documentada de sincronía generado-vs-generador

## Functional Requirements

### FR-001: Cabeceras veraces — Must Have

THE SYSTEM SHALL describir en cada cabecera el comando y rutas reales de ejecución
SO THAT la documentación embebida sea ejecutable

### FR-002: Trazabilidad de generados — Must Have

THE SYSTEM SHALL citar en cada `.sql` generado su generador y comando de regeneración
SO THAT la fuente de verdad sea explícita

### FR-003: Sin referencias rotas — Must Have

THE SYSTEM SHALL no nombrar archivos, comandos ni sintaxis inexistentes en el repo actual
SO THAT no haya caminos que lleven a ninguna parte

### FR-004: Comprobación de sincronía — Should Have

THE SYSTEM SHALL ofrecer una comprobación documentada de que cada generado coincide con su generador
SO THAT una edición manual a `.sql` se detecte antes de regenerar

## Non-Functional Requirements

### NFR-001: Mantenibilidad

- Un colaborador nuevo distingue a simple vista qué `.sql` se edita y cuál se regenera.

## Out of Scope

- Cambios funcionales de DDL, datos o agregados (specs 006–009).
- Reescribir generadores; solo su trazabilidad.

## Decisions

Sin decisiones cerradas más allá de lo obvio: la fuente de verdad de un generado es su generador.

## Questions

Sin preguntas abiertas: el comportamiento quedó definido en la revisión aprobada.

## Glossary

- **Generador:** script `.py` que produce un `.sql` (no se edita la salida a mano).
- **Sincronía:** el `.sql` coincide con lo que su generador produciría hoy.
