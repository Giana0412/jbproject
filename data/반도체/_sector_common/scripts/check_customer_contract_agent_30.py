from __future__ import annotations
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
from common.jb_compact_agent_runtime import check_agent_30_main
if __name__ == "__main__":
    raise SystemExit(check_agent_30_main("customer_contract"))
