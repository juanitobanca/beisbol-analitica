# SDD Brief — 002 Pipeline y memoria

> Estado del spec: `implementation:in-progress`
> Fecha: 2026-12-17
> Fuentes: `requirements.md`, `design.md`, `tasks.md`, `review.md`, `.status` en `.ai/sdd/specs/002-pipeline-memoria/`

## Qué está aprobado

- Requirements, diseño y plan de tareas de 002 (slices US-002 y US-003 ejecutados; resto planificado).
- Veredicto parcial: aprobado con pendientes para US-002 y US-003.

## Lo ejecutado (con evidencia)

- T1 schedule ordenado/tolerante, T2 normalización de fechas (`scraper/scheduler.py`).
- T3 dump JSON de fallidos, T4 `--retry-file`/`--failed-file` (`scraper/orchestrator.py`).
- Probes aislados en `/tmp` (`probe_us002_1.py`, `probe_us002_2.py`, `probe_us003_post.py`): PASS.
- Chequeo API real: fecha con guion bajo → HTTP 400, con guion → HTTP 200.

## Orden de trabajo pendiente

1. T4-bis (F-001): validar elementos enteros en `_load_retry_file` (hoy una lista mixta revienta con `TypeError`).
2. T6: rastrear `awayId` además de `homeId` (FR-005).
3. T7: fallback de rango de transacciones a `--date` (FR-006).
4. T8: validación del CLI + `parser.error` para fechas inválidas (FR-007).
5. T9: verificación runtime del fan-out US-001 contra una fecha real.

## Archivos

- Implementación: `scraper/scheduler.py`, `scraper/orchestrator.py` (`scraper/pipeline.py` sin cambios).
- Verificación: probes en `/tmp` (el repo no tiene harness; `ruff`/`mypy` no instalados aquí).

## Readiness

- Listo para ejecutar T4-bis y T6–T9. No listo para release ni para `review:done`: faltan Must Have (FR-005/FR-006) y la revisión final.
