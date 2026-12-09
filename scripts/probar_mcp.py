"""Cliente de prueba de un servidor MCP por STDIO o Streamable HTTP."""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters


def argumentos_tool(pares: list[str]) -> dict:
    argumentos = {}
    for par in pares:
        clave, separador, valor = par.partition("=")
        if not separador or not clave or clave in argumentos:
            raise ValueError("Usa argumentos clave=valor con claves únicas.")
        try:
            argumentos[clave] = json.loads(valor)
        except json.JSONDecodeError:
            argumentos[clave] = valor
    return argumentos


async def probar(origen: str, herramienta: str | None, argumentos: dict) -> int:
    if origen.startswith(("http://", "https://")):
        destino = origen
    else:
        archivo = Path(origen).resolve()
        if not archivo.is_file():
            raise ValueError("El archivo del servidor MCP no existe.")
        env = {k: os.environ[k] for k in ("FS_RAIZ",) if k in os.environ}
        destino = StdioServerParameters(
            command=sys.executable, args=[str(archivo)], env=env
        )

    async with Client(destino, read_timeout_seconds=15) as client:
        disponibles = await client.list_tools()
        print("Herramientas disponibles:")
        for tool in disponibles.tools:
            print(f"- {tool.name}")
        if herramienta is None:
            return 0
        respuesta = await client.call_tool(herramienta, argumentos)
        print(f"Error de herramienta: {'sí' if respuesta.is_error else 'no'}")
        for bloque in respuesta.content:
            if bloque.type == "text":
                print(bloque.text)
            else:
                print(bloque.model_dump_json(exclude_none=True))
        if respuesta.structured_content is not None:
            print("Contenido estructurado:")
            print(
                json.dumps(respuesta.structured_content, ensure_ascii=False, indent=2)
            )
        return int(bool(respuesta.is_error))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("servidor", help="Ruta del script Python o URL Streamable HTTP")
    parser.add_argument("herramienta", nargs="?")
    parser.add_argument("argumentos", nargs="*", metavar="clave=valor")
    args = parser.parse_args()
    try:
        codigo = asyncio.run(
            probar(args.servidor, args.herramienta, argumentos_tool(args.argumentos))
        )
    except Exception as error:
        parser.exit(2, f"Error del cliente MCP: {error}\n")
    raise SystemExit(codigo)


if __name__ == "__main__":
    main()
