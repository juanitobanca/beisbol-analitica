# Feature: Fiabilidad y errores de red del scraper

> Status: Approved
> Source: plan de optimización del scraper (paso 1), aprobado en conversación

## Overview

El scraper consulta la MLB Stats API miles de veces por corrida. Hoy cada fallo —transitorio o permanente— cuesta una espera fija de 20 segundos repetida hasta 10 veces (~200s bloqueando un hilo por juego fallido), y los errores permanentes del cliente (p. ej. 404) se reintentan igual que un timeout. Este spec define el comportamiento de reintentos que lo corrige.

## Business Context

Las corridas cubren 11 ligas y rangos de meses: un puñado de juegos problemáticos no debe arrastrar el tiempo total ni esconder errores reales entre reintentos inútiles. El operador necesita distinguir "falló y se reintentó con criterio" de "falló al primer intento porque la petición era inválida".

## User Stories

### US-001: Fallo rápido ante errores del cliente

**As a** operador del scraper
**I want to** que un 4xx (salvo 429) se reporte al primer intento, sin reintentos
**So that** no se quemen ~200s por juego ante peticiones inválidas o recursos inexistentes

**Acceptance Criteria:**
- [x] Un 404 produce exactamente 1 llamada HTTP y un error reportado
- [x] Ningún 4xx (salvo 429) genera esperas entre reintentos

### US-002: Reintentos con criterio ante fallos transitorios

**As a** operador del scraper
**I want to** que timeouts, errores de conexión, 429 y 5xx se reintenten con espera creciente
**So that** un bache temporal de la API no marque juegos como fallidos

**Acceptance Criteria:**
- [x] Dos 500 seguidos de un 200 recuperan el juego con esperas crecientes entre intentos
- [x] Un timeout persistente agota los intentos configurados y reporta el juego como fallido
- [x] El peor caso por juego está acotado y documentado (tope 60s, peor caso ~8–11 min)

### US-003: Respeto a Retry-After

**As a** operador del scraper
**I want to** que ante un 429 se respete la cabecera `Retry-After`
**So that** no se agrave el rate limiting con reintentos prematuros

**Acceptance Criteria:**
- [x] Un 429 con `Retry-After: 10` espera al menos 10s antes de reintentar

### US-004: Diagnóstico sin ruido

**As a** operador del scraper
**I want to** que los campos que no se pueden extraer y las respuestas descartadas dejen rastro a nivel debug
**So that** se pueda diagnosticar sin tumbar juegos ni inundar el log normal

**Acceptance Criteria:**
- [x] Un campo con fallo de extracción guarda `None` y loguea el nombre del campo en debug
- [x] Una respuesta marcada como error de servidor queda registrada como descartada en debug

## Functional Requirements

### FR-001: Fail-fast en 4xx — Must Have

WHEN la API responde con un estado 4xx distinto de 429
THE SYSTEM SHALL no reintentar y reportar el fallo con la URL y el estado
SO THAT los errores permanentes cuesten una sola llamada

### FR-002: Reintento con backoff en fallos transitorios — Must Have

WHEN ocurre un timeout, un error de conexión, un 429 o un 5xx
THE SYSTEM SHALL reintentar con espera exponencial con tope más una pequeña variación aleatoria
SO THAT los baches temporales se absorban sin espera lineal infinita

### FR-003: Retry-After manda ante 429 — Must Have

WHEN la respuesta 429 trae cabecera `Retry-After` válida
THE SYSTEM SHALL esperar al menos esos segundos
SO THAT se respete el rate limiting de la API

### FR-004: Intentos acotados — Must Have

THE SYSTEM SHALL limitar los reintentos a un máximo fijo (10 por defecto, definido en el cliente)
SO THAT el peor caso por juego sea predecible

### FR-005: Cliente identificable y seguro — Should Have

THE SYSTEM SHALL usar HTTPS por defecto e identificarse con un `User-Agent` propio
SO THAT las llamadas sean trazables y seguras

### FR-006: Extracción defensiva con diagnóstico — Should Have

WHEN falla la extracción de un campo
THE SYSTEM SHALL guardar `None` y registrar el nombre del campo a nivel debug
SO THAT ningún campo tumbe un juego entero

### FR-007: Respuestas de error de servidor documentadas — Should Have

