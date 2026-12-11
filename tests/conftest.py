"""pytest configuration: make the ``app`` and ``scripts`` packages importable
when tests are collected from the ``tests/`` directory."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))