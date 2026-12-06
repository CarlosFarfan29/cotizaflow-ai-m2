# CotizaFlow AI — instrucciones para agentes
## Contexto
Laboratorio individual de Módulo 2 para registrar solicitudes, consultar catálogo y preparar borradores de cotización con datos ficticios de una empresa de demostración.
No representa el producto multiempresa completo ni una aplicación lista para producción.

## Comandos (sesión 1)
- Instalar: `poetry install`.
- Pruebas: `poetry run pytest -q`.
- Estilo: `poetry run ruff check .`.

## Arquitectura
- `app/`: API y reglas de negocio (previstas en S2).
- `db/`: esquema SQL; `scripts/`: inicialización y herramientas reproducibles.
- `tests/`: pruebas; `docs/adr/`: decisiones; `docs/arquitectura.md`: diagramas.
- Las carpetas de MCP, RAG y UI se crearán en las sesiones correspondientes.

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
