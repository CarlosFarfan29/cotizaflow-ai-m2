# ADR-0001 — Stack del laboratorio Módulo 2
- Estado: aprobado por el responsable del proyecto para el alcance académico del Módulo 2.
- Fecha: 2026-12-05.
- Aprobación: 2026-12-06.

## Contexto
Se requiere una aplicación local reproducible, comprensible para agentes, con API, UI, SQLite, pruebas y servidores MCP propios. El docente evalúa Poetry y pytest. Este laboratorio es independiente del entregable del Módulo 1.

## Decisión
- Python 3.12 para el entorno académico y Poetry en modo aplicación.
- FastAPI y Pydantic para contratos HTTP; SQLite para persistencia local.
- Streamlit para la interfaz de demostración; pytest y Ruff para calidad.
- SDK oficial de MCP y ChromaDB en la etapa correspondiente. Sus versiones se fijarán en el lock al incorporarlos.
- Monolito modular para catálogo, solicitudes y cotizaciones.
- El MCP de datos tiene acceso SQL estrictamente de solo lectura. Herramientas MCP específicas pueden iniciar escrituras mediante endpoints autorizados de FastAPI, que validan los contratos y las reglas de negocio. Se prohíbe la escritura SQL directa desde MCP.
- Se conservan `tenants`, `commercial_requests`, `products`, `quotations` y `quotation_lines`. Se utiliza una empresa ficticia. Una solicitud puede originar múltiples borradores de cotización y las solicitudes, cotizaciones y productos relacionados deben pertenecer a la misma empresa.
- Los importes se almacenan en centavos enteros. Cada línea conserva el precio unitario del catálogo aplicado al crear el borrador.
- El alcance excluye autenticación multiempresa de producción, tributación, emisión de PDF, flujos de aprobación e integraciones externas.

## Alternativas consideradas
- Django: ofrece ORM y administración integrados, pero añade componentes no necesarios para este taller orientado a contratos API.
- PostgreSQL: preferible para concurrencia y entornos empresariales, pero exige gestionar un servicio externo para este ejercicio local.
- Microservicios: introducen despliegues, comunicación y transacciones distribuidas que no justifican el alcance del laboratorio.

## Consecuencias
- (+) Instalación local simple y alineación con la rúbrica del docente.
- (+) Capas y contratos accesibles a agentes y pruebas.
- (-) SQLite tiene concurrencia de escritura limitada; no se presenta como arquitectura de producción.
- (-) Streamlit no sustituye al frontend definitivo del producto.
- (-) Las dependencias MCP/RAG requieren verificar compatibilidad e instalación antes de cerrar el laboratorio.
