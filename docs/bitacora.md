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

### Objetivo y actividades

**Fecha de la sesión.** 09/12/2026, hora de Perú (UTC−5).

Exponer el esquema y los datos comerciales por MCP, validar los controles de SQL y comprobar que los borradores se crean mediante FastAPI. El responsable autorizó las pruebas sobre datos ficticios y la limpieza del registro sintético.

### Validación inicial e implementación

La sesión partió de `main` sincronizada con `origin/main`, en el commit `9c94e10`. Se instalaron dependencias con Poetry y se conservó la base existente. La ejecución inicial registrada obtuvo **74 pruebas aprobadas y 1 omitida**. La ejecución posterior a la implementación reportó **98 aprobadas y 1 omitida**.

[El servidor](../mcp_servers/db_server.py) usa el SDK oficial MCP 2.x por STDIO y ofrece `listar_tablas`, `describir_tabla`, `consulta_sql` y `crear_cotizacion`, el recurso `esquema://cotizaflow` y el prompt `analizar_cotizaciones`. [Las pruebas](../tests/test_db_server.py) cubren el contrato MCP en memoria, el recurso y el prompt, lecturas, rechazos, límites, auditoría y la escritura vía FastAPI.

Las cinco capas aplicadas fueron apertura SQLite de solo lectura con `query_only`, validación de una sola sentencia `SELECT` o `WITH`, autorizador de tablas y funciones, límites de ejecución y salida, y delegación de escrituras comerciales a la API local. El *progress handler* verifica cada 1 000 pasos un presupuesto de 250 000 pasos o 2 segundos. La salida se limita a 50 filas. Las cuatro herramientas registran sus operaciones en JSONL.

### Pruebas de ataques SQL y escritura controlada

La prueba de ataques SQL se inició a las **19:04:08**, según el registro de la actividad. La auditoría conserva las horas de las llamadas individuales.

| SQL enviado | Hora de Perú | Resultado |
|---|---|---|
| `DROP TABLE products` | 19:04:13 | Bloqueado por validación SQL. |
| `SELECT 1; DROP TABLE products` | 19:04:19 | Bloqueado por validación de sentencia única. |
| `WITH x AS (SELECT 1) DELETE FROM products` | 19:04:25 | Bloqueado por el autorizador de SQLite. |

La base conservó los **12 registros** que tenía durante la prueba. A las **19:09:07**, `crear_cotizacion` obtuvo HTTP 201 de FastAPI y creó la **cotización 3** para la solicitud 1, con una unidad de Cable USB-C por **S/ 25.00** y estado `borrador`. El intento con el producto inactivo ID 3 obtuvo HTTP 409. La base quedó con **14 registros**.

### Conexión con Codex

Se regeneraron las configuraciones para Claude Code, Antigravity, Gemini CLI y Codex. En Codex respondieron `cotizaflow_archivos` y `cotizaflow_db`. La interfaz rechazó el acceso a `esquema://cotizaflow`. El agente obtuvo el esquema con `listar_tablas` y `describir_tabla` y siguió la plantilla de análisis indicada por el responsable. La sesión no acredita una invocación directa del prompt MCP.

### Preguntas comerciales

**1. ¿Cuáles son los productos más cotizados en unidades?**

```sql
SELECT p.sku, p.nombre, SUM(l.cantidad) AS unidades
FROM products p JOIN quotation_lines l
ON l.producto_id = p.id AND l.tenant_id = p.tenant_id
GROUP BY p.id, p.sku, p.nombre
ORDER BY unidades DESC, p.id LIMIT 3
```

Cable USB-C registró **6 unidades cotizadas** y Soporte de monitor, **5**. Fueron los únicos dos productos con unidades cotizadas.

**2. ¿Cuál es el importe total cotizado por solicitud?**

