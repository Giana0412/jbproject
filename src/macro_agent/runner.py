from __future__ import annotations
from .llm_analyzer import analyze_with_llm
from pathlib import Path
from datetime import datetime

from .loader import load_macro_data
from .preprocessor import preprocess_macro_data
from .feature_builder import build_macro_features
from .scorer import calculate_macro_score
from .decision import make_decision
from .reporter import save_json_report, save_csv_report, save_markdown_report


def run(date: str = "latest") -> dict:
    """
    macro_data CSV를 읽어서
    전처리 → feature 생성 → 점수 계산 → BUY/SELL/HOLD 판단 → 결과 저장
    """

    print("=" * 60)
    print("📊 Macro Agent 실행 시작")
    print("=" * 60)

    # 1. 경로 설정
    project_root = Path(__file__).resolve().parents[2]

    input_dir = project_root / "src" / "data" / "macro_data"
    output_dir = project_root / "data" / "macro_data" / "analysis"
    output_dir.mkdir(parents=True, exist_ok=True)

    run_date = datetime.now().strftime("%Y%m%d") if date == "latest" else date

    print(f"📁 입력 데이터 위치: {input_dir}")
    print(f"📁 결과 저장 위치: {output_dir}")
    print(f"📅 분석 기준일: {run_date}")

    # 2. 데이터 로드
    print("\n[1/6] 데이터 로드 중...")
    raw_data = load_macro_data(input_dir=input_dir, date=date)

    # 3. 전처리
    print("[2/6] 데이터 전처리 중...")
    clean_data = preprocess_macro_data(raw_data)

    # 4. Feature 생성
    print("[3/6] 매크로 Feature 생성 중...")
    feature_data = build_macro_features(clean_data)

    # 5. 점수 계산
    print("[4/6] 매크로 점수 계산 중...")
    score_result = calculate_macro_score(feature_data)

    llm_result = analyze_with_llm(score_result)
    print("LLM RESULT:", llm_result)
    score_result["llm_analysis"] = llm_result
    # 6. 최종 판단
    print("[5/6] BUY / SELL / HOLD 판단 중...")
    decision_result = make_decision(score_result)

    # 7. 결과 저장
    print("[6/6] 리포트 저장 중...")

    json_path = output_dir / f"macro_signal_{run_date}.json"
    csv_path = output_dir / f"macro_signal_{run_date}.csv"
    report_path = output_dir / f"macro_report_{run_date}.md"

    save_json_report(decision_result, json_path)
    save_csv_report(decision_result, csv_path)
    save_markdown_report(decision_result, report_path)

    print("\n✅ Macro Agent 실행 완료")
    print(f"판단 결과: {decision_result.get('signal')}")
    print(f"점수: {decision_result.get('score')}")
    print(f"JSON: {json_path}")
    print(f"CSV: {csv_path}")
    print(f"REPORT: {report_path}")

    return decision_result


if __name__ == "__main__":
    run()