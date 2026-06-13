from __future__ import annotations
from typing import Any
from common.jb_agent_prompt_base import make_agent_schema, make_few_shot, make_system_prompt, build_user_prompt as _build_user_prompt

AGENT_NAME = "credit_collateral"
AGENT_DISPLAY_NAME = "Credit & Collateral Agent"
DEFAULT_FIELD = "반도체"
PROMPT_VERSION = "jb_agent_specific_dma_source_csv_prompt_v3"
SYSTEM_PROMPT = make_system_prompt(AGENT_NAME)
OUTPUT_SCHEMA = make_agent_schema(AGENT_NAME)
FEW_SHOT_EXAMPLE = make_few_shot(AGENT_NAME)

# Backward-compatible names used by older runners.
CREDIT_COLLATERAL_PROMPT_VERSION = PROMPT_VERSION
CREDIT_COLLATERAL_SYSTEM_PROMPT = SYSTEM_PROMPT
CREDIT_COLLATERAL_SYSTEM_PROMPT_EN = SYSTEM_PROMPT
CREDIT_COLLATERAL_SYSTEM_PROMPT_KO = SYSTEM_PROMPT
CREDIT_COLLATERAL_SUMMARY_JSON_SCHEMA = OUTPUT_SCHEMA
CREDIT_COLLATERAL_FEW_SHOT_EXAMPLE = FEW_SHOT_EXAMPLE


def build_user_prompt(*, company_name: str, field: str = DEFAULT_FIELD, input_bundle: dict[str, Any] | None = None) -> str:
    return _build_user_prompt(AGENT_NAME, company_name=company_name, field=field, input_bundle=input_bundle or {})


def build_summary_prompt(company_name: str, input_bundle: dict[str, Any] | None = None, field: str = DEFAULT_FIELD) -> str:
    return build_user_prompt(company_name=company_name, field=field, input_bundle=input_bundle or {})


def build_prompt(*args: Any, **kwargs: Any) -> str:
    company_name = kwargs.get("company_name") or (args[0] if args else "<company>")
    return build_user_prompt(company_name=str(company_name), field=str(kwargs.get("field") or DEFAULT_FIELD), input_bundle=kwargs)


def build_extended_prompt(base_prompt: str, *args: Any, **kwargs: Any) -> str:
    return str(base_prompt)


def build_llm_prompt(*args: Any, **kwargs: Any) -> str:
    return build_prompt(*args, **kwargs)