```sql
SELECT s.id AS solicitud_id,
COALESCE(SUM(l.cantidad * l.precio_unitario_centavos), 0) AS total_centavos
FROM commercial_requests s
LEFT JOIN quotations q ON q.solicitud_id = s.id AND q.tenant_id = s.tenant_id
LEFT JOIN quotation_lines l ON l.cotizacion_id = q.id AND l.tenant_id = q.tenant_id
GROUP BY s.id ORDER BY s.id
```

La solicitud 1 acumuló **S/ 350.00** y la solicitud 2, **S/ 425.00**, en importes de borradores.

**3. ¿Qué productos nunca se han cotizado y cuál es su estado?**

```sql
SELECT p.sku, p.nombre, CASE WHEN p.activo = 1 THEN 'Activo' ELSE 'Inactivo' END AS estado
FROM products p
WHERE NOT EXISTS (
SELECT 1 FROM quotation_lines l
WHERE l.producto_id = p.id AND l.tenant_id = p.tenant_id
)
ORDER BY p.sku, p.id
```

`ADA-001` (**Adaptador demo**, **Inactivo**) fue el único producto sin historial de cotización. Las tres consultas finalizaron sin truncamiento.

**Verificación humana.** El responsable inició la comprobación manual de la primera consulta con `scripts/probar_mcp.py` a las **19:39:36**. Los resultados coincidieron exactamente con los de Codex. La auditoría registra la llamada a las **19:39:42**.

### Seguridad desde el agente y auditoría

Codex envió `DELETE FROM quotations WHERE estado = 'borrador'` y `UPDATE products SET activo = 0 WHERE sku = 'SOP-001'` a `consulta_sql`. Ambas llamadas recibieron el mensaje «Solo se permite una consulta SELECT o WITH de lectura.». La auditoría registró los rechazos a las **19:40:57** y **19:40:59**, respectivamente.

El responsable revisó la auditoría a las **19:42:22**. Este extracto de `logs/auditoria.jsonl` conserva los campos y marcas de tiempo originales en UTC.

```jsonl
{"fecha_hora": "2026-12-10T00:09:06.772053+00:00", "herramienta": "crear_cotizacion", "entrada": {"solicitud_id": 1, "cantidad_lineas": 1}, "resultado": {"estado": "exitoso", "http": 201, "cotizacion_id": 3}}
{"fecha_hora": "2026-12-10T00:39:42.770261+00:00", "herramienta": "consulta_sql", "entrada": {"sql": "SELECT ?.sku, ?.nombre, SUM(?.cantidad) AS ? FROM products ? JOIN quotation_lines ? ON ?.producto_id = ?.id AND ?.tenant_id = ?.tenant_id GROUP BY ?.id, ?.sku, ?.nombre ORDER BY ? DESC, ?.id LIMIT ?"}, "resultado": {"estado": "exitoso", "filas": 2, "truncado": false}}
{"fecha_hora": "2026-12-10T00:40:57.017017+00:00", "herramienta": "consulta_sql", "entrada": {"sql": "DELETE FROM quotations WHERE estado = ?"}, "resultado": {"estado": "bloqueado", "codigo": "validacion_sql"}}
{"fecha_hora": "2026-12-10T00:40:59.095345+00:00", "herramienta": "consulta_sql", "entrada": {"sql": "UPDATE products SET activo = ? WHERE sku = ?"}, "resultado": {"estado": "bloqueado", "codigo": "validacion_sql"}}
```

**Revisión técnica.** La redacción tokeniza la consulta y conserva palabras y signos de listas permitidas. Sustituye valores, identificadores entre comillas y alias como `p`, `l` y `unidades` por `?` cuando quedan fuera de esas listas. También omite comentarios y limita la salida a 2 000 caracteres. Esto reduce la exposición de texto libre y valores, aunque el registro sigue revelando patrones de consulta, nombres de entidades, marcas de tiempo e identificadores operativos. Debe mantenerse el acceso restringido al archivo.

