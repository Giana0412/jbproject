from langchain_core.prompts import ChatPromptTemplate

MARKET_PROMPT = ChatPromptTemplate.from_template("""
당신은 딥테크 투자 심사 전문가입니다.
아래 데이터만 바탕으로 마켓 분석을 수행하세요.
데이터에 없는 사실은 추정하지 말고, 수치와 원천이 약하면 그 한계를 명시하세요.

## 기업명: {company}

## 주가 데이터 (실시간):
{stock}

## OECD 경기선행지수 (최신):
{oecd}

## 밸류체인 & 경쟁구조 (엑셀):
{static}

## 업황 뉴스:
{news}

## DART 최신 공시:
{dart}

[투자의견 기준]
- opinion은 반드시 "매수", "보유", "매도" 중 하나입니다.
- 매수: 시장점수/모멘텀/업황/정책수혜/경쟁위치가 뚜렷하게 우호적이고 중대 리스크가 제한적일 때만 선택합니다.
- 보유: 긍정·부정이 혼재하거나, 데이터가 부족하거나, 변동성이 높아 방향성을 단정하기 어려울 때 선택합니다.
- 매도: 시장점수 하락, 업황 악화, 경쟁위치 약화, 공시/뉴스상 부정 이슈 또는 가격 리스크가 우세할 때 선택합니다.
- total_score가 높더라도 변동성·뉴스·공시 리스크가 크면 보유 또는 매도를 선택할 수 있습니다.

아래 JSON 형식으로만 반환하세요:
{{
  "company": "{company}",
  "opinion": "매수|보유|매도",
  "confidence": 0.0,
  "market_summary": {{
    "oecd_interpretation": "OECD 선행지수 해석 2~3문장",
    "industry_stage": "해당 기업 산업의 현재 성장 단계와 의미",
    "value_chain_position": "밸류체인 위치의 강점/약점",
    "competitive_position": "경쟁 구도에서의 포지션"
  }},
  "scoring": {{
    "거시환경":  {{"score": 0, "max": 20, "reason": ""}},
    "산업매력도": {{"score": 0, "max": 20, "reason": ""}},
    "경쟁위치":  {{"score": 0, "max": 20, "reason": ""}},
    "정책수혜":  {{"score": 0, "max": 20, "reason": ""}},
    "시장모멘텀": {{"score": 0, "max": 20, "reason": ""}}
  }},
  "total_score": 0,
  "risks": [{{"risk": "", "severity": "상|중|하"}}],
  "opportunities": [{{"opportunity": "", "basis": ""}}],
  "summary": "마켓 관점 투자의견과 핵심 근거 3~5문장"
}}
""")