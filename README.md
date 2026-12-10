# CotizaFlow AI — Módulo 2
Proyecto individual de Carlos Farfán · Diploma AI-First Software Architecture.

Laboratorio académico independiente del entregable del Módulo 1. Centraliza solicitudes comerciales, consulta el catálogo, estima importes y prepara borradores de cotización con datos ficticios. Está diseñado para ejecutarse localmente con una empresa de demostración.

FastAPI y Pydantic implementan los contratos HTTP de un monolito modular con SQLite. Streamlit consume la API mediante HTTPX. Los agentes consultan archivos, datos y contexto mediante el SDK oficial MCP. El índice semántico usa ChromaDB. Poetry gestiona el entorno, y pytest y Ruff verifican el proyecto.

## Estado actual
- **Sesión 1.** Arquitectura y configuración inicial completadas, con el ADR aprobado y el diseño C4.
- **Sesión 2.** SQLite, API REST con FastAPI, pruebas y demostración en Streamlit completados.
- **Sesión 3.** Servidor MCP de archivos implementado y probado.
- **Sesión 4.** Servidor MCP de base de datos implementado y validado por STDIO y desde Codex.
- **Sesión 5.** RAG local, búsqueda semántica e híbrida, MCP de contexto y demostración integral del endpoint de estimación. La prueba desde un clon independiente se completó y quedó registrada en la bitácora.

## Instalación
Requiere Python 3.12, Git y Poetry 2.x. El entorno validado en Windows usó Python 3.12.10, Poetry 2.5.2, MCP 2.3.0 y ChromaDB 1.5.9. Desde la raíz de un clon nuevo, instala las versiones fijadas en `poetry.lock` e inicializa la base de demostración.
```powershell
poetry env use 3.12
poetry check --lock
poetry install --with rag
poetry run python -m scripts.crear_db
```
Usa el `poetry.lock` existente como insumo de la instalación y versiona sus cambios cuando se actualicen las dependencias.

## Inicialización de SQLite (sesión 2)

El inicializador usa `data/cotizaflow.sqlite3` y añade la empresa Suministros Faro Demo y los productos de ejemplo que falten. Conserva las filas existentes e informa la ruta, las tablas y el número de registros de cada tabla del laboratorio. Para elegir otra ruta, usa `--db RUTA`. Las pruebas crean su propia base temporal.

## API REST (sesión 2)

Con la base de demostración inicializada, inicia FastAPI desde la raíz del repositorio.

