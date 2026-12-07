"""Reglas, consultas y persistencia de borradores."""

from datetime import UTC, datetime

from fastapi import APIRouter, Response

from app.contratos import (
    CotizacionCrear,
    CotizacionDetalle,
    CotizacionResumen,
    ErrorNegocio,
    IdRuta,
    Limite,
    LineaCotizacion,
    Offset,
    Pagina,
)
from app.db import NO_ENCONTRADO, BaseDatos, EmpresaDemo, error_api

router = APIRouter(prefix="/cotizaciones", tags=["Cotizaciones"])


@router.get("")
def listar_cotizaciones(
    db: BaseDatos, tenant_id: EmpresaDemo, limit: Limite = 50, offset: Offset = 0
) -> Pagina[CotizacionResumen]:
    rows = db.execute(
        "SELECT q.id, q.solicitud_id, q.estado, q.creada_en, COALESCE(("
        "SELECT SUM(l.cantidad * l.precio_unitario_centavos) FROM quotation_lines l "
        "WHERE l.tenant_id = q.tenant_id AND l.cotizacion_id = q.id"
        "), 0) AS subtotal_centavos "
        "FROM quotations q WHERE q.tenant_id = ? ORDER BY q.id DESC LIMIT ? OFFSET ?",
        (tenant_id, limit, offset),
    )
    return Pagina(
        items=[CotizacionResumen(**dict(row)) for row in rows],
        limit=limit,
        offset=offset,
    )


@router.get("/{id}", responses=NO_ENCONTRADO)
def detalle_cotizacion(
    id: IdRuta, db: BaseDatos, tenant_id: EmpresaDemo
) -> CotizacionDetalle:
    with db:
        db.execute("BEGIN")
        row = db.execute(
            "SELECT id, solicitud_id, estado, creada_en FROM quotations "
            "WHERE tenant_id = ? AND id = ?",
            (tenant_id, id),
        ).fetchone()
        if row is None:
            raise error_api(404, "cotizacion_no_encontrada", "La cotización no existe.")
        rows = db.execute(
            "SELECT producto_id, cantidad, precio_unitario_centavos, "
            "cantidad * precio_unitario_centavos AS subtotal_centavos "
            "FROM quotation_lines WHERE tenant_id = ? AND cotizacion_id = ? ORDER BY producto_id",
            (tenant_id, id),
        )
        lineas = [LineaCotizacion(**dict(linea)) for linea in rows]
    return CotizacionDetalle(
        **dict(row),
        lineas=lineas,
        subtotal_centavos=sum(linea.subtotal_centavos for linea in lineas),
    )


@router.post(
    "",
    status_code=201,
    responses={
        **NO_ENCONTRADO,
        201: {"headers": {"Location": {"schema": {"type": "string"}}}},
        409: {"model": ErrorNegocio, "description": "El producto está inactivo"},
    },
)
def crear_cotizacion(
    entrada: CotizacionCrear, response: Response, db: BaseDatos, tenant_id: EmpresaDemo
) -> CotizacionDetalle:
    creada_en = datetime.now(UTC)
    with db:
        db.execute("BEGIN IMMEDIATE")
        solicitud = db.execute(
            "SELECT id FROM commercial_requests WHERE tenant_id = ? AND id = ?",
            (tenant_id, entrada.solicitud_id),
        ).fetchone()
        if solicitud is None:
            raise error_api(404, "solicitud_no_encontrada", "La solicitud no existe.")

        lineas = []
        for linea in entrada.lineas:
            producto = db.execute(
                "SELECT precio_unitario_centavos, activo FROM products "
                "WHERE tenant_id = ? AND id = ?",
                (tenant_id, linea.producto_id),
            ).fetchone()
            if producto is None:
                raise error_api(404, "producto_no_encontrado", "El producto no existe.")
            if not producto["activo"]:
                raise error_api(
                    409,
                    "producto_inactivo",
                    "El producto seleccionado está inactivo y no se puede cotizar.",
                )
            precio = producto["precio_unitario_centavos"]
            lineas.append(
                LineaCotizacion(
                    producto_id=linea.producto_id,
                    cantidad=linea.cantidad,
                    precio_unitario_centavos=precio,
                    subtotal_centavos=precio * linea.cantidad,
                )
            )

        cotizacion = db.execute(
            "INSERT INTO quotations (tenant_id, solicitud_id, creada_en) VALUES (?, ?, ?) "
            "RETURNING id, estado",
            (tenant_id, entrada.solicitud_id, creada_en.isoformat()),
        ).fetchone()
        db.executemany(
            "INSERT INTO quotation_lines "
            "(tenant_id, cotizacion_id, producto_id, cantidad, precio_unitario_centavos) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                (
                    tenant_id,
                    cotizacion["id"],
                    linea.producto_id,
                    linea.cantidad,
                    linea.precio_unitario_centavos,
                )
                for linea in lineas
            ),
        )
        lineas.sort(key=lambda linea: linea.producto_id)
        detalle = CotizacionDetalle(
            id=cotizacion["id"],
            solicitud_id=entrada.solicitud_id,
            estado=cotizacion["estado"],
            creada_en=creada_en,
            lineas=lineas,
            subtotal_centavos=sum(linea.subtotal_centavos for linea in lineas),
        )
    response.headers["Location"] = f"/cotizaciones/{detalle.id}"
    return detalle
