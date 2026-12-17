# Review: Pipeline y memoria del scraper

> Status: Final
> Spec: `002-pipeline-memoria`
> Alcance revisado: slices US-002 y US-003 + T4-bis, T6, T7, T8 y T9 (código en `HEAD`).

## Cobertura de requirements

| Req | Veredicto | Evidencia |
|-----|-----------|-----------|
| US-002 criterio 1 (PKs ordenados, sin duplicados) | PASS | `/tmp/probe_us002_1.py`: ordenado, sin duplicados, `dates` vacío/ausente → `[]` |
| US-002 criterio 2 (mismos formatos, misma consulta) | PASS | `/tmp/probe_us002_2.py`: ambas formas → `date=2024-07-15`; 4 formatos malos → `ValueError` |
| US-003 criterio 1 (fallidos en JSON) | PASS | probe us003 caso 1: `{"failed_game_pks": [10, 30]}`; caso 2: sin fallos no escribe |
| US-003 criterio 2 (`--retry-file`) | PASS | probe us003 casos 3–4: schedule omitido, chunks `[[10], [30]]`, checkpoint reescrito |
| FR-001 / FR-002 (fan-out, todo o nada) | PASS | T9 runtime (operador): `wall ≈ slowest`, techo respetado, `failed=[]` |
| FR-003 / FR-004 | PASS | Cubiertos por US-002 |
| FR-005 (`awayId`) | PASS | probe `/tmp/probe_t6.py`: `[119, 147]`, `None` filtrado |
| FR-006 (rango efectivo) | PASS | probe `/tmp/probe_t7.py`: solo `--date` → `('2024-07-20', '2024-07-20')` |
| FR-007 (validación CLI) | PASS | probe `/tmp/probe_t8.py`: 4 casos → `SystemExit(2)`, caso válido intacto |
| NFR-001 / NFR-002 | PASS | Sin cambios de concurrencia; solo stdlib añadido |

## Cobertura de tareas y diseño

| Ítem | Veredicto |
|------|-----------|
| T0–T4, T4-bis, T6–T9 ejecutadas | PASS, evidencia citada |
| Decisiones TD-002-1 a TD-002-4 | Respetadas en código |
| Edge cases de `design.md` | Implementados |

## Calidad

- Convenciones (`conventions.md`): type hints, docstrings, logging por módulo, snake_case — OK. Sin espacios al final (verificado con `grep`).
- P-001 (staging intocable): no se toca escritura; solo se lee para decidir el dump. OK.
- P-002 (ningún dato inventado): sin IDs nuevos. OK.
- P-003 (verificación con evidencia): probes con salidas citadas + runtime T9 del operador; sin suite en el repo (limitación declarada en steering).
- P-005 (costo API): probes sin red salvo chequeos puntuales; T9 con 3 juegos de una fecha. OK.
- Cambio de contrato: `--lg` ahora requerido (antes `None` reventaba con `KeyError` de todos modos).

## Verificación

```
Command: python3 /tmp/probe_us002_1.py + /tmp/probe_us002_2.py + /tmp/probe_us003_post.py
Exit code: 0 (los tres)
Summary: orden/dedup/fechas/dump/retry/loader, todo PASS
Verdict: PASS
```

```
Command: curl schedule con date=2024_07_20 vs 2024-07-20
Exit code: 0
Summary: guion bajo → HTTP 400 Invalid Request (x2); guion → HTTP 200
Verdict: PASS (justifica la normalización)
```

```
Command: ../.venv/bin/python /tmp/run_t9.py desde scraper/ (operador, 2026-12-17)
Exit code: 0
Summary: workers=9 wall=4.3s slowest=4.3s max_inflight=9; workers=3 wall=1.6s slowest=1.5s max_inflight=3; failed=[]
Verdict: PASS (wall ≈ slowest, techo respetado)
```

`ruff`/`mypy`: no instalados en esta máquina, no ejecutados.

## Hallazgos

Todos resueltos: F-001 (loader, T4-bis), F-002 (alcance T6–T8, ejecutados), F-003 (T9 runtime del operador), F-004 (fechas CLI, T8). Sin hallazgos abiertos.

## Veredicto

**Approved**: todos los requirements del spec pasan con evidencia fresca y no quedan hallazgos abiertos.
