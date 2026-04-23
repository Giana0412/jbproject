from langchain_nvidia_ai_endpoints import ChatNVIDIA
from .schemas import Report
from .config import NVIDIA_API_KEY, MODEL_NAME

def build_llm() -> ChatNVIDIA:
    return ChatNVIDIA(
        model=MODEL_NAME,
        api_key=NVIDIA_API_KEY,
        temperature=0.2,
        max_completion_tokens=16384,
    )

def analyze_finance(prompt: str) -> Report:
    agent = build_llm()
    model_with_structure = agent.with_structured_output(Report)
    response = model_with_structure.invoke(prompt)
    return response
