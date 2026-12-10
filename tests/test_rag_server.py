import asyncio
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from mcp import Client
from mcp.server.mcpserver.exceptions import ToolError

from mcp_servers import rag_server
from rag.buscar import ERROR_LECTURA, SIN_INDICE, ErrorBusqueda
from scripts.probar_mcp import probar


FRAGMENTO = {
    "ruta": "app/demo.py",
    "nombre": "ejemplo",
    "tipo": "python",
    "inicio": 2,
    "fin": 3,
    "distancia": 0.415,
    "fragmento": "def ejemplo():\n    return 'CANARIO-S5'\n",
}


@pytest.mark.parametrize(("opciones", "cantidad", "tipo"), [
    ({}, 4, None),
    ({"cantidad": 1, "tipo": "python"}, 1, "python"),
    ({"cantidad": 8, "tipo": "markdown"}, 8, "markdown"),
])
def test_contrato_mcp_y_delegacion(monkeypatch, opciones, cantidad, tipo):
    llamadas = []

    def buscar(consulta, *, n, tipo):
        llamadas.append((consulta, n, tipo))
        return [FRAGMENTO]

    monkeypatch.setattr(rag_server, "buscar", buscar)

    async def comprobar():
        async with Client(rag_server.server) as cliente:
            herramientas = (await cliente.list_tools()).tools
            assert [h.name for h in herramientas] == ["buscar_codigo"]
            assert herramientas[0].annotations.read_only_hint is True
            propiedades = herramientas[0].input_schema["properties"]
            assert set(propiedades) == {"consulta", "cantidad", "tipo", "modo"}
            assert propiedades["cantidad"]["default"] == 4
            assert propiedades["modo"]["default"] == "semantico"
            assert herramientas[0].output_schema["properties"]["result"]["type"] == "array"
            respuesta = await cliente.call_tool(
                "buscar_codigo", {"consulta": "reglas comerciales", **opciones}
            )
            assert not respuesta.is_error
            assert respuesta.structured_content == {"result": [FRAGMENTO]}

    asyncio.run(comprobar())
    assert llamadas == [("reglas comerciales", cantidad, tipo)]


@pytest.mark.parametrize(("consulta", "opciones", "mensaje"), [
    ("", {}, "debe contener texto"),
    (" \n", {}, "debe contener texto"),
    ("catálogo", {"cantidad": 0}, "entre 1 y 8"),
    ("catálogo", {"cantidad": 9}, "entre 1 y 8"),
    ("catálogo", {"cantidad": True}, "entre 1 y 8"),
    ("catálogo", {"tipo": "sql"}, "debe ser python o markdown"),
    ("catálogo", {"modo": "remoto"}, "debe ser semantico o hibrido"),
])
def test_rechaza_argumentos_sin_consultar(monkeypatch, consulta, opciones, mensaje):
    def no_buscar(*args, **kwargs):
        pytest.fail("La búsqueda debe rechazarse antes de acceder al índice.")

    monkeypatch.setattr(rag_server, "buscar", no_buscar)
    with pytest.raises(ToolError, match=mensaje):
        rag_server.buscar_codigo(consulta, **opciones)


@pytest.mark.parametrize(("error", "mensaje"), [
    (ErrorBusqueda(SIN_INDICE), SIN_INDICE),
    (ErrorBusqueda("dato interno de prueba"), ERROR_LECTURA),
    (ValueError("dato interno de prueba"), ERROR_LECTURA),
    (OSError("dato interno de prueba"), ERROR_LECTURA),
])
def test_convierte_errores_sin_exponer_detalles(monkeypatch, error, mensaje):
    def fallar(*args, **kwargs):
        raise error

    monkeypatch.setattr(rag_server, "buscar", fallar)

    async def comprobar():
        async with Client(rag_server.server) as cliente:
            respuesta = await cliente.call_tool("buscar_codigo", {"consulta": "catálogo"})
            assert respuesta.is_error
            assert mensaje in respuesta.content[0].text
            assert "dato interno" not in respuesta.content[0].text

    asyncio.run(comprobar())


def test_mcp_propaga_modo_hibrido_y_conserva_distancia_nula(monkeypatch):
    esperado = {**FRAGMENTO, "distancia": None}

    def hibrido(consulta, *, n, tipo):
        assert (consulta, n, tipo) == ("renderizar cuadro", 8, "python")
        return [esperado]

    def no_semantico(*args, **kwargs):
        pytest.fail("El modo híbrido debe llamar a buscar_hibrido.")

    monkeypatch.setattr(rag_server, "buscar_hibrido", hibrido)
    monkeypatch.setattr(rag_server, "buscar", no_semantico)

    async def comprobar():
        async with Client(rag_server.server) as cliente:
            respuesta = await cliente.call_tool("buscar_codigo", {
                "consulta": "renderizar cuadro", "cantidad": 8, "tipo": "python", "modo": "hibrido",
            })
            assert not respuesta.is_error
            assert respuesta.structured_content == {"result": [esperado]}

    asyncio.run(comprobar())


@pytest.fixture
def servidor_temporal(tmp_path_factory):
    destino = tmp_path_factory.mktemp("mcp")
    raiz = Path(rag_server.__file__).resolve().parents[1]
    for relativa in ("mcp_servers/rag_server.py", "rag/__init__.py", "rag/buscar.py"):
        copia = destino / relativa
        copia.parent.mkdir(exist_ok=True)
        shutil.copyfile(raiz / relativa, copia)
    return destino / "mcp_servers/rag_server.py"


def test_stdio_con_cliente_existente_y_sin_indice(servidor_temporal, capsys):
    codigo = asyncio.run(
        probar(str(servidor_temporal), "buscar_codigo", {"consulta": "catálogo", "cantidad": 2})
    )
    salida = capsys.readouterr().out
    assert codigo == 1
    assert "Herramientas disponibles:\n- buscar_codigo\n" in salida
    assert "Error de herramienta: sí" in salida
    assert SIN_INDICE in salida
    assert not (servidor_temporal.parents[1] / ".chroma").exists()


def test_stdio_separa_json_rpc_y_diagnostico(servidor_temporal):
    inicio = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "pytest", "version": "1"},
        },
    }
    proceso = subprocess.run(
        [sys.executable, str(servidor_temporal)],
        input=json.dumps(inicio) + "\n", text=True, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True, timeout=30, check=True,
    )
    mensajes = [json.loads(linea) for linea in proceso.stdout.splitlines()]
    assert len(mensajes) == 1
    assert mensajes[0]["jsonrpc"] == "2.0"
    assert mensajes[0]["id"] == 1
    assert mensajes[0]["result"]["serverInfo"]["name"] == "cotizaflow-contexto"
    assert "Iniciando cotizaflow-contexto" in proceso.stderr
    assert "STDIO" in proceso.stderr
