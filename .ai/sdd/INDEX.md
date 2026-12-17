# SDD Index — Beisbol Analitica

> Estado: Activo
> Idioma: Español
> Última actualización: 2026-12-17

## Steering

| Documento | Ruta | Estado | Notas |
|-----------|------|--------|-------|
| Producto | `.ai/steering/product.md` | borrador | Revisar y aprobar; tiene preguntas abiertas |
| Tech Stack | `.ai/steering/tech-stack.md` | borrador | Revisar comandos de verificación |
| Convenciones | `.ai/steering/conventions.md` | borrador | Revisar reglas de testing |
| Principios | `.ai/steering/principles.md` | activo | MUST/SHOULD/MAY iniciales |

## Plan

| Artefacto | Ruta | Estado | Notas |
|-----------|------|--------|-------|
| Plan | `.ai/sdd/PLAN.md` | missing | Crear con `/sdd-plan` si hay múltiples features |

## Ideas

| ID | Nombre | Estado | Ruta | Recomendación |
|----|--------|--------|------|---------------|
| | | | | |

## Feature Workspace

> Fuente de numeración: directorios reales bajo `.ai/sdd/specs/`, no este índice.

| Campo | Valor | Notas |
|-------|-------|-------|
| Next Feature ID | 016 | Specs 001–015 creados |
| Problemas de numeración | ninguno | |

## Specs

| ID | Feature | Estado | Requirements | Design | Tasks | Review | Próxima acción |
|----|---------|--------|--------------|--------|-------|--------|----------------|
| 001 | Fiabilidad y errores de red | requirements:approved | approved | — | — | — | Diseñar design.md |
| 002 | Pipeline y memoria | implementation:in-progress | approved | approved | approved | draft | Ejecutar T6–T8, F-001 y T9 |
| 003 | Escritura idempotente | requirements:draft | draft | — | — | — | Resolver Q-001 y aprobar |
| 004 | Robustez del parsing | requirements:draft | draft | — | — | — | Aprobar requirements |
| 005 | Operación y calidad | requirements:draft | draft | — | — | — | Resolver Q-001 y aprobar |
| 006 | DDL seguro | requirements:draft | draft | — | — | — | Aprobar requirements |
| 007 | Staging limpio y actualización | requirements:draft | draft | — | — | — | Resolver Q-001 y aprobar |
| 008 | Integridad referencial | requirements:draft | draft | — | — | — | Aprobar requirements |
| 009 | Tipos numéricos en staging | requirements:draft | draft | — | — | — | Aprobar requirements |
| 010 | Higiene de scripts SQL | requirements:draft | draft | — | — | — | Aprobar requirements |
| 011 | Nombre de rival correcto | requirements:draft | draft | — | — | — | Resolver Q-001 y aprobar |
| 012 | UPDATEs aplicables por tabla | requirements:draft | draft | — | — | — | Resolver Q-001 y aprobar |
| 013 | Sustituciones exactas | requirements:draft | draft | — | — | — | Aprobar requirements |
| 014 | Booleanos una convención | requirements:draft | draft | — | — | — | Aprobar requirements |
| 015 | Staging muerto y equipos | requirements:draft | draft | — | — | — | Resolver Q-001 y aprobar |

## Handoff

- `.ai/sdd/handoff/sdd-brief.md`: se genera después de tasks aprobadas o review completo.

## Próximas acciones

- [ ] Revisar y aprobar los 4 archivos de steering (corrige lo que esté mal: son borradores de la IA, no verdades).
- [ ] Capturar primera idea con `/sdd-idea`, o plan con `/sdd-plan`, o requirements con `/sdd-prd`.