THE SYSTEM SHALL tratar como descartables las respuestas con marcador de error de servidor y registrar el motivo a nivel debug
SO THAT se sepa por qué se salta un juego

## Non-Functional Requirements

### NFR-001: Fiabilidad

- Con tope 60s por espera (base 20s con duplicación, 10 intentos), el peor caso por juego es ~480s deterministas + hasta ~180s de jitter ≈ 8–11 min (antes del tope: ~2.8h; original fijo: ~180s).

### NFR-002: Sin nuevas dependencias

- Solo se usa lo ya declarado en `scraper/pyproject.toml` más la librería estándar.

### NFR-003: Configuración existente

- Todo ajuste vive en `config.yaml` + variables `SCRAPPER_`; nada hardcodeado.

### NFR-004: Seguridad / Privacidad

- Sin credenciales involucradas; la API es pública y ya lo era.

## Out of Scope

- Paralelismo y memoria del pipeline (siguiente spec).
- Escritura e idempotencia en base de datos (siguiente spec).
- Robustez del parsing por dominio (boxscore, play-by-play, etc.).
- `orchestrator.sh` y operación por ligas.
- Suite de tests del repositorio (spec transversal posterior).

## Decisions

### D-001: Fail-fast en 4xx salvo transitorios

**Decision:** Los 4xx no se reintentan, salvo 408/425/429 que son transitorios por definición.
**Reason:** Reintentar un error permanente solo quema tiempo e hilos.
**Source:** plan de optimización aprobado en conversación.
**Impacts:** FR-001, US-001

### D-002: Backoff exponencial sobre la base configurada

**Decision:** Espera `retry_delay_seconds * 2^(intento-1)` más jitter de hasta una base, con 10 intentos por defecto. Los 408/425 se reintentan como transitorios.
**Reason:** Revisión del operador: un solo `except RequestException`, sin ramas duplicadas, y 408/425 fuera del fail-fast por ser transitorios por definición.
**Source:** revisión del operador sobre la implementación de US-001.
**Impacts:** FR-002, FR-004, NFR-001, Q-001

### D-003: HTTPS y User-Agent por defecto

**Decision:** `https://statsapi.mlb.com` como URL base y `User-Agent` propio.
**Reason:** Seguridad y trazabilidad de las llamadas.
**Source:** plan de optimización aprobado en conversación.
**Impacts:** FR-005

### D-004: Tope de 60s por espera

**Decision:** Opción A — `min(base * 2^(intento-1), 60s)` como constante del módulo (`RETRY_MAX_DELAY_SECONDS`).
**Reason:** Recorta la cola larga sin tocar tolerancia, intentos ni base.
**Source:** Q-001, resuelta por el operador.
**Impacts:** FR-002, NFR-001

## Questions

### Q-001: ¿Cómo se acota el peor caso del backoff?

**Status:** answered (Opción A — tope 60s, implementado y verificado en probe)
**Why it matters:** Con base 20s y 10 intentos, el peor caso ronda ~2.8h de esperas por juego, muy por encima del original (~180s). Sin tope, un juego con fallo persistente bloquea un hilo horas.
**Recommended:** Opción A — tope por espera, porque conserva la tolerancia actual y solo recorta la cola larga.

| Option | Answer | Choose this if... | Impact |
|--------|--------|-------------------|--------|
| A | Tope máximo por espera (p. ej. 60–120s) | se quiere conservar intentos y base actuales | NFR-001 queda acotado |
| B | Menos intentos por defecto | se prefiere fallar antes y reintentar por `--retry-file` | FR-004 cambia el defecto |
| C | Base menor (p. ej. 1–2s) | se prefiere converger al diseño original del plan | NFR-001 y D-002 se actualizan |
| Custom | [User-defined answer] | None of the options fit | Update requirements accordingly |

## Glossary

- **Backoff exponencial:** espera entre reintentos que crece multiplicativamente con cada intento.
- **Jitter:** pequeña variación aleatoria sumada a la espera para evitar reintentos sincronizados.
- **Retry-After:** cabecera HTTP con la que el servidor pide esperar N segundos antes de reintentar.
- **Fail-fast:** reportar el error al primer intento en vez de reintentarlo.
- **Staging:** tablas `stg_*` donde el scraper deposita los datos crudos.
