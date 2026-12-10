import sqlite3
import sys
from contextlib import closing

import pytest

from rag import buscar as modulo
from rag.buscar import ERROR_LECTURA, SIN_INDICE, ErrorBusqueda, buscar, buscar_hibrido


class ColeccionDePrueba:
    def __init__(self, distancias, tipos=None):
        self.distancias = distancias
        self.tipos = ["python"] * len(distancias) if tipos is None else tipos
        self.consultas = []
        self.filtros = []

    def count(self):
        return len(self.distancias)

    def coincidencias(self, where):
        return [i for i, tipo in enumerate(self.tipos, 1) if where is None or tipo == where["tipo"]]

    def get(self, *, where, limit, include):
        self.filtros.append((where, limit, include))
        return {"ids": [str(i) for i in self.coincidencias(where)[:limit]]}

    def query(self, *, query_texts, n_results, include, **opciones):
        self.consultas.append((query_texts, n_results, include))
        where = opciones.get("where")
        indices = self.coincidencias(where)[:n_results]
        self.filtros.append(opciones)
        metadatos = [
            {"ruta": "app/demo.py", "nombre": f"f{i}", "tipo": self.tipos[i - 1],
             "inicio": i, "fin": i}
            for i in indices
        ]
        documentos = [
            f"# app/demo.py · f{i}\n\t# texto de f{i}\r\n"
            for i in indices
        ]
        return {
            "ids": [[f"app/demo.py:{i}" for i in indices]],
            "distances": [[self.distancias[i - 1] for i in indices]],
            "metadatas": [metadatos],
            "documents": [documentos],
        }


def test_buscar_conserva_metadatos_y_texto_y_ordena_antes_de_redondear(monkeypatch):
    coleccion = ColeccionDePrueba([0.41244, 0.41238, 0.54391, 0.7])
    monkeypatch.setattr(modulo, "_abrir_coleccion", lambda: coleccion)

    resultados = buscar("cálculo comercial")
    assert coleccion.consultas == [
        (["cálculo comercial"], 3, ["metadatas", "documents", "distances"])
    ]
    assert coleccion.filtros == [{}]
    assert [r["nombre"] for r in resultados] == ["f2", "f1", "f3"]
    assert [r["distancia"] for r in resultados] == [0.412, 0.412, 0.544]
    assert resultados[0] == {
        "ruta": "app/demo.py", "nombre": "f2", "tipo": "python", "inicio": 2, "fin": 2,
        "distancia": 0.412, "fragmento": "\t# texto de f2\r\n",
    }


@pytest.mark.parametrize("consulta", ["", " \t\n", None])
def test_buscar_rechaza_consultas_vacias(consulta):
    with pytest.raises(ValueError, match="contener texto"):
        buscar(consulta)


@pytest.mark.parametrize("n", [0, -1, 21, 1.5, True, "3"])
def test_buscar_rechaza_cantidades_invalidas(n):
    with pytest.raises(ValueError, match="entero entre 1 y 20"):
        buscar("cotizaciones", n)


@pytest.mark.parametrize("distancias", [[], [0.1]])
def test_buscar_ajusta_cantidad_a_la_coleccion(monkeypatch, distancias):
    coleccion = ColeccionDePrueba(distancias)
    monkeypatch.setattr(modulo, "_abrir_coleccion", lambda: coleccion)
    assert len(buscar("catálogo", n=20)) == len(distancias)
    assert [consulta[1] for consulta in coleccion.consultas] == ([1] if distancias else [])


