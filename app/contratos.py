"""Contratos HTTP de CotizaFlow."""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import Path, Query
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator

MAX_SQLITE_INT = 2**63 - 1


def entero_en_ruta(value: str) -> int:
    if not value.isascii() or not value.isdecimal():
        raise ValueError("El identificador debe contener únicamente dígitos.")
    return int(value)


def entero_en_cantidad(value: str) -> int:
    if not value.isascii() or not value.isdecimal():
        raise ValueError("La cantidad debe contener únicamente dígitos.")
    return int(value)


IdRuta = Annotated[int, Path(gt=0, le=MAX_SQLITE_INT), BeforeValidator(entero_en_ruta)]
IdEntrada = Annotated[int, Field(strict=True, gt=0, le=MAX_SQLITE_INT)]
Limite = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=MAX_SQLITE_INT)]
CantidadEstimacion = Annotated[int, Query(ge=1, le=10000), BeforeValidator(entero_en_cantidad)]


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Producto(BaseModel):
    id: int
    sku: str
    nombre: str
    precio_unitario_centavos: int
    activo: bool


class EstimacionProducto(BaseModel):
    producto_id: int
    cantidad: int
    precio_unitario_centavos: int
    importe_estimado_centavos: int


class SolicitudCrear(Entrada):
    descripcion: str = Field(max_length=4000)

    @field_validator("descripcion")
    @classmethod
    def validar_contenido(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("La descripción debe contener texto.")
        return value


class Solicitud(BaseModel):
    id: int
    descripcion: str
    creada_en: datetime


class LineaCrear(Entrada):
    producto_id: IdEntrada
    cantidad: int = Field(gt=0, le=10000)


class CotizacionCrear(Entrada):
    solicitud_id: IdEntrada
    lineas: list[LineaCrear] = Field(min_length=1, max_length=100)

    @field_validator("lineas")
    @classmethod
    def validar_productos_unicos(cls, value: list[LineaCrear]) -> list[LineaCrear]:
        if len({linea.producto_id for linea in value}) != len(value):
            raise ValueError("Cada producto puede aparecer una sola vez.")
        return value


class LineaCotizacion(BaseModel):
    producto_id: int
    cantidad: int
    precio_unitario_centavos: int
    subtotal_centavos: int


class CotizacionResumen(BaseModel):
    id: int
    solicitud_id: int
    estado: Literal["borrador"]
    creada_en: datetime
    subtotal_centavos: int


class CotizacionDetalle(CotizacionResumen):
    lineas: list[LineaCotizacion]


class Pagina[T](BaseModel):
    items: list[T]
    limit: int
    offset: int


class Salud(BaseModel):
    estado: Literal["ok"]


class DetalleError(BaseModel):
    codigo: str
    mensaje: str


class ErrorNegocio(BaseModel):
    detail: DetalleError
