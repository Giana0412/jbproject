# -*- coding: utf-8 -*-
from __future__ import annotations

"""Wrapper for src.data_intake.intake_legacy_backfill."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from data_intake.intake_legacy_backfill import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
