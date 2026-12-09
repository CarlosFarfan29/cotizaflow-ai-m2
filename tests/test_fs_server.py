import asyncio
import os
import sys

import pytest
from mcp import Client
from mcp.server.mcpserver.exceptions import ToolError

from mcp_servers.fs_server import MAX_BYTES, leer_archivo, listar_archivos, server
from scripts.probar_mcp import argumentos_tool


@pytest.fixture
def repo_temporal(tmp_path, monkeypatch):
    raiz = tmp_path / "repo"
    raiz.mkdir()
    textos = {
        "AGENTS.md": "Instrucciones ficticias para agentes.\n",
        "docs/adr/0001-stack.md": "# Decisión ficticia\n",
        ".env": "CLAVE=FICTICIA",
        ".env.example": "CLAVE=EJEMPLO",
        ".git/config": "configuración ficticia",
        "data/cotizaflow.sqlite3": "base ficticia",
        ".agents/mcp_config.json": "{}",
        ".codex/config.toml": "ficticio = true",
        ".gemini/settings.json": "{}",
        ".mcp.json": "{}",
        ".venv/placeholder.txt": "entorno ficticio",
        ".chroma/index.txt": "índice ficticio",
        "logs/run.log": "registro ficticio",
        "__pycache__/placeholder.txt": "caché ficticia",
        ".streamlit/secrets.toml": "clave = 'ficticia'",
        "docs/backup.sqlite3-wal": "registro ficticio",
        "docs/secrets.json": "{}",
    }
    for nombre, texto in textos.items():
        ruta = raiz / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8", newline="\n")
    monkeypatch.setenv("FS_RAIZ", str(raiz))
    return raiz


def test_leer_y_listar_archivos_autorizados(repo_temporal):
    assert leer_archivo("AGENTS.md") == "Instrucciones ficticias para agentes.\n"
    assert listar_archivos("docs/adr") == ["0001-stack.md"]
    assert listar_archivos("docs\\adr") == ["0001-stack.md"]
    assert listar_archivos() == ["AGENTS.md", "docs/"]
    assert listar_archivos("docs") == ["adr/"]


@pytest.mark.parametrize(
    "ruta",
    [
        "../x",
        "docs/../../x",
        "docs\\..\\..\\x",
        "/tmp/x",
        r"C:\x",
        r"C:x",
        r"\\host\share\x",
        ".env",
        ".ENV.EXAMPLE",
        ".git/config",
        "data/cotizaflow.sqlite3",
        ".agents/mcp_config.json",
        ".codex/config.toml",
        ".gemini/settings.json",
        ".mcp.json",
        ".streamlit/secrets.toml",
        "docs/secrets.json",
        "docs/backup.sqlite3-wal",
        ".venv/placeholder.txt",
        ".chroma/index.txt",
        "logs/run.log",
        "__pycache__/placeholder.txt",
        "AGENTS.md:otro",
        ".git./config",
        "CON",
    ],
)
def test_rechazar_rutas_en_ambas_herramientas(repo_temporal, ruta):
    for herramienta in (leer_archivo, listar_archivos):
        with pytest.raises(ToolError) as error:
            herramienta(ruta)
        assert str(repo_temporal) not in str(error.value)


def test_limites_y_texto_utf8(repo_temporal):
    (repo_temporal / "exacto.txt").write_bytes(b"a" * MAX_BYTES)
    (repo_temporal / "largo.txt").write_bytes("é".encode() * (MAX_BYTES // 2 + 1))
    (repo_temporal / "binario.txt").write_bytes(b"\xff\x00")
    assert len(leer_archivo("exacto.txt")) == MAX_BYTES
    with pytest.raises(ToolError, match="límite"):
        leer_archivo("largo.txt")
    with pytest.raises(ToolError, match="UTF-8"):
        leer_archivo("binario.txt")
    with pytest.raises(ToolError, match="no existe"):
        leer_archivo("ausente.txt")
    with pytest.raises(ToolError, match="archivo regular"):
        leer_archivo("docs")
    with pytest.raises(ToolError, match="no es una carpeta"):
        listar_archivos("AGENTS.md")


def test_rechaza_enlace_simbolico_a_directorio_externo(repo_temporal):
    exterior = repo_temporal.parent / "exterior"
    exterior.mkdir()
    (exterior / "ficticio.txt").write_text("ficticio", encoding="utf-8")
    try:
        (repo_temporal / "enlace").symlink_to(exterior, target_is_directory=True)
    except OSError as error:
        if sys.platform == "win32" and error.winerror == 1314:
            pytest.skip("Windows requiere privilegios para crear enlaces simbólicos.")
        raise
    assert "enlace/" not in listar_archivos()
    with pytest.raises(ToolError, match="enlaces"):
        leer_archivo("enlace/ficticio.txt")


@pytest.mark.skipif(
    sys.platform != "win32", reason="Las junctions son específicas de Windows."
)
def test_rechaza_junction_a_directorio_externo(repo_temporal):
    import _winapi

    exterior = repo_temporal.parent / "exterior"
    exterior.mkdir()
    (exterior / "ficticio.txt").write_text("ficticio", encoding="utf-8")
    junction = repo_temporal / "junction"
    _winapi.CreateJunction(str(exterior), str(junction))
    assert "junction/" not in listar_archivos()
    with pytest.raises(ToolError, match="puntos de reanálisis"):
        leer_archivo("junction/ficticio.txt")


def test_rechaza_enlaces_duros(repo_temporal):
    os.link(repo_temporal / ".env", repo_temporal / "alias.txt")
    assert "alias.txt" not in listar_archivos()
    with pytest.raises(ToolError, match="enlaces adicionales"):
        leer_archivo("alias.txt")


def test_raiz_predeterminada_no_depende_del_directorio_actual(tmp_path, monkeypatch):
    monkeypatch.delenv("FS_RAIZ", raising=False)
    monkeypatch.chdir(tmp_path)
    assert "AGENTS.md" in listar_archivos()


def test_contrato_mcp_de_solo_lectura(repo_temporal):
    async def comprobar():
        async with Client(server) as client:
            herramientas = (await client.list_tools()).tools
            assert {tool.name for tool in herramientas} == {
                "listar_archivos",
                "leer_archivo",
            }
            lectura = await client.call_tool("leer_archivo", {"ruta": "AGENTS.md"})
            assert not lectura.is_error
            assert "Instrucciones ficticias" in lectura.content[0].text
            bloqueado = await client.call_tool("leer_archivo", {"ruta": ".env"})
            assert bloqueado.is_error
            assert "protegida" in bloqueado.content[0].text
            assert "FICTICIA" not in bloqueado.content[0].text

    asyncio.run(comprobar())


def test_argumentos_del_cliente():
    assert argumentos_tool(
        ["ruta=docs/adr", "n=4", "activo=true", 'tags=["a"]', "texto=a=b"]
    ) == {"ruta": "docs/adr", "n": 4, "activo": True, "tags": ["a"], "texto": "a=b"}
    with pytest.raises(ValueError, match="claves únicas"):
        argumentos_tool(["ruta=uno", "ruta=dos"])
