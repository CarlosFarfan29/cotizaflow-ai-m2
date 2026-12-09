# CotizaFlow AI — Módulo 2
Proyecto individual de Carlos Farfán · Diploma AI-First Software Architecture.

Laboratorio independiente del entregable del Módulo 1 para centralizar solicitudes comerciales, consultar productos y preparar borradores de cotización. Emplea datos ficticios.

## Estado actual
- **Sesión 1.** Arquitectura y configuración inicial completadas, con el ADR aprobado y el diseño C4.
- **Sesión 2.** SQLite, API REST con FastAPI, pruebas y demostración en Streamlit completados.
- **Sesión 3.** Servidor MCP de archivos implementado y probado.
- **Sesión 4.** MCP de base de datos pendiente.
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

## Documentación
- [Instrucciones para agentes](AGENTS.md)
- [Arquitectura](docs/arquitectura.md)
- [Decisión de stack](docs/adr/0001-stack.md)
- [Bitácora](docs/bitacora.md)
