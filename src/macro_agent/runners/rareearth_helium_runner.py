from __future__ import annotations
import runpy
from pathlib import Path
def run() -> None:
    raw_script = Path(__file__).resolve().parents[1] / "raw" / "rareearth_helium_notebook_raw.py"
    runpy.run_path(str(raw_script), run_name="__main__")