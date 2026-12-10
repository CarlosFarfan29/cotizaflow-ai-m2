"""Consultas HTTP del catálogo."""

from fastapi import APIRouter

from app.contratos import (
    CantidadEstimacion,
    ErrorNegocio,
    EstimacionProducto,
    IdRuta,
    Limite,
    Offset,
    Pagina,
    Producto,
)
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


def _obtener_producto(producto_id: int, db: BaseDatos, tenant_id: int) -> Producto:
    row = db.execute(
        f"SELECT {CAMPOS} FROM products WHERE tenant_id = ? AND id = ?", (tenant_id, producto_id)
    ).fetchone()
    if row is None:
        raise error_api(404, "producto_no_encontrado", "El producto no existe.")
    return Producto(**dict(row))


@router.get("/{id}", responses=NO_ENCONTRADO)
def detalle_producto(id: IdRuta, db: BaseDatos, tenant_id: EmpresaDemo) -> Producto:
    return _obtener_producto(id, db, tenant_id)


@router.get(
    "/{producto_id}/estimacion",
    responses={
        **NO_ENCONTRADO,
        409: {"model": ErrorNegocio, "description": "El producto está inactivo"},
    },
)
def estimar_producto(
    producto_id: IdRuta, cantidad: CantidadEstimacion, db: BaseDatos, tenant_id: EmpresaDemo
) -> EstimacionProducto:
    producto = _obtener_producto(producto_id, db, tenant_id)
    if not producto.activo:
        raise error_api(409, "producto_inactivo", "El producto está inactivo.")
    return EstimacionProducto(
        producto_id=producto.id,
        cantidad=cantidad,
        precio_unitario_centavos=producto.precio_unitario_centavos,
        importe_estimado_centavos=producto.precio_unitario_centavos * cantidad,
    )
