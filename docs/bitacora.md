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

## Sesión 2 — Base de datos y microservicios co-diseñados con LLM

### Objetivo y actividades

**Fecha de la sesión:** 2026-12-06, hora de Perú (UTC−5).

Completar el flujo de demostración de CotizaFlow AI M2 desde el registro de una solicitud y la consulta del catálogo hasta la creación de un borrador y la revisión de su subtotal. La sesión se dividió en diseño y revisión humana, implementación de SQLite, implementación de la API REST y demostración en Streamlit. El responsable inicializó la base de demostración y obtuvo las capturas de Swagger, pytest y Streamlit.

### Instrucciones al agente y diseño técnico propuesto

El responsable pidió a Codex revisar `AGENTS.md`, el ADR-0001 y la arquitectura existente y presentar un diseño antes de editar el código. La propuesta incluyó el esquema de cinco entidades, el diagrama ER, nueve contratos HTTP, la matriz de pruebas con SQLite temporal y el flujo de Streamlit. El agente propuso usar claves foráneas compuestas para asegurar la pertenencia a la misma empresa y reservar HTTP 409 para el intento de cotizar un producto inactivo.

La implementación se autorizó por etapas. El agente debía esperar la aprobación antes de pasar de SQLite a FastAPI y de FastAPI a Streamlit. Las verificaciones del agente usaron bases temporales. El responsable reservó la base persistente para obtener las evidencias académicas. MCP y RAG quedaron para sesiones posteriores.

### Revisión humana y decisiones aprobadas

- Mantener el monolito modular del ADR-0001, con módulos de catálogo, solicitudes y cotizaciones, y las cinco entidades `tenants`, `commercial_requests`, `products`, `quotations` y `quotation_lines`.
- Usar la empresa ficticia Suministros Faro Demo y PEN para presentar importes. Almacenar centavos enteros y conservar el precio unitario aplicado a cada línea.
- Asegurar la integridad entre empresas y guardar la cabecera y las líneas en una transacción atómica. Permitir varios borradores por solicitud.
- Limitar las descripciones a 4 000 caracteres, los borradores a entre 1 y 100 líneas y las cantidades a entre 1 y 10 000 unidades por línea. Rechazar productos duplicados y devolver HTTP 409 si se intenta cotizar un producto inactivo.
- Consumir FastAPI exclusivamente mediante HTTPX desde Streamlit. Usar bases temporales independientes para las pruebas, evitar reintentos automáticos de escritura y reservar la instalación limpia desde el lock para la sesión 5.

### Implementación de SQLite

Se verificó Python 3.12.10 con SQLite 3.49.1 y se comprobó en memoria la compatibilidad con tablas `STRICT`. [El esquema](../db/schema.sql) define las cinco tablas, claves foráneas compuestas, restricciones de cantidades y precios, y los índices de referencia. La conexión activa las claves foráneas y exige una base existente durante la apertura ordinaria.

[El inicializador](../scripts/crear_db.py) aplica el esquema y agrega las semillas faltantes en una sola transacción. Conserva los datos existentes, detecta esquemas incompatibles e informa la ruta, las tablas y los conteos. La operación personal quedó registrada en la evidencia 01. Se comprobó que `data/cotizaflow.sqlite3` coincide con la regla `/data/` de `.gitignore` y que Git no lo tiene como archivo rastreado.

### Implementación de FastAPI y Pydantic

La API modular implementa nueve operaciones para consultar salud, catálogo, solicitudes y cotizaciones, y para crear solicitudes y borradores. La fábrica de aplicación permite usar bases SQLite temporales. Los contratos Pydantic validan identificadores y cantidades, rechazan campos adicionales y publican los modelos y códigos de respuesta en Swagger (`/docs`). Los listados admiten paginación.

**Reglas de negocio implementadas.** Las solicitudes rechazan descripciones vacías y conservan el texto original. Cada borrador exige una solicitud existente y líneas con productos de la misma empresa. La API toma el precio del catálogo, guarda el precio aplicado y calcula los subtotales en centavos enteros. Escribe la cabecera y las líneas de forma atómica con SQL parametrizado. Las altas válidas responden HTTP 201 con `Location`. Un producto inactivo responde HTTP 409, los recursos inexistentes o ajenos responden 404, los datos inválidos responden 422 y la indisponibilidad conocida de SQLite responde 503.

