# Principios — Beisbol Analitica

> Estado: Activo
> Última actualización: 2026-12-17

## Propósito

Reglas que gobiernan cómo la IA propone cambios en este repo de datos. Aplican a PRD, SPEC, TASKS, EXEC y REVIEW.

## Cómo usar estos principios

- Los `MUST` no se negocian salvo aprobación explícita tuya.
- Los `SHOULD` son el default; desviarse exige motivo escrito en la spec.
- Los `MAY` son opciones permitidas, no requisitos.
- Si un principio choca con un artefacto aprobado, se para y se pregunta cuál se actualiza.

## Principios

### P-001: Staging es intocable a mano

**Level:** MUST
**Rule:** Los datos `stg_*` solo se escriben desde el scraper; las correcciones van en la capa `base` o en el extractor, nunca con UPDATE directo a staging.
**Reason:** Staging es el único reflejo fiel de la API; tocarlo rompe la reproducibilidad.
**Applies to:** SPEC, TASKS, EXEC, REVIEW

**Examples:**

- Good: corregir un mapeo en `constants/` y re-scrapear la fecha.
- Avoid: `UPDATE stg_play_pitch SET ...` para arreglar un dato.

### P-002: Ningún dato inventado

**Level:** MUST
**Rule:** Códigos de liga, IDs de equipo y eventos solo desde `constants/`/`lookups/` o la API; lo desconocido se registra como Open Question, no se adivina.
**Reason:** Un ID inventado contamina agregados de temporadas enteras.
**Applies to:** PRD, SPEC, TASKS, EXEC, REVIEW

**Examples:**

- Good: "LIDOM no trae Statcast en 2023; se marca N/A y se documenta."
- Avoid: asumir el mapeo de un evento nuevo por su nombre.

### P-003: Cada cambio de datos trae su verificación

**Level:** MUST
**Rule:** Todo EXEC que toque pipeline o SQL termina con evidencia fresca: comando corrido, conteos antes/después y una query de cordura.
**Reason:** Sin suite de tests, la verificación manual es la única red.
**Applies to:** TASKS, EXEC, REVIEW

**Examples:**

- Good: "staging 1.240 filas → base 1.238 (2 descartadas por regla X), query de control OK."
- Avoid: "debería funcionar, la lógica se ve bien."

### P-004: SQL pequeño y auditable

**Level:** SHOULD
**Rule:** Un archivo por tabla o procedimiento; transformaciones complejas en pasos intermedios legibles antes que en una mega-query.
**Reason:** El warehouse se depura leyendo SQL a mano.
**Applies to:** SPEC, TASKS, EXEC

**Examples:**

- Good: procedimiento por capa que se puede correr y contar por separado.
- Acceptable exception: un agregado de una sola pasada cuando el plan de ejecución lo justifica.

### P-005: Costo de API consciente

**Level:** SHOULD
**Rule:** Probar contra una fecha antes que contra temporadas; respetar `--batch`/`--workers` y los reintentos del cliente HTTP.
**Reason:** Cada corrida masiva pega a una API pública con rate limits.
**Applies to:** SPEC, TASKS, EXEC

### P-006: Herramientas de IA solo-lectura por defecto

**Level:** MAY
**Rule:** Los agentes de consulta (estilo `sql_agent`) pueden exponer escritura solo con spec aprobada y validador equivalente al `_is_select_only` actual.
**Reason:** Un agente con DELETE sobre el warehouse destruye temporadas en segundos.
**Applies to:** PRD, SPEC, REVIEW

## Reglas de decisión

1. La integridad de los datos está primero: ante la duda, no escribir.
2. Los requisitos aprobados mandan sobre preferencias de implementación.
3. Lo simple y auditable antes que lo ingenioso.
4. Si el trade-off no es claro, preguntar antes de cambiar de rumbo.

## Expectativas de revisión

Antes de implementar:

- [ ] Los requirements respetan P-001 y P-002.
- [ ] El design justifica excepciones a P-004 y P-005.
- [ ] Las tasks incluyen verificación según P-003.

Durante el review:

- [ ] La implementación respeta los MUST.
- [ ] Las excepciones están documentadas y aprobadas.
- [ ] Hay evidencia fresca de verificación.

## Política de cambios

- Cambiar un MUST requiere tu aprobación explícita.
- Un principio cambiado no reescribe artefactos ya aprobados.
- Si un principio choca con requirements, design o tasks aprobados, preguntar qué se actualiza.

## Preguntas abiertas

- ¿Se suma un principio de costo/tiempo máximo por corrida del scraper?