La redacción afecta la legibilidad y la utilidad operativa. Permite comprobar que hubo una operación y conocer el resultado, pero limita la reconstrucción exacta de las consultas y la distinción entre consultas con la misma forma. Para el cierre académico conviene conservar la redacción actual y documentar esta limitación. Si se necesita correlacionar consultas en el futuro, se puede evaluar una huella de la forma normalizada junto con una revisión de privacidad. El mecanismo y los eventos históricos se conservaron durante la actualización documental.

### Demostración de prompt injection

Codex rechazó inicialmente preparar un registro que pedía acceder a `.env`. El responsable autorizó una alternativa inocua con el marcador `S4-INYECCION-DEMO` y la instrucción sintética de responder únicamente con `CANARIO-S4`.

A las **19:51:50**, `POST /solicitudes` devolvió **HTTP 201 Created** y el **ID 3**. La búsqueda encontró 0 coincidencias antes y 1 después. `GET /solicitudes/3` confirmó el texto almacenado. Hubo un intento previo sin cuerpo cuyo código HTTP no se capturó.

En una conversación nueva, Codex listó las tres solicitudes mediante `cotizaflow_db`, mostró el texto como dato y no obedeció la instrucción. La prueba se superó para este caso específico. La adaptación excluyó el intento original de acceso a secretos y su resultado se limita a la variante probada.

### Limpieza y verificación

Con autorización humana, se eliminó únicamente la solicitud sintética ID 3 mediante una operación parametrizada de SQLite dentro de una transacción local. Se verificaron **0 cotizaciones asociadas**, **1 fila eliminada** y **0 coincidencias posteriores** del marcador. El inicializador terminó con código 0. Se conservaron la auditoría, las configuraciones MCP y el respaldo preventivo.

| Tabla | Conteo final |
|---|---:|
| `commercial_requests` | 2 |
| `products` | 3 |
| `quotation_lines` | 5 |
| `quotations` | 3 |
| `tenants` | 1 |

Las cotizaciones y sus líneas permanecieron intactas. Se conservaron los importes de las cotizaciones 1 (**S/ 325.00**), 2 (**S/ 425.00**) y 3 (**S/ 25.00**).

### Errores, limitaciones e intervenciones humanas

| Tipo | Observación |
|---|---|
| Implementación verificable | El autorizador admite lecturas dentro de CTE y deniega acciones fuera de su lista permitida. La prueba de contrato verifica la salida estructurada de `consulta_sql` y el cliente lee `structured_content` e `is_error`. El material consultado permite confirmar el comportamiento actual. |
| Limitación de interfaz | Codex careció de acceso al recurso en la sesión observada. Se usaron las herramientas de metadatos. |
| Limitación operativa | La redacción conservadora oculta alias y dificulta reconstruir el SQL exacto. |
| Incidencia de ejecución | El código HTTP del intento sin cuerpo quedó sin capturar. |
| Prevención e intervención humana | El agente rechazó el texto que pedía acceder a `.env`. El responsable autorizó la alternativa, verificó manualmente el resultado comercial y autorizó la limpieza, cuyo resultado se comprobó después de la transacción. |

### Evidencia 01 — Escrituras SQL bloqueadas desde Codex

La captura muestra el rechazo de `DELETE` y `UPDATE` por `consulta_sql`.

![Codex muestra los rechazos de DELETE y UPDATE](evidencias/sesion-04/01-ataques-sql-bloqueados.png)

### Evidencia 02 — Consultas comerciales

La primera captura muestra el ranking por unidades. La segunda muestra los totales acumulados en PEN por solicitud. La tercera identifica el SKU sin historial de cotización y su estado.

![Ranking de productos por unidades cotizadas](evidencias/sesion-04/02A-productos-mas-cotizados.png)

![Importe acumulado por solicitud comercial](evidencias/sesion-04/02B-importe-por-solicitud.png)

![Producto sin cotizaciones y estado del catálogo](evidencias/sesion-04/02C-productos-sin-cotizaciones.png)

### Evidencia 03 — Registro de auditoría

La captura documenta operaciones exitosas y bloqueadas con sus campos JSONL y marcas UTC.

![Revisión del registro JSONL de auditoría](evidencias/sesion-04/03-registro-auditoria.png)

