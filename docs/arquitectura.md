# Arquitectura — CotizaFlow AI, Módulo 2
Arquitectura implementada al cierre técnico de la sesión 5. El laboratorio ejecuta la API, la interfaz, los tres servidores MCP y el índice RAG en el entorno local.

## C4 nivel 1 — Contexto
```mermaid
flowchart LR
  asesor["Asesor comercial"] -->|Consulta catálogo y prepara borradores| sistema["CotizaFlow AI · laboratorio local"]
  dev["Responsable del laboratorio"] -->|Supervisa y autoriza cambios| agente["Agente Codex"]
  agente -->|Consulta archivos, datos y contexto por MCP| sistema
  agente -->|Solicita borradores mediante la herramienta autorizada| sistema
```

## C4 nivel 2 — Contenedores y procesos locales
```mermaid
flowchart LR
  asesor["Asesor comercial"]
  dev["Responsable del laboratorio"]
  ag["Agente Codex"]

  subgraph laboratorio["CotizaFlow AI · entorno local"]
    ui["Streamlit"] -->|HTTP JSON mediante HTTPX| api["FastAPI · API REST"]
    api -->|SQL parametrizado y escrituras validadas| db[("SQLite · datos comerciales")]
    fs["MCP cotizaflow-archivos"] -->|Lectura restringida| repo["Repositorio"]
    datos["MCP cotizaflow-db"] -->|SQL de solo lectura| db
    datos -->|crear_cotizacion mediante POST /cotizaciones| api
    datos -->|Eventos de herramientas en JSONL| audit[("Auditoría local")]
    ctx["MCP cotizaflow-contexto"] -->|Consulta la colección codigo| vector[("ChromaDB · índice local de Python y Markdown")]
    ctx -->|Embeddings de consulta| modelo["all-MiniLM-L6-v2 · modelo local"]
    indexador["Proceso de indexación RAG"] -->|Lee Python y Markdown autorizados| repo
    indexador -->|Embeddings de fragmentos| modelo
    indexador -->|Publica la colección codigo| vector
  end

  asesor -->|Navegador| ui
  dev -->|Supervisa| ag
  dev -->|Ejecuta indexación local| indexador
  ag -->|MCP por STDIO| fs
  ag -->|MCP por STDIO| datos
  ag -->|MCP por STDIO| ctx
```

## Componentes y flujos

| Componente | Responsabilidad implementada |
|---|---|
| Streamlit | Presenta el flujo de solicitudes, catálogo y borradores. Consume exclusivamente la API HTTP. |
| FastAPI y SQLite | FastAPI reúne catálogo, solicitudes y cotizaciones en un monolito modular. SQLite conserva las cinco tablas comerciales. La API valida contratos, aplica reglas de negocio y protege las referencias entre empresas. |
| `cotizaflow-archivos` | `listar_archivos` y `leer_archivo` operan sobre una raíz autorizada. El servidor rechaza rutas protegidas, rutas fuera de la raíz y enlaces. STDIO es el transporte usado con Codex. El servidor también admite Streamable HTTP local como opción independiente. |
| `cotizaflow-db` | `listar_tablas`, `describir_tabla` y `consulta_sql` consultan SQLite en modo de solo lectura. `consulta_sql` valida una sola sentencia y aplica un autorizador, un presupuesto de ejecución y un límite de 50 filas. `crear_cotizacion` envía `POST /cotizaciones` a la API local autorizada. |
| `cotizaflow-contexto` | `buscar_codigo` consulta la colección local y devuelve ruta, nombre, tipo, líneas, distancia y texto del fragmento. Admite modos semántico e híbrido y filtro por tipo. Los fragmentos recuperados se tratan como datos no confiables. |
| Indexador y ChromaDB | El indexador toma archivos Python y Markdown autorizados por ubicación y Git, excluye rutas protegidas y genera fragmentos con metadatos. El modelo local `all-MiniLM-L6-v2` genera embeddings durante la indexación y la consulta. ChromaDB persiste el índice de código en `.chroma/`, con distancia coseno. |
| Auditoría | Las cuatro herramientas de datos registran las llamadas que alcanzan el bloque de auditoría en `logs/auditoria.jsonl` por defecto. Cada evento usa una marca UTC y guarda la herramienta, la entrada y el resultado. La auditoría SQL redacta literales y tokens fuera de su lista permitida y omite las filas devueltas. |