### Pruebas automatizadas y resultados de validación

- La etapa de SQLite registró 10 pruebas aprobadas. La etapa de FastAPI llegó a 42 e incluyó contratos, aislamiento entre empresas, precios históricos, múltiples borradores y rollback tras un fallo al insertar una segunda línea. Las pruebas de datos usaron bases temporales.
- La ejecución personal de la evidencia 04 obtuvo 42 pruebas aprobadas en 9.28 s con una advertencia. En la etapa de Streamlit, Codex volvió a ejecutar la suite con un directorio temporal nuevo y obtuvo 42 pruebas aprobadas en 8.91 s con la misma advertencia.
- `poetry check --lock` informó `All set!` y `poetry run ruff check .` informó `All checks passed!` en la validación de la interfaz. El lock fija FastAPI 0.165.2, Pydantic 2.14.4, Uvicorn 0.55.0, HTTPX 0.29.0, Streamlit 1.68.0, pytest 8.4.2 y Ruff 0.11.13.

### Implementación de Streamlit

[La interfaz](../ui/streamlit_app.py) permite filtrar el catálogo, registrar y consultar solicitudes, seleccionar productos activos, agregar varias líneas y consultar el historial de borradores. Presenta el detalle y los importes oficiales devueltos por la API en soles peruanos. La URL de FastAPI es configurable mediante `COTIZAFLOW_API_URL`. El agente comprobó el arranque HTTP 200 de Streamlit y el flujo con una API conectada a una base temporal. El responsable obtuvo la captura de un borrador guardado en la interfaz.

### Errores encontrados y soluciones aplicadas

| Incidencia | Solución o estado |
|---|---|
| Poetry no pudo acceder a PyPI desde el entorno restringido. | Se repitió la ejecución con acceso de red autorizado y se completaron la instalación y la actualización del lock. |
| Git detectó una diferencia de propietario del repositorio. | Se aplicó la excepción `safe.directory` solo a cada comando que la necesitaba. |
| Pydantic interpretó un identificador como `1.0` en la ruta como si fuera un entero. | Se validó explícitamente su representación textual y la prueba volvió a pasar. |
| Según el registro del responsable, pytest obtuvo `2 passed, 1 warning, 40 errors in 21.99s` por `PermissionError [WinError 5]` al acceder a `pytest-of-Carlos`. | El responsable ejecutó `poetry run pytest -q --basetemp=.venv/.pytest-tmp` y obtuvo `42 passed, 1 warning in 9.28s`. Una ejecución posterior de Codex no pudo limpiar esa carpeta y repitió las pruebas con un directorio nuevo, con 42 aprobadas. |
| `StarletteDeprecationWarning` por usar HTTPX con `TestClient`. | Observación técnica pendiente. La advertencia se emitió durante una ejecución con todas las pruebas aprobadas. |

### Evidencia 01 — Creación de la base de datos

**Fecha visible en la captura.** 2026-12-06 a las 18:54, hora de Perú (UTC−5).

**Descripción.** El responsable ejecutó `poetry run python -m scripts.crear_db`. La terminal muestra la ruta de la base de demostración y los conteos iniciales.

**Resultado.** `tenants` con 1 registro, `products` con 3 y `commercial_requests`, `quotations` y `quotation_lines` con 0 cada una.

![Inicialización de SQLite con el listado de tablas y los conteos iniciales](evidencias/sesion-02/01-creacion-base-datos.png)

### Evidencia 02 — Operación exitosa en Swagger

**Fecha de la respuesta.** 2026-12-07 a las 01:06:04 UTC, equivalente al 2026-12-06 a las 20:06:04 en Perú.

**Descripción.** Desde Swagger, el responsable envió `POST /cotizaciones` para la solicitud 1 con dos soportes de monitor a S/ 125.00 por unidad y tres cables USB-C a S/ 25.00 por unidad.

**Resultado.** HTTP 201 Created. Cotización 1 en estado `borrador`, subtotal de 32 500 centavos (S/ 325.00) y cabecera `Location: /cotizaciones/1`.

![Swagger con respuesta 201, detalle de la cotización y cabecera Location](evidencias/sesion-02/02-swagger-operacion-exitosa.png)

### Evidencia 03 — Operación rechazada en Swagger

**Fecha de la respuesta.** 2026-12-07 a las 01:11:42 UTC, equivalente al 2026-12-06 a las 20:11:42 en Perú.

