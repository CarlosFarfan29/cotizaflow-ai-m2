# CotizaFlow AI — Módulo 2
Proyecto individual de Carlos Farfán · Diploma AI-First Software Architecture.

Laboratorio independiente del entregable del Módulo 1 para centralizar solicitudes comerciales, consultar productos y preparar borradores de cotización. Emplea datos ficticios.

## Estado actual
La base de la sesión 1 incluye la estructura, las instrucciones para agentes, el ADR aprobado y el diseño C4. La API, la base de datos, Streamlit, MCP y RAG se incorporarán en las sesiones previstas.

## Instalación (sesión 1)
Requiere Python 3.12, Git y Poetry 2.x. Desde la raíz del repositorio, selecciona Python 3.12 e instala las versiones fijadas en el `poetry.lock` existente.
```powershell
poetry env use 3.12
poetry check --lock
poetry install
poetry run python --version
poetry env info --path
poetry run pytest -q
poetry run ruff check .
```
Usa el `poetry.lock` existente como insumo de la instalación y versiona sus cambios cuando se actualicen las dependencias.

## Documentación
- [Instrucciones para agentes](AGENTS.md)
- [Arquitectura](docs/arquitectura.md)
- [Decisión de stack](docs/adr/0001-stack.md)
- [Bitácora](docs/bitacora.md)
