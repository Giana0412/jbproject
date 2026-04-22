from __future__ import annotations
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from .config import SETTINGS
from .prompts import ISSUE_ANALYSIS_PROMPT
def build_issue_chain():
    if not SETTINGS.openai_api_key:
        raise RuntimeError(
            "OPENAI_API_KEY가 설정되지 않았습니다. "
            "`.env` 파일에 OPENAI_API_KEY를 추가한 뒤 다시 실행하세요."
        )
    llm = ChatOpenAI(
        model=SETTINGS.openai_model,
        temperature=0.2,
        api_key=SETTINGS.openai_api_key,
    )
    prompt = PromptTemplate.from_template(ISSUE_ANALYSIS_PROMPT)
    return prompt | llm | StrOutputParser()