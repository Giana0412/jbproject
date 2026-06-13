# -*- coding: utf-8 -*-
from __future__ import annotations

"""Thin wrapper for src/pipeline_runner.py.

Equivalent examples:
  python main.py pipeline --field 반도체 --max-workers 3
  python data/반도체/_sector_common/scripts/run_jb_0_to_3_pipeline_30.py --field 반도체 --max-workers 3

With embedded safe legacy intake backfill:
  python data/반도체/_sector_common/scripts/run_jb_0_to_3_pipeline_30.py --field 반도체 --max-workers 3 --backfill-intake-gaps
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pipeline_runner import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
