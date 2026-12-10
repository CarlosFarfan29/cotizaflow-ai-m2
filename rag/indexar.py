"""Construye el índice local del repositorio. Los fragmentos son datos no confiables."""

import ast
import io
import os
import re
import stat
import subprocess
import sys
import tokenize
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path, PureWindowsPath
from uuid import uuid4

RAIZ = Path(__file__).resolve().parents[1]
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(RAIZ))

from mcp_servers.fs_server import MAX_BYTES, _protegido  # noqa: E402

DIRECTORIOS = {"app", "db", "docs", "mcp_servers", "rag", "scripts", "tests", "ui"}
DOCUMENTOS_RAIZ = {"AGENTS.md", "README.md"}
PRIVADO = {
    "backup", "backups", "respaldo", "respaldos", "private", "privado",
    "privados", "config", "configs", "configuracion", "configuraciones",
    "credential", "credentials", "credenciales", "temp", "tmp", "evidencias",
}
SUFIJO_PRIVADO = re.compile(
    r"(?:^|[._-])(?:bak|backup|respaldo|old|tmp|temp|secrets?|credentials?|"
    r"credenciales|privad[oa]s?|private|mcp[._-]config)(?:$|[._-])", re.I
)
SECRETO = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}\b"
    r"|\b(?:sk-|github_pat_)[A-Za-z0-9_-]{20,}\b"
    r"|(?i:\b(?:api[_-]?key|access[_-]?token|password|client[_-]?secret)"
    r"\s*[:=]\s*[\"'][^\"'<>\s]{12,}[\"'])"
)
ENCABEZADO = re.compile(r"^ {0,3}#{1,3}(?:[ \t]+|$)(.*)$")
CERCA = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
SUBRAYADO = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")
INICIO_BLOQUE = re.compile(r"^(?: {4}|\t| {0,3}(?:[#>]|[-+*][ \t]|\d+[.)][ \t]))")


class ErrorIndexacion(RuntimeError):
    """Error propio con un mensaje apto para la salida del indexador."""


@dataclass(frozen=True)
class Fragmento:
    ruta: str
    nombre: str
    tipo: str
    inicio: int
    fin: int
    texto: str

    @property
    def id(self) -> str:
        return f"{self.ruta}:{self.inicio}"


def _nombre_permitido(parte: str) -> bool:
    return (
        not parte.startswith(".")
        and not parte.endswith((".", " "))
        and ":" not in parte
        and "\\" not in parte
        and not PureWindowsPath(parte).is_reserved()
        and not _protegido(parte)
        and parte.casefold() not in PRIVADO
        and not SUFIJO_PRIVADO.search(parte)
        and not SECRETO.search(parte)
    )


def _archivo_regular(ruta: Path, raiz: Path) -> os.stat_result | None:
    actual = raiz
    for parte in ruta.relative_to(raiz).parts:
        if not _nombre_permitido(parte):
            return None
        actual /= parte
        try:
            info = actual.lstat()
        except (FileNotFoundError, NotADirectoryError):
            return None
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        return None
    return info


def _leer(ruta: Path, raiz: Path) -> list[str]:
    info = _archivo_regular(ruta, raiz)
    if info is None or info.st_size > MAX_BYTES:
        return []
    with ruta.open("rb") as archivo:
        actual = os.fstat(archivo.fileno())
        if not os.path.samestat(info, actual) or actual.st_nlink != 1:
            raise ErrorIndexacion("El archivo cambió durante la apertura.")
        contenido = archivo.read(MAX_BYTES + 1)
    if len(contenido) > MAX_BYTES or b"\0" in contenido:
        return []
    try:
        texto = contenido.decode("utf-8")
    except UnicodeDecodeError:
        print(f"Omitido por UTF-8 inválido: {ruta.relative_to(raiz).as_posix()}", file=sys.stderr)
        return []
    if SECRETO.search(texto):
        print("Omitido un archivo por un posible secreto.", file=sys.stderr)
        return []
    return re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+$", texto)


