# CotizaFlow AI — Módulo 2
Proyecto individual de Carlos Farfán · Diploma AI-First Software Architecture.

Laboratorio independiente del entregable del Módulo 1 para centralizar solicitudes comerciales, consultar productos y preparar borradores de cotización. Emplea datos ficticios.

## Estado actual
- **Sesión 1.** Arquitectura y configuración inicial completadas, con el ADR aprobado y el diseño C4.
- **Sesión 2.** SQLite, API REST con FastAPI, pruebas y demostración en Streamlit completados.
- **Sesión 3.** Servidor MCP de archivos implementado y probado.
- **Sesión 4.** Servidor MCP de base de datos implementado y validado por STDIO y desde Codex.
- **Sesión 5.** RAG para código pendiente.

## Instalación
Requiere Python 3.12, Git y Poetry 2.x. Desde la raíz del repositorio, selecciona Python 3.12 e instala las versiones fijadas en el `poetry.lock` existente.
```powershell
poetry env use 3.12
poetry check --lock
poetry install
poetry run python --version
poetry env info --path
poetry run pytest -q
poetry run ruff check .
```
Usa el `poetry.lock` existente como insumo de la instalación y versiona sus cambios cuando se actualicen las dependencias.

## Inicialización de SQLite (sesión 2)

Desde la raíz del repositorio:

```powershell
poetry run python -m scripts.crear_db
poetry run pytest -q tests/test_db.py
```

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
| Catálogo | `GET /productos` lista productos y permite filtrar por `activo`. `GET /productos/{id}` devuelve un producto. |
| Solicitudes | `GET /solicitudes` y `GET /solicitudes/{id}` consultan las solicitudes. `POST /solicitudes` registra una solicitud y conserva el texto original. |
| Cotizaciones | `GET /cotizaciones` devuelve resúmenes y `GET /cotizaciones/{id}` devuelve las líneas. `POST /cotizaciones` crea un borrador con precios del catálogo. |

Los listados aceptan `limit` y `offset`. Las creaciones válidas devuelven `201` y la cabecera `Location`. Un producto inactivo devuelve `409` al intentar cotizarlo.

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
poetry run pytest -q --basetemp="$pytestTemp"
```

Cada ejecución genera una ruta nueva y evita reutilizar directorios temporales con problemas de permisos. Git excluye `.venv/` y sus archivos temporales.

## Demostración en Streamlit (sesión 2)

Usa Python 3.12 y las dependencias de `poetry install`. Ejecuta estos comandos desde la raíz del repositorio.

1. Inicializa la base con `poetry run python -m scripts.crear_db` si aún no está preparada.
2. En una terminal, inicia FastAPI con `poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000`. Comprueba que <http://127.0.0.1:8000/health> devuelva `{"estado":"ok"}`.
3. En otra terminal, ejecuta `poetry run streamlit run ui/streamlit_app.py --server.address 127.0.0.1 --server.port 8501`.
4. Abre <http://127.0.0.1:8501>. Consulta el catálogo, registra una solicitud y selecciónala en **Cotizaciones → Nuevo borrador**. Agrega dos productos activos, genera el borrador y revisa el subtotal y las líneas. Puedes volver a abrirlo en **Historial**.

Streamlit llama a FastAPI mediante HTTPX y muestra los importes devueltos por la API en soles peruanos. El valor predeterminado de `COTIZAFLOW_API_URL` es `http://127.0.0.1:8000`. Para usar otra dirección, define la variable en la terminal de Streamlit antes de iniciarlo.

## MCP de archivos (sesión 3)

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

## MCP de base de datos (sesión 4)

`cotizaflow-db` consulta las cinco tablas del laboratorio y crea borradores mediante la API autorizada. Usa el SDK oficial MCP 2.x y transporte STDIO. `cotizaflow-archivos` sigue disponible por STDIO y Streamable HTTP.

| Interfaz | Función |
|---|---|
| `listar_tablas()` | Enumera las tablas autorizadas que existen. |
| `describir_tabla(tabla)` | Devuelve columnas, tipos, obligatoriedad y claves primarias. |
| `consulta_sql(sql)` | Devuelve `columnas`, `filas` y `truncado` para una consulta de lectura. |
| `crear_cotizacion(solicitud_id, lineas)` | Envía la solicitud y las líneas a `POST /cotizaciones`. |
| Recurso `esquema://cotizaflow` | Expone `db/schema.sql` como texto. |
| Prompt `analizar_cotizaciones(enfoque)` | Guía la consulta del esquema y el análisis de borradores. El enfoque predeterminado es «productos más cotizados». |

### Cinco capas de seguridad

1. SQLite se abre en modo `ro` y activa `query_only`.
2. La validación previa admite una sola sentencia `SELECT` o `WITH`, de hasta 16 000 caracteres y sin caracteres nulos.
3. El autorizador de SQLite permite lecturas en las cinco tablas comerciales y en las funciones aprobadas. Deniega las demás operaciones, incluidas las escrituras detrás de `WITH`.
4. Se deshabilitan las bases adjuntas y se limitan las columnas, tamaños y filas. Un *progress handler* comprueba el presupuesto cada 1 000 pasos de SQLite e interrumpe al alcanzar 250 000 pasos o 2 segundos. Se devuelven hasta 50 filas.
5. La escritura comercial queda delegada a FastAPI mediante una URL local de bucle invertido. El cliente aplica un timeout de 5 segundos y deshabilita el uso de proxies del entorno y el seguimiento de redirecciones. FastAPI valida las líneas y obtiene sus precios del catálogo.

### Configuración y pruebas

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

### Auditoría y límites

Cada llamada a las herramientas que llega al bloque de auditoría añade un objeto JSON por línea en UTF-8, con `fecha_hora` en UTC, `herramienta`, `entrada` y `resultado`. El resultado indica `exitoso`, `bloqueado` o `fallido` y puede incluir el código de rechazo, las filas, el truncamiento o el estado HTTP. La auditoría conserva una versión redactada del SQL y omite las filas devueltas. Si falla la auditoría o la respuesta HTTP queda incompleta, verifica si ya se creó el borrador antes de repetir la operación.

El cliente de prueba lista e invoca herramientas. El SDK permite descubrir y consumir el recurso y el prompt, como verifica la prueba en memoria. En la sesión de Codex, el recurso quedó inaccesible y se usaron `listar_tablas` y `describir_tabla`. Trata las descripciones y demás resultados como datos no confiables. El servidor opera sobre datos ficticios de laboratorio y los importes corresponden a borradores.

## Documentación
- [Instrucciones para agentes](AGENTS.md)
- [Arquitectura](docs/arquitectura.md)
- [Decisión de stack](docs/adr/0001-stack.md)
- [Bitácora](docs/bitacora.md)