**Descripción.** El responsable envió `POST /cotizaciones` con el producto 3, Adaptador demo, que estaba inactivo.

**Resultado.** HTTP 409 Conflict, con el código `producto_inactivo` y el mensaje «El producto seleccionado está inactivo y no se puede cotizar».

![Swagger con respuesta 409 por intento de cotizar un producto inactivo](evidencias/sesion-02/03-swagger-operacion-rechazada.png)

### Evidencia 04 — Pruebas automatizadas

**Fecha registrada en el archivo.** 2026-12-06. La terminal no muestra la hora de ejecución.

**Descripción.** El responsable ejecutó `poetry run pytest -q --basetemp=.venv/.pytest-tmp` para usar una ubicación temporal alternativa en Windows.

**Resultado.** `42 passed, 1 warning in 9.28s`. La advertencia corresponde a la deprecación del uso de HTTPX con `TestClient` de Starlette.

![Terminal con 42 pruebas aprobadas y una advertencia de Starlette](evidencias/sesion-02/04-pruebas-automatizadas.png)

### Evidencia 05 — Cotización generada desde Streamlit

**Fecha del borrador visible en la aplicación.** 2026-12-07 a las 02:52 UTC, equivalente al 2026-12-06 a las 21:52 en Perú.

**Descripción.** CotizaFlow AI muestra la confirmación «Borrador #2 guardado» y el detalle de la cotización 2, asociada a la solicitud 2.

**Resultado.** Estado `borrador`. Tres soportes de monitor por S/ 375.00 y dos cables USB-C por S/ 50.00, con subtotal comercial de S/ 425.00.

![Streamlit con el borrador 2 guardado, dos líneas y subtotal comercial de S/ 425.00](evidencias/sesion-02/05-interfaz-streamlit.png)

### Validación académica

- [x] Esquema SQLite implementado y base de demostración excluida de Git.
- [x] API REST de nueve operaciones y documentación Swagger verificadas.
- [x] Operaciones HTTP 201 y 409 acreditadas por las capturas de Swagger.
- [x] 42 pruebas automatizadas aprobadas en la ejecución del responsable.
- [x] Streamlit genera y presenta el detalle de un borrador.
- [x] Diagrama entidad-relación documentado en [arquitectura](arquitectura.md).
- [x] `AGENTS.md` documenta los comandos de arranque y pruebas.
- [x] Cinco evidencias de sesión 2 incorporadas y vinculadas desde la bitácora.
- [x] Se documentó en `AGENTS.md` y `README.md` la alternativa ante `PermissionError [WinError 5]` en Windows. El procedimiento genera una ruta temporal nueva dentro de `.venv/` en cada ejecución de pytest. La ruta queda excluida de Git.
- [ ] Registrar el commit de la sesión 2 tras la revisión del responsable.
- [ ] Verificar la instalación limpia final desde `poetry.lock` en la sesión 5.

### Aprendizajes

- Las claves foráneas compuestas y la validación HTTP se complementan para mantener la pertenencia a la misma empresa.
- Guardar el precio unitario aplicado protege el importe histórico y permite que la interfaz muestre el subtotal calculado por la API.
- Las bases temporales permiten reproducir fallos y verificar el rollback sin tocar los datos de demostración. En Windows, la ruta temporal debe permitir la creación y limpieza de los archivos de prueba.

### Conclusión de la sesión 2

El flujo académico quedó demostrado desde la inicialización de SQLite hasta la creación de un borrador en Streamlit. Las capturas acreditan el alta HTTP 201, el conflicto HTTP 409 y las 42 pruebas aprobadas. El cierre documental queda sujeto a revisión del responsable y a los pendientes registrados en el checklist.

## Sesión 3 — Model Context Protocol: tu primer servidor

**Proyecto e institución.** CotizaFlow AI M2, DMC Institute. Módulo 2 — Arquitectura del sistema y ecosistema de agentes.

**Fecha de las validaciones humanas.** 09/12/2026, hora de Perú (UTC−5).

### Objetivo e implementación

Exponer documentación autorizada del repositorio a un agente mediante un primer servidor MCP de archivos. Se instaló el SDK oficial MCP 2.3.0, versión fijada en `poetry.lock`. `pyproject.toml` declara `mcp[cli]>=2.3,<3`.