@pytest.mark.parametrize(("tipo", "n", "nombres"), [
    ("python", 20, ["f3", "f1"]),
    ("markdown", 20, ["f2"]),
    ("python", 1, ["f1"]),
])
def test_buscar_filtra_por_tipo_y_limita_cantidad(monkeypatch, tipo, n, nombres):
    coleccion = ColeccionDePrueba([0.4, 0.1, 0.3], ["python", "markdown", "python"])
    monkeypatch.setattr(modulo, "_abrir_coleccion", lambda: coleccion)
    resultados = buscar("catálogo", n=n, tipo=tipo)
    assert [r["nombre"] for r in resultados] == nombres
    assert all(r["tipo"] == tipo for r in resultados)
    assert coleccion.consultas[0][1] == len(nombres)
    assert coleccion.filtros == [({"tipo": tipo}, n, []), {"where": {"tipo": tipo}}]


def test_buscar_no_consulta_si_el_tipo_no_tiene_coincidencias(monkeypatch):
    coleccion = ColeccionDePrueba([0.1])
    monkeypatch.setattr(modulo, "_abrir_coleccion", lambda: coleccion)
    assert buscar("catálogo", tipo="markdown") == []
    assert coleccion.consultas == []


@pytest.mark.parametrize("tipo", ["", "Python", "sql", False])
def test_buscar_rechaza_tipos_invalidos(tipo):
    with pytest.raises(ValueError, match="debe ser python o markdown"):
        buscar("catálogo", tipo=tipo)


def test_buscar_no_crea_indice_ausente(monkeypatch, tmp_path):
    destino = tmp_path / ".chroma"
    monkeypatch.setattr(modulo, "INDICE", destino)
    with pytest.raises(ErrorBusqueda) as error:
        buscar("catálogo")
    assert str(error.value) == SIN_INDICE
    assert not destino.exists()


@pytest.mark.parametrize("contenido", [b"", b"SQLite corrupto de prueba"])
def test_buscar_distingue_indice_ilegible_y_no_lo_reconstruye(monkeypatch, tmp_path, contenido):
    monkeypatch.setattr(modulo, "INDICE", tmp_path)
    archivo = tmp_path / "chroma.sqlite3"
    archivo.write_bytes(contenido)
    with pytest.raises(ErrorBusqueda) as error:
        buscar("catálogo")
    assert str(error.value) == ERROR_LECTURA
    assert archivo.read_bytes() == contenido


def test_buscar_informa_coleccion_inexistente(monkeypatch, tmp_path):
    chromadb = pytest.importorskip("chromadb")
    with closing(sqlite3.connect(tmp_path / "chroma.sqlite3")) as db:
        db.execute("CREATE TABLE collections (id TEXT)")
    monkeypatch.setattr(modulo, "INDICE", tmp_path)

    class ClienteSinColeccion:
        def get_collection(self, name, *, embedding_function):
            assert name == "codigo"
            assert embedding_function.name() == "default"
            raise chromadb.errors.NotFoundError("Detalle de prueba")

    def cliente(*, path, settings):
        assert path == str(tmp_path)
        assert settings.migrations == "validate"
        assert settings.anonymized_telemetry is False
        return ClienteSinColeccion()

    monkeypatch.setattr(chromadb, "PersistentClient", cliente)
    with pytest.raises(ErrorBusqueda) as error:
        buscar("catálogo")
    assert str(error.value) == SIN_INDICE


def test_salida_de_terminal(monkeypatch, capsys):
    coleccion = ColeccionDePrueba([0.4122, 0.1])
    monkeypatch.setattr(modulo, "_abrir_coleccion", lambda: coleccion)
    monkeypatch.setattr(sys, "argv", ["buscar.py", "pregunta"])
    assert modulo.main() == 0
    captura = capsys.readouterr()
    assert captura.out.splitlines() == [
        "0.100  app/demo.py:2-2  (f2)",
        "0.412  app/demo.py:1-1  (f1)",
    ]
    assert not captura.err


