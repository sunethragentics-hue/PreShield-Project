"""Architectural isolation tests for engine/alerts/ module."""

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


def _get_engine_alerts_files() -> list[Path]:
    root_dir = Path(__file__).resolve().parent.parent.parent
    alerts_dir = root_dir / "engine" / "alerts"
    return list(alerts_dir.glob("*.py"))


def _check_forbidden_import(forbidden_module: str) -> None:
    py_files = _get_engine_alerts_files()
    assert len(py_files) > 0, "No python files found in engine/alerts/"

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


def test_59_ast_check_for_engine_alerts() -> None:
    """Test 59: Verify all engine/alerts/ files parse as valid Python ASTs."""
    py_files = _get_engine_alerts_files()
    assert len(py_files) >= 6
    for py_file in py_files:
        with open(py_file, "r", encoding="utf-8") as f:
            ast.parse(f.read(), filename=str(py_file))


def test_60_verify_no_sqlalchemy_import() -> None:
    """Test 60: Verify engine/alerts/ does not import sqlalchemy."""
    _check_forbidden_import("sqlalchemy")


def test_61_verify_no_psycopg_import() -> None:
    """Test 61: Verify engine/alerts/ does not import psycopg."""
    _check_forbidden_import("psycopg")


def test_62_verify_no_psycopg2_import() -> None:
    """Test 62: Verify engine/alerts/ does not import psycopg2."""
    _check_forbidden_import("psycopg2")


def test_63_verify_no_fastapi_import() -> None:
    """Test 63: Verify engine/alerts/ does not import fastapi."""
    _check_forbidden_import("fastapi")


def test_64_verify_no_requests_import() -> None:
    """Test 64: Verify engine/alerts/ does not import requests."""
    _check_forbidden_import("requests")


def test_65_verify_no_httpx_import() -> None:
    """Test 65: Verify engine/alerts/ does not import httpx."""
    _check_forbidden_import("httpx")


def test_66_verify_no_simulator_import() -> None:
    """Test 66: Verify engine/alerts/ does not import simulator."""
    _check_forbidden_import("simulator")
