# Design: Pipeline y memoria del scraper

> Status: Approved
> Spec: `002-pipeline-memoria`
> Alcance: slices US-002 (corrida determinista) y US-003 (checkpoint de fallidos). US-001 (fan-out) preexistente y sin cambios. FR-005/FR-006/FR-007 quedan fuera de este diseño.

## Overview

Dos cambios pequeños sobre el pipeline existente: el schedule devuelve PKs ordenados con fechas normalizadas, y la corrida vuelca los fallidos a un JSON reinyectable. Sin nuevas dependencias (NFR-002) y sin tocar la concurrencia (NFR-001).

## Requirements Mapping

| Req | Estado en este diseño | Sección |
|-----|----------------------|---------|
| FR-001 Fan-out con techo | Preexistente, sin cambios | §3.1 |
| FR-002 Todo o nada + fallidos ordenados | Preexistente + ordenado entre chunks en `run()` | §3.1, §3.3 |
| FR-003 Schedule ordenado y tolerante | Implementado | §3.2 |
| FR-004 Fechas normalizadas y validadas | Implementado | §3.2 |
| FR-005 Equipos locales y visitantes | NO implementado (pendiente T6) | — |
| FR-006 Rango efectivo de transacciones | NO implementado (pendiente T7) | — |
| FR-007 Validación del CLI | NO implementado (pendiente T8) | — |
| NFR-001 Latencia al endpoint más lento | Por construcción (pool único, sin cambios) | §3.1 |
| NFR-002 Sin nuevas dependencias | Solo `json`, `argparse`, `datetime` (stdlib) | — |

## Componentes

### 3.1 Fan-out por juego (sin cambios)

`pipeline.scrape_chunk` ya existe: un `ThreadPoolExecutor(max_workers)` con una tarea por cada par (juego, endpoint) vía `FETCHERS`. Un juego se fusiona solo si sus 3 endpoints tienen éxito; si alguno falla, el PK cae en `failed_game_pks` ordenados. No se modificó.

### 3.2 Schedule determinista (`scraper/scheduler.py`)

- `normalize_date(value)`: convierte `_` en `-`, valida con `strptime(..., "%Y-%m-%d")` y devuelve `YYYY-MM-DD`. `None` pasa intacto. Formatos inválidos (incluido `MM-DD-YYYY` o meses imposibles) levantan `ValueError` con mensaje claro.
- `get_schedule`: normaliza `date`, `start_date` y `end_date` antes de armar el query, así `YYYY_MM_DD` y `YYYY-MM-DD` producen la misma consulta. Lee con `schedule.get("dates", [])`, `d.get("games", [])` e ignora entradas sin `gamePk`. Devuelve `sorted(games)`.

### 3.3 Checkpoint de fallidos (`scraper/orchestrator.py`)

- `DEFAULT_FAILED_FILE = "failed_game_pks.json"`.
- `run(..., failed_path=None)`: acumula `all_failed` entre chunks; al terminar, si hay fallidos, los ordena, deduplica, loguea y — solo si `failed_path` está definido — escribe `{"failed_game_pks": [...]}`. Sin fallidos no escribe nada.
- `_load_retry_file(path)`: acepta el dict que escribe `run()` (clave `failed_game_pks` obligatoria) o una lista JSON simple. Devuelve PKs ordenados y deduplicados. Lo ilegible o malformado levanta `ValueError`. Hallazgo F-001: una lista mixta (ej. `[1, "x"]`) supera el chequeo y revienta en `sorted()` con `TypeError` crudo.
- `main(argv)`: extrae el bloque CLI anterior para hacerlo testeable. Suma `--retry-file` (salta `get_schedule` y usa los PKs del archivo) y `--failed-file` (default `failed_game_pks.json`). Un `ValueError` del loader termina en `parser.error` (exit 2).

## Flujo de reintento

1. Corrida normal con fallos → escribe `failed_game_pks.json`.
2. `python scraper/orchestrator.py --lg MLB --retry-file failed_game_pks.json` → no consulta el schedule, scrapea solo esos PKs y deja un checkpoint nuevo si vuelve a haber fallos.

## Edge cases

| Caso | Comportamiento |
|------|---------------|
| `dates` ausente o `[]` | Cero juegos, sin excepción |
| Entrada de juego sin `gamePk` | Se ignora |
| Fecha inválida (`2024/07/15`, `ayer`, mes 13) | `ValueError` antes de cualquier request |
| Retry con `[]` | Cero juegos, corrida exitosa, sin dump |
| Retry con dict sin la clave | `ValueError` → `parser.error` |
| `--retry-file` + `--startDate` sin rango | Transacciones reciben `None` (comportamiento previo; FR-006 pendiente) |

## Decisiones técnicas

- **TD-002-1 — Normalizar en `scheduler`, no en el CLI.** Un solo choke point cubre todos los llamadores presentes y futuros. Alternativa descartada: normalizar en `main()` habría dejado la librería frágil.
- **TD-002-2 — Loader tolerante en formato, estricto en contenido.** Acepta dict propio o lista simple (archivos hechos a mano), pero exige la clave y una lista.
- **TD-002-3 — `main(argv)` testeable.** Permite verificar el flujo `--retry-file` sin ejecutar el CLI real.
- **TD-002-4 — Dump solo con fallidos.** Evita checkpoints vacíos que confunden al operador.

## Verificación (P-003)

El repo no tiene harness: probes aislados con stubs en `/tmp` (sin red, salvo un chequeo puntual contra la API real que devolvió 400 a fechas con guion bajo). Evidencia completa en `review.md`. `ruff`/`mypy` no instalados en esta máquina.

## FAQ

- **¿Por qué `sorted(set())` y no preservar orden de API?** El orden de la API no es contrato; ordenar es idempotente y barato para miles de PKs.
- **¿Por qué `ValueError` y no `parser.error` en `scheduler`?** Es librería; el CLI decide la presentación. Hoy un formato malo en `--date` termina en traceback; llevarlo a `parser.error` es parte de FR-007 (T8).
- **¿Reintento por endpoint?** No: el retry es a nivel corrida (US-003), no por endpoint (spec 001).

## Riesgos

- **R-001:** F-001 (loader, lista mixta → `TypeError`). Mitigación propuesta: validar elementos enteros en el loader.
- **R-002:** Cerrar el spec 002 exige T6–T8 (FR-005/FR-006/FR-007), fuera de este slice.
