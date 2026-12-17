# Convenciones — Beisbol Analitica

> Estado: Borrador
> Última actualización: 2026-12-17

## Estilo de código (Python)

- Formato ruff: línea máxima 120, comillas dobles, imports ordenados (reglas `E,F,W,I,N,UP,B,SIM`).
- Type hints en firmas nuevas (mypy con `warn_return_any`); dataclasses para estructuras (ej. `ChunkResult`).
- Logging por módulo: `logger = logging.getLogger(__name__)`; sin `print` en código de pipeline.
- Docstrings de una línea en módulos y funciones públicas: qué hace, no cómo.
- Configuración solo vía `core/config.py` (YAML + env `SCRAPPER_`); prohibido hardcodear URLs o conexiones.

## Patrones de arquitectura

- **Carpetas:** `core/` (infraestructura), `scrapers/` (un módulo por dominio con clase + `set_data`), `constants/` (mapeos), `db/` (escritura), `lookups/`.
- Scrapers nuevos heredan de `scrapers/base.py` y exponen `.datasets` (`{table_name: datos}`).
- Inserción a BD solo vía `db/writer.py` (`db.insert_dataset`); no abrir engines en los scrapers.
- SQL: un archivo por tabla o procedimiento; `tablas/` es DDL, `procedimientos/` es DML; `setup/` solo orquesta el orden.

## Nomenclatura

| Elemento | Convención | Ejemplo |
|----------|------------|---------|
| Archivos Python | snake_case | `play_by_play.py` |
| Clases scraper | PascalCase por dominio | `Boxscore`, `PlayByPlay` |
| Tablas staging | `stg_` + dominio | `stg_play_pitch` |
| Tablas base y agregados | sin prefijo `stg_` | `atbats`, `agg_batting_stats` |
| Índices SQL | `idx_tabla_columnas` | `idx_actions_gamePk_atBatIndex` |
| Columnas heredadas de la API | camelCase de la API | `gamePk`, `playerId` |
| Ligas | códigos definidos en `constants/` | `MLB`, `LIDOM`, `LVBP` |

## Reglas de testing

- Hoy no hay suite: cada spec que toque pipeline o SQL MUST incluir su verificación (comando + evidencia).
- Verificación mínima SQL: conteos staging → base y una query de cordura sobre el agregado afectado.
- Verificación mínima scraper: corrida contra una fecha real antes de tocar rangos grandes.
- Mocks solo para la API externa; nunca mockear la BD que se está probando.

## Seguridad / Privacidad

- La API es pública y no hay credenciales en el repo; si aparecen, van a env, nunca al código.
- `sql_agent` MUST mantener el validador de solo-SELECT; cualquier herramienta de escritura requiere spec aprobada.

## Reglas de flujo de trabajo

- Ramas y commits: sin convención detectada; proponer en la primera spec o PLAN.
- No commitear `baseball.db` ni artefactos generados (revisar `.gitignore` en la primera spec).
- Verificación fresca antes de declarar done: re-ejecutar el comando, no citar corridas viejas.

## Anti-patrones

- Nuevo código de liga con el ID hardcodeado en vez de usar `constants/` y mapeos.
- DDL mezclado con DML en el mismo archivo fuera de `setup/`.
- Columnas nuevas en camelCase que no vengan de la API (las propias van en snake_case o se documentan).
- Editar los SQL maestros de `setup/` sin actualizar el archivo fuente de la capa.

## Preguntas abiertas

- ¿Se adopta pytest como estándar de tests?
- ¿El `.gitignore` cubre `baseball.db`, `__pycache__` y `.venv`?
