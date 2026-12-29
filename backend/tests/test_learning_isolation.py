"""Architectural isolation tests for engine/learning/ package.

Ensures that engine/learning/ remains a pure, decoupled analytical component
with ZERO imports from persistence layers, network frameworks, or simulation modules.
"""

import ast
from pathlib import Path
import pytest

FORBIDDEN_MODULES = [
    "sqlalchemy",
    "psycopg",
    "psycopg2",
    "fastapi",
    "requests",
    "httpx",
    "simulator",
]


def _get_engine_learning_files() -> list[Path]:
    root_dir = Path(__file__).resolve().parent.parent.parent
    learning_dir = root_dir / "engine" / "learning"
    return list(learning_dir.glob("*.py"))


def _check_forbidden_import(forbidden_module: str) -> None:
    py_files = _get_engine_learning_files()
    assert len(py_files) > 0, "No python files found in engine/learning/"

    for py_file in py_files:
        with open(py_file, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(py_file))

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name_root = alias.name.split(".")[0]
                    assert name_root != forbidden_module, (
                        f"Forbidden import '{alias.name}' in {py_file.name}"
                    )
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    name_root = node.module.split(".")[0]
                    assert name_root != forbidden_module, (
                        f"Forbidden import '{node.module}' in {py_file.name}"
                    )


def test_ast_check_for_engine_learning() -> None:
    """Verify all engine/learning/ files parse as valid Python ASTs."""
    py_files = _get_engine_learning_files()
    assert len(py_files) >= 7, f"Expected at least 7 files in engine/learning/, found {len(py_files)}"
    for py_file in py_files:
        with open(py_file, "r", encoding="utf-8") as f:
            ast.parse(f.read(), filename=str(py_file))


def test_verify_no_sqlalchemy_import() -> None:
    """Verify engine/learning/ does not import sqlalchemy."""
    _check_forbidden_import("sqlalchemy")


def test_verify_no_psycopg_import() -> None:
    """Verify engine/learning/ does not import psycopg."""
    _check_forbidden_import("psycopg")


def test_verify_no_psycopg2_import() -> None:
    """Verify engine/learning/ does not import psycopg2."""
    _check_forbidden_import("psycopg2")


def test_verify_no_fastapi_import() -> None:
    """Verify engine/learning/ does not import fastapi."""
    _check_forbidden_import("fastapi")


def test_verify_no_requests_import() -> None:
    """Verify engine/learning/ does not import requests."""
    _check_forbidden_import("requests")


def test_verify_no_httpx_import() -> None:
    """Verify engine/learning/ does not import httpx."""
    _check_forbidden_import("httpx")


def test_verify_no_simulator_import() -> None:
    """Verify engine/learning/ does not import simulator."""
    _check_forbidden_import("simulator")
