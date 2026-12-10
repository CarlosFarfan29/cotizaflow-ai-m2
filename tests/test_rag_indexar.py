import os
import subprocess

import pytest

from rag import indexar as modulo_indexar
from rag.indexar import ErrorIndexacion, fragmentos_markdown, fragmentos_python, indexar, recorrer


@pytest.fixture
def repo(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("r")
    subprocess.run(["git", "-c", "core.longpaths=true", "init", "-q", str(raiz)], check=True)
    return raiz


def escribir(raiz, relativa, texto):
    ruta = raiz / relativa
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(texto.encode("utf-8"))
    return ruta


def test_python_con_decoradores_clases_y_funciones_asincronas(tmp_path):
    fuente = (
        "# cabecera\r\n\r\n@(\r\n    registrar\r\n)\r\n"
        "async def tarea():\r\n    return 1\r\n\r\n"
        "@otra\r\nclass Servicio:\r\n    def metodo(self):\r\n        pass\r\n\r\n"
        "def sincrona():\r\n    pass"
    )
    ruta = escribir(tmp_path, "app/demo.py", fuente)
    fragmentos = list(fragmentos_python(ruta, raiz=tmp_path))
    assert [(f.nombre, f.inicio, f.fin) for f in fragmentos] == [
        ("tarea", 3, 7), ("Servicio", 9, 12), ("sincrona", 14, 15)
    ]
    lineas = fuente.splitlines(keepends=True)
    assert [f.texto for f in fragmentos] == [
        "".join(lineas[2:7]), "".join(lineas[8:12]), "".join(lineas[13:])
    ]
    assert {f.id for f in fragmentos} == {"app/demo.py:3", "app/demo.py:9", "app/demo.py:14"}
    assert all(f.tipo == "python" for f in fragmentos)


def test_python_modulo_completo_o_invalido(tmp_path, capsys):
    for fuente, resultado in (("VALOR = 1\n\n", 1), (" \n", 0), ("def rota(:\n", 0)):
        ruta = escribir(tmp_path, "app/valores.py", fuente)
        fragmentos = list(fragmentos_python(ruta, raiz=tmp_path))
        assert len(fragmentos) == resultado
        if fragmentos:
            assert (fragmentos[0].inicio, fragmentos[0].fin, fragmentos[0].texto) == (
                1, 2, fuente
            )
    assert "sintaxis Python inválida" in capsys.readouterr().err


def test_markdown_preambulo_encabezados_y_cercas(tmp_path):
    fuente = (
        "Introducción\n\n# Título ###\n````py\n# literal\n```\n## literal\n"
        "````\n#### Parte\n## Sección\n~~~\n# otro literal\n~~~\n\n"
        "Subtítulo\n--------\n### Cierre"
    )
    ruta = escribir(tmp_path, "docs/guia.md", fuente)
    fragmentos = list(fragmentos_markdown(ruta, raiz=tmp_path))
    assert [(f.nombre, f.inicio, f.fin) for f in fragmentos] == [
        ("guia", 1, 2), ("Título", 3, 9), ("Sección", 10, 14),
        ("Subtítulo", 15, 16), ("Cierre", 17, 17),
    ]
    assert "".join(f.texto for f in fragmentos) == fuente
    assert all(f.ruta == "docs/guia.md" and f.tipo == "markdown" for f in fragmentos)


def test_recorrer_filtra_archivos_rastreados_e_ignorados(repo, monkeypatch):
    escribir(repo, ".gitignore", "docs/ignorado.md\n")
    for relativa in (
        "README.md", "app/nuevo.py", "docs/estable.md", "docs/ignorado.md",
        ".env.py", ".venv/demo.py", ".agents/privado.md", "logs/entrada.md",
        "data/borrador.py", "docs/.aws/demo.md", "docs/backup/copia.md",
        "docs/copias/demo.bak.md", "docs/creds/credentials.md", "docs/evidencias/e.md",
        "docs/binario.png", "app/__pycache__/simulado.py",
    ):
        escribir(repo, relativa, "Contenido ficticio\n")
    escribir(repo, "docs/ghp_" + "x" * 32 + ".md", "Contenido ficticio\n")
    git_real = modulo_indexar._git

    def git_con_rastreados(raiz, *args, entrada=None):
        if args[:3] == ("ls-files", "-z", "--cached"):
            return b"docs/estable.md\0docs/ignorado.md\0"
        return git_real(raiz, *args, entrada=entrada)

    monkeypatch.setattr(modulo_indexar, "_git", git_con_rastreados)
    os.link(repo / "docs/backup/copia.md", repo / "docs/enlace-duro.md")
    assert [ruta.relative_to(repo).as_posix() for ruta in recorrer(repo)] == [
        "docs/estable.md", "README.md", "app/nuevo.py"
    ]


def test_recorrer_excluye_enlaces_a_directorios_externos(repo, tmp_path_factory):
    externo = tmp_path_factory.mktemp("e")
    escribir(externo, "externo.md", "Externo\n")
    (repo / "docs").mkdir()
    enlace = repo / "docs/enlace"
    try:
        enlace.symlink_to(externo, target_is_directory=True)
    except OSError as error:
        if getattr(error, "winerror", None) != 1314:
            raise
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(enlace), str(externo)], check=True
        )
    assert list(recorrer(repo)) == []


