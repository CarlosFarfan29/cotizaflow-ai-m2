"""Conexiones a SQLite para el laboratorio."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, HTTPException, Request

from app.contratos import ErrorNegocio

DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "cotizaflow.sqlite3"
NO_ENCONTRADO = {404: {"model": ErrorNegocio, "description": "Recurso no encontrado"}}
NO_DISPONIBLE = {
    503: {"model": ErrorNegocio, "description": "Base de datos no disponible"}
}


@contextmanager
def connect_db(
    path: Path = DEFAULT_DB_PATH,
    *,
    create: bool = False,
    check_same_thread: bool = True,
) -> Iterator[sqlite3.Connection]:
    """Abre una base existente, salvo al inicializarla explícitamente."""
    mode = "rwc" if create else "rw"
    connection = sqlite3.connect(
        f"{path.resolve().as_uri()}?mode={mode}",
        uri=True,
        check_same_thread=check_same_thread,
    )
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection
    finally:
        connection.close()


def error_api(status: int, codigo: str, mensaje: str) -> HTTPException:
    return HTTPException(
        status_code=status, detail={"codigo": codigo, "mensaje": mensaje}
    )


def request_db(request: Request) -> Iterator[sqlite3.Connection]:
    # FastAPI puede preparar la dependencia y ejecutar la ruta en hilos distintos.
    # La conexión se usa secuencialmente y pertenece a una sola petición.
    with connect_db(request.app.state.db_path, check_same_thread=False) as connection:
        yield connection


BaseDatos = Annotated[sqlite3.Connection, Depends(request_db)]


def demo_tenant(db: BaseDatos) -> int:
    row = db.execute("SELECT id FROM tenants WHERE slug = ?", ("demo",)).fetchone()
    if row is None:
        raise error_api(
            503,
            "base_no_disponible",
            "La empresa de demostración no está inicializada.",
        )
    return row["id"]


EmpresaDemo = Annotated[int, Depends(demo_tenant)]
