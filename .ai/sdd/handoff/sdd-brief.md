# SDD Brief — 002 Pipeline y memoria

> Estado del spec: `review:done`
> Fecha: 2026-12-17
> Fuentes: `requirements.md`, `design.md`, `tasks.md`, `review.md`, `.status` en `.ai/sdd/specs/002-pipeline-memoria/`

## Qué está aprobado

Requirements, diseño, plan de tareas y revisión final de 002. Veredicto: aprobado, sin hallazgos abiertos.

## Lo ejecutado (con evidencia)

- T1 schedule ordenado/tolerante, T2 normalización de fechas (`scraper/scheduler.py`).
- T3 dump JSON de fallidos, T4 `--retry-file`/`--failed-file`, T4-bis validación de enteros (`scraper/orchestrator.py`).
- T6 `awayId` en `seen_teams`, T7 fallback de rango a `--date`, T8 validación del CLI (`main()`, `_positive_int`).
- T9 runtime del fan-out por el operador (2026-09-27, 3 PKs): `wall ≈ slowest`, techo respetado.
- Probes aislados en `/tmp` (`probe_us002_1.py`, `probe_us002_2.py`, `probe_us003_post.py`, `probe_t6.py`, `probe_t7.py`, `probe_t8.py`) + chequeo API real (400 a fechas con guion bajo).

## Orden de trabajo pendiente

Ninguno para 002. Siguiente sugerido: diseñar 001 (fiabilidad de red) u otro spec.

## Archivos

- Implementación: `scraper/scheduler.py`, `scraper/orchestrator.py` (`scraper/pipeline.py` sin cambios).
- Verificación: probes en `/tmp` y corrida T9 del operador (el repo no tiene harness; `ruff`/`mypy` no instalados aquí).

## Readiness

Listo. 002 cerrado en `review:done`.
