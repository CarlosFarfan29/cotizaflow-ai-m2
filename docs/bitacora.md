# Bitácora de evidencias — Carlos Farfán
Registra fechas reales y capturas propias. Los campos pendientes no acreditan ejecución.

## Sesión 1 — Arquitectura de software AI-First

### Objetivo y actividades

**Fechas de la sesión:** 2026-12-05 y 2026-12-06.

Validar la base del repositorio y acordar la arquitectura del laboratorio antes de implementar los datos y la API. El 2026-12-05 se realizó una auditoría de solo lectura de la estructura y la documentación. Se verificaron el entorno, el lock y los comandos de pruebas y estilo. El 2026-12-06 el responsable aprobó las decisiones, se actualizó la documentación y se recopilaron las evidencias de la sesión.

### Instrucciones al agente

El responsable pidió a Codex auditar el repositorio en modo de solo lectura y reportar los resultados reales. Tras aprobar las decisiones, autorizó únicamente la actualización de los cinco documentos indicados. Para la evidencia de validación, pidió a Codex identificar en `AGENTS.md` los comandos de pytest y Ruff y ejecutarlos en el entorno virtual de Poetry sin modificar archivos.

### Configuración y verificaciones

Poetry 2.5.2 gestiona el entorno virtual local `.venv`. En Windows, el intérprete base y el ejecutable `.venv\Scripts\python.exe` usan CPython 3.12.10. Poetry reportó el entorno como válido.

Las evidencias muestran que Python y Poetry estaban operativos. El material disponible no registra problemas durante su instalación ni acciones de resolución. La auditoría comprobó el lock con el entorno existente y no ejecutó una instalación limpia.

Durante la validación documental, Git rechazó los comandos de consulta por una diferencia entre el propietario del repositorio y la cuenta de ejecución. Las comprobaciones se repitieron con `safe.directory` limitado a cada comando, sin cambiar la configuración global. `git status --short` y `git diff --check` devolvieron código 0. En ese momento los archivos aparecían como no rastreados, por lo que se revisaron directamente los documentos editados para detectar espacios finales y marcadores de conflicto.

| Verificación de la auditoría inicial | Resultado |
|---|---|
| `poetry check` | `All set!` |
| `poetry check --lock` | `All set!` |
| `poetry run pytest -v` | Dos pruebas aprobadas en 0.04 s. Comprobaron la versión mínima de Python y la presencia de documentación básica. |
| `poetry run ruff check .` | `All checks passed!` |

### Observaciones del agente y decisiones aprobadas

- El ADR-0001 requería aprobación. El responsable lo aprobó el 2026-12-06 y ratificó el monolito modular con Python 3.12, Poetry, FastAPI, Pydantic, SQLite, Streamlit, pytest, Ruff, MCP y ChromaDB. El laboratorio es independiente del entregable del Módulo 1 y excluye autenticación multiempresa de producción, tributación, PDF, aprobaciones e integraciones externas.
- El acceso de escritura desde MCP admitía dos interpretaciones. Se aclaró en `AGENTS.md`, el ADR y los diagramas que el acceso SQL desde MCP es estrictamente de solo lectura. Las herramientas que inician escrituras invocan endpoints autorizados de FastAPI, sujetos a validación de contratos y reglas de negocio.
- El modelo preliminar requería confirmar cardinalidad y pertenencia. Se conservaron `tenants`, `commercial_requests`, `products`, `quotations` y `quotation_lines`. Se acordó usar una empresa ficticia, permitir varios borradores por solicitud y exigir que las solicitudes, cotizaciones y productos relacionados pertenezcan a la misma empresa. Los importes se almacenarán en centavos enteros y cada línea conservará el precio unitario del catálogo aplicado.
- El README describía la generación inicial de un lock que ya existía. Se actualizaron las instrucciones para seleccionar Python 3.12, comprobar `poetry.lock` e instalar desde ese archivo.

### Evidencia 01 — Entorno de desarrollo

**Fecha visible en la captura:** 2026-12-06, 11:18.

**Descripción.** La terminal muestra las versiones de las herramientas y los datos del entorno virtual.

**Resultado.** Se verificaron Python 3.12.10, Poetry 2.5.2 y la ubicación de `.venv`. El entorno figura como válido.

![Terminal con las versiones de Python y Poetry y el entorno virtual válido](evidencias/sesion-01/01-entorno-desarrollo.png)

### Evidencia 02 — Validación de AGENTS.md con Codex

**Fecha registrada en el archivo:** 2026-12-06.

**Descripción.** Codex identificó en `AGENTS.md` los comandos de pruebas y estilo y los ejecutó en el entorno virtual gestionado por Poetry.

**Resultado.** `poetry run pytest -q` aprobó dos pruebas en 0.07 s y `poetry run ruff check .` devolvió `All checks passed!`. Ambos comandos terminaron con código 0.

![Validación de AGENTS.md con Codex y resultados de pytest y Ruff](evidencias/sesion-01/02-validacion-agente.png)

### Evidencia 03 — Diagramas C4 renderizados

**Fecha registrada en el archivo:** 2026-12-06.

**Descripción.** La vista previa de `docs/arquitectura.md` muestra los diagramas Mermaid de contexto y contenedores previstos.

**Resultado.** Se visualizaron los dos niveles de C4. El diagrama de contenedores muestra la consulta SQL de solo lectura desde MCP y el flujo de escritura a través de endpoints autorizados de FastAPI.

![Diagramas C4 de contexto y contenedores de CotizaFlow AI M2](evidencias/sesion-01/03-diagramas-c4.png)

### Evidencia 04 — Primer commit

**Fecha visible en la captura:** 2026-12-06, 15:19.

**Descripción.** La terminal muestra el primer commit, `0bc47b8`, en la rama `main`, con el mensaje `S1: proyecto Poetry, AGENTS.md, ADR-0001 y diagramas C4`. El estado mostrado en la captura solo lista la rama `main`.

![Historial de Git con el primer commit de la sesión 1 en main](evidencias/sesion-01/04-primer-commit.png)

### Aprendizajes

- Validar la coherencia del lock y ejecutar pruebas básicas permite verificar la preparación del entorno antes de escribir las pruebas de negocio.
- Expresar los mismos permisos en `AGENTS.md`, el ADR y C4 reduce interpretaciones distintas sobre quién puede iniciar, validar y ejecutar una escritura.
- Acordar la cardinalidad y la pertenencia de los registros convierte el modelo preliminar en criterios que podrán verificarse al implementar la sesión 2.

### Conclusión de la sesión 1

La base del repositorio quedó validada en el entorno existente. El ADR-0001 quedó aprobado y se documentaron el entorno, la validación con Codex, los diagramas C4 y el primer commit. Las pruebas de entorno y Ruff pasaron.

**Verificación pendiente.** Instalación limpia a partir de `poetry.lock`.

## Sesión 2 — Datos y API
Pendiente: esquema ER, API /docs, pruebas, pantalla Streamlit, error y revisión humana.

## Sesión 3 — MCP de archivos
Pendiente: cliente MCP, bloqueo de rutas, configuración del agente, STDIO/HTTP, error y revisión humana.

## Sesión 4 — MCP de datos
Pendiente: consultas, bloqueos, auditoría y escritura por API, error y revisión humana.

## Sesión 5 — RAG para código
Pendiente: indexación, búsqueda, tres MCP, demostración de endpoint, prueba de instalación limpia, error y revisión humana.
