# Tech Stack — Beisbol Analitica

> Estado: Borrador
> Última actualización: 2026-12-17

## Runtime / Plataforma

- **Runtime:** Python >=3.10 (ruff apunta a `py310`).
- **Gestor de paquetes:** pip + `pyproject.toml` (proyecto `beisbol-scrapper 1.0.0` en `scraper/`).
- **Despliegue:** local, scripts CLI; sin Dockerfile ni CI detectados.
- **Monorepo:** no; dos componentes (`scraper/`, `database/`) más `sql_agent/` experimental.

## Scraper (`scraper/`)

- **HTTP:** `requests` con cliente propio y reintentos (`core/http_client.py`).
- **Datos:** pandas + SQLAlchemy para inserción (~18-22 tablas staging).
- **Config:** `config.yaml` + variables de entorno con prefijo `SCRAPPER_` vía pydantic-settings (`core/config.py`).
- **Concurrencia:** `ThreadPoolExecutor` (`--workers`, default 10; `--batch`, default 500).
- **CLI:** `python scraper/orchestrator.py --lg MLB --startDate 2024_04_01 --endDate 2024_09_30 --con sqlite:///baseball.db`.

## Base de datos (`database/`)

- **Motor:** SQLite (CLI `sqlite3` + SQLAlchemy); PostgreSQL declarado compatible vía SQLAlchemy.
- **Arquitectura:** staging (`stg_*`) → base → agregados + park_factors + run_expectancy + win_expectancy.
- **Formato:** scripts SQL planos; cada capa separa `tablas/` (DDL) de `procedimientos/` (DML); `setup/` orquesta con `tables.sql` y `procedures.sql`.
- **Creación:** `sqlite3 baseball.db < database/setup/tables.sql`; transformaciones con `procedures.sql`.

## Agente SQL (`sql_agent/`) — estado por confirmar

- LangGraph + langchain-ollama (`llama3.2` en `http://localhost:11434`), solo SELECT con validador `_is_select_only`.
- OJO: `DB_PATH = empresa.db` no coincide con `baseball.db`; hoy no corre contra el warehouse real.

## Testing / Comandos de verificación

| Propósito | Comando | Notas |
|-----------|---------|-------|
| Instalar | `pip install -e "scraper/.[dev]"` | Incluye ruff y mypy |
| Lint | `ruff check scraper` + `ruff format --check scraper` | Línea 120, comillas dobles |
| Typecheck | `mypy scraper` | `python_version = 3.10` |
| Crear BD | `sqlite3 baseball.db < database/setup/tables.sql` | |
| Transformar | `sqlite3 baseball.db < database/setup/procedures.sql` | |
| Scrapear | `python scraper/orchestrator.py --lg MLB --date 2024_07_15` | Una fecha para pruebas |
| Tests | (sin framework detectado) | Pregunta abierta |

## Restricciones de arquitectura

- Python 3.10+ (sintaxis moderna OK; reglas ruff `UP` activas).
- Sin dependencias privadas; todo en `pyproject.toml`.
- Los códigos de liga válidos viven en `constants/` (`LEAGUE_ID`, `SPORT_ID`, mapeos); no inventar códigos.

## Observabilidad

- **Logging:** `logging` estándar por módulo (`logger = logging.getLogger(__name__)`).
- **Métricas / trazas / alertas:** no detectadas; candidatas a spec futura.

## Decisiones técnicas

| ID | Decisión | Fundamento |
|----|----------|-----------|
| TD-001 | Staging crudo separado de base limpia | Re-scrapear sin perder transformaciones |
| TD-002 | SQL plano con `tablas/` + `procedimientos/` | Auditable sin ORM; orden de ejecución vía `setup/` |

## Preguntas abiertas

- ¿Hay suite de tests? No se encontró; definir pytest o verificación por queries.
- ¿PostgreSQL se prueba en algún lado o es solo aspiracional?
- ¿`sql_agent` se mantiene, se integra al warehouse o se archiva?
