from pathlib import Path

import streamlit as st

from dashboard.companies import companies_by_sector


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"


def initialize_state() -> None:
    defaults = {
        "selected_menu": "investor_report",
        "selected_sector": None,
        "company_name": None,
        "chart_period": "6M",
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def get_company_name(companies: list[str]) -> str | None:
    company_name = st.session_state.get("company_name")
    return company_name if company_name in companies else None


def reset_company_if_needed(companies: list[str]) -> None:
    if get_company_name(companies) is None:
        st.session_state.company_name = None


def select_sector(sector: str) -> None:
    st.session_state.selected_sector = sector
    reset_company_if_needed(companies_by_sector.get(sector, []))


def select_company(company_name: str) -> None:
    st.session_state.company_name = company_name


def get_chair_report_dir() -> Path | None:
    selected_sector = st.session_state.get("selected_sector")
    company_name = st.session_state.get("company_name")
    if not selected_sector or not company_name:
        return None
    return DATA_DIR / selected_sector / company_name / "chair"
