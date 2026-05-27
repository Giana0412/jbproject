from __future__ import annotations

# Backward-compatible wrapper for the Tech Agent formula exporter.
import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "src").is_dir() and (p / "main.py").exists())
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tech_agent.scripts.export_formula_rules import main


if __name__ == "__main__":
    main()
