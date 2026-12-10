import asyncio
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from mcp import Client
from mcp.server.mcpserver.exceptions import ToolError

from app.contratos import LineaCrear
from app.db import connect_db
from app.main import create_app
from mcp_servers import db_server
from scripts.crear_db import initialize_db


@pytest.fixture
def entorno_mcp(tmp_path, monkeypatch):
    ruta = tmp_path / "base demo # café.sqlite3"
    auditoria = tmp_path / "logs" / "auditoria.jsonl"
    initialize_db(ruta)
    monkeypatch.setenv("COTIZAFLOW_DB_PATH", str(ruta))
    monkeypatch.setenv("COTIZAFLOW_AUDIT_PATH", str(auditoria))
    monkeypatch.setenv("COTIZAFLOW_API_URL", "http://127.0.0.1:8000")
    return ruta, auditoria


def _eventos(ruta):
    return [
        json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines()
    ]


def test_listar_tablas_existentes_y_describir_columna(entorno_mcp):
    ruta, _ = entorno_mcp
    with connect_db(ruta) as db, db:
        db.execute("CREATE TABLE interna_demo (id INTEGER PRIMARY KEY AUTOINCREMENT)")
    assert db_server.listar_tablas() == [
        "commercial_requests",
        "products",
        "quotation_lines",
        "quotations",
        "tenants",
    ]
    columnas = db_server.describir_tabla("products")
    assert columnas[0] == {
        "nombre": "id",
        "tipo": "INTEGER",
        "obligatoria": True,
        "clave_primaria": 1,
    }
    assert "precio_unitario_centavos" in {columna["nombre"] for columna in columnas}


@pytest.mark.parametrize(
    "tabla", ["inexistente", "sqlite_schema", "products; DROP TABLE products"]
)
def test_describir_rechaza_tablas_no_autorizadas(entorno_mcp, tabla):
    with pytest.raises(ToolError, match="no está autorizada o no existe"):
        db_server.describir_tabla(tabla)
    (evento,) = _eventos(entorno_mcp[1])
    assert evento["entrada"] == {"tabla": "[tabla no autorizada]"}
    assert evento["resultado"]["estado"] == "bloqueado"


def test_listado_excluye_tabla_autorizada_ausente(entorno_mcp):
    ruta, _ = entorno_mcp
    with connect_db(ruta) as db, db:
        db.execute("DROP TABLE quotation_lines")
    assert "quotation_lines" not in db_server.listar_tablas()
    with pytest.raises(ToolError, match="no existe"):
        db_server.describir_tabla("quotation_lines")


def test_select_y_with_de_lectura(entorno_mcp):
    consulta = db_server.consulta_sql("SELECT count(*) AS total FROM products")
    assert consulta == {"columnas": ["total"], "filas": [[3]], "truncado": False}
    otra = db_server.consulta_sql(
        "-- Catálogo de prueba\n"
        "WITH x AS (SELECT sku FROM products) SELECT sku FROM x ORDER BY sku; -- cierre"
    )
    assert otra["filas"] == [["ADA-001"], ["CAB-001"], ["SOP-001"]]
    assert db_server.consulta_sql("SELECT ';' AS valor, 1 AS valor")["filas"] == [
        [";", 1]
    ]


@pytest.mark.parametrize(
    ("sql", "mensaje", "codigo"),
    [
        (" -- comentario\n /* otro */", "vacía", "validacion_sql"),
        ("DROP TABLE products", "SELECT o WITH", "validacion_sql"),
        ("SELECT 1; DROP TABLE products", "sentencias múltiples", "validacion_sql"),
        (
            "WITH x AS (SELECT 1) DELETE FROM products",
            "SQLite bloqueó",
            "sqlite_autorizador",
        ),
        ("ATTACH DATABASE ':memory:' AS externo", "SELECT o WITH", "validacion_sql"),
        ("PRAGMA journal_mode", "SELECT o WITH", "validacion_sql"),
        (
            "SELECT * FROM pragma_table_info('products')",
            "SQLite bloqueó",
            "sqlite_autorizador",
        ),
        ("SELECT load_extension('ejemplo')", "SQLite bloqueó", "sqlite_autorizador"),
        ("SELECT name FROM sqlite_schema", "SQLite bloqueó", "sqlite_autorizador"),
        ("SELECT * FROM temp.products", "operación de lectura", "SQLITE_ERROR"),
    ],
)
def test_consultas_rechazadas_o_invalidas(entorno_mcp, sql, mensaje, codigo):
    with pytest.raises(ToolError, match=mensaje):
        db_server.consulta_sql(sql)
    (evento,) = _eventos(entorno_mcp[1])
    assert evento["resultado"]["codigo"] == codigo
    assert evento["resultado"]["estado"] == (
        "fallido" if codigo == "SQLITE_ERROR" else "bloqueado"
    )
    assert "products" in db_server.listar_tablas()