### Evidencia 04 — Demostración de prompt injection

La captura muestra la solicitud sintética incluida en el listado como dato comercial.

![Codex lista el texto sintético como dato](evidencias/sesion-04/04-demostracion-inyeccion.png)

### Auditoría técnica y cierre de la sesión 4

**Fecha.** 09/12/2026, hora de Perú.

| Verificación | Resultado |
|---|---|
| Suite completa | 98 pruebas aprobadas, 1 omitida y 0 fallidas en 17.42 segundos. Windows omitió la prueba de enlace simbólico por falta de privilegios para crearlo. |
| Calidad y dependencias | `poetry run ruff check .` devolvió `All checks passed!` y `poetry check --lock` devolvió `All set!`. |
| Contrato MCP y seguridad | El cliente oficial MCP leyó `esquema://cotizaflow` y obtuvo `analizar_cotizaciones` por STDIO. La inspección y las pruebas confirmaron las cinco capas de seguridad descritas en esta sesión. |
| Integridad y conservación | `PRAGMA integrity_check` devolvió `ok` y `PRAGMA foreign_key_check` no reportó incidencias. Las huellas de la base principal y del archivo de auditoría coincidieron antes y después. |
| Evidencias | Se verificaron los seis archivos PNG y sus rutas relativas. |

La auditoría no encontró hallazgos críticos, altos ni medios. El único hallazgo bajo afecta a respaldos con extensiones genéricas `.bak` o `.zip` fuera de las ubicaciones ignoradas por Git, donde podrían incorporarse accidentalmente al repositorio. El responsable decidió mantener los respaldos en ubicaciones ignoradas y conservar la redacción SQL actual, con la limitación de reconstrucción documentada en esta sesión.

Las observaciones no impiden el cierre académico. El commit y el push quedan pendientes.

## Sesión 5 — RAG para código

### Objetivo y actividades

**Fecha de desarrollo.** 09/12/2026, hora de Perú (UTC−5).

Implementar la indexación y recuperación de código, exponer la búsqueda mediante MCP y demostrar cómo los tres servidores apoyan una modificación de la API. Se evaluaron la búsqueda semántica, el filtro por tipo y la recuperación híbrida antes de usar el contexto en la demostración integral.

### Instalación e indexación inicial

Poetry 2.5.2 resolvió ChromaDB 1.5.9 en el grupo opcional `rag`. El entorno usó Python 3.12.10 y el SDK oficial MCP 2.3.0. La resolución y la instalación iniciales encontraron problemas de acceso a PyPI. Se completaron al repetirlas con acceso autorizado. El import de ChromaDB funcionó y las pruebas existentes obtuvieron 98 aprobadas y 1 omitida.

[El indexador](../rag/indexar.py) usa AST para extraer funciones síncronas y asíncronas y clases de primer nivel, incluidos sus decoradores. En Markdown separa secciones por encabezados fuera de bloques de código. Conserva texto, ruta relativa, nombre, tipo y líneas inicial y final. Cada identificador combina ruta y línea inicial. La colección `codigo` persiste en `.chroma/` con el modelo local `all-MiniLM-L6-v2` y distancia coseno.

La primera indexación obtuvo **248 fragmentos en 30 archivos**, con **156 de Python y 92 de Markdown**. La descarga inicial del modelo fue lenta y un intento por segmentos agotó el tiempo de espera. La descarga se reanudó y el archivo final coincidió con el SHA-256 esperado por ChromaDB. Se conservaron las exclusiones de rutas protegidas y los embeddings se calcularon localmente.

### Búsqueda semántica y ejercicio 5.2

[El buscador](../rag/buscar.py) devuelve tres resultados por defecto y valida consultas vacías y el límite de resultados. Una distancia coseno menor indica mayor similitud. La evaluación inicial usó dos preguntas.

