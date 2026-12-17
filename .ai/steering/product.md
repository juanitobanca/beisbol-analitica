# Beisbol Analitica — Producto

> Estado: Borrador
> Última actualización: 2026-12-17

## Visión del producto

Plataforma de datos para análisis de béisbol profesional: extrae datos de la MLB Stats API, los almacena en un data warehouse relacional por capas y los transforma en métricas analíticas avanzadas. Cubre MLB y ligas latinoamericanas e internacionales (LMB, LMP, LIDOM, LVBP, LBPRC, DSL, VSL, WBC, Serie del Caribe).

## Problema que resuelve

- Los datos crudos de la API vienen anidados y sin normalizar; analizarlos directo es lento y frágil.
- Las ligas invernales y latinas tienen menos cobertura analítica que MLB.
- Las métricas avanzadas (wOBA, FIP, park factors, WPA) exigen play-by-play y Statcast bien modelados.

## Usuarios / Personas

### Analista de béisbol

- **Quién:** persona que estudia rendimiento de jugadores y equipos.
- **Necesita:** estadísticas agregadas por temporada, splits, heatmaps, factores de parque, modelos RE24/WE.
- **Dolores:** limpiar datos crudos a mano; resultados no reproducibles.

### Operador del pipeline

- **Quién:** quien ejecuta el scraper y las transformaciones SQL.
- **Necesita:** comandos claros por liga y fecha, re-ejecución segura, SQLite/PostgreSQL vía SQLAlchemy.

## Propuesta de valor

Un solo pipeline reproducible — API → staging → base → agregados y modelos — con las mismas queries corriendo sobre MLB y diez ligas más.

## Casos de uso principales

| Caso de uso | Persona | Valor |
|-------------|---------|-------|
| Scrapear juegos por liga y fecha | Operador | Datos crudos en staging |
| Transformar staging → base → agregados | Operador / Analista | Métricas listas para consulta |
| Consultar agregados y modelos (RE24, WE, park factors) | Analista | Análisis avanzado |
| Preguntas en lenguaje natural (sql_agent) | Analista | Acceso sin escribir SQL |

## Límites del producto

### Dentro del alcance

- ETL desde la MLB Stats API; warehouse SQLite por capas; métricas derivadas documentadas en `database/README.md`.

### Fuera del alcance

- App o UI web: hoy no existe frontend, solo scripts, SQL y un agente experimental.
- Datos en tiempo real o streaming: el scraper trabaja por lotes con `ThreadPoolExecutor`.

## Métricas de éxito

| Métrica | Señal |
|---------|-------|
| Cobertura de ligas | 11 códigos de liga soportados con staging poblado |
| Reproducibilidad | Mismo rango de fechas produce los mismos agregados |
| Frescura | Temporada completa scrapeable con lotes configurables |

## Riesgos

| Riesgo | Impacto | Mitigación |
|--------|---------|------------|
| Cambios en la API no versionada (statsapi.mlb.com) | Alto | Extractores por dominio + mapeos aislados en `constants/` |
| SQLite como límite de escala | Medio | SQLAlchemy permite PostgreSQL; verificar qué partes asumen SQLite |
| `sql_agent` apunta a `empresa.db`, que no existe | Bajo | Decidir si es producto o experimento (ver Preguntas abiertas) |

## Glosario del dominio

- **staging (`stg_*`):** datos crudos de la API, sin validar.
- **base:** datos limpios y normalizados.
- **agregados:** estadísticas acumuladas por temporada con `groupingId`/`groupingDescription`.
- **RE24 / WPA:** valor en carreras y probabilidad de victoria aportada por jugada.
- **Park factors:** ajuste de estadísticas según estadio y zona del campo.

## Preguntas abiertas

- ¿El `sql_agent` es parte del producto o un experimento? Hoy apunta a `empresa.db`, no a `baseball.db`.
- ¿PostgreSQL está soportado de verdad o solo es compatibilidad teórica vía SQLAlchemy?
- ¿Quién consume los agregados hoy: notebooks, dashboards, consultas ad hoc?
