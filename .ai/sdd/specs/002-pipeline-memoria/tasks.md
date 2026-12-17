# Tasks: Pipeline y memoria del scraper

> Status: Draft (no vinculante: el diseño aún no está aprobado)
> Spec: `002-pipeline-memoria`
> Slices ejecutados: US-002, US-003. Pendientes: FR-005, FR-006, FR-007, verificación runtime US-001.

## Requirement Coverage

| Req | Tarea | Estado |
|-----|-------|--------|
| US-002 (orden + fechas) | T1, T2 | Hecho, con evidencia |
| US-003 (checkpoint + retry) | T3, T4 | Hecho, con evidencia |
| FR-001, FR-002 | T0 | Preexistente, inspección de código |
| FR-005 Equipos locales y visitantes | T6 | Pendiente |
| FR-006 Rango efectivo de transacciones | T7 | Pendiente |
| FR-007 Validación del CLI | T8 | Pendiente |
| US-001 runtime (latencia / techo) | T9 | Pendiente |

## Tareas ejecutadas

### T0 — Fan-out preexistente (inspección)

- **Cubre:** FR-001, FR-002.
- **Archivos:** `scraper/pipeline.py` (sin cambios).
- **Aceptación:** una tarea por (juego, endpoint) en un pool único con techo `max_workers`; fusión solo con los 3 endpoints OK; `failed_game_pks` ordenados.
- **Verificación:** lectura de código. Sin probe runtime (T9).

### T1 — Schedule ordenado y tolerante

- **Cubre:** US-002 (criterio 1), FR-003.
- **Archivos:** `scraper/scheduler.py` (`get_schedule`).
- **Aceptación:** PKs ordenados y sin duplicados; `dates` vacío o ausente → cero juegos; entradas sin `gamePk` se ignoran.
- **Verificación:** probe aislado `/tmp/probe_us002_1.py` — PASS (incluye PKs realistas 717948–718125 donde el `set` crudo salía desordenado).

### T2 — Fechas normalizadas y validadas

- **Cubre:** US-002 (criterio 2), FR-004.
- **Archivos:** `scraper/scheduler.py` (`normalize_date`, uso en `get_schedule`).
- **Aceptación:** `YYYY_MM_DD` y `YYYY-MM-DD` producen la misma consulta; otros formatos → `ValueError` claro.
- **Verificación:** probe `/tmp/probe_us002_2.py` — PASS; más chequeo contra la API real: `date=2024_07_20` → HTTP 400 `Invalid Request`, `date=2024-07-20` → HTTP 200.

### T3 — Dump JSON de fallidos

- **Cubre:** US-003 (criterio 1).
- **Archivos:** `scraper/orchestrator.py` (`run(failed_path)`, `DEFAULT_FAILED_FILE`).
- **Aceptación:** con fallos escribe `{"failed_game_pks": [...]}` ordenados y deduplicados; sin fallos no escribe.
- **Verificación:** probe `/tmp/probe_us003_post.py` casos 1–2 — PASS.

### T4 — `--retry-file`

- **Cubre:** US-003 (criterio 2).
- **Archivos:** `scraper/orchestrator.py` (`_load_retry_file`, `main()`, flags `--retry-file`/`--failed-file`).
- **Aceptación:** reprocesa solo los PKs del archivo sin consultar el schedule; archivo ilegible o malformado → error CLI (exit 2); deja checkpoint nuevo si vuelve a haber fallos.
- **Verificación:** probe `/tmp/probe_us003_post.py` casos 3–4 — PASS (schedule omitido, chunks `[[10], [30]]`, checkpoint reescrito).

## Tareas pendientes

### T6 — Rastrear `awayId` (FR-005)

- **Archivos:** `scraper/orchestrator.py` (`seen_teams`, línea de `homeId`).
- **Aceptación:** `seen_teams` incluye `homeId` y `awayId`.
- **Verificación:** probe con `context_metrics` de ambos lados.

### T7 — Rango efectivo de transacciones (FR-006)

- **Archivos:** `scraper/orchestrator.py` (`run()`, `main()`).
- **Aceptación:** con solo `--date`, las transacciones usan esa fecha como inicio y fin, nunca `None`.
- **Verificación:** probe del rango pasado a `Transactions.set_data`.

### T8 — Validación del CLI (FR-007)

- **Archivos:** `scraper/orchestrator.py` (`main()`).
- **Aceptación:** `--lg` desconocido y `batch`/`workers` no positivos fallan con mensaje de uso al inicio; fecha inválida en CLI → `parser.error` en vez de traceback.
- **Verificación:** invocaciones de `main()` con args inválidos (exit 2).

### T9 — Verificación runtime del fan-out (US-001)

- **Archivos:** `scraper/pipeline.py` (sin cambios previstos).
- **Aceptación:** latencia por juego sano ≈ endpoint más lento; concurrencia total ≤ `max_workers`.
- **Verificación:** corrida instrumentada contra una fecha real (P-005: una fecha antes que rangos).

## Readiness Check

| Chequeo | Resultado |
|---------|-----------|
| Requirements cubiertos por diseño | Sí, incluidos FR-005/006/007 como no implementados explícitos |
| Must Have con tarea | Sí (T0–T4 ejecutadas, T6–T7 pendientes de ejecución) |
| Toda tarea mapea a req/NFR/decisión | Sí |
| Preguntas críticas abiertas | No (`requirements.md`: sin preguntas abiertas) |
| Tareas con aceptación, archivos y verificación | Sí |
| Comandos de verificación conocidos | Probes en `/tmp`; `ruff`/`mypy` no instalados (limitación declarada) |

## Bloqueadores

- F-001 (`review.md`): loader acepta listas mixtas y revienta con `TypeError`. Propuesta: validar enteros (T4-bis).
- El cierre del spec requiere ejecutar T6–T8.
