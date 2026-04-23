import json
from typing import Dict, Any, List

def build_prompt(company_name: str, finance_result: List[Dict[str, Any]], stock_result: Dict[str, Any], warning_info: Dict[str, Any]) -> str:
    return f"""
  너는 딥테크 기업 분석 에이전트다.

  아래는 사람이 중요하다고 판단해 정제한 재무 및 주가 데이터다.
  주어진 데이터만 바탕으로 기업에 대한 투자 의견서를 작성해라.
  딥테크 기업 특성상 일반 기업과 다른 해석이 필요할 수 있으므로,
  성장성, 수익성, 변동성, 리스크를 함께 고려해라.

  [기업명]
  {company_name}

  [재무 데이터: 2023~2025]
  {json.dumps(finance_result, ensure_ascii=False, indent=2)}

  [주가 요약: 2023-01-01 이후]
  {json.dumps(stock_result, ensure_ascii=False, indent=2)}

  [투자경고 체크]
  {json.dumps(warning_info, ensure_ascii=False, indent=2)}

  [작성 규칙]
  1. 최종 출력은 json만 출력한다.
  2. opinion은 "매수", "보유", "매도" 중 하나다.
  3. warning_info.warning이 true이면 warning_note에 주의문을 반드시 반영한다.
  4. evidence에는 찬성/반대 근거를 모두 포함한다.
  5. 데이터에 없는 사실은 추정하지 말고, 불확실하면 그 점을 명시한다.
  """
