from __future__ import annotations
import json
from langchain_openai import ChatOpenAI
from .config import OPENAI_API_KEY
from .prompts import MARKET_PROMPT
from .schemas import MarketState


def build_llm() -> ChatOpenAI:
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY 가 비어 있습니다. .env 파일을 확인하세요.")
    return ChatOpenAI(model="gpt-4o", temperature=0)


def clean_json(text: str) -> dict:
    return json.loads(text.replace("```json", "").replace("```", "").strip())


def analyze_node(state: MarketState, llm: ChatOpenAI) -> dict:
    company = state["company"]
    result = (MARKET_PROMPT | llm).invoke({
        "company": company,
        "stock":   json.dumps(state["stock_data"],  ensure_ascii=False),
        "oecd":    json.dumps(state["oecd_data"],   ensure_ascii=False),
        "static":  json.dumps(state["static_data"], ensure_ascii=False),
        "news":    json.dumps(state["news_data"],   ensure_ascii=False),
        "dart":    json.dumps(state["dart_data"],   ensure_ascii=False),
    })
    try:
        analysis = clean_json(result.content)
        analysis["total_score"] = sum(v["score"] for v in analysis["scoring"].values())
    except Exception as e:
        print(f"  [{company}] 파싱 실패: {e}")
        analysis = {"company": company, "error": result.content[:200]}

    print(f"  [{company}] 마켓 점수: {analysis.get('total_score', '?')}/100")
    return {"analysis": analysis}
