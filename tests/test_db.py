import sqlite3
import subprocess
import sys

import pytest

from app.db import connect_db
from scripts import crear_db
from scripts.crear_db import initialize_db

EXPECTED_COUNTS = {
    "tenants": 1,
    "commercial_requests": 0,
    "products": 3,
    "quotations": 0,
    "quotation_lines": 0,
}


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "db con espacios #.sqlite3"
    initialize_db(path)
    return path


def test_open_missing_database_does_not_create_file(tmp_path):
    path = tmp_path / "missing.sqlite3"
    with pytest.raises(sqlite3.OperationalError), connect_db(path):
        pytest.fail("Se abrió una base inexistente")
    assert not path.exists()


def test_create_strict_schema_and_seed(tmp_path):
    path = tmp_path / "new.sqlite3"
    tables, counts = initialize_db(path)
    assert tables == sorted(EXPECTED_COUNTS)
    assert counts == EXPECTED_COUNTS
    with connect_db(path) as connection:
        strict = {row["name"] for row in connection.execute("PRAGMA table_list") if row["strict"]}
        assert strict == EXPECTED_COUNTS.keys()
        assert connection.execute("SELECT nombre FROM tenants").fetchone()[0] == (
            "Suministros Faro Demo"
        )
        products = connection.execute(
            "SELECT sku, precio_unitario_centavos, activo FROM products ORDER BY sku"
        )
        assert [tuple(row) for row in products] == [
            ("ADA-001", 4_500, 0),
            ("CAB-001", 2_500, 1),
            ("SOP-001", 12_500, 1),
        ]
        indexes = {
            row["name"] for row in connection.execute(
                "SELECT name FROM sqlite_schema WHERE type = ?", ("index",)
            )
        }
        assert {"idx_quotations_solicitud", "idx_quotation_lines_producto"} <= indexes


def test_initialization_preserves_existing_data(db_path):
    with connect_db(db_path) as connection, connection:
        tenant_id = connection.execute("SELECT id FROM tenants").fetchone()[0]
        product_id = connection.execute(
            "SELECT id FROM products WHERE sku = ?", ("SOP-001",)
        ).fetchone()[0]
        request_id = connection.execute(
            "INSERT INTO commercial_requests (tenant_id, descripcion, creada_en) "
            "VALUES (?, ?, ?)", (tenant_id, "  Solicitud ficticia  ", "2026-12-06T00:00:00Z")
        ).lastrowid
        quote_id = connection.execute(
            "INSERT INTO quotations (tenant_id, solicitud_id, creada_en) VALUES (?, ?, ?)",
            (tenant_id, request_id, "2026-12-06T00:00:00Z"),
        ).lastrowid
        connection.execute(
            "INSERT INTO quotation_lines VALUES (?, ?, ?, ?, ?)",
            (tenant_id, quote_id, product_id, 2, 12_500),
        )
        connection.execute(
            "UPDATE products SET precio_unitario_centavos = ?, activo = ? WHERE id = ?",
            (15_000, 0, product_id),
        )
    first = initialize_db(db_path)
    assert initialize_db(db_path) == first
    assert first[1] == EXPECTED_COUNTS | {
        "commercial_requests": 1, "quotations": 1, "quotation_lines": 1
    }
    with connect_db(db_path) as connection:
        row = connection.execute(
            "SELECT precio_unitario_centavos, activo FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        assert tuple(row) == (15_000, 0)
        assert connection.execute(
            "SELECT precio_unitario_centavos FROM quotation_lines"
        ).fetchone()[0] == 12_500
        assert connection.execute(
            "SELECT descripcion FROM commercial_requests"
        ).fetchone()[0] == "  Solicitud ficticia  "


def test_foreign_keys_enabled_and_missing_tenant_rejected(db_path):
    for _ in range(2):
        with connect_db(db_path) as connection:
            assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
            with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
                connection.execute(
                    "INSERT INTO commercial_requests (tenant_id, descripcion, creada_en) "
                    "VALUES (?, ?, ?)", (999, "Solicitud huérfana", "2026-12-06T00:00:00Z")
                )


def test_cross_tenant_references_rejected(db_path):
    date = "2026-12-06T00:00:00Z"
    with connect_db(db_path) as connection, connection:
        demo_id = connection.execute("SELECT id FROM tenants WHERE slug = ?", ("demo",)).fetchone()[0]
        other_id = connection.execute(
            "INSERT INTO tenants (slug, nombre) VALUES (?, ?)", ("otra", "Otra Demo")
        ).lastrowid
        request_id = connection.execute(
            "INSERT INTO commercial_requests (tenant_id, descripcion, creada_en) VALUES (?, ?, ?)",
            (other_id, "Solicitud de otra empresa", date),
        ).lastrowid
        insert_quote = (
            "INSERT INTO quotations (tenant_id, solicitud_id, creada_en) VALUES (?, ?, ?)"
        )
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            connection.execute(insert_quote, (demo_id, request_id, date))
        quote_id = connection.execute(insert_quote, (other_id, request_id, date)).lastrowid
        product_id = connection.execute(
            "SELECT id FROM products WHERE tenant_id = ? LIMIT 1", (demo_id,)
        ).fetchone()[0]
        for tenant_id in (demo_id, other_id):
            with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
                connection.execute(
                    "INSERT INTO quotation_lines VALUES (?, ?, ?, ?, ?)",
                    (tenant_id, quote_id, product_id, 1, 100),
                )


def test_incompatible_schema_preserved(tmp_path):
    path = tmp_path / "incompatible.sqlite3"
    with connect_db(path, create=True) as connection, connection:
        connection.execute("CREATE TABLE tenants (nombre TEXT)")
        connection.execute("INSERT INTO tenants VALUES (?)", ("Conservar",))
    with pytest.raises(ValueError, match="Esquema incompatible"):
        initialize_db(path)
    with connect_db(path) as connection:
        assert connection.execute("SELECT nombre FROM tenants").fetchone()[0] == "Conservar"
        assert connection.execute(
            "SELECT count(*) FROM sqlite_schema WHERE type = ?", ("table",)
        ).fetchone()[0] == 1


def test_initializer_cli_reports_real_counts(tmp_path):
    path = tmp_path / "cli.sqlite3"
    result = subprocess.run(
        [sys.executable, "-m", "scripts.crear_db", "--db", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert f"Base: {path}" in result.stdout
    assert f"Tablas existentes: {', '.join(sorted(EXPECTED_COUNTS))}" in result.stdout
    for table, count in EXPECTED_COUNTS.items():
        assert f"{table}: {count} registros" in result.stdout


def test_initializer_rolls_back_schema_and_seeds_on_failure(tmp_path, monkeypatch):
    path = tmp_path / "rollback.sqlite3"
    invalid_product = ("NEG-001", "Producto de prueba", -1, 1)
    monkeypatch.setattr(crear_db, "SKU_SEEDS", (*crear_db.SKU_SEEDS, invalid_product))
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        initialize_db(path)
    with connect_db(path) as connection:
        assert connection.execute(
            "SELECT name FROM sqlite_schema WHERE type = ?", ("table",)
        ).fetchall() == []