Las diez operaciones HTTP cubren salud, catálogo, solicitudes y cotizaciones. La estimación `GET /productos/{producto_id}/estimacion?cantidad=N` consulta por empresa y producto activo y multiplica el precio vigente por una cantidad válida en centavos enteros. La estimación es de solo lectura. Para crear un borrador, FastAPI valida la solicitud y los productos y guarda en cada línea el precio aplicado en ese momento.

## Alcance y límites

Laboratorio local con datos sintéticos de una empresa ficticia, independiente del entregable del Módulo 1. El alcance excluye inventarios, autenticación multiempresa de producción, flujos de aprobación, tributación, emisión de PDF e integraciones externas. Los importes de los borradores representan subtotales comerciales.

El índice refleja la última ejecución del indexador y la pertinencia de los fragmentos depende de la consulta. Verifica las fuentes y vuelve a indexar después de cambios importantes. La validación desde un clon independiente sigue pendiente.

## Modelo de datos SQLite implementado
```mermaid
erDiagram
  TENANTS ||--o{ COMMERCIAL_REQUESTS : agrupa
  TENANTS ||--o{ PRODUCTS : posee
  TENANTS ||--o{ QUOTATIONS : posee
  COMMERCIAL_REQUESTS ||--o{ QUOTATIONS : origina
  QUOTATIONS ||--o{ QUOTATION_LINES : contiene
  PRODUCTS ||--o{ QUOTATION_LINES : referencia

  TENANTS {
    INTEGER id PK
    TEXT slug UK
    TEXT nombre
  }
  COMMERCIAL_REQUESTS {
    INTEGER id PK
    INTEGER tenant_id FK
    TEXT descripcion
    TEXT creada_en
  }
  PRODUCTS {
    INTEGER id PK
    INTEGER tenant_id FK
    TEXT sku
    TEXT nombre
    INTEGER precio_unitario_centavos
    INTEGER activo
  }
  QUOTATIONS {
    INTEGER id PK
    INTEGER tenant_id FK
    INTEGER solicitud_id FK
    TEXT estado
    TEXT creada_en
  }
  QUOTATION_LINES {
    INTEGER tenant_id PK, FK
    INTEGER cotizacion_id PK, FK
    INTEGER producto_id PK, FK
    INTEGER cantidad
    INTEGER precio_unitario_centavos
  }
```

Una solicitud puede originar cero o más borradores de cotización. La solicitud, sus cotizaciones y los productos de sus líneas deben pertenecer a la misma empresa. Los importes se almacenan en centavos enteros y cada línea conserva el precio unitario del catálogo aplicado al crear el borrador.

Las cinco tablas son `STRICT`. La cotización referencia la solicitud por `(tenant_id, solicitud_id)`. Cada línea referencia la cotización por `(tenant_id, cotizacion_id)` y el producto por `(tenant_id, producto_id)`. La clave primaria de la línea reúne los tres campos e impide repetir un producto en el mismo borrador. Los índices de referencia cubren las cotizaciones por solicitud y las líneas por producto. El SKU es único por empresa.

El diagrama refleja la cardinalidad que permite SQLite. La API exige de 1 a 100 líneas al crear un borrador y rechaza productos inactivos. SQLite limita el estado a `borrador` y cada línea a entre 1 y 10 000 unidades. La API limita las descripciones de solicitudes a 4 000 caracteres. La moneda de presentación es PEN.

## Referencias

- [Guía de instalación y demostración](../README.md)
- [Instrucciones para agentes](../AGENTS.md)
- [ADR-0001 — Stack del laboratorio](adr/0001-stack.md)
- [Bitácora de evidencias](bitacora.md)
