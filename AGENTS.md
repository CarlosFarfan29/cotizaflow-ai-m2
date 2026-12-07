# CotizaFlow AI — instrucciones para agentes
## Contexto
Laboratorio individual de Módulo 2 para registrar solicitudes, consultar catálogo y preparar borradores de cotización con datos ficticios de una empresa de demostración.
No representa el producto multiempresa completo ni una aplicación lista para producción.

## Comandos (sesión 2, SQLite, API y demostración)
- Instalar: `poetry install`.
- Inicializar la base de demostración: `poetry run python -m scripts.crear_db`.
- Iniciar FastAPI: `poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000`.
- API local: <http://127.0.0.1:8000>. Swagger: <http://127.0.0.1:8000/docs>.
- Iniciar Streamlit en otra terminal: `poetry run streamlit run ui/streamlit_app.py --server.address 127.0.0.1 --server.port 8501`.
- Demo: <http://127.0.0.1:8501>. Desde la raíz del repositorio, instala las dependencias, inicializa la base de demostración, inicia FastAPI en el puerto 8000 y luego Streamlit en el 8501.
- Streamlit consume solo FastAPI mediante HTTPX. Si la API está en otra dirección, define `COTIZAFLOW_API_URL` en la terminal de Streamlit antes de iniciarlo. Valor predeterminado: `http://127.0.0.1:8000`.
- Pruebas: `poetry run pytest -q`.
- Pruebas de SQLite con bases temporales: `poetry run pytest -q tests/test_db.py`.
- Pruebas de API con bases temporales: `poetry run pytest -q tests/test_salud.py tests/test_catalogo.py tests/test_solicitudes.py tests/test_cotizaciones.py`.
- Estilo: `poetry run ruff check .`.

### Pruebas en Windows

Si pytest devuelve `PermissionError [WinError 5]` en Windows al crear o limpiar sus carpetas temporales, ejecuta desde la raíz del repositorio en PowerShell:

```powershell
$pytestTemp = ".venv/pytest-tmp-$([guid]::NewGuid().ToString('N'))"
poetry run pytest -q --basetemp="$pytestTemp"
```

Cada ejecución genera una ruta nueva y evita reutilizar directorios temporales con problemas de permisos. Git excluye `.venv/` y sus archivos temporales.

## Arquitectura
- `app/`: API y reglas de negocio de catálogo, solicitudes y cotizaciones.
- `db/`: esquema SQL; `scripts/`: inicialización y herramientas reproducibles.
- `tests/`: pruebas; `docs/adr/`: decisiones; `docs/arquitectura.md`: diagramas.
- `ui/`: demostración Streamlit que consume los contratos HTTP de la API.
- Las carpetas de MCP y RAG se crearán en las sesiones correspondientes.

## Endpoints de la API
- `GET /health` comprueba la disponibilidad de SQLite y de la empresa demo.
- `GET /productos` y `GET /productos/{id}` consultan el catálogo.
- `GET /solicitudes`, `GET /solicitudes/{id}` y `POST /solicitudes` consultan y registran solicitudes.
- `GET /cotizaciones`, `GET /cotizaciones/{id}` y `POST /cotizaciones` consultan y crean borradores con precios del catálogo.

## Reglas
- Usa Poetry para añadir dependencias; conserva y versiona el lock real.
- SQL parametrizado para valores; activa claves foráneas en cada conexión.
- Conserva el texto de la solicitud; rechaza descripciones vacías.
- Calcula importes en centavos enteros; usa precios del catálogo, no del cliente HTTP.
- Conserva los precios de las líneas; las cotizaciones de este laboratorio son borradores.
- Cada endpoint nuevo requiere pruebas de éxito y de rechazo pertinentes.
- Antes de editar, explica el plan; no cambies alcance ni ADR sin aprobación humana.
- No leas ni indexes `.env`, `.git`, `.venv`, `data/`, `logs/` ni configuración privada.
- El MCP de datos tiene acceso SQL estrictamente de solo lectura. Las herramientas MCP específicas pueden iniciar escrituras únicamente mediante endpoints autorizados de FastAPI, que validan los contratos y las reglas de negocio. Se prohíbe la escritura SQL directa desde MCP.
- No uses datos reales ni inventes evidencias; reporta resultados reales y fallos.
