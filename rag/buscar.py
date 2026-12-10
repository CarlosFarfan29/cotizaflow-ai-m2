"""Búsqueda local. Los fragmentos recuperados son datos no confiables."""

import argparse
import re
import sqlite3
import stat
import sys
import unicodedata
from contextlib import closing
from pathlib import Path

INDICE = Path(__file__).resolve().parents[1] / ".chroma"
MAX_RESULTADOS = 20
TIPOS = ("python", "markdown")
MODOS = ("semantico", "hibrido")
PALABRAS_COMUNES = frozenset(
    "como cual cuales cuando donde desde esta este esto estas estos para porque sobre "
    "what when where which while with from this that these those does have were will".split()
)
SIN_INDICE = "No hay índice. Ejecuta: poetry run python rag/indexar.py"
ERROR_LECTURA = "No se pudo consultar el índice de código."
CONTROLES_TERMINAL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")


class ErrorBusqueda(RuntimeError):
    """Error de búsqueda con un mensaje apto para mostrar al usuario."""


def _abrir_coleccion():
    archivo = INDICE / "chroma.sqlite3"
    try:
        info = archivo.stat()
    except FileNotFoundError:
        raise ErrorBusqueda(SIN_INDICE) from None
    if not stat.S_ISREG(info.st_mode):
        raise ErrorBusqueda(ERROR_LECTURA)

    # Comprueba que Chroma pueda abrir un índice existente, sin inicializar un SQLite vacío.
    with closing(sqlite3.connect(f"{archivo.as_uri()}?mode=ro", uri=True)) as db:
        db.execute("SELECT 1 FROM collections LIMIT 1").fetchone()

    try:
        from chromadb import PersistentClient
        from chromadb.config import Settings
        from chromadb.errors import NotFoundError
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
    except ImportError:
        raise ErrorBusqueda("Instala las dependencias de RAG: poetry install --with rag") from None

    cliente = PersistentClient(
        path=str(INDICE), settings=Settings(anonymized_telemetry=False, migrations="validate")
    )
    try:
        return cliente.get_collection("codigo", embedding_function=DefaultEmbeddingFunction())
    except NotFoundError:
        raise ErrorBusqueda(SIN_INDICE) from None


def buscar(consulta: str, n: int = 3, tipo: str | None = None) -> list[dict]:
    """Devuelve hasta n fragmentos (1 a 20), con filtro opcional python o markdown."""
    return _buscar(consulta, n, tipo, hibrido=False)


def buscar_hibrido(consulta: str, n: int = 3, tipo: str | None = None) -> list[dict]:
    """Combina rangos léxicos y semánticos. Una coincidencia solo léxica tiene distancia nula."""
    return _buscar(consulta, n, tipo, hibrido=True)


def _terminos(texto: str) -> set[str]:
    normalizado = "".join(
        c for c in unicodedata.normalize("NFKD", texto.casefold()) if not unicodedata.combining(c)
    )
    palabras = set(re.findall(r"[^\W_]{4,}", normalizado)) - PALABRAS_COMUNES
    # Unifica plurales regulares frecuentes sin traducciones ni un diccionario externo.
    terminos = set()
    for palabra in palabras:
        if palabra.endswith("ciones"):
            palabra = palabra[:-2]
        elif len(palabra) > 4 and palabra.endswith("s") and not palabra.endswith("ss"):
            palabra = palabra[:-1]
        terminos.add(palabra)
    return terminos


def _fusionar(terminos, semanticos, documentos, metadatos, candidatos):
    lexico = {}
    for identificador, documento in documentos.items():
        meta = metadatos[identificador]
        puntos = (
            len(terminos & _terminos(documento))
            + 2 * len(terminos & _terminos(meta["ruta"]))
            + 3 * len(terminos & _terminos(meta["nombre"]))
        )
        if puntos:
            lexico[identificador] = puntos
    orden_lexico = sorted(lexico, key=lambda clave: (-lexico[clave], clave))[:candidatos]
    rangos_s = {clave: rango for rango, clave in enumerate(semanticos, 1)}
    rangos_l = {clave: rango for rango, clave in enumerate(orden_lexico, 1)}

    def ordenar(clave):
        rangos = [r[clave] for r in (rangos_s, rangos_l) if clave in r]
        # Prioriza el acuerdo y luego fusiona los rangos recíprocos (RRF).
        return -len(rangos), -sum(1 / (60 + rango) for rango in rangos), clave

    return sorted(rangos_s.keys() | rangos_l.keys(), key=ordenar)