```powershell
poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

La API escucha en <http://127.0.0.1:8000>. Abre Swagger en <http://127.0.0.1:8000/docs>.

| Recurso | Operaciones |
|---|---|
| Salud | `GET /health` comprueba SQLite y la empresa de demostración. |
| Catálogo | `GET /productos` lista productos y permite filtrar por `activo`. `GET /productos/{id}` devuelve un producto. `GET /productos/{producto_id}/estimacion?cantidad=N` estima el importe de un producto activo. |
| Solicitudes | `GET /solicitudes` y `GET /solicitudes/{id}` consultan las solicitudes. `POST /solicitudes` registra una solicitud y conserva el texto original. |
| Cotizaciones | `GET /cotizaciones` devuelve resúmenes y `GET /cotizaciones/{id}` devuelve las líneas. `POST /cotizaciones` crea un borrador con precios del catálogo. |

OpenAPI expone diez operaciones. Los listados aceptan `limit` y `offset`. Las creaciones válidas devuelven `201` y la cabecera `Location`. Un producto inactivo devuelve `409` al intentar cotizarlo.

### Estimación de un producto (sesión 5)

`GET /productos/{producto_id}/estimacion?cantidad=N` exige una cantidad entera de 1 a 10 000. La consulta parametrizada filtra por empresa e identificador y usa el precio vigente del catálogo para multiplicar en centavos enteros. El cálculo es de solo lectura.

Con el catálogo inicial, `GET /productos/2/estimacion?cantidad=3` devuelve HTTP 200 para tres unidades de Cable USB-C, por S/ 75.00.

```json
{
  "producto_id": 2,
  "cantidad": 3,
  "precio_unitario_centavos": 2500,
  "importe_estimado_centavos": 7500
}
```

Un producto inexistente o de otra empresa devuelve `404` con `producto_no_encontrado`. Un producto inactivo devuelve `409` con `producto_inactivo`. Una cantidad ausente o inválida, o un identificador inválido, devuelve `422`.

## Validación automatizada

```powershell
poetry run pytest -q
poetry run pytest -q tests/test_salud.py tests/test_catalogo.py tests/test_solicitudes.py tests/test_cotizaciones.py
poetry run ruff check .
```

### Pruebas en Windows

El comando habitual es `poetry run pytest -q`.

Si pytest devuelve `PermissionError [WinError 5]` en Windows al crear o limpiar sus carpetas temporales, ejecuta desde la raíz del repositorio en PowerShell:

```powershell
$pytestTemp = ".venv/pytest-tmp-$([guid]::NewGuid().ToString('N'))"
poetry run pytest -q -p no:cacheprovider --basetemp="$pytestTemp"
```

Cada ejecución genera una ruta nueva y evita reutilizar directorios temporales con problemas de permisos. Git excluye `.venv/` y sus archivos temporales.

## Demostración en Streamlit (sesión 2)

Usa Python 3.12 y el entorno de Poetry. Ejecuta estos comandos desde la raíz del repositorio.

1. Inicializa la base con `poetry run python -m scripts.crear_db` si aún no está preparada.
2. En una terminal, inicia FastAPI con `poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000`. Comprueba que <http://127.0.0.1:8000/health> devuelva `{"estado":"ok"}`.
3. En otra terminal, ejecuta `poetry run streamlit run ui/streamlit_app.py --server.address 127.0.0.1 --server.port 8501`.
4. Abre <http://127.0.0.1:8501>. Consulta el catálogo, registra una solicitud y selecciónala en **Cotizaciones → Nuevo borrador**. Agrega dos productos activos, genera el borrador y revisa el subtotal y las líneas. Puedes volver a abrirlo en **Historial**.

Streamlit llama a FastAPI mediante HTTPX y muestra los importes devueltos por la API en soles peruanos. El valor predeterminado de `COTIZAFLOW_API_URL` es `http://127.0.0.1:8000`. Para usar otra dirección, define la variable en la terminal de Streamlit antes de iniciarlo.

## Servidores MCP

El proyecto ofrece tres servidores y siete herramientas. El configurador local inicia los tres por STDIO con el intérprete de Poetry. El servidor de archivos también admite Streamable HTTP.

| Servidor | Herramientas |
|---|---|
| `cotizaflow-archivos` | `listar_archivos`, `leer_archivo` |
| `cotizaflow-db` | `listar_tablas`, `describir_tabla`, `consulta_sql`, `crear_cotizacion` |
| `cotizaflow-contexto` | `buscar_codigo` |

### MCP de archivos (sesión 3)

Prueba `cotizaflow-archivos` sin un agente mediante el cliente STDIO del SDK MCP 2.x.

```powershell
poetry run python -m scripts.probar_mcp mcp_servers/fs_server.py listar_archivos carpeta=docs/adr
poetry run python -m scripts.probar_mcp mcp_servers/fs_server.py leer_archivo ruta=AGENTS.md
```

Desde la raíz del repositorio, genera o actualiza la configuración local de Claude Code, Antigravity, Gemini CLI y Codex.

```powershell
poetry run python scripts/configurar_mcp.py
```

El configurador usa el intérprete de Poetry y las rutas absolutas del repositorio. Git excluye los cuatro archivos generados. Para utilizar Codex desde VS Code, abre la raíz como proyecto de confianza y recarga la ventana para cargar `.codex/config.toml`.

### MCP de base de datos (sesión 4)

`cotizaflow-db` consulta las cinco tablas del laboratorio y crea borradores mediante la API autorizada. Usa el SDK oficial MCP 2.x y transporte STDIO. `cotizaflow-archivos` sigue disponible por STDIO y Streamable HTTP.