def fragmentos_python(ruta: Path, *, raiz: Path = RAIZ) -> Iterator[Fragmento]:
    ruta = raiz / ruta
    relativa = ruta.relative_to(raiz).as_posix()
    lineas = _leer(ruta, raiz)
    texto = "".join(lineas)
    if not texto.strip():
        return
    fuente = texto.removeprefix("\ufeff")
    try:
        arbol = ast.parse(fuente)
    except (SyntaxError, ValueError):
        print(f"Omitido por sintaxis Python inválida: {relativa}", file=sys.stderr)
        return
    decoradores = []
    profundidad = 0
    for token in tokenize.generate_tokens(io.StringIO(fuente, newline=None).readline):
        if token.type != tokenize.OP:
            continue
        if token.string == "@" and token.start[1] == 0 and profundidad == 0:
            decoradores.append(token.start[0])
        elif token.string in {"(", "[", "{"}:
            profundidad += 1
        elif token.string in {")", "]", "}"}:
            profundidad -= 1
    fin_anterior = 0
    encontrado = False
    for nodo in arbol.body:
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            encontrado = True
            inicio = min(
                (linea for linea in decoradores if fin_anterior < linea < nodo.lineno),
                default=nodo.lineno,
            )
            yield Fragmento(
                relativa, nodo.name, "python", inicio, nodo.end_lineno,
                "".join(lineas[inicio - 1:nodo.end_lineno]),
            )
        fin_anterior = nodo.end_lineno
    if not encontrado:
        yield Fragmento(relativa, ruta.stem, "python", 1, len(lineas), texto)


def fragmentos_markdown(ruta: Path, *, raiz: Path = RAIZ) -> Iterator[Fragmento]:
    ruta = raiz / ruta
    relativa = ruta.relative_to(raiz).as_posix()
    lineas = _leer(ruta, raiz)
    secciones = [(1, ruta.stem)]
    cerca_abierta = ""
    parrafo = None
    for numero, linea in enumerate(lineas, 1):
        texto = linea.rstrip("\r\n")
        cerca = CERCA.match(texto)
        if cerca_abierta:
            if (
                cerca and cerca[1].startswith(cerca_abierta) and not cerca[2].strip()
            ):
                cerca_abierta = ""
            continue
        if cerca and (cerca[1][0] == "~" or "`" not in cerca[2]):
            cerca_abierta = cerca[1]
            parrafo = None
            continue
        encabezado = ENCABEZADO.match(texto)
        if encabezado:
            titulo = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", encabezado[1]).strip()
            secciones.append((numero, titulo or ruta.stem))
            parrafo = None
        elif SUBRAYADO.match(texto):
            if parrafo is not None:
                titulo = " ".join(linea.strip() for linea in lineas[parrafo - 1:numero - 1])
                secciones.append((parrafo, titulo))
            parrafo = None
        elif not texto.strip() or INICIO_BLOQUE.match(texto):
            parrafo = None
        elif parrafo is None:
            parrafo = numero
    limites = [inicio for inicio, _ in secciones[1:]] + [len(lineas) + 1]
    for (inicio, nombre), siguiente in zip(secciones, limites):
        texto = "".join(lineas[inicio - 1:siguiente - 1])
        if texto.strip():
            yield Fragmento(relativa, nombre, "markdown", inicio, siguiente - 1, texto)


def _git(raiz: Path, *args: str, entrada: bytes | None = None) -> bytes:
    proceso = subprocess.run(
        [
            "git", "--no-optional-locks", "-c", f"safe.directory={raiz.as_posix()}",
            "-c", "core.longpaths=true", "-c", "core.fsmonitor=false", *args,
        ],
        cwd=raiz,
        input=entrada,
        capture_output=True,
        check=False,
    )
    codigos = (0, 1) if args[0] == "check-ignore" else (0,)
    if proceso.returncode not in codigos:
        raise ErrorIndexacion(f"Git no pudo ejecutar {args[0]} ({proceso.returncode}).")
    return proceso.stdout


