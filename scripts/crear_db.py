"""Inicialización transaccional de SQLite y del catálogo de demostración."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

from app.db import DEFAULT_DB_PATH, connect_db

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
SKU_SEEDS = (
    ("SOP-001", "Soporte de monitor", 12_500, 1),
    ("CAB-001", "Cable USB-C", 2_500, 1),
    ("ADA-001", "Adaptador demo", 4_500, 0),
)


def schema_objects(connection: sqlite3.Connection) -> dict[str, tuple[str, str]]:
    rows = connection.execute(
        "SELECT name, type, sql FROM sqlite_schema WHERE sql IS NOT NULL"
    )
    return {row[0]: (row[1], row[2]) for row in rows}


def initialize_db(path: Path) -> tuple[list[str], dict[str, int]]:
    """Crea el esquema y agrega las semillas que falten, sin modificar otras filas."""
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.executescript(schema)
        expected = schema_objects(reference)

    path.parent.mkdir(parents=True, exist_ok=True)
    with connect_db(path, create=True) as connection, connection:
        # Ejecutar sentencias individuales evita el commit implícito de executescript.
        connection.execute("BEGIN IMMEDIATE")
        existing = schema_objects(connection)
        if expected.keys() & {name.lower() for name in existing}:
            incompatible = [
                name for name in expected if existing.get(name) != expected[name]
            ]
            if incompatible:
                raise ValueError(f"Esquema incompatible: {', '.join(incompatible)}")
        else:
            statement = ""
            for line in schema.splitlines(keepends=True):
                statement += line
                if sqlite3.complete_statement(statement):
                    connection.execute(statement)
                    statement = ""
            if statement.strip():
                raise ValueError("El esquema contiene una sentencia incompleta")

        if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ValueError("La base contiene referencias inválidas")

        triggers = connection.execute(
            "SELECT name, tbl_name FROM sqlite_schema WHERE type = ?", ("trigger",)
        )
        for name, table in triggers:
            if table.lower() in expected:
                raise ValueError(f"Esquema incompatible: trigger adicional {name}")

        connection.execute(
            "INSERT INTO tenants (slug, nombre) VALUES (?, ?) "
            "ON CONFLICT (slug) DO NOTHING",
            ("demo", "Suministros Faro Demo"),
        )
        tenant_id = connection.execute(
            "SELECT id FROM tenants WHERE slug = ?", ("demo",)
        ).fetchone()["id"]
        connection.executemany(
            "INSERT INTO products "
            "(tenant_id, sku, nombre, precio_unitario_centavos, activo) "
            "VALUES (?, ?, ?, ?, ?) ON CONFLICT (tenant_id, sku) DO NOTHING",
            ((tenant_id, *product) for product in SKU_SEEDS),
        )

        tables = sorted(
            name for name, (kind, _) in schema_objects(connection).items()
            if kind == "table"
        )
        counts = {
            name: connection.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
            for name, (kind, _) in expected.items()
            if kind == "table"
        }
    return tables, counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    args = parser.parse_args()
    path = args.db.resolve()
    try:
        tables, counts = initialize_db(path)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"Error al inicializar {path}: {error}\n")

    print(f"Base: {path}")
    print(f"Tablas existentes: {', '.join(tables)}")
    for name, count in sorted(counts.items()):
        print(f"{name}: {count} registros")


if __name__ == "__main__":
    main()
