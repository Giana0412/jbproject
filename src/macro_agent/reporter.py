from __future__ import annotations

import json
import pandas as pd
from pathlib import Path
from typing import Dict, Any


def save_json_report(result: Dict[str, Any], path: Path) -> None:
    """
    결과를 JSON 파일로 저장
    """

    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"  ✅ JSON 저장 완료: {path}")


def save_csv_report(result: Dict[str, Any], path: Path) -> None:
    """
    결과를 CSV로 저장 (한 행)
    """

    flat = flatten_dict(result)

    df = pd.DataFrame([flat])
    df.to_csv(path, index=False, encoding="utf-8-sig")

    print(f"  ✅ CSV 저장 완료: {path}")


def save_markdown_report(result: Dict[str, Any], path: Path) -> None:
    """
    결과를 Markdown 리포트로 저장
    """

    report = f"""# 📊 매크로 분석 리포트

## 📘 지표 설명

### 🔢 점수 Score
- 매크로 환경을 종합한 점수입니다.
- 양수는 위험자산에 우호적, 음수는 위험자산에 비우호적입니다.

| 점수 구간 | 의미 |
|---|---|
| +4 이상 | 강한 매수 환경 |
| +2 ~ +3 | 매수 우위 |
| -1 ~ +1 | 중립 |
| -2 ~ -3 | 매도 우위 |
| -4 이하 | 강한 매도 환경 |

### ⚠️ 위험도 Risk Level
- 현재 시장의 전반적인 리스크 수준입니다.

| 위험도 | 의미 |
|---|---|
| LOW | 매우 안정 |
| MEDIUM_LOW | 비교적 안정 |
| NEUTRAL | 중립 / 방향성 불확실 |
| MEDIUM_HIGH | 리스크 증가 |
| HIGH | 매우 위험 |

### 🎯 신뢰도 Confidence
- 판단의 확실성입니다.
- 0에 가까울수록 불확실하고, 1에 가까울수록 확신이 강합니다.

| 신뢰도 | 의미 |
|---|---|
| 0.7 이상 | 높은 신뢰 |
| 0.4 ~ 0.7 | 중간 신뢰 |
| 0.4 이하 | 낮은 신뢰 |

---

## 🧾 요약

- 생성 시각: {result.get("created_at")}
- 신호: **{result.get("signal")}**
- 점수: {result.get("score")}
- 위험도: {result.get("risk_level")}
- 신뢰도: {result.get("confidence")}

---

## 📌 한 줄 요약

{result.get("summary")}

---

## 🔍 판단 근거

"""

    for r in result.get("reasons", []):
        report += f"- {r}\n"


    details = result.get("details", {})

    llm_analysis = details.get("llm_analysis")

    if llm_analysis:
        report += "\n---\n\n## 🤖 LLM 보조 분석\n\n"

        report += f"### 요약\n{llm_analysis.get('llm_summary', '')}\n\n"
        report += f"### 매크로 해석\n{llm_analysis.get('macro_interpretation', '')}\n\n"

        report += "### 주요 리스크\n"
        for risk in llm_analysis.get("key_risks", []):
            report += f"- {risk}\n"

        report += "\n### 확인 포인트\n"
        for point in llm_analysis.get("watch_points", []):
            report += f"- {point}\n"
    report += "\n---\n\n## 📊 상세 데이터\n\n"

    for section, values in details.items():
        if section == "llm_analysis":
            continue
        report += f"### {section}\n"

        if isinstance(values, dict):
            for k, v in values.items():
                report += f"- {k}: {v}\n"

        report += "\n"

    with open(path, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"  ✅ 리포트 저장 완료: {path}")


def flatten_dict(d: Dict[str, Any], parent_key: str = "", sep: str = "_") -> Dict[str, Any]:
    """
    nested dict → 1차원 dict로 변환 (CSV용)
    """

    items = []

    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k

        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))

    return dict(items)