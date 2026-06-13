from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from common.data_paths import normalize_field_name
from common.jb_agent_outcome_targets import AGENTS, AFFILIATE_OUTCOME_TARGETS
from common.jb_dma_posterior_update import update_posterior_from_history, write_weight_report, flatten_weight_rows, row_likelihood
from common.jb_dma_history_schema import DMA_WEIGHT_COLUMNS


def read_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            with path.open("r", newline="", encoding=enc) as f:
                return list(csv.DictReader(f))
        except Exception:
            pass
    return []


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=DMA_WEIGHT_COLUMNS)
        writer.writeheader()
        writer.writerows([{c: r.get(c, "") for c in DMA_WEIGHT_COLUMNS} for r in rows])


def _valid_history_count(rows: list[dict]) -> int:
    return sum(1 for r in rows if row_likelihood(r) is not None)


def update(field: str, alpha: float = 0.99, occam_ratio: float = 0.05) -> dict:
    field = normalize_field_name(field, "반도체")
    base = PROJECT_ROOT / "data" / field / "_sector_common" / "evaluation"
    agent_hist_path = base / "agent_outcome_history.csv"
    aff_hist_path = base / "affiliate_outcome_history.csv"
    agent_hist = read_rows(agent_hist_path)
    aff_hist = read_rows(aff_hist_path)
    # Fallback to templates only when actual history file does not exist at all.
    # Blank target_value rows are harmless: they are ignored by row_likelihood.
    if not agent_hist and not agent_hist_path.exists():
        agent_hist = read_rows(base / "agent_outcome_history_template.csv")
    if not aff_hist and not aff_hist_path.exists():
        aff_hist = read_rows(base / "affiliate_outcome_history_template.csv")

    reports = {}
    reports["agent"] = update_posterior_from_history(AGENTS, agent_hist, scope="agent", alpha=alpha, occam_ratio=occam_ratio)
    reports["portfolio_fit"] = update_posterior_from_history(["liquidity", "risk", "market", "valuation"], agent_hist, scope="agent", alpha=alpha, occam_ratio=occam_ratio)
    reports["affiliate"] = update_posterior_from_history(list(AFFILIATE_OUTCOME_TARGETS.keys()), aff_hist, scope="affiliate", alpha=alpha, occam_ratio=occam_ratio)

    json_report = {k: v.to_dict() for k, v in reports.items()}
    json_report["input_status"] = {
        "agent_outcome_history_path": str(agent_hist_path),
        "affiliate_outcome_history_path": str(aff_hist_path),
        "agent_history_rows_total": len(agent_hist),
        "agent_history_rows_with_target_value": _valid_history_count(agent_hist),
        "affiliate_history_rows_total": len(aff_hist),
        "affiliate_history_rows_with_target_value": _valid_history_count(aff_hist),
        "note": "target_value가 비어 있으면 posterior는 prior 상태를 유지합니다. signal/export/template 파일은 정상이어도 실현성과 target_value가 없으면 history_used=false가 정상입니다.",
    }

    out_json = base / "dma_posterior_weights.json"
    write_weight_report(out_json, json_report)
    out_csv = base / "dma_posterior_weights.csv"
    write_csv(out_csv, flatten_weight_rows(reports, field=field))
    print(f"[dma-update] agent_history_rows_total={len(agent_hist)} valid_target_rows={_valid_history_count(agent_hist)}")
    print(f"[dma-update] affiliate_history_rows_total={len(aff_hist)} valid_target_rows={_valid_history_count(aff_hist)}")
    print(f"[dma-update] json={out_json}")
    print(f"[dma-update] csv={out_csv}")
    return json_report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--alpha", type=float, default=0.99)
    parser.add_argument("--occam-ratio", type=float, default=0.05)
    args = parser.parse_args(argv)
    update(args.field, args.alpha, args.occam_ratio)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