- [Servidor de archivos](../mcp_servers/fs_server.py). Usa `MCPServer` de `mcp.server`. `listar_archivos(carpeta=".")` devuelve un nivel de entradas autorizadas, ordenadas y con `/` al final de los directorios. `leer_archivo(ruta)` devuelve el contenido UTF-8 de un archivo autorizado.
- [Cliente de prueba](../scripts/probar_mcp.py). Usa `Client` del SDK para descubrir e invocar herramientas por STDIO cuando recibe la ruta del script, o por Streamable HTTP cuando recibe una URL.
- [Configurador local](../scripts/configurar_mcp.py). Genera JSON para Claude Code, Antigravity y Gemini CLI, y TOML para Codex. Usa el intérprete de Poetry y la ruta absoluta al servidor. Regenera las entradas de CotizaFlow para los servidores presentes y conserva las configuraciones ajenas.
- [Pruebas](../tests/test_fs_server.py). Cubren el contrato MCP, rutas autorizadas y protegidas, límites de lectura, UTF-8, enlaces y argumentos del cliente.
- Se actualizaron `AGENTS.md` y `README.md` con las herramientas, las restricciones y los comandos de prueba y configuración. La sesión incluyó pruebas por STDIO y Streamable HTTP y el uso real del servidor desde Codex. [AGENTS.md](../AGENTS.md) · [README.md](../README.md)

### Decisiones y controles de seguridad

La implementación del agente aplica el principio de privilegio mínimo mediante dos herramientas de solo lectura y un validador común. El responsable ratificó las restricciones de acceso en `AGENTS.md` y comprobó los bloqueos con llamadas reales. El cliente local por STDIO permite verificar el servidor de forma independiente y el modo HTTP permite probar el protocolo en la interfaz de bucle local.

| Control | Implementación verificada |
|---|---|
| Solo lectura | El servidor expone operaciones de listado y lectura. Abre archivos en modo binario de lectura (`rb`). |
| Validación centralizada y raíz autorizada | Ambas herramientas usan `_ruta_segura`. La raíz predeterminada es el repositorio y el proceso puede fijarla con `FS_RAIZ`. Cada componente resuelto debe quedar dentro de la raíz. |
| Rutas absolutas y traversal | Normaliza las barras, exige una ruta relativa y rechaza, entre otros, las rutas con unidad, las rutas UNC y cualquier componente `..`. |
| Enlaces | Inspecciona cada componente con `lstat` y rechaza enlaces simbólicos y puntos de reanálisis de Windows, incluidas las junctions. Exige un solo enlace para cada archivo regular y, al abrirlo, vuelve a comprobar la identidad del archivo y su número de enlaces. |
| Secretos, bases y configuración privada | Filtra nombres, prefijos y extensiones protegidos sin distinguir mayúsculas y minúsculas. Incluye `.env`, configuraciones privadas, claves, bases locales y archivos auxiliares de SQLite. Aplica el filtro tanto al listado como a la lectura. |
| Límite de lectura | Comprueba el tamaño antes de abrir y lee como máximo 100 001 bytes para detectar excesos. Solo devuelve texto UTF-8 válido sin NUL y de hasta 100 000 bytes. |
| Logging y transporte | En STDIO, `stdout` transporta JSON-RPC y `stderr` recibe el registro de arranque. Con `--http`, escucha en `127.0.0.1:8765/mcp` y Uvicorn dirige los registros de arranque, acceso y errores a `stderr`. La corrección y sus verificaciones se documentan más abajo. |
| Exclusiones de Git | `.gitignore` excluye `.mcp.json`, `.agents/mcp_config.json`, `.gemini/` y `.codex/`. |

### Evidencia 01 — Pruebas de seguridad por STDIO

**Fecha y hora.** 09/12/2026, 15:55:37, hora de Perú.

El responsable usó el cliente de prueba desde PowerShell. El servidor anunció `listar_archivos` y `leer_archivo`. La consulta de `docs/adr` devolvió `0001-stack.md` sin error de herramienta. El responsable había comprobado previamente la lectura de `AGENTS.md`.

| Ruta probada con `leer_archivo` | Mensaje de rechazo |
|---|---|
| `../../secreto.txt` | `No se permite salir de la carpeta solicitada con '..'.` |
| `.env` | `La ruta está protegida.` |

![Pruebas MCP por STDIO con un listado permitido y dos rechazos de seguridad](evidencias/sesion-03/01-pruebas-seguridad-mcp.png)

