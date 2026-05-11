from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

import pandas as pd


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if text.lower() in {"nan", "none", "null", "nat"}:
        return ""
    if text.endswith(".0") and re.fullmatch(r"\d+\.0", text):
        text = text[:-2]
    return text.strip()


def _norm_key(value: Any) -> str:
    text = _clean_text(value).lower()
    return re.sub(r"[\s_\-./()\[\]{}:]+", "", text)


def _digits(value: Any) -> str:
    text = _clean_text(value)
    if not text:
        return ""
    return re.sub(r"\D+", "", text)


def _read_csv(path: Path) -> pd.DataFrame:
    last_error: Exception | None = None
    for enc in ["utf-8-sig", "utf-8", "cp949", "euc-kr"]:
        try:
            return pd.read_csv(path, encoding=enc, dtype=str).fillna("")
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"CSV 읽기 실패: {path} / {last_error}")


def _find_col(df: pd.DataFrame, aliases: list[str]) -> str:
    norm_map = {_norm_key(c): c for c in df.columns}

    for alias in aliases:
        key = _norm_key(alias)
        if key in norm_map:
            return norm_map[key]

    for alias in aliases:
        key = _norm_key(alias)
        for nk, col in norm_map.items():
            if key and (key in nk or nk in key):
                return col

    return ""


def _score_application_number_column(df: pd.DataFrame, col: str) -> int:
    score = 0
    for value in df[col].head(300).tolist():
        d = _digits(value)
        if not d:
            continue

        # 국내 특허 출원번호 예: 1020180096318 / 10-2018-0096318
        if d.startswith("10") and len(d) >= 11:
            score += 3
        elif len(d) >= 10 and d[:4] in {"1998", "1999", "2000", "2001", "2002", "2003", "2004", "2005", "2006", "2007", "2008", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025"}:
            score += 1

    return score


def _guess_application_number_col(df: pd.DataFrame) -> str:
    aliases = [
        "application_number",
        "applicationNumber",
        "application_no",
        "applicationNo",
        "application_id",
        "applicationId",
        "app_no",
        "appNo",
        "appl_no",
        "applNo",
        "patent_application_number",
        "patentApplicationNumber",
        "출원번호",
        "출원 번호",
        "출원번호정보",
        "출원",
        "출원번호(원출원)",
    ]

    col = _find_col(df, aliases)
    if col:
        return col

    scored = []
    for c in df.columns:
        score = _score_application_number_column(df, c)
        if score > 0:
            scored.append((score, c))

    if not scored:
        return ""

    scored.sort(reverse=True)
    return scored[0][1]


def _normalize_application_number(value: Any) -> str:
    d = _digits(value)

    if not d:
        return ""

    # 이미 10 + 연도 + 일련번호 형태인 경우
    if d.startswith("10") and len(d) >= 11:
        return d

    # 연도 + 일련번호 형태라면 국내 특허 코드 10을 보수적으로 붙임
    # 예: 20180096318 -> 1020180096318 형태로 보정 가능
    if len(d) >= 10 and d[:4].isdigit() and 1990 <= int(d[:4]) <= 2026:
        return "10" + d

    return d


def prepare_one(field: str, company_name: str, company_slug: str) -> dict[str, Any]:
    tech_dir = Path("data") / field / company_name / "tech"
    tech_dir.mkdir(parents=True, exist_ok=True)

    candidates = [
        tech_dir / f"{company_slug}_kipris_bibliographic_normalized.csv",
        tech_dir / f"{company_slug}_kipris_patents_normalized.csv",
        tech_dir / f"{company_slug}_tech_patent_normalized.csv",
        tech_dir / "source" / f"kipris_{company_slug}_patents.csv",
    ]

    input_csv = next((p for p in candidates if p.exists()), None)
    if input_csv is None:
        return {
            "company_name": company_name,
            "company_slug": company_slug,
            "status": "INPUT_NOT_FOUND",
            "searched": [str(p) for p in candidates],
        }

    df = _read_csv(input_csv)

    app_col = _guess_application_number_col(df)
    if not app_col:
        return {
            "company_name": company_name,
            "company_slug": company_slug,
            "status": "APPLICATION_NUMBER_COLUMN_NOT_FOUND",
            "input_csv": str(input_csv),
            "columns": list(df.columns),
        }

    df["application_number"] = df[app_col].map(_normalize_application_number)
    before = len(df)
    df = df[df["application_number"] != ""].copy()
    df = df.drop_duplicates(subset=["application_number"]).reset_index(drop=True)
    after = len(df)

    # application_number를 맨 앞으로 이동
    cols = list(df.columns)
    cols = ["application_number"] + [c for c in cols if c != "application_number"]
    df = df[cols]

    output_csv = tech_dir / f"{company_slug}_kipris_bibliographic_normalized.csv"
    backup_csv = tech_dir / f"{company_slug}_kipris_bibliographic_normalized.backup_before_prepare.csv"

    if output_csv.exists() and output_csv.resolve() != input_csv.resolve():
        old = _read_csv(output_csv)
        old.to_csv(backup_csv, index=False, encoding="utf-8-sig")

    df.to_csv(output_csv, index=False, encoding="utf-8-sig")

    return {
        "company_name": company_name,
        "company_slug": company_slug,
        "status": "OK",
        "input_csv": str(input_csv),
        "output_csv": str(output_csv),
        "application_number_source_column": app_col,
        "rows_before": before,
        "rows_after": after,
        "sample_application_numbers": df["application_number"].head(5).tolist(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare KIPRIS bibliographic normalized CSV for KIPRIS Plus scripts.")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--company-name", required=True)
    parser.add_argument("--company-slug", required=True)
    args = parser.parse_args()

    result = prepare_one(
        field=args.field,
        company_name=args.company_name,
        company_slug=args.company_slug,
    )

    print("[PREPARE RESULT]")
    for k, v in result.items():
        print(f"- {k}: {v}")

    return 0 if result.get("status") == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
