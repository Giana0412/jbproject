from pathlib import Path

import streamlit as st

from dashboard.companies import companies_by_sector


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"


def initialize_state() -> None:
    defaults = {
        "selected_menu": "investor_report",
        "selected_sector": "반도체",
        "selected_company": None,
        "selected_company_name": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def get_selected_company(companies: list[str]) -> str | None:
    selected_company = st.session_state.get("selected_company")
    return selected_company if selected_company in companies else None


def reset_company_if_needed(companies: list[str]) -> None:
    if get_selected_company(companies) is None:
        st.session_state.selected_company = None
        st.session_state.selected_company_name = None


def select_sector(sector: str) -> None:
    st.session_state.selected_sector = sector
    reset_company_if_needed(companies_by_sector.get(sector, []))


def select_company(company_name: str) -> None:
    st.session_state.selected_company = company_name
    st.session_state.selected_company_name = company_name


def get_chair_report_dir() -> Path | None:
    company_name = st.session_state.get("selected_company_name")
    if not company_name:
        return None
    return DATA_DIR / st.session_state.selected_sector / company_name / "chair"
