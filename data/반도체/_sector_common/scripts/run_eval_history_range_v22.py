from __future__ import annotations

import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "src").is_dir() and (p / "main.py").exists())
EVAL_SRC = ROOT / "src" / "eval"
SRC = ROOT / "src"
for p in [str(EVAL_SRC), str(SRC)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from evaluation.history_runner import main

if __name__ == "__main__":
    main()
