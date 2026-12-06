# Arquitectura — CotizaFlow AI, Módulo 2
Diseño objetivo; los componentes aún no implementados se incorporarán por sesión.

## C4 nivel 1 — Contexto
```mermaid
flowchart LR
  asesor["Asesor comercial"] -->|Solicitudes y borradores| sistema["CotizaFlow AI - laboratorio"]
  dev["Desarrollador"] -->|Supervisa y aprueba| agente["Agente de IA"]
  agente -->|Consulta e inicia escrituras autorizadas| sistema
```

## C4 nivel 2 — Contenedores previstos
```mermaid
flowchart LR
  asesor["Asesor comercial"] --> ui["Streamlit"]
  ui -->|HTTP JSON| api["FastAPI"]
  api -->|Lecturas y escrituras validadas| db[("SQLite")]
  dev["Desarrollador"] --> ag["Agente IA"]
  ag -->|MCP| fs["MCP archivos"]
  ag -->|MCP| datos["MCP datos"]
  ag -->|MCP| ctx["MCP contexto"]
  fs -->|Lectura restringida| repo["Repositorio"]
  datos -->|Solo lectura SQL| db
  datos -->|Herramientas específicas invocan endpoints autorizados| api
  datos --> audit["Auditoría local"]
  ctx --> vector[("ChromaDB")]
  repo -->|Indexación autorizada| vector
```

## Alcance y límites
FastAPI alojará los módulos de catálogo, solicitudes y cotizaciones en un monolito modular. El MCP de datos consultará SQLite con acceso SQL estrictamente de solo lectura. Sus herramientas de escritura invocarán endpoints autorizados de FastAPI, que validará los contratos y las reglas de negocio antes de persistir cambios. Se prohíbe la escritura SQL directa desde MCP.

Laboratorio local con datos sintéticos de una empresa ficticia, independiente del entregable del Módulo 1. El alcance excluye autenticación multiempresa de producción, flujos de aprobación, tributación, emisión de PDF e integraciones externas. El importe mostrado será el subtotal comercial.

## Modelo preliminar (a validar en S2)
```mermaid
erDiagram
  TENANTS ||--o{ COMMERCIAL_REQUESTS : agrupa
  TENANTS ||--o{ PRODUCTS : posee
  TENANTS ||--o{ QUOTATIONS : posee
  COMMERCIAL_REQUESTS ||--o{ QUOTATIONS : origina
  QUOTATIONS ||--|{ QUOTATION_LINES : contiene
  PRODUCTS ||--o{ QUOTATION_LINES : referencia
```

Una solicitud puede originar cero o más borradores de cotización. La solicitud, sus cotizaciones y los productos de sus líneas deben pertenecer a la misma empresa. Los importes se almacenan en centavos enteros y cada línea conserva el precio unitario del catálogo aplicado al crear el borrador.
