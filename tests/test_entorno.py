"""Comprobación inicial; no sustituye las pruebas de negocio de S2."""

import sys
from pathlib import Path


def test_python_version():
    assert sys.version_info >= (3, 11)


def test_documentacion_basica():
    root = Path(__file__).resolve().parents[1]
    for path in ("AGENTS.md", "docs/arquitectura.md", "docs/adr/0001-stack.md"):
        assert (root / path).is_file()