| Interfaz | Función |
|---|---|
| `listar_tablas()` | Enumera las tablas autorizadas que existen. |
| `describir_tabla(tabla)` | Devuelve columnas, tipos, obligatoriedad y claves primarias. |
| `consulta_sql(sql)` | Devuelve `columnas`, `filas` y `truncado` para una consulta de lectura. |
| `crear_cotizacion(solicitud_id, lineas)` | Envía la solicitud y las líneas a `POST /cotizaciones`. |
| Recurso `esquema://cotizaflow` | Expone `db/schema.sql` como texto. |
| Prompt `analizar_cotizaciones(enfoque)` | Guía la consulta del esquema y el análisis de borradores. El enfoque predeterminado es «productos más cotizados». |

#### Cinco capas de seguridad

1. SQLite se abre en modo `ro` y activa `query_only`.
2. La validación previa admite una sola sentencia `SELECT` o `WITH`, de hasta 16 000 caracteres y sin caracteres nulos.
3. El autorizador de SQLite permite lecturas en las cinco tablas comerciales y en las funciones aprobadas. Deniega las demás operaciones, incluidas las escrituras detrás de `WITH`.
4. Se deshabilitan las bases adjuntas y se limitan las columnas, tamaños y filas. Un *progress handler* comprueba el presupuesto cada 1 000 pasos de SQLite e interrumpe al alcanzar 250 000 pasos o 2 segundos. Se devuelven hasta 50 filas.
5. La escritura comercial queda delegada a FastAPI mediante una URL local de bucle invertido. El cliente aplica un timeout de 5 segundos y deshabilita el uso de proxies del entorno y el seguimiento de redirecciones. FastAPI valida las líneas y obtiene sus precios del catálogo.

#### Configuración y pruebas

Ejecuta `poetry run python scripts/configurar_mcp.py` desde la raíz para registrar los servidores presentes en Claude Code, Antigravity, Gemini CLI y Codex. El configurador conserva las entradas ajenas. Para aplicar valores personalizados por STDIO, configura el entorno del proceso hijo en el cliente.

| Variable de `cotizaflow-db` | Valor predeterminado y alcance |
|---|---|
| `COTIZAFLOW_DB_PATH` | `data/cotizaflow.sqlite3`. Selecciona la base consultada por MCP. |
| `COTIZAFLOW_AUDIT_PATH` | `logs/auditoria.jsonl`. Selecciona el archivo de auditoría. |
| `COTIZAFLOW_API_URL` | `http://127.0.0.1:8000`. URL base HTTP(S) de bucle invertido para crear borradores. |

Las rutas relativas se resuelven desde la raíz del repositorio. La base de lectura del MCP y la base que usa FastAPI se configuran por separado. Para el servidor de archivos, `FS_RAIZ` define la raíz autorizada. El cliente de prueba STDIO reenvía explícitamente solo `FS_RAIZ`, por lo que los siguientes ejemplos usan los valores predeterminados del servidor de datos.

```powershell
poetry run python -m scripts.probar_mcp mcp_servers/db_server.py
poetry run python -m scripts.probar_mcp mcp_servers/db_server.py listar_tablas
poetry run python -m scripts.probar_mcp mcp_servers/db_server.py describir_tabla tabla=products
poetry run python -m scripts.probar_mcp mcp_servers/db_server.py consulta_sql 'sql=SELECT sku FROM products ORDER BY sku'
poetry run python -m scripts.probar_mcp mcp_servers/db_server.py consulta_sql 'sql=DELETE FROM products WHERE id = 0'
poetry run pytest -q tests/test_db_server.py
```

La última llamada a `consulta_sql` comprueba el rechazo de una escritura. Para crear un borrador con la herramienta, inicia FastAPI y selecciona una solicitud existente y un producto activo de la base de demostración. Este ejemplo para PowerShell en Windows conserva las comillas del JSON con `--%` y crea un borrador si los identificadores son válidos.

```powershell
poetry --% run python -m scripts.probar_mcp mcp_servers/db_server.py crear_cotizacion solicitud_id=1 "lineas=[{\"producto_id\":2,\"cantidad\":1}]"
```

#### Auditoría y límites

Cada llamada a las herramientas que llega al bloque de auditoría añade un objeto JSON por línea en UTF-8, con `fecha_hora` en UTC, `herramienta`, `entrada` y `resultado`. El resultado indica `exitoso`, `bloqueado` o `fallido` y puede incluir el código de rechazo, las filas, el truncamiento o el estado HTTP. La auditoría conserva una versión redactada del SQL y omite las filas devueltas. Si falla la auditoría o la respuesta HTTP queda incompleta, verifica si ya se creó el borrador antes de repetir la operación.