def recorrer(raiz: Path = RAIZ) -> Iterator[Path]:
    """Selecciona archivos de Git en directorios de código y documentación."""
    raiz = raiz.resolve(strict=True)
    if Path(os.fsdecode(_git(raiz, "rev-parse", "--show-toplevel")).rstrip()).resolve() != raiz:
        raise ErrorIndexacion("La ruta debe ser la raíz de un repositorio Git.")
    patrones = (
        *sorted(DOCUMENTOS_RAIZ),
        *(
            f":(glob){carpeta}/**/*{ext}"
            for carpeta in sorted(DIRECTORIOS)
            for ext in (".py", ".md")
        ),
    )
    candidatos = _git(raiz, "ls-files", "-z", "--cached", "--", *patrones)
    candidatos += _git(raiz, "ls-files", "-z", "--others", "--exclude-standard", "--", *patrones)
    permitidos = {}
    for valor in candidatos.split(b"\0"):
        if not valor:
            continue
        relativa = Path(os.fsdecode(valor))
        if relativa.name not in DOCUMENTOS_RAIZ or len(relativa.parts) != 1:
            if len(relativa.parts) < 2 or relativa.parts[0] not in DIRECTORIOS:
                continue
        ruta = raiz / relativa
        if _archivo_regular(ruta, raiz) is not None:
            permitidos[valor] = ruta
    if not permitidos:
        return
    ignorados = set(_git(
        raiz, "check-ignore", "--no-index", "-z", "--stdin",
        entrada=b"\0".join(permitidos) + b"\0",
    ).split(b"\0"))
    for valor, ruta in permitidos.items():
        if valor not in ignorados:
            yield ruta


def indexar(raiz: Path = RAIZ, *, destino: Path | None = None, embedding_function=None) -> int:
    """Prepara una colección completa antes de sustituir codigo."""
    from chromadb import PersistentClient
    from chromadb.config import Settings
    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

    raiz = raiz.resolve(strict=True)
    destino = raiz / ".chroma" if destino is None else destino
    fragmentos = [
        fragmento
        for ruta in recorrer(raiz)
        for fragmento in (
            fragmentos_python if ruta.suffix == ".py" else fragmentos_markdown
        )(ruta, raiz=raiz)
    ]
    if not fragmentos:
        raise ErrorIndexacion("No hay fragmentos autorizados para indexar.")

    destino.mkdir(parents=True, exist_ok=True)
    info = destino.lstat()
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ErrorIndexacion("El directorio del índice no puede ser un enlace.")
    bloqueo = destino / ".indexando"
    try:
        bloqueo.mkdir()
    except FileExistsError:
        raise ErrorIndexacion("Hay una indexación en curso o un bloqueo pendiente.") from None
    try:
        cliente = PersistentClient(path=str(destino), settings=Settings(anonymized_telemetry=False))
        sufijo = uuid4().hex
        temporal = f"codigo-nuevo-{sufijo}"
        anterior = f"codigo-anterior-{sufijo}"
        nueva = cliente.create_collection(
            temporal,
            configuration={"hnsw": {"space": "cosine"}},
            embedding_function=(
                DefaultEmbeddingFunction() if embedding_function is None else embedding_function
            ),
        )
        try:
            lote = min(128, cliente.get_max_batch_size())
            for inicio in range(0, len(fragmentos), lote):
                datos = fragmentos[inicio:inicio + lote]
                metadatos = [asdict(f) for f in datos]
                documentos = [
                    f"# {f.ruta} · {f.nombre}\n{m.pop('texto')}"
                    for f, m in zip(datos, metadatos)
                ]
                nueva.add(ids=[f.id for f in datos], documents=documentos, metadatas=metadatos)
            if nueva.count() != len(fragmentos):
                raise ErrorIndexacion("El número de elementos almacenados es incorrecto.")
            previa = None
            if "codigo" in {c.name for c in cliente.list_collections()}:
                previa = cliente.get_collection("codigo")
                previa.modify(name=anterior)
            try:
                nueva.modify(name="codigo")
            except Exception:
                if previa is not None:
                    previa.modify(name="codigo")
                raise
            if previa is not None:
                cliente.delete_collection(anterior)
        finally:
            if nueva.name == temporal:
                cliente.delete_collection(temporal)
        return len(fragmentos)
    finally:
        bloqueo.rmdir()


def main() -> int:
    try:
        cantidad = indexar()
    except ErrorIndexacion as error:
        print(f"No se pudo indexar el repositorio: {error}", file=sys.stderr)
        return 1
    except Exception as error:
        # Las bibliotecas pueden incluir contenido del índice en sus excepciones.
        print(f"No se pudo indexar el repositorio ({type(error).__name__}).", file=sys.stderr)
        return 1
    print(f"{cantidad} fragmentos indexados en .chroma/ (colección 'codigo')", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