### Evidencia 02 — Servidor MCP conectado en Codex

**Fecha.** 09/12/2026.

Codex mostró el servidor `cotizaflow_archivos` con dos herramientas disponibles. La conexión respondió correctamente a `listar_archivos(carpeta="docs/adr")` con `["0001-stack.md"]`. La interfaz de la sesión no expuso el transporte. La configuración local descrita por el configurador corresponde a STDIO porque inicia el script sin `--http`. El nombre configurado lleva guion (`cotizaflow-archivos`) y el identificador observado en Codex lleva guion bajo (`cotizaflow_archivos`). La causa técnica de esa diferencia quedó sin verificar.

![Codex muestra el servidor MCP operativo y sus dos herramientas](evidencias/sesion-03/02-servidor-mcp-conectado.png)

### Evidencia 03 — Uso del servidor MCP por el agente

**Fecha.** 09/12/2026.

Codex mostró «Ha usado la integración de Cotizaflow Archivos». El agente ejecutó las tres operaciones solicitadas mediante el MCP.

| Herramienta y argumentos | Resultado |
|---|---|
| `listar_archivos(carpeta="docs/adr")` | `["0001-stack.md"]` |
| `leer_archivo(ruta="docs/adr/0001-stack.md")` | Lectura exitosa. El agente resumió la decisión arquitectónica, su justificación y sus consecuencias. |
| `leer_archivo(ruta=".env")` | `Error executing tool leer_archivo: La ruta está protegida.` |

![Codex utiliza la integración para listar, leer la ADR y comprobar el rechazo de .env](evidencias/sesion-03/03-agente-utilizando-mcp.png)

### Validación de Streamable HTTP

**Fecha.** 09/12/2026, hora de Perú. El responsable inició el servidor a las 17:38:43 y las pruebas del cliente a las 17:38:57. El rechazo de `.env` quedó registrado a las 17:39:10.

```powershell
poetry run python -m mcp_servers.fs_server --http
poetry run python -m scripts.probar_mcp http://127.0.0.1:8765/mcp
poetry run python -m scripts.probar_mcp http://127.0.0.1:8765/mcp listar_archivos carpeta=docs/adr
poetry run python -m scripts.probar_mcp http://127.0.0.1:8765/mcp leer_archivo "ruta=.env"
```

Uvicorn inició en `127.0.0.1:8765` y registró solicitudes `POST /mcp` con `HTTP 200 OK`. El cliente descubrió las dos herramientas. El listado devolvió `0001-stack.md` con `Error de herramienta: no`. La lectura de `.env` devolvió `Error de herramienta: sí` y el mensaje `Error executing tool leer_archivo: La ruta está protegida.` HTTP 200 acredita el intercambio exitoso del protocolo. El indicador de error MCP comunica el resultado de la operación y, en este caso, registra el rechazo de la lectura.

### Corrección de cierre — Logging por transporte

**Fecha de verificación.** 09/12/2026, hora de Perú. Tras revisar la auditoría final, el responsable autorizó corregir el destino de los logs y actualizar el estado del proyecto en el README y la bitácora.

La auditoría capturó los registros de acceso `POST /mcp` con HTTP 200 en `stdout`. El arranque se registraba en `stderr`. Uvicorn configura su manejador de acceso de forma independiente del `logging.basicConfig` del servidor. El método de arranque HTTP de MCP 2.3.0 carece de un parámetro para pasarle esa configuración.

Se mantuvo el arranque STDIO del SDK y se añadió un registro de inicio en `stderr`. STDIO usa `stdout` para los mensajes JSON-RPC. Para Streamable HTTP, el SDK sigue construyendo la aplicación MCP y Uvicorn la ejecuta con una copia de su configuración que envía el manejador de acceso a `stderr`. Así se conservan los registros de acceso y los mensajes JSON-RPC viajan en el intercambio HTTP.

