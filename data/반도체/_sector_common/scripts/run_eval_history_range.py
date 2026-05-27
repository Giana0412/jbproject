from __future__ import annotations

from pathlib import Path
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "src").is_dir() and (p / "main.py").exists())
sys.path.insert(0, str(ROOT / "src_eval"))
sys.path.insert(1, str(ROOT / "src"))

from evaluation.history_runner import main

if __name__ == "__main__":
    raise SystemExit(main())