@pytest.mark.parametrize(("tipo", "distancia", "linea"), [
    ("python", "0.412", 1), ("markdown", "0.100", 2),
])
def test_terminal_filtra_por_tipo(monkeypatch, capsys, tipo, distancia, linea):
    coleccion = ColeccionDePrueba([0.4122, 0.1], ["python", "markdown"])
    monkeypatch.setattr(modulo, "_abrir_coleccion", lambda: coleccion)
    monkeypatch.setattr(sys, "argv", ["buscar.py", "--tipo", tipo, "pregunta"])
    assert modulo.main() == 0
    assert capsys.readouterr().out == f"{distancia}  app/demo.py:{linea}-{linea}  (f{linea})\n"


def test_hibrido_fusiona_por_id_y_desempata_de_forma_determinista(monkeypatch):
    entradas = [
        ("app/renderizador.py:1", "renderizar_cuadro", "python", "texto original\r\n"),
        ("app/plantilla.py:1", "renderizar_panel", "python", "renderizar\n"),
        ("docs/manual.md:1", "Panel", "markdown", "renderizar cuadro\n"),
        ("app/otro.py:1", "distinto", "python", "sin coincidencias\n"),
    ]
    distancias = {
        "app/plantilla.py:1": 0.4,
        "app/otro.py:1": 0.1,
        "docs/manual.md:1": 0.4,
    }

    class Coleccion:
        def get(self, *, include, where=None):
            assert include == ["metadatas", "documents"]
            elegidas = [e for e in entradas if where is None or e[2] == where["tipo"]]
            return serializar(elegidas)

        def query(self, *, query_texts, n_results, include, where=None):
            assert query_texts == ["renderizador renderizar cuadro"]
            elegidas = [
                e for e in entradas if e[0] in distancias and (where is None or e[2] == where["tipo"])
            ]
            assert n_results == (4 if where is None else 3)
            datos = {k: [v] for k, v in serializar(elegidas).items()}
            datos["distances"] = [[distancias[e[0]] for e in elegidas]]
            return datos

    def serializar(elegidas):
        return {
            "ids": [e[0] for e in elegidas],
            "metadatas": [
                {"ruta": clave.split(":")[0], "nombre": nombre, "tipo": tipo, "inicio": 1, "fin": 1}
                for clave, nombre, tipo, _ in elegidas
            ],
            "documents": [
                f"# {clave.split(':')[0]} · {nombre}\n{texto}"
                for clave, nombre, _, texto in elegidas
            ],
        }

    monkeypatch.setattr(modulo, "_abrir_coleccion", Coleccion)
    pregunta = "renderizador renderizar cuadro"
    resultados = buscar_hibrido(pregunta, n=4)
    assert {r["nombre"] for r in resultados[:2]} == {"renderizar_panel", "Panel"}
    assert len({r["ruta"] for r in resultados}) == len(resultados) == 4
    entradas.reverse()
    assert buscar_hibrido(pregunta, n=4) == resultados
    filtrados = buscar_hibrido(pregunta, n=3, tipo="python")
    assert [r["nombre"] for r in filtrados] == [
        "renderizar_panel", "distinto", "renderizar_cuadro",
    ]
    assert filtrados[2]["distancia"] is None
    assert filtrados[2]["fragmento"] == "texto original\r\n"


def test_cli_hibrido_y_modo_invalido(monkeypatch, capsys):
    def hibrido(consulta, n, tipo):
        assert (consulta, n, tipo) == ("renderizar cuadro", 3, "python")
        return [{"distancia": None, "ruta": "app/demo.py", "inicio": 1, "fin": 2, "nombre": "demo"}]

    monkeypatch.setattr(modulo, "buscar_hibrido", hibrido)
    monkeypatch.setattr(
        sys, "argv", ["buscar.py", "--modo", "hibrido", "--tipo", "python", "renderizar cuadro"]
    )
    assert modulo.main() == 0
    assert capsys.readouterr().out == "léxico  app/demo.py:1-2  (demo)\n"
    monkeypatch.setattr(sys, "argv", ["buscar.py", "--modo", "remoto", "renderizar cuadro"])
    with pytest.raises(SystemExit) as error:
        modulo.main()
    assert error.value.code == 2