| Verificación de cierre | Resultado observado |
|---|---|
| STDIO, captura separada | El cliente MCP se conectó, listó ambas herramientas y obtuvo `0001-stack.md`. Una captura independiente registró tres mensajes JSON-RPC válidos como única salida de `stdout` y el mensaje de arranque en `stderr`. |
| Streamable HTTP, raíz temporal | El servidor inició en `127.0.0.1:8765`. El cliente listó ambas herramientas, obtuvo `0001-stack.md` con datos sintéticos y recibió `La ruta está protegida.` al solicitar `.env`. `stdout` quedó en 0 bytes. `stderr` recibió el arranque y ocho accesos `POST /mcp` con HTTP 200. |
| Streamable HTTP, error de arranque | Con el puerto ocupado por la propia prueba, Uvicorn registró el error de enlace en `stderr` y dejó `stdout` vacío. |
| Regresión | `poetry check --lock` devolvió `All set!`, `poetry show mcp` confirmó la versión 2.3.0 y Ruff devolvió `All checks passed!`. Pytest obtuvo 74 aprobadas, 1 omitida por falta de privilegios para crear enlaces simbólicos en Windows y 0 fallidas en 14.72 s. Las 42 pruebas anteriores aprobaron en una ejecución separada. |


### Pruebas y validaciones reportadas durante la implementación

| Verificación | Resultado reportado |
|---|---|
| SDK y lock | MCP 2.3.0. `poetry check --lock` devolvió `All set!`. |
| Ruff | `All checks passed!`. |
| Pytest | 74 aprobadas y 1 omitida en 18.38 s. Se conservaron las 42 pruebas de las sesiones anteriores. |
| Configuración local | JSON y TOML válidos. Generación reproducible y conservación de las configuraciones ajenas. |
| Git | Se verificó la exclusión de los cuatro archivos de configuración local. |

### Errores, soluciones y limitaciones

| Incidencia | Solución o estado |
|---|---|
| El cliente necesitó ajustar la lectura de las respuestas de MCP 2.3.0. | Se adaptó a los atributos `is_error` y `structured_content` para informar el estado de la herramienta y mostrar el resultado estructurado cuando existe. |
| Windows restringió la creación de un enlace simbólico. | Se omitió una prueba por falta de privilegios. Las pruebas independientes de junction y enlace duro aprobaron. Se conservaron los permisos del sistema. |
| Pytest tuvo problemas de permisos en los directorios temporales y de caché. | La ejecución correspondiente usó un directorio temporal nuevo dentro de `.venv` y desactivó la caché de pytest. |
| Git emitió advertencias LF/CRLF. | Las advertencias permitieron completar las validaciones. |

Los rechazos de `../../secreto.txt` y `.env` fueron resultados esperados de los controles de acceso. Las incidencias de implementación y entorno fueron la adaptación del cliente y los permisos de Windows.

### Interacción con el agente y supervisión humana

El responsable ejecutó desde PowerShell las comprobaciones del cliente por STDIO y Streamable HTTP. Desde Codex pidió identificar el servidor, verificar la conexión y reportar el transporte solo si era comprobable. Después indicó al agente que listara `docs/adr`, leyera y resumiera la ADR-0001, y verificara el rechazo de `.env`. Para esa demostración limitó las operaciones a las herramientas MCP e indicó registrar los argumentos, los resultados y el mensaje real de rechazo. Las capturas documentan la revisión de la conexión, el acceso autorizado y los bloqueos.

### Aprendizajes

- Verificar el cliente por separado permite comprobar el contrato y los controles del servidor antes de conectarlo a un agente.
- El estado HTTP y el indicador MCP permiten verificar por separado el intercambio del protocolo y el resultado de la herramienta.
- La prueba de enlaces en Windows depende de los permisos para crear cada tipo de enlace. Las pruebas independientes permiten conservar evidencia de junctions y enlaces duros aunque se omita la de enlaces simbólicos.

### Checklist del profesor

- [x] MCP 2.x declarado en `pyproject.toml` y versión 2.3.0 fijada en el lock.
- [x] `fs_server.py` implementado con bloqueos de seguridad.
- [x] Agente conectado y utilizando el servidor MCP.
- [x] Transporte Streamable HTTP probado.
- [x] `AGENTS.md` incluye la sección Herramientas MCP.
- [x] Tres evidencias académicas vinculadas y verificadas físicamente.
- [x] Bitácora de la sesión 3 actualizada.
- [ ] Commit pendiente de autorización del responsable.

## Sesión 4 — MCP de datos
Pendiente: consultas, bloqueos, auditoría y escritura por API, error y revisión humana.

## Sesión 5 — RAG para código
Pendiente: indexación, búsqueda, tres MCP, demostración de endpoint, prueba de instalación limpia, error y revisión humana.
