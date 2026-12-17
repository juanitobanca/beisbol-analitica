# Tasks: Pipeline y memoria del scraper

> Status: Approved
> Spec: `002-pipeline-memoria`
> Slices ejecutados: US-002, US-003. Pendientes: FR-005, FR-006, FR-007, verificación runtime US-001.

## Requirement Coverage

| Req | Tarea | Estado |
|-----|-------|--------|
| US-002 (orden + fechas) | T1, T2 | Hecho, con evidencia |
| US-003 (checkpoint + retry) | T3, T4 | Hecho, con evidencia |
| FR-001, FR-002 | T0 | Preexistente, inspección de código |
| FR-005 Equipos locales y visitantes | T6 | Hecho, con evidencia |
| FR-006 Rango efectivo de transacciones | T7 | Hecho, con evidencia |
| FR-007 Validación del CLI | T8 | Hecho, con evidencia |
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

### T4-bis — Validación de enteros en el loader (F-001)

- **Cubre:** US-003 (robustez del retry).
- **Archivos:** `scraper/orchestrator.py` (`_load_retry_file`).
- **Aceptación:** una lista mixta (`[1, "x"]`) levanta `ValueError` limpio en vez de `TypeError` crudo.
- **Verificación:** probe `/tmp/probe_us003_post.py` caso 3 — PASS (más stub del probe actualizado con `awayId` por T6).

## Tareas pendientes

### T6 — Rastrear `awayId` (FR-005) — Hecho

- **Archivos:** `scraper/orchestrator.py` (`seen_teams`).
- **Aceptación:** `seen_teams` incluye `homeId` y `awayId`.
- **Verificación:** probe `/tmp/probe_t6.py` — PASS (`[119, 147]`, `None` filtrado).

### T7 — Rango efectivo de transacciones (FR-006) — Hecho

- **Archivos:** `scraper/orchestrator.py` (`main()`).
- **Aceptación:** con solo `--date`, las transacciones usan esa fecha como inicio y fin, nunca `None`; rango explícito intacto; ambas puntas normalizadas a `YYYY-MM-DD`.
- **Verificación:** probe `/tmp/probe_t7.py` — PASS (`('2024-07-20', '2024-07-20')`, explícito intacto). Rangos parciales quedan como estaban (alcance T8).

### T8 — Validación del CLI (FR-007) — Hecho

- **Archivos:** `scraper/orchestrator.py` (`main()`, `_positive_int`).
- **Aceptación:** `--lg` desconocido y `batch`/`workers` no positivos fallan con mensaje de uso al inicio; fecha inválida en CLI → `parser.error` en vez de traceback.
- **Verificación:** probe `/tmp/probe_t8.py` — PASS (4 casos → `SystemExit(2)`, caso válido intacto). `--lg` ahora requerido con `choices`; fechas se validan una vez y bajan normalizadas.

### T9 — Verificación runtime del fan-out (US-001) — Hecho

- **Archivos:** `scraper/pipeline.py` (sin cambios).
- **Aceptación:** latencia por juego sano ≈ endpoint más lento; concurrencia total ≤ `max_workers`.
- **Evidencia runtime (operador, 2026-09-27, 3 PKs, `/tmp/run_t9.py`):** `workers=9: wall=4.3s slowest=4.3s sum=6.4s max_inflight=9 failed=[]`; `workers=3: wall=1.6s slowest=1.5s sum=1.9s max_inflight=3 failed=[]`. `wall ≈ slowest` y techo respetado en ambas.
- **Premisa HTTP previa (juego 822679):** serie 25,8 s vs paralelo 5,7 s ≈ endpoint más lento.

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

- El cierre del spec requiere ejecutar T7–T8 (T6 hecho).
