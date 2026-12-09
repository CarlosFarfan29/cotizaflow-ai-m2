"""Genera la configuración MCP local del repositorio para cuatro clientes."""

import json
import os
import re
import stat
import sys
import tomllib
from pathlib import Path
from tempfile import NamedTemporaryFile

RAIZ_REPOSITORIO = Path(__file__).resolve().parents[1]
SERVIDORES = {
    "cotizaflow-archivos": "fs_server.py",
    "cotizaflow-db": "db_server.py",
    "cotizaflow-contexto": "rag_server.py",
}
RUTAS = (
    ".mcp.json",
    ".agents/mcp_config.json",
    ".gemini/settings.json",
    ".codex/config.toml",
)
TABLA_TOML = re.compile(r"(?m)^[ \t]*\[")


def servidores_mcp(raiz: Path) -> dict[str, dict]:
    python = os.path.abspath(sys.executable)
    return {
        nombre: {"command": python, "args": [str(script.resolve())]}
        for nombre, archivo in SERVIDORES.items()
        if (script := raiz / "mcp_servers" / archivo).is_file()
    }


def objeto(valor: object, nombre: str) -> dict:
    if not isinstance(valor, dict):
        raise ValueError(f"{nombre} debe ser un objeto de configuración.")
    return valor


def actualizar_json(texto: str, servidores: dict, *, gemini: bool = False) -> str:
    datos = objeto(json.loads(texto) if texto.strip() else {}, "La configuración")
    existentes = objeto(datos.setdefault("mcpServers", {}), "mcpServers")
    for nombre in SERVIDORES:
        existentes.pop(nombre, None)
    existentes.update(servidores)

    if gemini:
        contexto = objeto(datos.setdefault("context", {}), "context")
        archivos = contexto.setdefault("fileName", [])
        if isinstance(archivos, str):
            archivos = contexto["fileName"] = [archivos]
        if not isinstance(archivos, list) or not all(
            isinstance(ruta, str) for ruta in archivos
        ):
            raise ValueError("context.fileName debe contener nombres de archivos.")
        if "AGENTS.md" not in archivos:
            archivos.append("AGENTS.md")
    return json.dumps(datos, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def actualizar_codex(texto: str, servidores: dict) -> str:
    esperado = tomllib.loads(texto)
    existentes = objeto(esperado.get("mcp_servers", {}), "mcp_servers")
    for nombre in SERVIDORES:
        existentes.pop(nombre, None)
    existentes.update(
        {
            nombre: {**servidor, "startup_timeout_sec": 30}
            for nombre, servidor in servidores.items()
        }
    )
    if existentes:
        esperado["mcp_servers"] = existentes

    # Conserva el texto ajeno. Comprueba el resultado completo antes de escribirlo.
    nombres = "|".join(re.escape(nombre) for nombre in SERVIDORES)
    componente = rf"""(?:{nombres}|"(?:{nombres})"|'(?:{nombres})')"""
    propia = re.compile(
        rf"""\[\[?[ \t]*(?:mcp_servers|"mcp_servers"|'mcp_servers')[ \t]*\.[ \t]*"""
        rf"{componente}[ \t]*(?:\.|\])"
    )
    inicios = [match.start() for match in TABLA_TOML.finditer(texto)]
    bloques = zip(inicios, [*inicios[1:], len(texto)])
    partes = [texto[: inicios[0]]] if inicios else [texto]
    partes.extend(
        texto[inicio:fin]
        for inicio, fin in bloques
        if not propia.match(texto[inicio:fin].lstrip())
    )
    resultado = "".join(partes)
    if servidores and resultado and not resultado.endswith("\n\n"):
        resultado += "\n" if resultado.endswith("\n") else "\n\n"
    for nombre, servidor in servidores.items():
        command = json.dumps(servidor["command"], ensure_ascii=False)
        args = json.dumps(servidor["args"], ensure_ascii=False)
        resultado += (
            f"[mcp_servers.{nombre}]\n"
            f"command = {command}\n"
            f"args = {args}\n"
            "startup_timeout_sec = 30\n\n"
        )
    resultado = (
        resultado.removesuffix("\n") if resultado.endswith("\n\n") else resultado
    )
    if (
        not existentes
        and "mcp_servers" in esperado
        and "mcp_servers" not in tomllib.loads(resultado)
    ):
        del esperado["mcp_servers"]
    try:
        coincide = tomllib.loads(resultado) == esperado
    except tomllib.TOMLDecodeError:
        coincide = False
    if not coincide:
        raise ValueError(
            "El TOML existente no se puede combinar conservando la configuración ajena."
        )
    return resultado


def verificar_ruta_local(raiz: Path, relativa: str) -> Path:
    ruta = raiz
    for parte in Path(relativa).parts:
        ruta /= parte
        try:
            info = ruta.lstat()
        except FileNotFoundError:
            continue
        atributos = getattr(info, "st_file_attributes", 0)
        if stat.S_ISLNK(info.st_mode) or atributos & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"{relativa} contiene un enlace local no permitido.")
    return ruta


def escribir(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ruta.parent, delete=False
    ) as archivo:
        temporal = Path(archivo.name)
    try:
        temporal.write_text(texto, encoding="utf-8", newline="\n")
        temporal.replace(ruta)
    finally:
        temporal.unlink(missing_ok=True)


def configurar(raiz: Path) -> list[str]:
    servidores = servidores_mcp(raiz)
    cambios = {}
    for relativa in RUTAS:
        try:
            ruta = verificar_ruta_local(raiz, relativa)
            texto = ruta.read_text(encoding="utf-8") if ruta.exists() else ""
            actualizado = (
                actualizar_codex(texto, servidores)
                if ruta.suffix == ".toml"
                else actualizar_json(
                    texto, servidores, gemini=relativa == ".gemini/settings.json"
                )
            )
            if actualizado != texto:
                cambios[ruta] = actualizado
        except (OSError, ValueError):
            raise ValueError(
                f"No se pudo preparar {relativa}. Revisa su acceso y formato."
            ) from None
    for ruta, actualizado in cambios.items():
        escribir(ruta, actualizado)
    return list(servidores)


def main() -> None:
    try:
        nombres = configurar(RAIZ_REPOSITORIO)
    except (OSError, ValueError) as error:
        sys.exit(f"Error al configurar MCP: {error}")
    print(f"Servidores MCP del proyecto: {', '.join(nombres) or 'ninguno'}")
    print(f"Python: {sys.executable}")
    for ruta in RUTAS:
        print(f"Configuración local validada: {ruta}")


if __name__ == "__main__":
    main()
