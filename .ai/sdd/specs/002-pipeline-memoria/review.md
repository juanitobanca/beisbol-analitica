# Review: Pipeline y memoria del scraper

> Status: Draft (revisión parcial: diseño y tareas aprobados; final pendiente de T6–T8 y F-001)
> Spec: `002-pipeline-memoria`
> Alcance revisado: slices US-002 y US-003 (código en `HEAD`: commits `2745b9c`, `654eb23`, `8283733`). US-001 solo por inspección.

## Cobertura de requirements

| Req | Veredicto | Evidencia |
|-----|-----------|-----------|
| US-002 criterio 1 (PKs ordenados, sin duplicados) | PASS | `/tmp/probe_us002_1.py`: ordenado, sin duplicados, `dates` vacío/ausente → `[]` |
| US-002 criterio 2 (mismos formatos, misma consulta) | PASS | `/tmp/probe_us002_2.py`: ambas formas → `date=2024-07-15`; 4 formatos malos → `ValueError` |
| US-003 criterio 1 (fallidos en JSON) | PASS | probe us003 caso 1: `{"failed_game_pks": [10, 30]}`; caso 2: sin fallos no escribe |
| US-003 criterio 2 (`--retry-file`) | PASS | probe us003 casos 3–4: schedule omitido, chunks `[[10], [30]]`, checkpoint reescrito |
| FR-001 / FR-002 (fan-out, todo o nada) | PASS por inspección | `pipeline.py` sin cambios; no verificado en runtime (T9) |
| FR-003 / FR-004 | PASS | Cubiertos por US-002 |
| FR-005 / FR-006 / FR-007 | NO IMPLEMENTADO | Alcance pendiente (T6–T8); no es regresión |
| NFR-001 / NFR-002 | PASS | Sin cambios de concurrencia; solo stdlib añadido |

## Cobertura de tareas y diseño

| Ítem | Veredicto |
|------|-----------|
| T0–T4 ejecutadas según `tasks.md` | PASS, evidencia arriba |
| T6–T8 | Pendientes, fuera del slice revisado |
| Decisiones TD-002-1 a TD-002-4 | Respetadas en código |
| Edge cases de `design.md` | Implementados, salvo F-001 |

## Calidad

- Convenciones (`conventions.md`): type hints, docstrings, logging por módulo, snake_case — OK. Sin espacios al final (verificado con `grep`).
- P-001 (staging intocable): no se toca escritura; solo se lee para decidir el dump. OK.
- P-002 (ningún dato inventado): sin IDs nuevos. OK.
- P-003 (verificación con evidencia): probes con salidas citadas abajo; sin suite en el repo (limitación declarada en steering).
- P-005 (costo API): probes sin red salvo un chequeo puntual de una fecha. OK.

## Verificación

```
Command: python3 /tmp/probe_us002_1.py + /tmp/probe_us002_2.py + /tmp/probe_us003_post.py
Exit code: 0 (los tres)
Summary: orden/dedup/fechas/dump/retry/loader, todo PASS salvo F-001
Verdict: PASS con hallazgos
```

```
Command: curl schedule con date=2024_07_20 vs 2024-07-20
Exit code: 0
Summary: guion bajo → HTTP 400 Invalid Request (x2); guion → HTTP 200
Verdict: PASS (justifica la normalización)
```

`ruff`/`mypy`: no instalados en esta máquina, no ejecutados.

## Hallazgos

- **F-001 (medio):** `_load_retry_file` acepta listas mixtas (`[1, "x"]`) y `sorted()` levanta `TypeError` crudo en vez del `ValueError` documentado. El docstring promete validación de enteros que el código no hace. Propuesta: validar elementos (T4-bis).
- **F-002 (alcance):** FR-005 (`awayId`), FR-006 (fallback de rango) y FR-007 (validación CLI) siguen pendientes. El spec 002 no puede cerrarse sin T6–T8.
- **F-003 (nota):** US-001 verificado solo por inspección; falta T9 en runtime.
- **F-004 (bajo):** fecha inválida en `--date` termina en traceback (`ValueError` desde `scheduler`); con FR-007 debería ser `parser.error`. Cubierto por T8.

## Veredicto

**Approved with follow-ups** para los slices US-002 y US-003: los cuatro criterios de aceptación pasan con evidencia. No se declara `review:done` del spec: faltan T6–T8 (F-002) y la aprobación de diseño y tareas sigue pendiente.