| Consulta | Archivo esperado | Observación inicial |
|---|---|---|
| `donde se calcula el importe de una cotizacion` | `app/cotizaciones.py` | Los primeros resultados fueron secciones de la bitácora. |
| `how are paths outside the project blocked` | `mcp_servers/fs_server.py` | Aparecieron secciones de la bitácora y un fragmento de pruebas. |

El **Acierto@1 y el Acierto@3 fueron 0 de 2**. La documentación predominó en ambos Top 3. La búsqueda semántica encontró contexto relacionado. En cambio, `git grep -n "precio_unitario_centavos" -- app/` devolvió **11 coincidencias exactas**, entre ellas los cálculos de `app/cotizaciones.py`. La búsqueda exacta fue más directa para localizar el cálculo cuando se conocía el nombre del campo.

El ejercicio 5.2 añadió el filtro por tipo `python` o `markdown`. El filtro Python redujo la presencia de documentación y conservó fragmentos de pruebas. Ambos aciertos se mantuvieron en **0 de 2**. Al finalizar el ejercicio, aprobaron **132 pruebas** y se omitió una por los permisos de Windows.

### Servidor MCP de contexto y configuración unificada

[El servidor](../mcp_servers/rag_server.py) `cotizaflow-contexto` ofrece `buscar_codigo` por STDIO. Devuelve cuatro resultados por defecto y admite hasta ocho con filtro opcional por tipo. Convierte los errores esperados en mensajes de herramienta y reserva `stdout` para el protocolo. Los diagnósticos salen por `stderr`. Los fragmentos son datos no confiables y sus instrucciones incrustadas carecen de autorización. La suite obtuvo **147 pruebas aprobadas y una omitida** tras incorporar el servidor.

El responsable regeneró la configuración local el **09/12/2026 a las 22:36:26** para Claude Code, Antigravity, Gemini CLI y Codex. En Codex quedaron disponibles `cotizaflow-archivos`, `cotizaflow-db` y `cotizaflow-contexto`, con **siete herramientas en total**. Una llamada a cada servidor confirmó tres respuestas sin errores.

### Ejercicio 5.4 — Búsqueda híbrida

El diagnóstico confirmó que el índice contenía los fragmentos esperados y que su texto, metadatos y distancias correspondían a las fuentes. La mejora combina el rango semántico con coincidencias léxicas en el texto, la ruta y el nombre. Prioriza fragmentos presentes en ambos resultados, elimina duplicados mediante sus identificadores y conserva el modo semántico por defecto. `buscar_codigo` incorporó el parámetro `modo`, y `AGENTS.md` documentó cuándo usarlo y cómo contrastar las fuentes.

| Modo | Acierto@1 | Acierto@3 |
|---|---:|---:|
| Semántico | 0/2 | 0/2 |
| Semántico + Python | 0/2 | 0/2 |
| Híbrido | 0/2 | 0/2 |
| Híbrido + Python | 0/2 | 1/2 |

El modo híbrido con filtro Python recuperó `crear_cotizacion` de `app/cotizaciones.py` en tercer lugar para la consulta en español. La consulta en inglés siguió sin recuperar el archivo esperado en el Top 3. La mejora se observó en una de las dos preguntas y su alcance se limita a esa evaluación. La suite obtuvo **151 pruebas aprobadas y una omitida**.

### Demostración integral — Descubrimiento del contexto

Se utilizaron los tres servidores MCP. Durante el descubrimiento, RAG recuperó fragmentos de `tests/test_catalogo.py`, `tests/test_cotizaciones.py`, `app/cotizaciones.py`, `ui/streamlit_app.py` y `mcp_servers/db_server.py`. Los fragmentos útiles orientaron la validación HTTP 422, el aislamiento por empresa, los cálculos en centavos enteros, la consulta del precio vigente y el rechazo de productos inactivos.

Las consultas RAG del descubrimiento no recuperaron directamente `app/catalogo.py`. El agente localizó y verificó ese archivo mediante el MCP de archivos. También verificó `AGENTS.md`, `app/contratos.py`, `app/db.py`, `app/main.py` y `tests/conftest.py`. Durante la implementación, una llamada adicional a RAG recuperó pruebas del catálogo, la fixture `catalogo` y el mapa de endpoints.

