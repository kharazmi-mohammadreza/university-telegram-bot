"""Single-command test runner for the University security-audit test suite.

Discovers every ``tests/test_*.py`` module, imports it, and runs every
top-level ``test_*`` function (sync or async). Prints a compact PASS/FAIL
report with tracebacks and returns a non-zero exit code on any failure.

Usage:
    python run_tests.py
"""
from __future__ import annotations

import asyncio
import importlib
import inspect
import pathlib
import sys
from typing import Any, List, Tuple

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent
TESTS_DIR = PROJECT_ROOT / "tests"


def _discover_modules() -> list[tuple[str, pathlib.Path]]:
    """Return all test_*.py modules under tests/ as (module_name, path) pairs."""
    specs: list[tuple[str, pathlib.Path]] = []
    for path in sorted(TESTS_DIR.glob("test_*.py")):
        module_name = f"tests.{path.stem}"
        specs.append((module_name, path))
    return specs


def _run_one(module_name: str) -> Tuple[int, int, str]:
    """Run all test_* functions in one module.

    Returns (passed, failed, report_text).
    """
    try:
        module = importlib.import_module(module_name)
    except Exception as exc:
        return 0, 1, f"  [!] MODULE IMPORT FAILURE: {exc}\n"

    passed = failed = 0
    lines = [f"  Module: {module_name}"]
    for name in sorted(dir(module)):
        if not name.startswith("test_"):
            continue
        obj = getattr(module, name)
        if not inspect.isfunction(obj):
            continue
        try:
            result = obj()
            if inspect.isawaitable(result):
                asyncio.run(result)
            passed += 1
            lines.append(f"    PASS {name}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            lines.append(f"    FAIL {name}: {exc.__class__.__name__}: {exc}")
            lines.append("      " + "\n      ".join(traceback.format_exc().splitlines()))
    return passed, failed, "\n".join(lines) + "\n"


def main() -> int:
    total_passed = total_failed = 0
    report_lines = ["University Security-Audit Test Runner", "=" * 50]

    for module_name, _ in _discover_modules():
        p, f, text = _run_one(module_name)
        total_passed += p
        total_failed += f
        report_lines.append(text)

    report_lines.append("=" * 50)
    report_lines.append(f"TOTAL: {total_passed} passed, {total_failed} failed")
    print("\n".join(report_lines))

    if total_failed:
        print("\nRESULT: SOME TESTS FAILED")
        return 1
    print("\nRESULT: ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    import traceback

    sys.exit(main())