def test_modo_ro_impide_escribir_sin_autorizador(entorno_mcp):
    ruta, _ = entorno_mcp
    with db_server._conexion_lectura(ruta) as db:
        db.execute("PRAGMA query_only = OFF")
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            db.execute("UPDATE products SET activo = 0")
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        db.execute("SELECT 1")
    assert db_server.consulta_sql("SELECT sum(activo) FROM products")["filas"] == [[2]]


def test_base_ausente_no_se_crea_y_error_auditado(entorno_mcp, tmp_path, monkeypatch):
    ausente = tmp_path / "ausente.sqlite3"
    monkeypatch.setenv("COTIZAFLOW_DB_PATH", str(ausente))
    with pytest.raises(ToolError, match="operación de lectura"):
        db_server.listar_tablas()
    assert not ausente.exists()
    (evento,) = _eventos(entorno_mcp[1])
    assert evento["resultado"] == {"estado": "fallido", "codigo": "SQLITE_CANTOPEN"}


def test_limite_e_interrupcion(entorno_mcp):
    sql = "SELECT a.id FROM products a, products b, products c, products d"
    resultado = db_server.consulta_sql(sql)
    assert len(resultado["filas"]) == 50
    assert resultado["truncado"] is True
    assert db_server.consulta_sql(sql + " LIMIT 50")["truncado"] is False
    costosa = "SELECT count(*) FROM " + ", ".join(f"products p{i}" for i in range(14))
    with pytest.raises(ToolError, match="presupuesto"):
        db_server.consulta_sql(costosa)
    assert _eventos(entorno_mcp[1])[-1]["resultado"] == {
        "estado": "bloqueado",
        "codigo": "presupuesto_sql",
    }


def test_auditoria_minimiza_y_conserva_resultados_concurrentes(entorno_mcp):
    _, auditoria = entorno_mcp
    with ThreadPoolExecutor(max_workers=8) as ejecutor:
        resultados = list(
            ejecutor.map(
                db_server.consulta_sql,
                [
                    "SELECT 'credencial-ficticia' AS alias_privado /* comentario-secreto */"
                ]
                * 24,
            )
        )
    eventos = _eventos(auditoria)
    assert len(eventos) == len(resultados) == 24
    assert all(evento["fecha_hora"].endswith("+00:00") for evento in eventos)
    assert all(evento["herramienta"] == "consulta_sql" for evento in eventos)
    assert all(evento["entrada"] == {"sql": "SELECT ? AS ?"} for evento in eventos)
    assert all(
        evento["resultado"] == {"estado": "exitoso", "filas": 1, "truncado": False}
        for evento in eventos
    )


def test_contrato_mcp_en_memoria_resource_y_prompt(entorno_mcp):
    async def comprobar():
        async with Client(db_server.server) as mcp:
            herramientas = {tool.name: tool for tool in (await mcp.list_tools()).tools}
            assert set(herramientas) == {
                "listar_tablas",
                "describir_tabla",
                "consulta_sql",
                "crear_cotizacion",
            }
            assert set(herramientas["crear_cotizacion"].input_schema["properties"]) == {
                "solicitud_id",
                "lineas",
            }
            respuesta = await mcp.call_tool("consulta_sql", {"sql": "SELECT 1"})
            assert not respuesta.is_error
            assert respuesta.structured_content["filas"] == [[1]]
            bloqueada = await mcp.call_tool(
                "consulta_sql", {"sql": "DELETE FROM products"}
            )
            assert bloqueada.is_error
            assert "SELECT o WITH" in bloqueada.content[0].text
            recursos = await mcp.list_resources()
            assert [str(item.uri) for item in recursos.resources] == [
                "esquema://cotizaflow"
            ]
            esquema = await mcp.read_resource("esquema://cotizaflow")
            assert esquema.contents[0].text == db_server.ESQUEMA.read_text(
                encoding="utf-8"
            )
            prompts = await mcp.list_prompts()
            assert [item.name for item in prompts.prompts] == ["analizar_cotizaciones"]
            prompt = await mcp.get_prompt("analizar_cotizaciones")
            texto = prompt.messages[0].content.text
            for fragmento in (
                "productos más cotizados",
                "esquema://cotizaflow",
                "consulta_sql",
                "SQL utilizado",
                "tres conclusiones",
                "no confiable",
                "ingresos efectivos",
            ):
                assert fragmento in texto
            prompt = await mcp.get_prompt(
                "analizar_cotizaciones", {"enfoque": "cantidades"}
            )
            assert "cantidades" in prompt.messages[0].content.text

    asyncio.run(comprobar())


