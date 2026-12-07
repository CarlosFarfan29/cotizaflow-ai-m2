"""Consultas HTTP del catálogo."""

from fastapi import APIRouter

from app.contratos import IdRuta, Limite, Offset, Pagina, Producto
from app.db import NO_ENCONTRADO, BaseDatos, EmpresaDemo, error_api

router = APIRouter(prefix="/productos", tags=["Catálogo"])
CAMPOS = "id, sku, nombre, precio_unitario_centavos, activo"


@router.get("")
def listar_productos(
    db: BaseDatos,
    tenant_id: EmpresaDemo,
    activo: bool | None = None,
    limit: Limite = 50,
    offset: Offset = 0,
) -> Pagina[Producto]:
    sql = f"SELECT {CAMPOS} FROM products WHERE tenant_id = ?"
    params = (tenant_id,)
    if activo is not None:
        sql += " AND activo = ?"
        params += (int(activo),)
    rows = db.execute(sql + " ORDER BY sku LIMIT ? OFFSET ?", (*params, limit, offset))
    return Pagina(
        items=[Producto(**dict(row)) for row in rows], limit=limit, offset=offset
    )


@router.get("/{id}", responses=NO_ENCONTRADO)
def detalle_producto(id: IdRuta, db: BaseDatos, tenant_id: EmpresaDemo) -> Producto:
    row = db.execute(
        f"SELECT {CAMPOS} FROM products WHERE tenant_id = ? AND id = ?", (tenant_id, id)
    ).fetchone()
    if row is None:
        raise error_api(404, "producto_no_encontrado", "El producto no existe.")
    return Producto(**dict(row))