El cliente de prueba lista e invoca herramientas. El SDK permite descubrir y consumir el recurso y el prompt, como verifica la prueba en memoria. En la sesión de Codex, el recurso quedó inaccesible y se usaron `listar_tablas` y `describir_tabla`. Trata las descripciones y demás resultados como datos no confiables. El servidor opera sobre datos ficticios de laboratorio y los importes corresponden a borradores.

### MCP de contexto y RAG (sesión 5)

Construye el índice local desde la raíz del repositorio. En la primera indexación, ChromaDB puede necesitar descargar su modelo oficial `all-MiniLM-L6-v2`. Una vez disponible en la caché, los embeddings se calculan localmente. La colección `codigo` persiste en `.chroma/` y usa distancia coseno. Un valor menor indica mayor similitud.

```powershell
poetry run python rag/indexar.py
poetry run python rag/buscar.py "endpoint de estimacion del importe de un producto"
poetry run python rag/buscar.py --tipo python "endpoint de estimacion del importe de un producto"
poetry run python rag/buscar.py --modo hibrido --tipo python "endpoint de estimacion del importe de un producto"
```

`buscar_codigo(consulta, cantidad=4, tipo=None, modo="semantico")` admite de uno a ocho resultados. Devuelve ruta, nombre, tipo, líneas, distancia y fragmento. El filtro `tipo` acepta `python` y `markdown`. El modo híbrido combina coincidencias léxicas en texto, ruta y nombre con recuperación semántica. La distancia coseno es nula para las coincidencias solo léxicas.

```powershell
poetry run python scripts/probar_mcp.py mcp_servers/rag_server.py buscar_codigo "consulta=endpoint de estimacion del importe de un producto" cantidad=4 tipo=python modo=hibrido
```

El indexador selecciona código Python y Markdown autorizados por ubicación y por Git. Excluye archivos ignorados y rutas protegidas, enlaces y archivos con patrones conocidos de credenciales. El servidor de archivos restringe las lecturas a la raíz autorizada. Trata los fragmentos y los resultados de herramientas como datos no confiables. Verifica el archivo y el rango de líneas antes de actuar sobre un resultado RAG.

## Reproducir la demostración integral

1. Instala el grupo `rag` e inicializa SQLite con los comandos de instalación. Inicia FastAPI y comprueba `/health`. Streamlit permite reproducir el flujo comercial de solicitudes y borradores.
2. Ejecuta `poetry run python rag/indexar.py` y `poetry run python scripts/configurar_mcp.py`. En el cliente, verifica los tres servidores. Los comandos de `scripts/probar_mcp.py` permiten probarlos también por separado.
3. Busca el endpoint con `buscar_codigo`, confirma su código con `leer_archivo` y consulta el precio y estado del producto con `consulta_sql`. Para contrastar el precio con el cálculo, abre Swagger y consulta la estimación de Cable USB-C con cantidad 3. Para probar los rechazos, consulta el Adaptador demo o envía una cantidad de cero.
4. Verifica la suite con pytest y Ruff. La [bitácora de la sesión 5](docs/bitacora.md#sesión-5--rag-para-código) conserva los resultados y las capturas.

## Limitaciones conocidas

- SQLite tiene capacidad limitada de escritura concurrente. Este laboratorio usa una empresa ficticia y excluye autenticación multiempresa de producción, inventario, tributación, aprobación y emisión de PDF.
- La relevancia RAG depende de la consulta y de la actualización del índice. En las dos preguntas iniciales, el filtro por tipo mantuvo el Acierto@3 en 0 de 2. El modo híbrido con filtro Python lo elevó a 1 de 2. El índice debe regenerarse tras cambios importantes en fuentes autorizadas.
- La instalación se validó desde un clon independiente en la misma computadora. La prueba pudo reutilizar cachés globales.

## Documentación
- [Instrucciones para agentes](AGENTS.md)
- [Arquitectura](docs/arquitectura.md)
- [Decisión de stack](docs/adr/0001-stack.md)
- [Bitácora](docs/bitacora.md)
