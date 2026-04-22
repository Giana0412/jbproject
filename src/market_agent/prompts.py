from langchain_core.prompts import ChatPromptTemplate

MARKET_PROMPT = ChatPromptTemplate.from_template("""
당신은 딥테크 투자 심사 전문가입니다.
아래 데이터를 종합해서 마켓 분석을 수행하세요.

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

아래 JSON 형식으로만 반환하세요:
{{
  "company": "{company}",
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
  "summary": "마켓 관점 투자의견 3~5문장"
}}
""")
