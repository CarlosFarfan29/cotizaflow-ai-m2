"""Servidor MCP de archivos de solo lectura para CotizaFlow AI."""

import argparse
import logging
import os
import stat
import sys
from copy import deepcopy
from pathlib import Path, PureWindowsPath

import uvicorn
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

RAIZ_REPOSITORIO = Path(__file__).resolve().parents[1]
MAX_BYTES = 100_000
LOGGER = logging.getLogger(__name__)
NOMBRES_PROTEGIDOS = frozenset(
    {
        ".git",
        ".venv",
        "data",
        ".chroma",
        "logs",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".codex",
        ".agents",
        ".gemini",
        ".mcp.json",
        ".aws",
        ".ssh",
        ".streamlit",
        ".vscode",
        ".netrc",
        "_netrc",
        ".npmrc",
        ".pypirc",
        ".envrc",
        "id_rsa",
        "id_ed25519",
        "id_ecdsa",
        "id_dsa",
    }
)
EXTENSIONES_PRIVADAS = (
    ".db",
    ".sqlite",
    ".sqlite3",
    ".db3",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".kdbx",
    ".jks",
)
SUFIJOS_PRIVADOS = EXTENSIONES_PRIVADAS + tuple(
    extension + sidecar
    for extension in (".db", ".sqlite", ".sqlite3", ".db3")
    for sidecar in ("-journal", "-wal", "-shm")
)

server = MCPServer("cotizaflow-archivos")


def _protegido(nombre: str) -> bool:
    normalizado = nombre.casefold()
    return (
        normalizado in NOMBRES_PROTEGIDOS
        or normalizado == ".env"
        or normalizado.startswith((".env.", "secret.", "secrets.", "credentials."))
        or normalizado in {"secret", "secrets", "credentials"}
        or normalizado.endswith(SUFIJOS_PRIVADOS)
    )


def _ruta_segura(ruta: str) -> tuple[Path, os.stat_result]:
    """Valida componentes y tipo de cada entrada sin seguir enlaces."""
    texto = ruta.replace("\\", "/")
    if not texto or texto.startswith("/") or ":" in texto or "\0" in texto:
        raise ToolError("Usa una ruta relativa válida dentro del proyecto.")
    partes = [parte for parte in texto.split("/") if parte not in ("", ".")]
    if any(parte == ".." for parte in partes):
        raise ToolError("No se permite salir de la carpeta solicitada con '..'.")
    for parte in partes:
        if _protegido(parte):
            raise ToolError("La ruta está protegida.")
        if parte.endswith((".", " ")) or PureWindowsPath(parte).is_reserved():
            raise ToolError("La ruta contiene un nombre no permitido.")

    try:
        configurada = (
            Path(os.environ["FS_RAIZ"]) if "FS_RAIZ" in os.environ else Path(".")
        )
        raiz = (RAIZ_REPOSITORIO / configurada).resolve(strict=True)
        actual = raiz
        info = actual.stat()
        if not stat.S_ISDIR(info.st_mode):
            raise ToolError("La raíz del servidor no es un directorio disponible.")
        for parte in partes:
            actual = actual / parte
            info = actual.lstat()
            atributos = getattr(info, "st_file_attributes", 0)
            if (
                stat.S_ISLNK(info.st_mode)
                or atributos & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                raise ToolError(
                    "Los enlaces y puntos de reanálisis no están permitidos."
                )
            resuelta = actual.resolve(strict=True)
            if not resuelta.is_relative_to(raiz):
                raise ToolError("La ruta queda fuera del proyecto.")
            if any(_protegido(p) for p in resuelta.relative_to(raiz).parts):
                raise ToolError("La ruta está protegida.")
            actual = resuelta
        return actual, info
    except (FileNotFoundError, NotADirectoryError):
        raise ToolError("La ruta solicitada no existe.") from None
    except (OSError, ValueError, RuntimeError):
        raise ToolError("No se pudo acceder a la ruta solicitada.") from None


@server.tool()
def listar_archivos(carpeta: str = ".") -> list[str]:
    """Lista los archivos y directorios permitidos en una carpeta relativa al proyecto."""
    directorio, info = _ruta_segura(carpeta)
    if not stat.S_ISDIR(info.st_mode):
        raise ToolError("La ruta solicitada no es una carpeta.")
    resultado = []
    try:
        for entrada in directorio.iterdir():
            try:
                _, datos = _ruta_segura(f"{carpeta}/{entrada.name}")
            except ToolError:
                continue
            if stat.S_ISDIR(datos.st_mode):
                resultado.append(f"{entrada.name}/")
            elif stat.S_ISREG(datos.st_mode) and datos.st_nlink == 1:
                resultado.append(entrada.name)
    except OSError:
        raise ToolError("No se pudo listar la carpeta solicitada.") from None
    return sorted(resultado)


@server.tool()
def leer_archivo(ruta: str) -> str:
    """Lee el contenido UTF-8 de un archivo autorizado de hasta 100000 bytes."""
    archivo, info = _ruta_segura(ruta)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ToolError(
            "La ruta debe señalar un archivo regular sin enlaces adicionales."
        )
    if info.st_size > MAX_BYTES:
        raise ToolError(f"El archivo supera el límite de {MAX_BYTES} bytes.")
    try:
        with archivo.open("rb") as abierto:
            actual = os.fstat(abierto.fileno())
            if not os.path.samestat(info, actual) or actual.st_nlink != 1:
                raise ToolError("El archivo cambió durante la apertura.")
            contenido = abierto.read(MAX_BYTES + 1)
    except OSError:
        raise ToolError("No se pudo leer el archivo solicitado.") from None
    if len(contenido) > MAX_BYTES:
        raise ToolError(f"El archivo supera el límite de {MAX_BYTES} bytes.")
    try:
        texto = contenido.decode("utf-8")
    except UnicodeDecodeError:
        raise ToolError("El archivo no contiene texto UTF-8 válido.") from None
    if "\0" in texto:
        raise ToolError("El archivo no contiene texto UTF-8 válido.")
    return texto


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--http", action="store_true", help="Sirve MCP en 127.0.0.1:8765/mcp"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, stream=sys.stderr)
    if args.http:
        LOGGER.info("Iniciando Streamable HTTP en 127.0.0.1:8765/mcp")
        log_config = deepcopy(uvicorn.config.LOGGING_CONFIG)
        log_config["handlers"]["access"]["stream"] = "ext://sys.stderr"
        http_app = server.streamable_http_app(
            host="127.0.0.1", streamable_http_path="/mcp"
        )
        uvicorn.run(http_app, host="127.0.0.1", port=8765, log_config=log_config)
    else:
        LOGGER.info("Iniciando MCP por STDIO")
        server.run(transport="stdio")


if __name__ == "__main__":
    main()
