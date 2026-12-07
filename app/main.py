"""Punto de entrada de la API REST."""

import sqlite3
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from app import catalogo, cotizaciones, solicitudes
from app.contratos import Salud
from app.db import DEFAULT_DB_PATH, NO_DISPONIBLE, BaseDatos, demo_tenant, error_api

UNAVAILABLE_SQLITE_CODES = {
    sqlite3.SQLITE_BUSY,
    sqlite3.SQLITE_LOCKED,
    sqlite3.SQLITE_READONLY,
    sqlite3.SQLITE_IOERR,
    sqlite3.SQLITE_CORRUPT,
    sqlite3.SQLITE_FULL,
    sqlite3.SQLITE_CANTOPEN,
    sqlite3.SQLITE_NOTADB,
}


def create_app(db_path: Path = DEFAULT_DB_PATH) -> FastAPI:
    api = FastAPI(title="CotizaFlow AI M2", responses=NO_DISPONIBLE)
    api.state.db_path = db_path
    api.include_router(catalogo.router)
    api.include_router(solicitudes.router)
    api.include_router(cotizaciones.router)

    @api.exception_handler(sqlite3.DatabaseError)
    async def database_error(
        _request: Request, exc: sqlite3.DatabaseError
    ) -> JSONResponse:
        code = getattr(exc, "sqlite_errorcode", 0) & 0xFF
        missing_schema = code == sqlite3.SQLITE_ERROR and str(exc).startswith(
            ("no such table:", "no such column:")
        )
        if code not in UNAVAILABLE_SQLITE_CODES and not missing_schema:
            raise exc
        return JSONResponse(
            status_code=503,
            content={
                "detail": {
                    "codigo": "base_no_disponible",
                    "mensaje": "La base de datos no está disponible.",
                }
            },
        )

    @api.get("/health", tags=["Salud"], dependencies=[Depends(demo_tenant)])
    def health(db: BaseDatos) -> Salud:
        expected = {
            "tenants",
            "products",
            "commercial_requests",
            "quotations",
            "quotation_lines",
        }
        tables = {
            row["name"]
            for row in db.execute(
                "SELECT name FROM sqlite_schema WHERE type = ?", ("table",)
            )
        }
        if not expected <= tables:
            raise error_api(
                503, "base_no_disponible", "La base de datos no está inicializada."
            )
        return Salud(estado="ok")

    return api


app = create_app()
