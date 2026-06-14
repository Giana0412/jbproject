from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from common.jb_agent_outcome_targets import AGENTS, AGENT_OUTCOME_TARGETS, AFFILIATE_OUTCOME_TARGETS

SIGNAL_EXPORT_COLUMNS = [
    "as_of", "field", "company", "ticker", "agent", "domain_label", "domain_signal",
    "component_name", "component_signal", "component_weight", "metric_value", "metric_unit",
    "data_cut_off", "source_as_of", "source_data_cut_off", "data_cut_off_status", "source_json_path",
]

AGENT_OUTCOME_COLUMNS = [
    "as_of", "field", "company", "ticker", "agent", "component_name",
    "data_cut_off", "signal_date", "outcome_date", "domain_signal", "component_signal",
    "target_name", "target_value", "target_unit", "target_direction",
    "target_status", "outcome_source", "outcome_formula",
    "actual_committee_decision", "actual_affiliate_assignment", "notes",
]

AFFILIATE_OUTCOME_COLUMNS = [
    "as_of", "field", "company", "ticker", "affiliate", "agent_model",
    "data_cut_off", "signal_date", "outcome_date", "agent_signal", "affiliate_signal",
    "target_name", "target_value", "target_unit", "target_direction",
    "target_status", "outcome_source", "outcome_formula",
    "actual_committee_decision", "actual_affiliate_assignment", "notes",
]

DMA_WEIGHT_COLUMNS = [
    "as_of", "scope", "field", "company", "ticker", "agent", "affiliate",
    "model_name", "prior_weight", "predictive_likelihood", "posterior_weight",
    "history_rows", "history_used", "pruned_by_occam_window",
]


def write_csv_template(
    path: Path,
    columns: list[str],
    rows: Iterable[dict] | None = None,
    *,
    overwrite: bool = True,
) -> bool:
    """Write a CSV template.

    Returns True when a file was written.  Use overwrite=False for files that may
    contain user-entered realized outcomes or exported Agent signals.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        return False
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for row in rows or []:
            writer.writerow({c: row.get(c, "") for c in columns})
    return True


def create_evaluation_templates(
    base_dir: Path,
    *,
    preserve_signal_export: bool = True,
    preserve_realized_history: bool = True,
) -> dict[str, str]:
    """Create evaluation folder scaffolding without destroying signal/history data.

    Prior versions rewrote ``agent_signal_export.csv`` after export, leaving it
    header-only.  This function is now deliberately conservative:

    - ``agent_signal_export.csv`` is created only when missing by default.
    - ``agent_outcome_history.csv`` and ``affiliate_outcome_history.csv`` are
      never overwritten by default because users may later fill target_value.
    - ``*_template.csv`` files may be overwritten by the history builder because
      they are generated skeletons, not manually curated realized history.
    """
    base_dir.mkdir(parents=True, exist_ok=True)
    signal_path = base_dir / "agent_signal_export.csv"
    agent_template_path = base_dir / "agent_outcome_history_template.csv"
    affiliate_template_path = base_dir / "affiliate_outcome_history_template.csv"
    agent_history_path = base_dir / "agent_outcome_history.csv"
    affiliate_history_path = base_dir / "affiliate_outcome_history.csv"
    weights_template_path = base_dir / "dma_posterior_weights_template.csv"

    write_csv_template(signal_path, SIGNAL_EXPORT_COLUMNS, overwrite=not preserve_signal_export)
    write_csv_template(agent_template_path, AGENT_OUTCOME_COLUMNS, overwrite=False)
    write_csv_template(affiliate_template_path, AFFILIATE_OUTCOME_COLUMNS, overwrite=False)
    write_csv_template(agent_history_path, AGENT_OUTCOME_COLUMNS, overwrite=not preserve_realized_history)
    write_csv_template(affiliate_history_path, AFFILIATE_OUTCOME_COLUMNS, overwrite=not preserve_realized_history)
    write_csv_template(weights_template_path, DMA_WEIGHT_COLUMNS, overwrite=False)

    docs = base_dir / "README_DMA_OUTCOME_HISTORY.md"
    docs.write_text(build_history_readme(), encoding="utf-8")
    return {
        "signal_export": str(signal_path),
        "agent_outcome_template": str(agent_template_path),
        "affiliate_outcome_template": str(affiliate_template_path),
        "agent_outcome_history": str(agent_history_path),
        "affiliate_outcome_history": str(affiliate_history_path),
        "weights_template": str(weights_template_path),
        "readme": str(docs),
    }


def build_history_readme() -> str:
    lines = [
        "# JB DMA outcome history",
        "",
        "이 폴더는 Agent 결과 JSON에 논문명·DMA 설명을 넣지 않고, 별도 평가 단계에서 posterior weight를 계산하기 위한 공간입니다.",
        "Agent 결과는 예측/판단이고, outcome history의 target_value는 그 이후 실제로 발생한 사후성과입니다.",
        "",
        "## 파일 역할",
        "- agent_signal_export.csv: 30개 기업 × 11개 Agent JSON에서 추출한 domain/component signal. 자동 생성 파일입니다.",
        "- agent_outcome_history_template.csv: signal export를 기반으로 생성한 사후성과 입력용 골격입니다. target_value만 나중에 채우면 됩니다.",
        "- agent_outcome_history.csv: 실제로 사용되는 사후성과 history입니다. 기존 파일이 있으면 자동으로 덮어쓰지 않습니다.",
        "- affiliate_outcome_history_template.csv / affiliate_outcome_history.csv: JB 계열사 라우팅 사후성과용 파일입니다.",
        "- dma_posterior_weights.json/csv: target_value가 채워진 history가 있을 때 posterior weight가 계산됩니다. 없으면 prior 상태를 유지합니다.",
        "",
        "## target_value 입력 원칙",
        "- data_cut_off는 Agent가 볼 수 있었던 마지막 데이터 기준일입니다. signal_date와 같거나 그 이전이어야 합니다. agent_signal_export.csv의 source_as_of/source_data_cut_off가 요청 cut-off보다 뒤이면 진짜 백테스트가 아니라 최신 산출물에 과거 라벨만 붙인 상태입니다.",
        "- target_value에는 원천 금액 자체가 아니라 예측 이후 실제 결과를 입력합니다.",
        "- 원화 금액은 가능하면 비율·변화율·0/1 flag로 변환합니다. 예: 매출채권 49억 원이 아니라 매출채권/매출액 23.5%, 대손충당금 증가 flag 1.",
        "- target_direction=1은 값이 클수록 좋은 결과, -1은 값이 클수록 나쁜 결과입니다.",
        "- 0/1 target은 direction에 따라 해석합니다. 예: residual_value_shortfall_flag=0이고 direction=-1이면 좋은 결과입니다.",
        "- hard-gate는 posterior weight로 평균내지 않고 별도 constraint로 유지합니다.",
        "",
        "## Agent별 권장 target",
    ]
    for agent in AGENTS:
        spec = AGENT_OUTCOME_TARGETS.get(agent, {})
        lines.append(f"- {agent}: {', '.join(spec.get('targets', []))}")
    lines += ["", "## 계열사별 권장 target"]
    for aff, targets in AFFILIATE_OUTCOME_TARGETS.items():
        lines.append(f"- {aff}: {', '.join(targets)}")
    return "\n".join(lines) + "\n"