def test_fragmentacion_excluye_posible_credencial(tmp_path, capsys):
    valor = "ghp_" + "x" * 32
    ruta = escribir(tmp_path, "docs/nota.md", f"# Nota\n{valor}\n")
    assert list(fragmentos_markdown(ruta, raiz=tmp_path)) == []
    assert valor not in capsys.readouterr().err


def test_reindexacion_persistente_con_coseno_y_sin_duplicados(repo, monkeypatch):
    chromadb = pytest.importorskip("chromadb")
    from chromadb.api.types import EmbeddingFunction
    from chromadb.config import Settings
    from chromadb.utils.embedding_functions import register_embedding_function

    @register_embedding_function
    class EmbeddingsDePrueba(EmbeddingFunction):
        def __init__(self):
            self.vector = [1.0, 0.0, 0.0]

        def __call__(self, input):
            return [self.vector.copy() for _ in input]

        @staticmethod
        def name():
            return "local-test"

        def get_config(self):
            return {}

        @staticmethod
        def build_from_config(config):
            return EmbeddingsDePrueba()

    destino = repo / ".chroma"
    embedding = EmbeddingsDePrueba()
    ruta = escribir(repo, "app/demo.py", "def anterior():\n    pass\n")
    doc = escribir(repo, "docs/demo.md", "# Primera\n\n## Segunda\n")
    assert indexar(repo, destino=destino, embedding_function=embedding) == 3
    cliente = chromadb.PersistentClient(
        path=str(destino), settings=Settings(anonymized_telemetry=False)
    )
    cliente.create_collection("ajena")
    coleccion = cliente.get_collection("codigo", embedding_function=embedding)
    assert coleccion.configuration["hnsw"]["space"] == "cosine"
    assert set(coleccion.get()["ids"]) == {"app/demo.py:1", "docs/demo.md:1", "docs/demo.md:3"}

    def fallar(self, input):
        raise RuntimeError("Fallo simulado")

    with monkeypatch.context() as cambio:
        cambio.setattr(EmbeddingsDePrueba, "__call__", fallar)
        with pytest.raises(RuntimeError, match="Fallo simulado"):
            indexar(repo, destino=destino, embedding_function=embedding)
    assert cliente.get_collection("codigo").count() == 3
    assert {c.name for c in cliente.list_collections()} == {"codigo", "ajena"}
    doc.unlink()
    escribir(repo, "app/demo.py", "def nueva():\n    pass\n")
    for _ in range(2):
        assert indexar(repo, destino=destino, embedding_function=embedding) == 1
    assert {c.name for c in cliente.list_collections()} == {"codigo", "ajena"}
    datos = cliente.get_collection("codigo", embedding_function=embedding).get()
    assert datos["ids"] == ["app/demo.py:1"]
    assert datos["documents"] == ["# app/demo.py · nueva\ndef nueva():\n    pass\n"]
    assert datos["metadatas"] == [
        {"ruta": "app/demo.py", "nombre": "nueva", "tipo": "python", "inicio": 1, "fin": 2}
    ]
    ruta.unlink()
    with pytest.raises(ErrorIndexacion, match="No hay fragmentos"):
        indexar(repo, destino=destino, embedding_function=embedding)
    assert cliente.get_collection("codigo", embedding_function=embedding).count() == 1
