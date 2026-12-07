CREATE TABLE IF NOT EXISTS tenants (
    id INTEGER PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE CHECK (length(trim(slug)) > 0),
    nombre TEXT NOT NULL CHECK (length(trim(nombre)) > 0)
) STRICT;

CREATE TABLE IF NOT EXISTS commercial_requests (
    id INTEGER PRIMARY KEY,
    tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
    descripcion TEXT NOT NULL CHECK (length(trim(descripcion)) > 0),
    creada_en TEXT NOT NULL,
    UNIQUE (tenant_id, id)
) STRICT;

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
    sku TEXT NOT NULL,
    nombre TEXT NOT NULL,
    precio_unitario_centavos INTEGER NOT NULL CHECK (
        precio_unitario_centavos BETWEEN 0 AND 1000000000
    ),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    UNIQUE (tenant_id, sku),
    UNIQUE (tenant_id, id)
) STRICT;

CREATE TABLE IF NOT EXISTS quotations (
    id INTEGER PRIMARY KEY,
    tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
    solicitud_id INTEGER NOT NULL,
    estado TEXT NOT NULL DEFAULT 'borrador' CHECK (estado = 'borrador'),
    creada_en TEXT NOT NULL,
    UNIQUE (tenant_id, id),
    FOREIGN KEY (tenant_id, solicitud_id)
        REFERENCES commercial_requests(tenant_id, id) ON DELETE RESTRICT
) STRICT;

CREATE TABLE IF NOT EXISTS quotation_lines (
    tenant_id INTEGER NOT NULL,
    cotizacion_id INTEGER NOT NULL,
    producto_id INTEGER NOT NULL,
    cantidad INTEGER NOT NULL CHECK (cantidad BETWEEN 1 AND 10000),
    precio_unitario_centavos INTEGER NOT NULL CHECK (
        precio_unitario_centavos BETWEEN 0 AND 1000000000
    ),
    PRIMARY KEY (tenant_id, cotizacion_id, producto_id),
    FOREIGN KEY (tenant_id, cotizacion_id)
        REFERENCES quotations(tenant_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (tenant_id, producto_id)
        REFERENCES products(tenant_id, id) ON DELETE RESTRICT
) STRICT;

CREATE INDEX IF NOT EXISTS idx_quotations_solicitud
    ON quotations(tenant_id, solicitud_id);
CREATE INDEX IF NOT EXISTS idx_quotation_lines_producto
    ON quotation_lines(tenant_id, producto_id);
