"""Registro y consulta de solicitudes comerciales."""

from datetime import UTC, datetime

from fastapi import APIRouter, Response

from app.contratos import IdRuta, Limite, Offset, Pagina, Solicitud, SolicitudCrear
from app.db import NO_ENCONTRADO, BaseDatos, EmpresaDemo, error_api

router = APIRouter(prefix="/solicitudes", tags=["Solicitudes"])
CAMPOS = "id, descripcion, creada_en"


@router.get("")
def listar_solicitudes(
    db: BaseDatos, tenant_id: EmpresaDemo, limit: Limite = 50, offset: Offset = 0
) -> Pagina[Solicitud]:
    rows = db.execute(
        f"SELECT {CAMPOS} FROM commercial_requests WHERE tenant_id = ? "
        "ORDER BY id DESC LIMIT ? OFFSET ?",
        (tenant_id, limit, offset),
    )
    return Pagina(
        items=[Solicitud(**dict(row)) for row in rows], limit=limit, offset=offset
    )


@router.get("/{id}", responses=NO_ENCONTRADO)
def detalle_solicitud(id: IdRuta, db: BaseDatos, tenant_id: EmpresaDemo) -> Solicitud:
    row = db.execute(
        f"SELECT {CAMPOS} FROM commercial_requests WHERE tenant_id = ? AND id = ?",
        (tenant_id, id),
    ).fetchone()
    if row is None:
        raise error_api(404, "solicitud_no_encontrada", "La solicitud no existe.")
    return Solicitud(**dict(row))


@router.post(
    "",
    status_code=201,
    responses={
        201: {"headers": {"Location": {"schema": {"type": "string"}}}},
    },
)
def crear_solicitud(
    entrada: SolicitudCrear, response: Response, db: BaseDatos, tenant_id: EmpresaDemo
) -> Solicitud:
    creada_en = datetime.now(UTC)
    with db:
        row = db.execute(
            "INSERT INTO commercial_requests (tenant_id, descripcion, creada_en) "
            "VALUES (?, ?, ?) RETURNING id",
            (tenant_id, entrada.descripcion, creada_en.isoformat()),
        ).fetchone()
        solicitud = Solicitud(
            id=row["id"], descripcion=entrada.descripcion, creada_en=creada_en
        )
    response.headers["Location"] = f"/solicitudes/{solicitud.id}"
    return solicitud