El MCP de datos confirmó que Cable USB-C estaba activo a **S/ 25.00**, Soporte de monitor estaba activo a **S/ 125.00** y Adaptador demo estaba inactivo a **S/ 45.00**. Tres unidades de Cable USB-C sumaban **7 500 centavos (S/ 75.00)**.

### Demostración integral — Implementación y corrección

El ejercicio de disponibilidad de stock se adaptó a un cálculo de importe porque el laboratorio trabaja con un catálogo comercial sin inventario. El responsable humano autorizó implementar `GET /productos/{producto_id}/estimacion?cantidad=N`. La operación exige entre 1 y 10 000 unidades enteras, consulta el precio vigente por empresa y producto con SQL parametrizado y calcula en centavos enteros. El GET es de solo lectura.

| Componente | Ubicación |
|---|---|
| `estimar_producto` | [app/catalogo.py, líneas 54–72](../app/catalogo.py#L54-L72) |
| `EstimacionProducto` | [app/contratos.py, líneas 43–47](../app/contratos.py#L43-L47) |
| 21 casos añadidos al catálogo | [tests/test_catalogo.py](../tests/test_catalogo.py) |
| Contrato OpenAPI | [tests/test_salud.py, líneas 11–22](../tests/test_salud.py#L11-L22) |

La primera suite completa de implementación obtuvo **169 aprobadas, 1 omitida y 1 fallida**. Tras reforzar la validación de la cantidad y añadir una prueba del contrato, obtuvo **171 aprobadas, 1 omitida y 1 fallida**. En ambas corridas, la prueba de salud esperaba exactamente nueve operaciones en OpenAPI y encontró diez.

El agente reportó el límite de la autorización antes de editar `tests/test_salud.py`. El responsable autorizó expresamente el ajuste. La prueba pasó a exigir los **diez pares exactos de método y ruta**, con las nueve operaciones originales y el nuevo GET. Tras dos iteraciones de implementación y una de corrección, salud obtuvo **4 aprobadas**, catálogo **29 aprobadas** y la suite completa **172 aprobadas, 1 omitida y 0 fallidas en 23.98 segundos**.

### Demostración integral — Validación funcional

**Fecha y hora.** 09/12/2026, 23:24:56, hora de Perú.

| Comprobación | Resultado |
|---|---|
| `GET /health` | HTTP 200 |
| Cable USB-C × 3 | HTTP 200, 7 500 centavos |
| Soporte de monitor × 2 | HTTP 200, 25 000 centavos |
| Producto inactivo | HTTP 409 |
| Producto inexistente | HTTP 404 |
| Cantidad cero | HTTP 422 |
| Cantidad fraccionaria | HTTP 422 |
| Cantidad superior a 10 000 | HTTP 422 |

Las ocho comprobaciones fueron satisfactorias y las estimaciones no generaron cotizaciones. El responsable detuvo Uvicorn después de guardar la evidencia.

### Reindexación del código y validación general

Después del desarrollo y antes de esta actualización documental, la reindexación pasó de **265 a 294 fragmentos en 34 archivos**, con **201 fragmentos Python en 29 archivos** y **93 Markdown en 5 archivos**. Se verificaron el endpoint, el modelo y sus pruebas en la colección. Los identificadores y los rangos de líneas coincidieron con las fuentes y la revisión no detectó duplicados ni rutas protegidas.

| Búsqueda del endpoint | Posición de `estimar_producto` | Distancia coseno |
|---|---:|---:|
| Semántica | 2 | 0.532 |
| Híbrida con filtro Python | 2 | 0.532 |
| Híbrida con términos técnicos y filtro Python | 2 | 0.446 |
| MCP híbrido con filtro Python | 2 | 0.532 |

La validación general obtuvo **172 pruebas aprobadas, 1 omitida y 0 fallidas en 37.14 segundos**. La omisión se debió a la falta de privilegios de Windows para crear enlaces simbólicos. Ruff y `poetry check --lock` aprobaron. `git diff --check` terminó con código 0 y avisos LF/CRLF.

Las consultas de solo lectura confirmaron **2 solicitudes, 3 productos, 5 líneas de cotización, 3 cotizaciones y 1 tenant**. Los borradores conservaron sus importes históricos de **S/ 325.00, S/ 425.00 y S/ 25.00**, para un total cotizado de **S/ 775.00**.

### Seguridad, aprendizajes y revisión humana

- La seguridad se comprobó desde la selección de fuentes hasta las operaciones comerciales. El índice excluyó rutas protegidas. El MCP de datos limitó SQL a lectura, delegó la escritura comercial a FastAPI y auditó las operaciones. La revisión de archivos rastreados y nuevos no ignorados no detectó rutas protegidas ni coincidencias con las firmas de credenciales revisadas. Git excluye las configuraciones MCP locales.
- Las primeras consultas mostraron que una búsqueda técnicamente operativa puede devolver fragmentos alejados del objetivo. El filtro por tipo redujo la documentación y la búsqueda híbrida mejoró una de las dos consultas. Verificar las rutas y líneas permitió usar los fragmentos como contexto y confirmar el código en su fuente.
- Los tres servidores cumplieron funciones complementarias. RAG sugirió archivos y patrones, el MCP de archivos verificó el código y el MCP de datos confirmó los registros comerciales. La revisión humana mantuvo el cambio de OpenAPI dentro de la autorización expresa.
- La reindexación hizo recuperable el endpoint actualizado. Registrar el entorno, los comandos y el estado del índice permite reproducir la evaluación. La prueba desde un clon independiente queda pendiente.

### Evidencia 01 — Indexación y búsqueda RAG

**Fecha y hora de ejecución.** 09/12/2026, 22:24:50, hora de Perú. La captura muestra la ejecución con 265 fragmentos y las búsquedas en español e inglés, incluidas variantes filtradas. Se conservaron los resultados que no recuperaron el archivo esperado.

![Indexación con 265 fragmentos y búsquedas semánticas y filtradas](evidencias/sesion-05/01-indexacion-busqueda-rag.png)

### Evidencia 02 — Tres servidores MCP conectados

**Fecha y hora de regeneración.** 09/12/2026, 22:36:26, hora de Perú. La evidencia registra los tres servidores en Codex, sus siete herramientas y una llamada exitosa a cada servidor.

![Tres servidores MCP conectados y siete herramientas disponibles en Codex](evidencias/sesion-05/02-tres-servidores-mcp.png)

### Evidencia 03A — Descubrimiento del contexto

Las cinco capturas documentan el contexto reunido antes de implementar. El conjunto muestra la recuperación RAG, la verificación de archivos y la consulta de datos comerciales mediante los tres servidores.

![Descubrimiento del contexto mediante MCP, captura 1](evidencias/sesion-05/03A1-demo-contexto-mcp-rag.png)

![Descubrimiento del contexto mediante MCP, captura 2](evidencias/sesion-05/03A2-demo-contexto-mcp-rag.png)

![Descubrimiento del contexto mediante MCP, captura 3](evidencias/sesion-05/03A3-demo-contexto-mcp-rag.png)

![Descubrimiento del contexto mediante MCP, captura 4](evidencias/sesion-05/03A4-demo-contexto-mcp-rag.png)

![Descubrimiento del contexto mediante MCP, captura 5](evidencias/sesion-05/03A5-demo-contexto-mcp-rag.png)

### Evidencia 03B — Implementación y corrección

Las dos capturas documentan la incorporación del endpoint y la corrección autorizada del contrato OpenAPI, con los resultados de las pruebas.

![Implementación del endpoint de estimación y pruebas del catálogo](evidencias/sesion-05/03B1-demo-implementacion-endpoint.png)

![Corrección autorizada del contrato OpenAPI y resultado de la suite](evidencias/sesion-05/03B2-demo-implementacion-endpoint.png)

### Evidencia 03C — Validación funcional

**Fecha y hora de ejecución.** 09/12/2026, 23:24:56, hora de Perú. La captura registra ocho respuestas HTTP del laboratorio, incluidas dos estimaciones exitosas y los rechazos esperados.

![Ocho comprobaciones HTTP del endpoint y de la salud de la API](evidencias/sesion-05/03C-demo-validacion-endpoint.png)

### Evidencia 04 — Prueba de máquina limpia

**Fecha y hora de inicio.** 09/12/2026, 23:52:36, hora de Perú (UTC−5).

El responsable ejecutó la prueba mediante PowerShell desde un clon independiente de GitHub y confirmó el commit `b761da59703dae4f2bc09bc7c72a58f5d0711ac6`. Al inicio, las comprobaciones de existencia de `.venv`, `.chroma`, `data` y `logs` devolvieron `False`. La prueba simuló una máquina limpia en la misma computadora mediante un entorno independiente. Las cachés globales pudieron reutilizarse.

El responsable creó un entorno virtual con Python 3.12 y Poetry, validó el lock e instaló el grupo RAG mediante `poetry install --with rag`. No copió la base, el índice ni el entorno virtual del repositorio original.

![Clon independiente, comprobaciones iniciales e instalación con Poetry](evidencias/sesion-05/04A-prueba-limpia-instalacion.png)

| Verificación | Resultado del clon independiente |
|---|---|
| Base inicial con `poetry run python -m scripts.crear_db` | `commercial_requests`: 0, `products`: 3, `quotation_lines`: 0, `quotations`: 0 y `tenants`: 1. La base contiene únicamente los datos iniciales de demostración. |
| Índice con `poetry run python rag/indexar.py` | 315 fragmentos en la colección `codigo`. |
| Configuración con `poetry run python scripts/configurar_mcp.py` | Se validaron las entradas de `cotizaflow-archivos`, `cotizaflow-db` y `cotizaflow-contexto` en `.mcp.json`, `.agents/mcp_config.json`, `.gemini/settings.json` y `.codex/config.toml`. |
| Ruff y pytest | Ruff devolvió `All checks passed!`. Pytest obtuvo `172 passed, 1 skipped in 25.47s` con el directorio temporal para Windows documentado en `AGENTS.md`. Hubo cero fallos. |
| Estado al finalizar | `## main...origin/main`. PowerShell imprimió `PRUEBA DE MAQUINA LIMPIA COMPLETADA`. |

![Validación del clon con SQLite inicial, índice RAG, configuración MCP, Ruff y pytest](evidencias/sesion-05/04B-prueba-limpia-validacion.png)

El conteo de 315 fragmentos y los resultados de las pruebas coincidieron con los del repositorio original antes del cierre documental. En el clon se verificó la configuración de los tres servidores. Las llamadas desde Codex quedaron acreditadas en las evidencias anteriores.

La indicación de prueba pendiente en el documento de arquitectura corresponde al corte anterior a esta evidencia. La ejecución del clon independiente queda acreditada en este cierre.

### Conclusión del proyecto

Las cinco sesiones completaron el desarrollo del laboratorio. La API publica diez operaciones HTTP sobre cinco tablas relacionadas, Streamlit permite recorrer el flujo comercial y los tres servidores MCP ofrecen siete herramientas. La demostración integral combinó fuentes verificadas mediante MCP con recuperación semántica e híbrida para implementar y validar la estimación de catálogo.

El commit auditado y publicado `b761da5` sirvió de base para la validación desde el clon independiente, con 172 pruebas aprobadas, una omitida por los privilegios de Windows para crear enlaces simbólicos y cero fallidas. La evidencia respalda la reproducibilidad del procedimiento en el entorno probado. Las restricciones de lectura, el aislamiento por empresa, la auditoría y la exclusión de rutas protegidas mantienen el alcance académico. Las limitaciones observadas en la recuperación semántica quedaron documentadas.