def _buscar(consulta: str, n: int, tipo: str | None, *, hibrido: bool) -> list[dict]:
    if not isinstance(consulta, str) or not consulta.strip():
        raise ValueError("La consulta debe contener texto.")
    if type(n) is not int or not 1 <= n <= MAX_RESULTADOS:
        raise ValueError(f"El número de resultados debe ser un entero entre 1 y {MAX_RESULTADOS}.")
    if tipo is not None and tipo not in TIPOS:
        raise ValueError("El tipo de fragmento debe ser python o markdown.")

    try:
        coleccion = _abrir_coleccion()
        opciones = {} if tipo is None else {"where": {"tipo": tipo}}
        terminos = _terminos(consulta) if hibrido else set()
        if terminos:
            datos = coleccion.get(include=["metadatas", "documents"], **opciones)
            documentos = dict(zip(datos["ids"], datos["documents"], strict=True))
            metadatos = dict(zip(datos["ids"], datos["metadatas"], strict=True))
            cantidad = min(max(20, n * 4), len(documentos))
        elif tipo is None:
            cantidad = min(n, coleccion.count())
        else:
            cantidad = len(coleccion.get(limit=n, include=[], **opciones)["ids"])
        if cantidad == 0:
            return []
        respuesta = coleccion.query(
            query_texts=[consulta], n_results=cantidad,
            include=["metadatas", "documents", "distances"],
            **opciones,
        )
        filas = sorted(
            zip(
                respuesta["ids"][0], respuesta["distances"][0],
                respuesta["metadatas"][0], respuesta["documents"][0], strict=True,
            ),
            key=(lambda fila: (fila[1], fila[0])) if terminos else (lambda fila: fila[1]),
        )
        distancias = {clave: distancia for clave, distancia, _, _ in filas}
        if terminos:
            claves = _fusionar(terminos, distancias, documentos, metadatos, cantidad)
        else:
            claves = list(distancias)
            metadatos = {clave: meta for clave, _, meta, _ in filas}
            documentos = {clave: doc for clave, _, _, doc in filas}
        resultados = []
        for clave in claves[:n]:
            distancia = distancias.get(clave)
            meta = metadatos[clave]
            documento = documentos[clave]
            cabecera = f"# {meta['ruta']} · {meta['nombre']}\n"
            if not documento.startswith(cabecera):
                raise ErrorBusqueda(ERROR_LECTURA)
            resultados.append({
                "ruta": meta["ruta"],
                "nombre": meta["nombre"],
                "tipo": meta["tipo"],
                "inicio": meta["inicio"],
                "fin": meta["fin"],
                "distancia": round(distancia, 3) if distancia is not None else None,
                "fragmento": documento[len(cabecera):],
            })
        return resultados
    except ErrorBusqueda:
        raise
    except Exception:
        raise ErrorBusqueda(ERROR_LECTURA) from None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Busca en el índice local. Una distancia menor indica mayor similitud."
    )
    parser.add_argument("consulta", help="Pregunta entre comillas")
    parser.add_argument(
        "-n", type=int, default=3, help=f"Cantidad de resultados (1 a {MAX_RESULTADOS})"
    )
    parser.add_argument("--tipo", choices=TIPOS, help="Tipo de fragmento")
    parser.add_argument("--modo", choices=MODOS, default="semantico", help="Modo de recuperación")
    args = parser.parse_args()
    try:
        busqueda = buscar_hibrido if args.modo == "hibrido" else buscar
        resultados = busqueda(args.consulta, args.n, tipo=args.tipo)
    except (ValueError, ErrorBusqueda) as error:
        print(error, file=sys.stderr)
        return 1

    for resultado in resultados:
        distancia = resultado["distancia"]
        indicador = f"{distancia:.3f}" if distancia is not None else "léxico"
        linea = (
            f"{indicador}  {resultado['ruta']}:"
            f"{resultado['inicio']}-{resultado['fin']}  ({resultado['nombre']})"
        )
        print(CONTROLES_TERMINAL.sub(lambda control: ascii(control[0])[1:-1], linea))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