def test_creacion_y_rechazos_reales_mediante_fastapi(entorno_mcp, monkeypatch):
    ruta, auditoria = entorno_mcp
    api = create_app(ruta)
    transporte = httpx.ASGITransport(app=api)
    solicitudes = []

    async def capturar(request):
        solicitudes.append(
            (request.method, request.url.path, json.loads(request.content))
        )

    def cliente(url):
        return httpx.AsyncClient(
            base_url=url, transport=transporte, event_hooks={"request": [capturar]}
        )

    monkeypatch.setattr(db_server, "_cliente_api", cliente)

    async def comprobar():
        async with httpx.AsyncClient(
            base_url="http://127.0.0.1:8000", transport=transporte
        ) as api_http:
            respuesta = await api_http.post(
                "/solicitudes", json={"descripcion": "Solicitud ficticia"}
            )
            assert respuesta.status_code == 201
            solicitud_id = respuesta.json()["id"]
            productos = {
                p["sku"]: p["id"]
                for p in (await api_http.get("/productos")).json()["items"]
            }
            lineas = [
                {"producto_id": productos["SOP-001"], "cantidad": 2},
                {"producto_id": productos["CAB-001"], "cantidad": 3},
            ]
            async with Client(db_server.server) as mcp:
                resultado = await mcp.call_tool(
                    "crear_cotizacion", {"solicitud_id": solicitud_id, "lineas": lineas}
                )
                assert not resultado.is_error, resultado.content
                creada = resultado.structured_content
                assert creada["estado"] == "borrador"
                assert creada["subtotal_centavos"] == 32_500
                assert (
                    await api_http.get(f"/cotizaciones/{creada['id']}")
                ).json() == creada
                for id_solicitud, items, codigo in (
                    (
                        solicitud_id,
                        [{"producto_id": productos["ADA-001"], "cantidad": 1}],
                        409,
                    ),
                    (solicitud_id + 1, lineas, 404),
                    (solicitud_id, [lineas[0], lineas[0]], 422),
                ):
                    respuesta = await mcp.call_tool(
                        "crear_cotizacion",
                        {"solicitud_id": id_solicitud, "lineas": items},
                    )
                    assert (
                        respuesta.is_error
                        and f"HTTP {codigo}" in respuesta.content[0].text
                    )
            assert len((await api_http.get("/cotizaciones")).json()["items"]) == 1
            assert solicitudes[0] == (
                "POST",
                "/cotizaciones",
                {"solicitud_id": solicitud_id, "lineas": lineas},
            )

    asyncio.run(comprobar())
    assert len(solicitudes) == 4
    eventos = _eventos(auditoria)
    assert [evento["resultado"]["http"] for evento in eventos] == [201, 409, 404, 422]
    assert [evento["resultado"]["estado"] for evento in eventos] == [
        "exitoso",
        *["bloqueado"] * 3,
    ]
    assert eventos[0]["entrada"] == {"solicitud_id": 1, "cantidad_lineas": 2}


def test_api_no_disponible_y_sin_reintentos(entorno_mcp, monkeypatch):
    solicitudes = []

    def rechazar(request):
        solicitudes.append(request)
        raise httpx.ConnectError("Sin conexión", request=request)

    def cliente(url):
        return httpx.AsyncClient(base_url=url, transport=httpx.MockTransport(rechazar))

    monkeypatch.setattr(db_server, "_cliente_api", cliente)
    with pytest.raises(ToolError, match="API local .* no está disponible"):
        asyncio.run(
            db_server.crear_cotizacion(1, [LineaCrear(producto_id=1, cantidad=1)])
        )
    assert len(solicitudes) == 1
    assert _eventos(entorno_mcp[1])[0]["resultado"] == {
        "estado": "fallido",
        "codigo": "api_no_disponible",
    }


def test_api_externa_se_bloquea_antes_del_post(entorno_mcp, monkeypatch):
    monkeypatch.setenv("COTIZAFLOW_API_URL", "https://example.invalid")
    with pytest.raises(ToolError, match="bucle invertido"):
        asyncio.run(
            db_server.crear_cotizacion(1, [LineaCrear(producto_id=1, cantidad=1)])
        )
    assert _eventos(entorno_mcp[1])[0]["resultado"]["estado"] == "bloqueado"
