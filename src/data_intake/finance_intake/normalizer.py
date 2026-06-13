import re
import warnings
import zipfile
from io import BytesIO

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


def _safe_xml_soup(raw: str) -> BeautifulSoup:
    """Parse DART report XML without printing XMLParsedAsHTMLWarning.

    DART document.xml is XML, but some tables are HTML-like.  Prefer the XML
    parser when lxml is installed; if not, fall back to html.parser while
    suppressing BeautifulSoup's noisy warning.  This keeps Finance Intake logs
    clean without changing the existing extraction logic.
    """
    try:
        return BeautifulSoup(raw, "xml")
    except Exception:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", XMLParsedAsHTMLWarning)
            return BeautifulSoup(raw, "html.parser")


# =========================
# 공통
# =========================

def _to_number(value):
    if value is None:
        return None

    text = str(value).strip().replace(",", "").replace(" ", "")
    if text in ["", "-", "　", "nan", "None", "null"]:
        return 0

    # DART 주석 표에는 (123,456)처럼 괄호로 음수를 표시하는 경우가 있습니다.
    negative = text.startswith("(") and text.endswith(")")
    if negative:
        text = text[1:-1]

    # HTML/XML 표에서 금액 뒤에 붙는 비숫자 기호를 최대한 제거합니다.
    text = re.sub(r"[^0-9.\-]", "", text)
    if text in ["", "-", "."]:
        return 0

    try:
        value_f = float(text)
        return -value_f if negative else value_f
    except Exception:
        return None


# =========================
# warning
# =========================

def normalize_warning(new_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["회사명", "종목코드", "구분", "지정일", "해제일", "비고"]

    rename_map = {}

    for col in new_df.columns:
        col_str = str(col).strip()

        if "종목" in col_str and "코드" in col_str:
            rename_map[col] = "종목코드"
        elif "회사" in col_str or "종목명" in col_str or "법인명" in col_str:
            rename_map[col] = "회사명"
        elif "구분" in col_str or "조치" in col_str or "유형" in col_str:
            rename_map[col] = "구분"
        elif "지정" in col_str:
            rename_map[col] = "지정일"
        elif "해제" in col_str:
            rename_map[col] = "해제일"
        elif "비고" in col_str or "사유" in col_str:
            rename_map[col] = "비고"

    new_df = new_df.rename(columns=rename_map)

    for col in cols:
        if col not in new_df.columns:
            new_df[col] = None

    new_df = new_df[cols].copy()

    new_df["종목코드"] = (
        new_df["종목코드"]
        .astype(str)
        .str.replace(".0", "", regex=False)
        .str.zfill(6)
    )

    new_df.loc[
        new_df["종목코드"].isin(["000nan", "00None", "000000"]),
        "종목코드"
    ] = None

    for date_col in ["지정일", "해제일"]:
        new_df[date_col] = pd.to_datetime(new_df[date_col], errors="coerce")
        new_df[date_col] = new_df[date_col].dt.strftime("%Y-%m-%d")

    return new_df


def merge_warning(old_df: pd.DataFrame, new_df: pd.DataFrame) -> pd.DataFrame:
    final_df = pd.concat([old_df, new_df], ignore_index=True)

    final_df = final_df.drop_duplicates(
        subset=["종목코드", "구분", "지정일"],
        keep="last",
    )

    return final_df


# =========================
# financial
# =========================

def normalize_financials(raw: dict, year: int) -> dict:
    df = pd.DataFrame(raw.get("list", []))

    def get_amount(patterns):
        for pattern in patterns:
            temp = df[df["account_nm"].str.contains(pattern, na=False, regex=True)]
            if not temp.empty:
                return temp.iloc[0].get("thstrm_amount")
        return None

    result = {
        "year": year,
        "sales": get_amount([r"^매출액$", r"^매출$", r"^영업수익$"]),
        "operating_income": get_amount([r"^영업이익$"]),
        "net_income": get_amount([r"^당기순이익\(손실\)$", r"^당기순이익$", r"당기순이익"]),
        "total_assets": get_amount([r"^자산총계$"]),
        "total_liabilities": get_amount([r"^부채총계$"]),
        "total_equity": get_amount([r"^자본총계$"]),
        "current_assets": get_amount([r"^유동자산$"]),
        "current_liabilities": get_amount([r"^유동부채$"]),
    }

    for key, value in result.items():
        if key != "year":
            result[key] = _to_number(value)

    return result


def normalize_capex_ocf(raw: dict):
    if not raw:
        return None, None

    df = pd.DataFrame(raw.get("list", []))
    if df.empty or "sj_div" not in df.columns:
        return None, None

    df_cf = df[df["sj_div"] == "CF"]

    def extract_sum(patterns):
        temp_all = pd.DataFrame()

        for p in patterns:
            temp = df_cf[df_cf["account_nm"].str.contains(p, na=False, regex=True)]
            if not temp.empty:
                temp_all = pd.concat([temp_all, temp])

        if temp_all.empty:
            return None

        values = pd.to_numeric(
            temp_all["thstrm_amount"].astype(str).str.replace(",", "", regex=False),
            errors="coerce",
        )

        return values.sum()

    capex_val = extract_sum([
        r"유형자산.*취득",
        r"무형자산.*취득",
        r"유무형자산.*취득",
    ])

    ocf_val = extract_sum([
        r"영업활동.*현금흐름",
    ])

    return abs(capex_val) if capex_val else None, ocf_val


# =========================
# CAPEX / 투자활동현금흐름 세분화
# =========================
# 기존 normalize_capex_ocf()는 하위 호환을 위해 유지합니다.
# 신규 JB 여신·리스 심사 관점에서는 유형자산 취득과 무형자산 취득을 분리해
# 설비금융에 직접 연결되는 capex_ppe와 전체 투자성 지출 capex_total을 함께 보존합니다.

def _match_cashflow_amount_by_priority(
    raw_cfs: dict | None,
    raw_ofs: dict | None,
    include_patterns: list[str],
    exclude_patterns: list[str] | None = None,
    *,
    label: str,
    mode: str = "sum",
    abs_value: bool = False,
):
    """CFS → OFS 순서로 현금흐름표 계정 금액을 찾습니다."""
    cfs_df = _build_account_df(raw_cfs)
    ofs_df = _build_account_df(raw_ofs)

    for source_name, df in [("DART_CFS_CF_ACCOUNTS", cfs_df), ("DART_OFS_CF_ACCOUNTS", ofs_df)]:
        amount = _match_account_amount(
            df,
            include_patterns,
            exclude_patterns or [],
            sj_div="CF",
            mode=mode,
        )
        if amount is None:
            continue
        try:
            amount = float(amount)
        except Exception:
            continue
        if abs_value:
            amount = abs(amount)
        return amount, f"{source_name}:{label}"
    return None, None


def normalize_capex_cashflows(raw_cfs: dict, raw_ofs: dict = None) -> dict:
    """CAPEX와 투자활동현금흐름을 세분화합니다.

    반환 컬럼:
      - capex_ppe: 유형자산 취득액. 설비투자/리스 검토에 직접 연결되는 핵심 CAPEX입니다.
      - capex_intangible: 무형자산 취득액.
      - capex_total: capex_ppe + capex_intangible 또는 결합 계정.
      - investing_cash_flow: 투자활동으로 인한 순현금흐름. 유출이면 보통 음수로 보존합니다.
      - ocf: 영업활동현금흐름. 기존 normalize_capex_ocf()와 동일 호환 컬럼입니다.
      - capex_source_map / capex_missing_fields: 원천 추적 및 결측 진단.

    기존 finance CSV 호환을 위해 runner에서 capex = capex_total로 유지합니다.
    """
    result: dict[str, object] = {
        "capex_ppe": None,
        "capex_intangible": None,
        "capex_total": None,
        "investing_cash_flow": None,
        "ocf": None,
    }
    source_map: dict[str, str] = {}

    # 유형자산 취득: 처분/매각/처분대금/정부보조금 등 유입·차감 항목은 제외합니다.
    ppe, ppe_source = _match_cashflow_amount_by_priority(
        raw_cfs,
        raw_ofs,
        [
            r"유형자산.*취득",
            r"취득.*유형자산",
            r"유형자산.*매입",
            r"유형자산의취득",
            r"유형자산취득",
            r"기계장치.*취득",
            r"시설장치.*취득",
            r"건물.*취득",
        ],
        [
            r"처분",
            r"매각",
            r"처분대금",
            r"매각예정",
            r"정부보조",
            r"감가상각",
            r"손상",
            r"리스",
            r"사용권자산",
            r"무형",
        ],
        label="capex_ppe",
        mode="sum",
        abs_value=True,
    )

    # 무형자산 취득: 개발비/소프트웨어 취득 등은 무형 CAPEX로 분리합니다.
    intangible, intangible_source = _match_cashflow_amount_by_priority(
        raw_cfs,
        raw_ofs,
        [
            r"무형자산.*취득",
            r"취득.*무형자산",
            r"무형자산.*매입",
            r"무형자산의취득",
            r"무형자산취득",
            r"개발비.*취득",
            r"소프트웨어.*취득",
        ],
        [
            r"처분",
            r"매각",
            r"처분대금",
            r"감가상각",
            r"상각비",
            r"손상",
            r"유형",
        ],
        label="capex_intangible",
        mode="sum",
        abs_value=True,
    )

    # 일부 회사는 유무형자산 취득을 결합 계정으로만 공시할 수 있습니다.
    combined, combined_source = _match_cashflow_amount_by_priority(
        raw_cfs,
        raw_ofs,
        [
            r"유무형자산.*취득",
            r"유형및무형자산.*취득",
            r"유형자산및무형자산.*취득",
            r"유무형자산의취득",
            r"유형자산과무형자산의취득",
        ],
        [r"처분", r"매각", r"처분대금", r"감가상각", r"상각비", r"손상"],
        label="capex_total",
        mode="sum",
        abs_value=True,
    )

    investing_cf, investing_source = _match_cashflow_amount_by_priority(
        raw_cfs,
        raw_ofs,
        [
            r"^투자활동현금흐름$",
            r"투자활동.*현금흐름",
            r"투자활동으로인한현금흐름",
            r"투자활동으로부터의현금흐름",
            r"투자활동순현금흐름",
        ],
        [r"유형", r"무형", r"영업", r"재무"],
        label="investing_cash_flow",
        mode="first",
        abs_value=False,
    )

    ocf, ocf_source = _match_cashflow_amount_by_priority(
        raw_cfs,
        raw_ofs,
        [
            r"^영업활동현금흐름$",
            r"영업활동.*현금흐름",
            r"영업활동으로인한현금흐름",
            r"영업활동으로부터의현금흐름",
            r"영업활동순현금흐름",
        ],
        [r"투자", r"재무"],
        label="ocf",
        mode="first",
        abs_value=False,
    )

    result["capex_ppe"] = ppe
    result["capex_intangible"] = intangible
    result["investing_cash_flow"] = investing_cf
    result["ocf"] = ocf

    if ppe_source:
        source_map["capex_ppe"] = ppe_source
    if intangible_source:
        source_map["capex_intangible"] = intangible_source
    if investing_source:
        source_map["investing_cash_flow"] = investing_source
    if ocf_source:
        source_map["ocf"] = ocf_source

    if ppe is not None or intangible is not None:
        result["capex_total"] = float(ppe or 0) + float(intangible or 0)
        source_map["capex_total"] = "capex_ppe + capex_intangible"
    elif combined is not None:
        result["capex_total"] = combined
        source_map["capex_total"] = combined_source or "COMBINED_CAPEX_ACCOUNT"

    missing_fields = []
    for field in ["capex_ppe", "capex_intangible", "capex_total", "investing_cash_flow", "ocf"]:
        if result.get(field) is None:
            missing_fields.append(field)

    result["capex_source_map"] = ";".join(f"{k}:{v}" for k, v in sorted(source_map.items()))
    result["capex_missing_fields"] = ";".join(missing_fields)
    return result


def normalize_interest(raw_cfs: dict, raw_ofs: dict = None):
    for raw in [raw_cfs, raw_ofs]:
        if not raw:
            continue

        df = pd.DataFrame(raw.get("list", []))
        if df.empty:
            continue

        patterns = [
            r"이자비용",
            r"차입금.*이자",
            r"사채.*이자",
            r"지급이자",
            r"금융원가",
            r"금융비용",
        ]

        for pattern in patterns:
            temp = df[df["account_nm"].str.contains(pattern, na=False, regex=True)]
            if not temp.empty:
                return _to_number(temp.iloc[0].get("thstrm_amount"))

    return None


# =========================
# 차입금/사채/리스부채 구조
# =========================
# Finance Intake는 여신심사 관점에서 차입금 구조의 원천값을 만들어야 합니다.
# 기존 재무제표 수집 흐름은 유지하고, DART 전체 재무제표 계정(CFS 우선, OFS 보완)과
# 사업보고서 XML 주석 표를 보조적으로 읽어 아래 7개 필드를 채웁니다.
#   - short_term_borrowings
#   - current_portion_lt_debt
#   - long_term_borrowings
#   - bonds
#   - lease_liabilities
#   - total_interest_bearing_debt
#   - cash_and_cash_equivalents

_DEBT_FIELDS = [
    "short_term_borrowings",
    "current_portion_lt_debt",
    "long_term_borrowings",
    "bonds",
    "lease_liabilities",
    "cash_and_cash_equivalents",
]

_DEBT_FIELD_LABELS = {
    "short_term_borrowings": "단기차입금",
    "current_portion_lt_debt": "유동성장기부채",
    "long_term_borrowings": "장기차입금",
    "bonds": "사채",
    "lease_liabilities": "리스부채",
    "cash_and_cash_equivalents": "현금및현금성자산",
}


def _clean_account_name(value) -> str:
    text = str(value or "").strip()
    text = re.sub(r"\s+", "", text)
    text = text.replace("ㆍ", "").replace("·", "")
    return text


def _amount_from_series(value):
    parsed = _to_number(value)
    if parsed is None:
        return None
    return float(parsed)


def _build_account_df(raw: dict | None) -> pd.DataFrame:
    if not raw:
        return pd.DataFrame()
    df = pd.DataFrame(raw.get("list", []))
    if df.empty or "account_nm" not in df.columns:
        return pd.DataFrame()
    df = df.copy()
    df["_account_clean"] = df["account_nm"].map(_clean_account_name)
    if "thstrm_amount" not in df.columns:
        df["thstrm_amount"] = None
    if "sj_div" not in df.columns:
        df["sj_div"] = None
    return df


def _match_account_amount(
    df: pd.DataFrame,
    include_patterns: list[str],
    exclude_patterns: list[str] | None = None,
    *,
    sj_div: str | None = "BS",
    mode: str = "sum",
):
    """DART 계정명에서 금액을 추출합니다.

    - include_patterns: 공백 제거 후 계정명 기준 정규식
    - exclude_patterns: subtotal/중복 가능 계정을 배제하기 위한 정규식
    - mode="sum": 서로 다른 세부 계정을 합산
    - mode="first": 가장 먼저 발견된 단일 계정 사용
    """
    if df.empty:
        return None

    work = df.copy()
    if sj_div and "sj_div" in work.columns:
        work = work[work["sj_div"].astype(str).str.upper().eq(sj_div.upper())]
    if work.empty:
        return None

    mask = False
    for pattern in include_patterns:
        mask = mask | work["_account_clean"].str.contains(pattern, na=False, regex=True)
    matched = work[mask].copy()

    if exclude_patterns:
        ex_mask = False
        for pattern in exclude_patterns:
            ex_mask = ex_mask | matched["_account_clean"].str.contains(pattern, na=False, regex=True)
        matched = matched[~ex_mask]

    if matched.empty:
        return None

    matched["_amount"] = matched["thstrm_amount"].map(_amount_from_series)
    matched = matched.dropna(subset=["_amount"])
    if matched.empty:
        return None

    # 동일 계정명이 여러 fs_div/row로 반복되는 경우 마지막 값을 우선합니다.
    matched = matched.drop_duplicates(subset=["_account_clean"], keep="last")

    if mode == "first":
        return float(matched.iloc[0]["_amount"])
    return float(matched["_amount"].sum())


def _infer_xml_table_multiplier(table_text: str) -> int:
    compact = _clean_account_name(table_text)
    if re.search(r"단위[:：]?백만원|단위는백만원|금액단위[:：]?백만원", compact):
        return 1_000_000
    if re.search(r"단위[:：]?천원|단위는천원|금액단위[:：]?천원", compact):
        return 1_000
    if re.search(r"단위[:：]?억원|단위는억원|금액단위[:：]?억원", compact):
        return 100_000_000
    return 1


def _xml_row_amount(row: list[str], multiplier: int):
    # 첫 셀은 보통 계정명/구분이므로 금액 후보에서 제외합니다.
    candidates = []
    for cell in row[1:]:
        value = _to_number(cell)
        if value is not None:
            candidates.append(value)
    if not candidates:
        return None
    # 사업보고서 표는 대체로 당기 금액이 첫 번째 숫자 열입니다.
    return float(candidates[0]) * multiplier


def _classify_debt_xml_label(label: str) -> str | None:
    text = _clean_account_name(label)
    if not text or re.search(r"합계|총계|소계|계$|장부금액|공정가치", text):
        return None

    if re.search(r"현금및현금성자산|현금성자산", text):
        return "cash_and_cash_equivalents"
    if re.search(r"유동성.*(장기차입|장기부채|사채|전환사채|신주인수권|교환사채)|유동성장기", text):
        return "current_portion_lt_debt"
    if re.search(r"단기차입|단기차입부채|유동차입", text) and not re.search(r"장기|사채|리스", text):
        return "short_term_borrowings"
    if re.search(r"장기차입|장기차입부채|비유동차입", text) and not re.search(r"유동성|사채|리스", text):
        return "long_term_borrowings"
    if re.search(r"금융리스부채|리스부채", text):
        return "lease_liabilities"
    if re.search(r"전환사채|신주인수권부사채|교환사채|회사채|사채", text) and not re.search(r"유동성", text):
        return "bonds"
    return None


def _extract_debt_from_xml_tables(zip_bytes) -> dict[str, float | None]:
    result: dict[str, float | None] = {field: None for field in _DEBT_FIELDS}
    if not zip_bytes:
        return result

    try:
        tables = _extract_xml_tables(zip_bytes)
    except Exception:
        return result

    # field -> label -> amount. 같은 라벨이 여러 표에 반복되면 절댓값이 큰 값을 사용합니다.
    buckets: dict[str, dict[str, float]] = {field: {} for field in _DEBT_FIELDS}

    for rows in tables:
        table_text = " ".join(" ".join(row) for row in rows)
        if not re.search(r"차입|사채|리스부채|현금및현금성자산|만기|유동성위험", table_text):
            continue
        multiplier = _infer_xml_table_multiplier(table_text)

        for row in rows:
            if not row:
                continue
            label = str(row[0] or "").strip()
            field = _classify_debt_xml_label(label)
            if field is None:
                continue
            amount = _xml_row_amount(row, multiplier)
            if amount is None:
                continue
            label_key = _clean_account_name(label)
            prev = buckets[field].get(label_key)
            if prev is None or abs(amount) > abs(prev):
                buckets[field][label_key] = amount

    for field, items in buckets.items():
        if not items:
            continue

        # 리스부채는 '리스부채' 총액과 유동/비유동 세부 항목이 같이 있으면 세부 항목 합산을 우선합니다.
        if field == "lease_liabilities":
            child_items = {
                k: v for k, v in items.items()
                if re.search(r"유동|비유동|장기|단기", k)
            }
            use_items = child_items or items
            result[field] = float(sum(use_items.values()))
        else:
            result[field] = float(sum(items.values()))

    return result


def normalize_debt_structure(raw_cfs: dict, raw_ofs: dict = None, report_zip=None) -> dict:
    """차입금·사채·리스부채·현금성자산 원천값을 정규화합니다.

    우선순위:
      1) DART 전체 재무제표 CFS 계정
      2) DART 전체 재무제표 OFS 계정
      3) 사업보고서 XML 주석 표 fallback

    반환 금액 단위는 기존 finance CSV와 동일하게 원 단위입니다.
    """
    cfs_df = _build_account_df(raw_cfs)
    ofs_df = _build_account_df(raw_ofs)
    xml_fallback = _extract_debt_from_xml_tables(report_zip)

    field_specs = {
        "short_term_borrowings": {
            "include": [r"^단기차입금$", r"^단기차입부채$", r"^유동차입금$", r"^유동성차입금$"],
            "exclude": [r"장기", r"사채", r"리스"],
        },
        "current_portion_lt_debt": {
            "include": [r"유동성.*장기.*차입", r"유동성.*장기.*부채", r"유동성.*사채", r"유동성.*전환사채", r"유동성.*신주인수권", r"유동성.*교환사채"],
            "exclude": [r"리스"],
        },
        "long_term_borrowings": {
            "include": [r"^장기차입금$", r"^장기차입부채$", r"^비유동차입금$", r"^비유동성차입금$", r"장기성차입금"],
            "exclude": [r"유동성", r"사채", r"리스"],
        },
        "bonds": {
            "include": [r"^사채$", r"^장기사채$", r"^회사채$", r"^전환사채$", r"^신주인수권부사채$", r"^교환사채$", r"비유동.*사채"],
            "exclude": [r"유동성", r"리스"],
        },
        "lease_liabilities": {
            "include": [r"금융리스부채", r"리스부채"],
            "exclude": [],
        },
        "cash_and_cash_equivalents": {
            "include": [r"^현금및현금성자산$", r"^현금성자산$", r"^현금및예치금$", r"^현금및현금성예치금$"],
            "exclude": [r"사용제한", r"담보", r"단기금융상품"],
            "mode": "first",
        },
    }

    result: dict[str, object] = {}
    source_map: dict[str, str] = {}

    for field, spec in field_specs.items():
        amount = None
        source = None
        for source_name, df in [("DART_CFS_ACCOUNTS", cfs_df), ("DART_OFS_ACCOUNTS", ofs_df)]:
            amount = _match_account_amount(
                df,
                spec["include"],
                spec.get("exclude", []),
                sj_div="BS",
                mode=str(spec.get("mode", "sum")),
            )
            if amount is not None:
                source = source_name
                break
        if amount is None:
            amount = xml_fallback.get(field)
            if amount is not None:
                source = "DART_BUSINESS_REPORT_XML_NOTE"

        result[field] = amount
        if source:
            source_map[field] = source

    component_fields = [
        "short_term_borrowings",
        "current_portion_lt_debt",
        "long_term_borrowings",
        "bonds",
        "lease_liabilities",
    ]
    component_values = [result.get(field) for field in component_fields]
    known_components = [float(v) for v in component_values if v is not None]

    if known_components:
        total_debt = float(sum(known_components))
        total_source = "SUM_OF_DEBT_COMPONENTS"
    else:
        total_debt = None
        total_source = None
        for source_name, df in [("DART_CFS_ACCOUNTS", cfs_df), ("DART_OFS_ACCOUNTS", ofs_df)]:
            total_debt = _match_account_amount(
                df,
                [r"^차입금및사채$", r"^차입금및회사채$", r"^총차입금$", r"^이자부부채$", r"^이자부금융부채$"],
                [r"한도", r"약정"],
                sj_div="BS",
                mode="first",
            )
            if total_debt is not None:
                total_source = source_name
                break

    result["total_interest_bearing_debt"] = total_debt
    if total_source:
        source_map["total_interest_bearing_debt"] = total_source

    cash = result.get("cash_and_cash_equivalents")
    if total_debt is not None and cash is not None:
        result["net_debt"] = float(total_debt) - float(cash)
        source_map["net_debt"] = "total_interest_bearing_debt - cash_and_cash_equivalents"
    else:
        result["net_debt"] = None

    missing_fields = [
        field for field in [*component_fields, "cash_and_cash_equivalents"]
        if result.get(field) is None
    ]
    result["debt_structure_source_map"] = ";".join(f"{k}:{v}" for k, v in sorted(source_map.items()))
    result["debt_structure_missing_fields"] = ";".join(missing_fields)

    return result


def _extract_xml_text(zip_bytes):
    with zipfile.ZipFile(BytesIO(zip_bytes)) as zf:
        xml_name = zf.namelist()[0]
        raw = zf.read(xml_name).decode("utf-8", errors="ignore")
        soup = _safe_xml_soup(raw)
        return soup.get_text("\n", strip=True)


def _extract_xml_tables(zip_bytes):
    tables = []

    with zipfile.ZipFile(BytesIO(zip_bytes)) as zf:
        for xml_name in zf.namelist():
            raw = zf.read(xml_name).decode("utf-8", errors="ignore")
            soup = _safe_xml_soup(raw)

            for table in soup.find_all("table"):
                rows = []

                for tr in table.find_all("tr"):
                    cells = []

                    for cell in tr.find_all(["th", "td"]):
                        txt = cell.get_text(" ", strip=True)
                        cells.append(txt)

                    if cells:
                        rows.append(cells)

                if rows:
                    tables.append(rows)

    return tables


# =========================
# 차입금 만기구조
# =========================
# DART 주석 표의 만기분석은 회사마다 표 구조가 다르므로 보수적으로 처리합니다.
# 1) 사업보고서 XML 표에서 차입금/사채/리스부채 행과 만기 bucket 열을 찾습니다.
# 2) XML에서 찾지 못해도 핵심 지표인 1년 내 만기도래 금액은
#    단기차입금 + 유동성장기부채 계정으로 계산합니다.
# 3) 1~2년, 2~5년, 5년 초과 bucket은 원천 표가 없으면 임의 추정하지 않고 결측으로 둡니다.

_MATURITY_BUCKET_FIELDS = [
    "maturity_bucket_1y",
    "maturity_bucket_1_2y",
    "maturity_bucket_2_5y",
    "maturity_bucket_over_5y",
]


def _normalize_maturity_text(value) -> str:
    text = _clean_account_name(value)
    text = text.replace("개월", "개월")
    text = text.replace("이하", "이내")
    text = text.replace("미만", "이내")
    text = text.replace("초과", "초과")
    return text


def _classify_maturity_header(header: str) -> str | None:
    """만기분석 표의 열 제목을 표준 bucket으로 분류합니다."""
    text = _normalize_maturity_text(header)
    if not text:
        return None

    # 합계/장부금액/비파생금융부채 등은 bucket 열이 아닙니다.
    if re.search(r"합계|총계|장부금액|장부가액|계약상현금흐름|현재가치|공정가치", text):
        return None

    # 1년 이내: 3개월 이하, 3개월~1년, 6개월~1년 등도 모두 1년 내 bucket으로 합산합니다.
    if re.search(r"1년이내|1년이하|1년미만|12개월이내|12개월이하|3개월이내|6개월이내|3개월초과1년이내|6개월초과1년이내|1년미만", text):
        return "maturity_bucket_1y"
    if re.search(r"1년내", text):
        return "maturity_bucket_1y"

    # 1년 초과~2년 이내
    if re.search(r"1년초과2년이내|1년이상2년이내|1년후2년이내|1년~2년|1년-2년|1년에서2년", text):
        return "maturity_bucket_1_2y"

    # 2년 초과~5년 이내. 회사별로 2~3년, 3~4년, 4~5년으로 나뉜 경우도 합산합니다.
    if re.search(r"2년초과5년이내|2년이상5년이내|2년후5년이내|2년~5년|2년-5년|2년에서5년", text):
        return "maturity_bucket_2_5y"
    if re.search(r"2년초과3년이내|3년초과4년이내|4년초과5년이내|2년~3년|3년~4년|4년~5년|2년-3년|3년-4년|4년-5년", text):
        return "maturity_bucket_2_5y"

    # 5년 초과
    if re.search(r"5년초과|5년이후|5년후|5년이상", text):
        return "maturity_bucket_over_5y"

    return None


def _is_debt_maturity_row(label: str) -> bool:
    """만기분석 표에서 이자성 차입금 관련 행만 선별합니다."""
    text = _clean_account_name(label)
    if not text:
        return False

    # 매입채무/미지급금/기타금융부채는 금융부채 만기표에 자주 나오지만
    # 차입금 만기구조 분모와 맞지 않으므로 제외합니다.
    if re.search(r"매입채무|미지급|기타금융부채|파생|보증|리스채권|충당부채|예수금|임대보증금|금융보증", text):
        return False

    return bool(re.search(r"차입금|차입부채|사채|회사채|전환사채|신주인수권부사채|교환사채|리스부채|금융리스부채", text))


def _extract_maturity_from_xml_tables(zip_bytes) -> dict[str, object]:
    """사업보고서 XML 주석 표에서 차입금 만기 bucket 금액을 추출합니다.

    반환 금액 단위는 원 단위입니다. 표를 확신하기 어려운 경우에는 값을 만들지 않습니다.
    """
    result: dict[str, object] = {field: None for field in _MATURITY_BUCKET_FIELDS}
    result["maturity_structure_source_map"] = ""
    result["maturity_structure_missing_fields"] = ""

    if not zip_bytes:
        result["maturity_structure_missing_fields"] = ";".join(_MATURITY_BUCKET_FIELDS)
        return result

    try:
        tables = _extract_xml_tables(zip_bytes)
    except Exception:
        result["maturity_structure_missing_fields"] = ";".join(_MATURITY_BUCKET_FIELDS)
        return result

    bucket_values: dict[str, list[float]] = {field: [] for field in _MATURITY_BUCKET_FIELDS}

    for rows in tables:
        if not rows:
            continue

        table_text = " ".join(" ".join(row) for row in rows)
        compact = _clean_account_name(table_text)
        # 표 제목이 table 밖에 있는 경우도 있어, 본문에 만기라는 단어가 없어도
        # 1년/2년/5년/개월 bucket 헤더와 차입금 행이 있으면 후보로 봅니다.
        if not re.search(r"만기|유동성위험|계약상현금흐름|잔존만기|상환|1년|2년|5년|개월", compact):
            continue
        if not re.search(r"차입|사채|리스부채|금융부채", compact):
            continue

        multiplier = _infer_xml_table_multiplier(table_text)

        # 헤더 후보는 앞쪽 여러 행을 함께 봅니다. DART 표는 다단 헤더가 많기 때문입니다.
        max_cols = max((len(row) for row in rows), default=0)
        col_to_bucket: dict[int, str] = {}
        for idx in range(max_cols):
            header_text = " ".join(str(row[idx]) for row in rows[:4] if idx < len(row))
            bucket = _classify_maturity_header(header_text)
            if bucket:
                col_to_bucket[idx] = bucket

        if not col_to_bucket:
            continue

        table_bucket_sum = {field: 0.0 for field in _MATURITY_BUCKET_FIELDS}
        matched_row_count = 0
        for row in rows:
            if not row:
                continue
            label = str(row[0] or "")
            if not _is_debt_maturity_row(label):
                continue
            matched_row_count += 1
            for idx, bucket in col_to_bucket.items():
                if idx >= len(row):
                    continue
                amount = _to_number(row[idx])
                if amount is None:
                    continue
                table_bucket_sum[bucket] += abs(float(amount)) * multiplier

        if matched_row_count == 0:
            continue

        for bucket, amount in table_bucket_sum.items():
            if amount != 0:
                bucket_values[bucket].append(float(amount))

    source_map: dict[str, str] = {}
    for bucket, values in bucket_values.items():
        if not values:
            continue
        # 같은 만기표가 여러 번 반복되면 중복합산을 피하기 위해 절댓값이 큰 값을 사용합니다.
        result[bucket] = float(max(values, key=abs))
        source_map[bucket] = "DART_BUSINESS_REPORT_XML_MATURITY_NOTE"

    result["maturity_structure_source_map"] = ";".join(f"{k}:{v}" for k, v in sorted(source_map.items()))
    result["maturity_structure_missing_fields"] = ";".join(
        field for field in _MATURITY_BUCKET_FIELDS if result.get(field) is None
    )
    return result


def normalize_maturity_structure(debt: dict, report_zip=None) -> dict:
    """차입금 만기구조를 정규화합니다.

    핵심 산출값:
      - maturity_bucket_1y: 1년 내 만기도래 금액
      - maturity_bucket_1_2y: 1년 초과~2년 이내 만기도래 금액
      - maturity_bucket_2_5y: 2년 초과~5년 이내 만기도래 금액
      - maturity_bucket_over_5y: 5년 초과 만기도래 금액

    debt_due_within_1y_ratio는 compute_financial_metrics()에서
    maturity_bucket_1y / total_interest_bearing_debt × 100으로 계산합니다.
    """
    xml_result = _extract_maturity_from_xml_tables(report_zip)
    result: dict[str, object] = {field: xml_result.get(field) for field in _MATURITY_BUCKET_FIELDS}

    source_parts = []
    if xml_result.get("maturity_structure_source_map"):
        source_parts.append(str(xml_result.get("maturity_structure_source_map")))

    # 가장 중요한 1년 내 만기도래 금액은 주석 표가 없어도 BS 계정으로 안전하게 산출합니다.
    # 기획안 산식: 단기차입금 + 유동성장기부채
    if result.get("maturity_bucket_1y") is None:
        st = debt.get("short_term_borrowings") if debt else None
        cp = debt.get("current_portion_lt_debt") if debt else None
        if st is not None or cp is not None:
            result["maturity_bucket_1y"] = float(st or 0) + float(cp or 0)
            source_parts.append("maturity_bucket_1y:short_term_borrowings + current_portion_lt_debt")

    missing_fields = [field for field in _MATURITY_BUCKET_FIELDS if result.get(field) is None]
    result["maturity_structure_source_map"] = ";".join(part for part in source_parts if part)
    result["maturity_structure_missing_fields"] = ";".join(missing_fields)
    return result


# =========================
# 감가상각비/무형자산상각비/EBITDA 보조 원천값
# =========================
# EBITDA는 여신심사 상환능력 지표(Net Debt/EBITDA, Debt/EBITDA 등)의 분모로 쓰이므로
# Finance Intake에서 operating_income과 함께 감가상각·무형자산상각 원천값을 보존합니다.
# 기존 normalize_amortization()은 레거시 호환을 위해 남겨두고, 신규 CSV에는 아래 함수의
# 표준 컬럼(depreciation, amortization, depreciation_amortization_total)을 사용합니다.

_DA_FIELDS = [
    "depreciation",
    "amortization",
    "depreciation_amortization_total",
]


def _safe_abs_amount(value):
    if value is None:
        return None
    try:
        return abs(float(value))
    except Exception:
        return None


def _match_account_amount_by_priority(
    cfs_df: pd.DataFrame,
    ofs_df: pd.DataFrame,
    include_patterns: list[str],
    exclude_patterns: list[str] | None = None,
    *,
    label: str,
):
    """DART 계정에서 CF → IS 순서로 비용성 계정을 찾습니다.

    감가상각비와 무형자산상각비는 BS의 누계액/장부금액 계정과 혼동되면 안 되므로
    재무상태표(BS)는 검색하지 않습니다. CFS를 우선하고, 없을 때 OFS를 보완 사용합니다.
    """
    for source_name, df in [
        ("DART_CFS_CF_ACCOUNTS", cfs_df),
        ("DART_CFS_IS_ACCOUNTS", cfs_df),
        ("DART_OFS_CF_ACCOUNTS", ofs_df),
        ("DART_OFS_IS_ACCOUNTS", ofs_df),
    ]:
        sj_div = "CF" if "_CF_" in source_name else "IS"
        amount = _match_account_amount(
            df,
            include_patterns,
            exclude_patterns or [],
            sj_div=sj_div,
            mode="sum",
        )
        amount = _safe_abs_amount(amount)
        if amount is not None:
            return amount, f"{source_name}:{label}"
    return None, None


def _classify_da_xml_label(label: str) -> str | None:
    text = _clean_account_name(label)
    if not text:
        return None

    # 재무상태표성 누계/장부가/변동표 항목은 비용 원천값이 아니므로 제외합니다.
    if re.search(r"누계|장부금액|장부가액|취득원가|기초|기말|처분|손상|환산|대체|증가|감소", text):
        return None

    if re.search(r"감가상각.*무형자산상각|무형자산상각.*감가상각", text):
        return "depreciation_amortization_total"
    if re.search(r"^감가상각비$|유형자산감가상각비|사용권자산감가상각비", text):
        return "depreciation"
    if re.search(r"^무형자산상각비$|무형자산.*상각비|개발비상각|기타상각비", text):
        return "amortization"
    return None


def _extract_da_from_xml_tables(zip_bytes) -> dict[str, float | None]:
    result: dict[str, float | None] = {field: None for field in _DA_FIELDS}
    if not zip_bytes:
        return result

    try:
        tables = _extract_xml_tables(zip_bytes)
    except Exception:
        return result

    buckets: dict[str, list[float]] = {field: [] for field in _DA_FIELDS}

    for rows in tables:
        table_text = " ".join(" ".join(row) for row in rows)
        compact = _clean_account_name(table_text)
        if not re.search(r"감가상각|무형자산상각|기타상각비|개발비상각", compact):
            continue

        # PPE/무형자산 변동표는 열별 장부금액 표일 가능성이 높아 보수적으로 제외합니다.
        if re.search(r"취득원가|상각누계액|손상차손누계액|기초장부금액|기말장부금액", compact):
            continue

        multiplier = _infer_xml_table_multiplier(table_text)
        for row in rows:
            if not row:
                continue
            field = _classify_da_xml_label(str(row[0] or ""))
            if field is None:
                continue
            amount = _xml_row_amount(row, multiplier)
            amount = _safe_abs_amount(amount)
            if amount is not None:
                buckets[field].append(amount)

    for field, values in buckets.items():
        if not values:
            continue
        # 같은 항목이 여러 표에 반복되면 중복합산을 피하기 위해 가장 큰 값을 사용합니다.
        result[field] = float(max(values, key=abs))

    return result


def normalize_depreciation_amortization(raw_cfs: dict, raw_ofs: dict = None, report_zip=None, year: int | None = None) -> dict:
    """감가상각비·무형자산상각비 원천값을 정규화합니다.

    반환 컬럼:
      - depreciation: 감가상각비
      - amortization: 무형자산상각비
      - depreciation_amortization_total: 감가상각비+무형자산상각비 합계 또는 결합 계정
      - da_source_map: 각 값의 원천
      - da_missing_fields: 누락 필드 진단값

    EBITDA와 EBITDA margin은 compute_financial_metrics()에서 계산합니다.
    """
    cfs_df = _build_account_df(raw_cfs)
    ofs_df = _build_account_df(raw_ofs)
    xml_fallback = _extract_da_from_xml_tables(report_zip)

    dep_patterns = [
        r"^감가상각비$",
        r"유형자산.*감가상각비",
        r"사용권자산.*감가상각비",
        r"감가상각비.*유형자산",
    ]
    amort_patterns = [
        r"^무형자산상각비$",
        r"무형자산.*상각비",
        r"영업권이외의무형자산.*상각",
        r"개발비.*상각",
        r"기타상각비",
    ]
    combined_patterns = [
        r"감가상각비.*무형자산상각비",
        r"무형자산상각비.*감가상각비",
        r"감가상각및무형자산상각",
        r"감가상각비와무형자산상각비",
        r"감가상각비및상각비",
    ]
    common_excludes = [
        r"누계",
        r"충당금",
        r"장부",
        r"취득",
        r"처분",
        r"손상",
        r"감소",
        r"증가",
        r"리스료",
    ]

    result: dict[str, object] = {
        "depreciation": None,
        "amortization": None,
        "depreciation_amortization_total": None,
    }
    source_map: dict[str, str] = {}

    dep, dep_source = _match_account_amount_by_priority(
        cfs_df, ofs_df, dep_patterns, common_excludes + [r"무형"], label="depreciation"
    )
    amort, amort_source = _match_account_amount_by_priority(
        cfs_df, ofs_df, amort_patterns, common_excludes + [r"감가"], label="amortization"
    )
    combined, combined_source = _match_account_amount_by_priority(
        cfs_df, ofs_df, combined_patterns, common_excludes, label="depreciation_amortization_total"
    )

    if dep is None and xml_fallback.get("depreciation") is not None:
        dep = xml_fallback.get("depreciation")
        dep_source = "DART_BUSINESS_REPORT_XML_NOTE:depreciation"
    if amort is None and xml_fallback.get("amortization") is not None:
        amort = xml_fallback.get("amortization")
        amort_source = "DART_BUSINESS_REPORT_XML_NOTE:amortization"
    if combined is None and xml_fallback.get("depreciation_amortization_total") is not None:
        combined = xml_fallback.get("depreciation_amortization_total")
        combined_source = "DART_BUSINESS_REPORT_XML_NOTE:depreciation_amortization_total"

    result["depreciation"] = dep
    result["amortization"] = amort
    if dep_source:
        source_map["depreciation"] = dep_source
    if amort_source:
        source_map["amortization"] = amort_source

    if dep is not None or amort is not None:
        result["depreciation_amortization_total"] = float(dep or 0) + float(amort or 0)
        source_map["depreciation_amortization_total"] = "depreciation + amortization"
    elif combined is not None:
        # 결합 계정만 있는 경우 EBITDA 계산에는 사용할 수 있도록 합계 컬럼에 보존합니다.
        result["depreciation_amortization_total"] = combined
        source_map["depreciation_amortization_total"] = combined_source or "COMBINED_DA_ACCOUNT"

    missing_fields = []
    for field in ["depreciation", "amortization"]:
        if result.get(field) is None:
            missing_fields.append(field)
    if result.get("depreciation_amortization_total") is None:
        missing_fields.append("depreciation_amortization_total")

    result["da_source_map"] = ";".join(f"{k}:{v}" for k, v in sorted(source_map.items()))
    result["da_missing_fields"] = ";".join(missing_fields)

    return result


def normalize_amortization(zip_bytes, year: int) -> dict:
    if not zip_bytes:
        return {
            "amort_cogs": None,
            "amort_sga": None,
            "amort_total": None,
        }

    try:
        tables = _extract_xml_tables(zip_bytes)

        for rows in tables:
            table_text = " ".join(" ".join(row) for row in rows)

            if not re.search(r"기타\s*상각비|영업권\s*이외의\s*무형자산|무형자산", table_text):
                continue

            if not re.search(r"매출원가|판매비|일반관리비|기능별|항목", table_text):
                continue

            for row in rows:
                row_text = " ".join(row)

                if not re.search(r"기타\s*상각비|영업권\s*이외의\s*무형자산", row_text):
                    continue

                nums = [_to_number(x) for x in row]
                nums = [x for x in nums if x is not None]

                if len(nums) >= 3:
                    return {
                        "amort_cogs": nums[-3] * 1000,
                        "amort_sga": nums[-2] * 1000,
                        "amort_total": nums[-1] * 1000,
                    }

                if len(nums) == 2:
                    return {
                        "amort_cogs": 0,
                        "amort_sga": nums[-2] * 1000,
                        "amort_total": nums[-1] * 1000,
                    }

    except Exception:
        pass

    return {
        "amort_cogs": None,
        "amort_sga": None,
        "amort_total": None,
    }


def normalize_rnd_from_xml(zip_bytes, year: int):
    if not zip_bytes:
        return None

    try:
        text = _extract_xml_text(zip_bytes)
        lines = text.splitlines()

        num_pattern = re.compile(r"\(?-?\d[\d,]*\)?")

        keyword_patterns = [
            r"연구\s*개발\s*비",
            r"연구\s*개발\s*비용",
            r"경상\s*연구\s*개발\s*비",
            r"개발\s*비",
            r"R\s*&\s*D",
        ]

        for i, line in enumerate(lines):
            if not any(re.search(p, line, re.IGNORECASE) for p in keyword_patterns):
                continue

            if re.search(r"활동|인력|조직|현황|과제|실적", line):
                continue

            window = lines[i:min(len(lines), i + 10)]
            context = " ".join(window)

            nums = num_pattern.findall(context)
            nums = [
                n.replace(",", "").replace("(", "-").replace(")", "")
                for n in nums
            ]

            parsed = []

            for n in nums:
                try:
                    parsed.append(abs(int(n)))
                except Exception:
                    pass

            parsed = [v for v in parsed if v >= 1_000_000_000]

            if parsed:
                return min(parsed)

    except Exception:
        pass

    return None


def compute_financial_metrics(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    numeric_exclude_cols = {
        "report_code",
        "report_name",
        "period_type",
        "debt_structure_source_map",
        "debt_structure_missing_fields",
        "da_source_map",
        "da_missing_fields",
        "repayment_capacity_source_map",
        "repayment_capacity_missing_fields",
        "maturity_structure_source_map",
        "maturity_structure_missing_fields",
        "capex_source_map",
        "capex_missing_fields",
        "rnd_source_map",
        "rnd_missing_fields",
        "growth_source_map",
        "sales_growth_basis",
        "operating_income_growth_basis",
        "growth_missing_fields",
    }
    for col in df.columns:
        if col != "year" and col not in numeric_exclude_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    def _safe_divide(numerator, denominator):
        """0 또는 결측 분모를 NaN 처리하는 안전 나눗셈."""
        numerator = pd.to_numeric(numerator, errors="coerce")
        denominator = pd.to_numeric(denominator, errors="coerce")
        denominator = denominator.where(denominator != 0, np.nan)
        result = numerator / denominator
        return result.replace([np.inf, -np.inf], np.nan)

    df["roe"] = _safe_divide(df["net_income"], df["total_equity"]) * 100

    df["operating_margin"] = (
        _safe_divide(df["operating_income"], df["sales"]) * 100
    )

    df["current_ratio_%"] = (
        _safe_divide(df["current_assets"], df["current_liabilities"]) * 100
    )
    df["debt_ratio"] = (
        _safe_divide(df["total_liabilities"], df["total_equity"]) * 100
    )
    df["interest_coverage"] = (
        _safe_divide(df["operating_income"], df["interest_expense"])
    )

    # EBITDA = 영업이익 + 감가상각비 + 무형자산상각비
    # 별도 감가상각/상각 계정이 없고 결합 D&A 계정만 있는 경우에는
    # depreciation_amortization_total을 우선 사용합니다.
    if "depreciation" not in df.columns:
        df["depreciation"] = np.nan
    if "amortization" not in df.columns:
        df["amortization"] = np.nan
    if "depreciation_amortization_total" not in df.columns:
        df["depreciation_amortization_total"] = np.nan

    da_total = df["depreciation_amortization_total"].where(
        df["depreciation_amortization_total"].notna(),
        df["depreciation"].fillna(0) + df["amortization"].fillna(0),
    )
    df["ebitda"] = df["operating_income"] + da_total
    df.loc[df["operating_income"].isna() | da_total.isna(), "ebitda"] = np.nan
    df["ebitda_margin"] = _safe_divide(df["ebitda"], df["sales"]) * 100

    # =========================
    # 상환능력 파생지표
    # =========================
    # ocf_coverage: 영업현금흐름 / 총이자성차입금
    # debt_to_ebitda: 총이자성차입금 / EBITDA
    # net_debt_to_ebitda: 순차입금 / EBITDA
    # ebitda_interest_coverage: EBITDA / 이자비용
    repayment_required_cols = [
        "ocf",
        "total_interest_bearing_debt",
        "net_debt",
        "ebitda",
        "interest_expense",
    ]
    for col in repayment_required_cols:
        if col not in df.columns:
            df[col] = np.nan

    df["ocf_coverage"] = _safe_divide(df["ocf"], df["total_interest_bearing_debt"])
    df["debt_to_ebitda"] = _safe_divide(df["total_interest_bearing_debt"], df["ebitda"])
    df["net_debt_to_ebitda"] = _safe_divide(df["net_debt"], df["ebitda"])
    df["ebitda_interest_coverage"] = _safe_divide(df["ebitda"], df["interest_expense"])

    source_entries = []
    if "ocf" in df.columns:
        source_entries.append("ocf:DART_CFS_CF_ACCOUNTS")
    if "total_interest_bearing_debt" in df.columns:
        source_entries.append("total_interest_bearing_debt:SUM_OF_DEBT_COMPONENTS")
    if "net_debt" in df.columns:
        source_entries.append("net_debt:total_interest_bearing_debt - cash_and_cash_equivalents")
    if "ebitda" in df.columns:
        source_entries.append("ebitda:operating_income + depreciation_amortization_total")
    if "interest_expense" in df.columns:
        source_entries.append("interest_expense:DART_CFS_OR_OFS_ACCOUNTS")
    source_entries.extend([
        "ocf_coverage:ocf / total_interest_bearing_debt",
        "debt_to_ebitda:total_interest_bearing_debt / ebitda",
        "net_debt_to_ebitda:net_debt / ebitda",
        "ebitda_interest_coverage:ebitda / interest_expense",
    ])
    df["repayment_capacity_source_map"] = ";".join(source_entries)

    missing_by_row = []
    for _, row in df.iterrows():
        missing = []
        for col in repayment_required_cols:
            val = row.get(col)
            if pd.isna(val):
                missing.append(col)
        denominator_checks = {
            "ocf_coverage_denominator_zero": row.get("total_interest_bearing_debt"),
            "debt_to_ebitda_denominator_zero": row.get("ebitda"),
            "net_debt_to_ebitda_denominator_zero": row.get("ebitda"),
            "ebitda_interest_coverage_denominator_zero": row.get("interest_expense"),
        }
        for label, val in denominator_checks.items():
            if pd.notna(val) and val == 0:
                missing.append(label)
        missing_by_row.append(";".join(missing) if missing else None)
    df["repayment_capacity_missing_fields"] = missing_by_row

    # =========================
    # 차입금 만기구조 파생지표
    # =========================
    # debt_due_within_1y_ratio = 1년 내 만기도래 금액 / 총이자성차입금 × 100
    # bucket 금액은 원 단위로 보존하고, 비중은 별도 ratio 컬럼으로 계산합니다.
    for col in [
        "maturity_bucket_1y",
        "maturity_bucket_1_2y",
        "maturity_bucket_2_5y",
        "maturity_bucket_over_5y",
        "total_interest_bearing_debt",
    ]:
        if col not in df.columns:
            df[col] = np.nan

    df["debt_due_within_1y_ratio"] = (
        _safe_divide(df["maturity_bucket_1y"], df["total_interest_bearing_debt"]) * 100
    )

    maturity_source_entries = []
    if "maturity_bucket_1y" in df.columns:
        maturity_source_entries.append("maturity_bucket_1y:DART_XML_MATURITY_NOTE_OR_SHORT_TERM_BORROWINGS_PLUS_CURRENT_PORTION_LT_DEBT")
    maturity_source_entries.extend([
        "debt_due_within_1y_ratio:maturity_bucket_1y / total_interest_bearing_debt * 100",
        "maturity_bucket_1_2y:DART_XML_MATURITY_NOTE_IF_AVAILABLE",
        "maturity_bucket_2_5y:DART_XML_MATURITY_NOTE_IF_AVAILABLE",
        "maturity_bucket_over_5y:DART_XML_MATURITY_NOTE_IF_AVAILABLE",
    ])

    # normalize_maturity_structure()에서 원천 map이 이미 있으면 유지하고,
    # 없으면 계산식 설명만 넣습니다.
    if "maturity_structure_source_map" not in df.columns:
        df["maturity_structure_source_map"] = ""
    df["maturity_structure_source_map"] = df["maturity_structure_source_map"].fillna("").astype(str)
    formula_map = ";".join(maturity_source_entries)
    df["maturity_structure_source_map"] = df["maturity_structure_source_map"].apply(
        lambda x: f"{x};{formula_map}" if x else formula_map
    )

    missing_by_row = []
    for _, row in df.iterrows():
        missing = []
        for col in [
            "maturity_bucket_1y",
            "maturity_bucket_1_2y",
            "maturity_bucket_2_5y",
            "maturity_bucket_over_5y",
        ]:
            if pd.isna(row.get(col)):
                missing.append(col)
        if pd.isna(row.get("total_interest_bearing_debt")):
            missing.append("total_interest_bearing_debt")
        elif row.get("total_interest_bearing_debt") == 0:
            missing.append("debt_due_within_1y_ratio_denominator_zero")
        missing_by_row.append(";".join(missing) if missing else None)
    df["maturity_structure_missing_fields"] = missing_by_row

    # =========================
    # R&D 집중도
    # =========================
    # R&D 비용은 회사별 공시 표기 방식 차이가 크므로 값이 없으면 0으로 보정하지 않고
    # NaN + missing field로 남깁니다.
    if "rnd" not in df.columns:
        df["rnd"] = np.nan
    if "rnd_source_map" not in df.columns:
        df["rnd_source_map"] = np.nan
    if "rnd_missing_fields" not in df.columns:
        df["rnd_missing_fields"] = np.nan

    df["rnd_intensity"] = _safe_divide(df["rnd"], df["sales"]) * 100
    rnd_missing_by_row = []
    for _, row in df.iterrows():
        missing = []
        if pd.isna(row.get("rnd")):
            missing.append("rnd")
        if pd.isna(row.get("sales")):
            missing.append("sales")
        elif row.get("sales") == 0:
            missing.append("rnd_intensity_denominator_zero")
        rnd_missing_by_row.append(";".join(missing) if missing else None)
    # runner에서 이미 결측 사유가 있으면 유지하고, 계산 단계에서 탐지한 결측만 보강합니다.
    existing_rnd_missing = df["rnd_missing_fields"].astype("object")
    df["rnd_missing_fields"] = [
        old if pd.notna(old) and str(old).strip() else new
        for old, new in zip(existing_rnd_missing, rnd_missing_by_row)
    ]

    df["rnd_source_map"] = df["rnd_source_map"].fillna("rnd:LOCAL_RND_CSV_OR_DART_XML_IF_AVAILABLE")

    # =========================
    # 성장성 지표
    # =========================
    # sales_growth / operating_income_growth는 annual-to-annual 비교일 때만 계산합니다.
    # 2026년 1분기보고서 같은 interim 값을 전년도 annual과 비교하면 -70%대처럼
    # 왜곡될 수 있으므로, sales_growth는 NaN으로 남기고 basis 컬럼에 사유를 기록합니다.
    if "period_type" not in df.columns:
        df["period_type"] = "annual"
    if "report_code" not in df.columns:
        df["report_code"] = np.nan

    df = df.sort_values("year").reset_index(drop=True)
    df["sales_growth"] = np.nan
    df["operating_income_growth"] = np.nan
    df["sales_growth_basis"] = None
    df["operating_income_growth_basis"] = None
    df["growth_missing_fields"] = None

    annual_lookup = {
        int(row["year"]): row
        for _, row in df.iterrows()
        if str(row.get("period_type", "")).lower() == "annual"
    }

    for idx, row in df.iterrows():
        year_val = int(row["year"]) if pd.notna(row.get("year")) else None
        period_type = str(row.get("period_type", "")).lower()
        missing = []

        if period_type != "annual":
            basis = "SKIPPED_INTERIM_NOT_ANNUAL_COMPARABLE"
            df.at[idx, "sales_growth_basis"] = basis
            df.at[idx, "operating_income_growth_basis"] = basis
            missing.append("annual_comparable_prior_period")
            df.at[idx, "growth_missing_fields"] = ";".join(missing)
            continue

        prior = annual_lookup.get(year_val - 1) if year_val is not None else None
        if prior is None:
            df.at[idx, "sales_growth_basis"] = "NO_PRIOR_ANNUAL_REPORT"
            df.at[idx, "operating_income_growth_basis"] = "NO_PRIOR_ANNUAL_REPORT"
            missing.append("prior_annual_report")
        else:
            cur_sales = row.get("sales")
            prior_sales = prior.get("sales")
            if pd.notna(cur_sales) and pd.notna(prior_sales) and prior_sales != 0:
                df.at[idx, "sales_growth"] = ((cur_sales - prior_sales) / prior_sales) * 100
                df.at[idx, "sales_growth_basis"] = "ANNUAL_TO_PRIOR_ANNUAL"
            else:
                df.at[idx, "sales_growth_basis"] = "MISSING_OR_ZERO_PRIOR_ANNUAL_SALES"
                missing.append("sales_or_prior_sales")

            cur_op = row.get("operating_income")
            prior_op = prior.get("operating_income")
            if pd.notna(cur_op) and pd.notna(prior_op) and prior_op != 0:
                df.at[idx, "operating_income_growth"] = ((cur_op - prior_op) / abs(prior_op)) * 100
                df.at[idx, "operating_income_growth_basis"] = "ANNUAL_TO_PRIOR_ANNUAL_ABS_DENOMINATOR"
            else:
                df.at[idx, "operating_income_growth_basis"] = "MISSING_OR_ZERO_PRIOR_ANNUAL_OPERATING_INCOME"
                missing.append("operating_income_or_prior_operating_income")

        df.at[idx, "growth_missing_fields"] = ";".join(missing) if missing else None

    df["growth_source_map"] = (
        "sales_growth:annual_report_sales_vs_prior_annual_report_sales;"
        "operating_income_growth:(annual_operating_income-prior_annual_operating_income)/abs(prior_annual_operating_income);"
        "interim_growth:skipped_to_prevent_quarter_vs_annual_misinterpretation"
    )

    return df


# =========================
# stock
# =========================

def normalize_stock_price(df: pd.DataFrame, price_col: str = "Close") -> pd.DataFrame:
    df = df.copy()
    df["Return"] = df[price_col].pct_change()
    return df


def normalize_market_return(
    df: pd.DataFrame,
    mkt: pd.DataFrame,
    price_col: str = "Close",
) -> pd.DataFrame:
    df = df.copy()
    mkt = mkt.copy()

    mkt = mkt[[price_col]].rename(columns={price_col: "Market_Close"})
    mkt["market_return"] = mkt["Market_Close"].pct_change()

    df = df.join(mkt[["Market_Close", "market_return"]], how="left")
    df["market_return"] = df["market_return"].ffill()
    df["ABNRET"] = df["Return"] - df["market_return"]

    return df


def normalize_stock_risk_metrics(
    df: pd.DataFrame,
    return_col: str = "Return",
    market_return_col: str = "market_return",
    annualize: bool = True,
) -> pd.DataFrame:
    """
    Finance Intake 주가 리스크 지표를 계산합니다.

    기존 주가 컬럼을 삭제하지 않고 다음 파생 컬럼만 추가합니다.
      - volatility_20d / 60d / 120d: 일별 수익률 rolling 표준편차
      - beta_20d / 60d / 120d: 개별 수익률과 시장수익률의 rolling beta

    산식:
      volatility_Nd = std(stock_return, N trading days) * sqrt(252)
      beta_Nd = cov(stock_return, market_return, N trading days) / var(market_return, N trading days)

    분모가 0이거나 입력 수익률이 부족한 경우에는 임의값을 넣지 않고 NaN으로 둡니다.
    """
    df = df.copy()

    windows = [20, 60, 120]
    trading_days = 252.0
    annualizer = np.sqrt(trading_days) if annualize else 1.0

    if return_col not in df.columns:
        for w in windows:
            df[f"volatility_{w}d"] = np.nan
            df[f"beta_{w}d"] = np.nan
        df["stock_risk_source_map"] = None
        df["stock_risk_missing_fields"] = "return"
        return df

    stock_ret = pd.to_numeric(df[return_col], errors="coerce")

    if market_return_col in df.columns:
        market_ret = pd.to_numeric(df[market_return_col], errors="coerce")
    else:
        market_ret = pd.Series(np.nan, index=df.index, dtype="float64")

    missing_by_row = []
    for w in windows:
        # min_periods는 window 전체를 요구합니다. 금융 리스크 지표는 관측치가 충분할 때만 계산합니다.
        vol_col = f"volatility_{w}d"
        beta_col = f"beta_{w}d"

        df[vol_col] = stock_ret.rolling(window=w, min_periods=w).std() * annualizer

        cov = stock_ret.rolling(window=w, min_periods=w).cov(market_ret)
        var = market_ret.rolling(window=w, min_periods=w).var()
        beta = cov / var.replace(0, np.nan)
        df[beta_col] = beta.replace([np.inf, -np.inf], np.nan)

    source_map = ";".join([
        "return:stock_daily_close_pct_change",
        "market_return:market_index_close_pct_change",
        "volatility_20d:rolling_std(return,20)*sqrt(252)",
        "volatility_60d:rolling_std(return,60)*sqrt(252)",
        "volatility_120d:rolling_std(return,120)*sqrt(252)",
        "beta_20d:rolling_cov(return,market_return,20)/rolling_var(market_return,20)",
        "beta_60d:rolling_cov(return,market_return,60)/rolling_var(market_return,60)",
        "beta_120d:rolling_cov(return,market_return,120)/rolling_var(market_return,120)",
    ])
    df["stock_risk_source_map"] = source_map

    for idx, row in df.iterrows():
        missing = []
        if pd.isna(stock_ret.loc[idx]):
            missing.append("return")
        if pd.isna(market_ret.loc[idx]):
            missing.append("market_return")
        for w in windows:
            if pd.isna(row.get(f"volatility_{w}d")):
                missing.append(f"volatility_{w}d")
            if pd.isna(row.get(f"beta_{w}d")):
                missing.append(f"beta_{w}d")
        missing_by_row.append(";".join(missing) if missing else None)

    df["stock_risk_missing_fields"] = missing_by_row
    return df


def normalize_volatility(
    df: pd.DataFrame,
    vix_df: pd.DataFrame,
    vkospi_df: pd.DataFrame,
    price_col: str = "Close",
) -> pd.DataFrame:
    df = df.copy()
    df.index = pd.to_datetime(df.index).normalize()

    # VIX 처리
    if vix_df is not None and not vix_df.empty and price_col in vix_df.columns:
        vix_df = vix_df.copy()
        vix_df.index = pd.to_datetime(vix_df.index).normalize()

        vix = vix_df[[price_col]].rename(columns={price_col: "VIX"})
        df = df.join(vix, how="left")
    else:
        df["VIX"] = np.nan

    # VKOSPI 처리
    if vkospi_df is not None and not vkospi_df.empty and price_col in vkospi_df.columns:
        vkospi_df = vkospi_df.copy()
        vkospi_df.index = pd.to_datetime(vkospi_df.index).normalize()

        vkospi = vkospi_df[[price_col]].rename(columns={price_col: "VKOSPI"})
        df = df.join(vkospi, how="left")
    else:
        df["VKOSPI"] = np.nan

    df[["VIX", "VKOSPI"]] = (
        df[["VIX", "VKOSPI"]]
        .ffill()
        .bfill()
    )

    return df


def normalize_car(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    cum = (1 + df["Return"]).cumprod()
    peak = cum.cummax()

    df["MDD"] = (cum - peak) / peak

    df["MA20"] = df["Close"].rolling(20).mean()
    df["MA60"] = df["Close"].rolling(60).mean()
    df["MA20_ratio"] = df["Close"] / df["MA20"]
    df["MA60_ratio"] = df["Close"] / df["MA60"]

    df["CAR_3"] = df["ABNRET"].rolling(3).sum()
    df["CAR_5"] = df["ABNRET"].rolling(5).sum()

    return df


def normalize_eps_psr(
    df: pd.DataFrame,
    df_dart: pd.DataFrame,
    shares: float,
    price_col: str = "Close",
) -> pd.DataFrame:
    df = df.copy()

    if df_dart is None or df_dart.empty or pd.isna(shares):
        df["EPS"] = np.nan
        df["PSR"] = np.nan
        return df

    quarter_end_map = {
        "1Q": "-03-31",
        "2Q": "-06-30",
        "3Q": "-09-30",
        "4Q": "-12-31",
    }

    df_dart = df_dart.copy()

    df_dart["date"] = pd.to_datetime(
        df_dart["year"].astype(str) + df_dart["quarter"].map(quarter_end_map)
    )

    df_dart = df_dart.set_index("date").sort_index()

    df_dart["ttm_net_income"] = df_dart["net_income"].rolling(4).sum()
    df_dart["ttm_revenue"] = df_dart["revenue"].rolling(4).sum()

    df_dart["EPS"] = df_dart["ttm_net_income"] / shares

    mktcap_q = df[price_col].reindex(df_dart.index, method="nearest") * shares
    df_dart["PSR"] = mktcap_q / df_dart["ttm_revenue"]

    df = df.join(df_dart["EPS"], how="left")
    df = df.join(df_dart["PSR"], how="left")

    df["EPS"] = df["EPS"].ffill()
    df["PSR"] = df["PSR"].ffill()

    return df


def normalize_supply(df: pd.DataFrame, df_supply: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    supply_cols = ["기관_순매매", "외국인_순매매", "보유주수", "보유율_%"]

    if df_supply is None or df_supply.empty:
        for col in supply_cols:
            df[col] = np.nan
        return df

    df_supply = df_supply.copy()
    df_supply.index = pd.to_datetime(df_supply.index)
    df_supply.columns = df_supply.columns.str.strip()

    df = df.drop(columns=supply_cols, errors="ignore")
    df = df.join(df_supply, how="left")

    df[supply_cols] = df[supply_cols].ffill()

    return df


def rename_stock_columns(
    df: pd.DataFrame,
    shares: float,
    price_col: str = "Close",
) -> pd.DataFrame:
    df = df.copy()

    rename_dict = {
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume",
        "Return": "return",
        "Market_Close": "market_close",
        "market_return": "market_return",
        "ABNRET": "abnormal_return",
        "MDD": "mdd",
        "MA20": "ma20",
        "MA60": "ma60",
        "MA20_ratio": "ma20_ratio",
        "MA60_ratio": "ma60_ratio",
        "volatility_20d": "volatility_20d",
        "volatility_60d": "volatility_60d",
        "volatility_120d": "volatility_120d",
        "beta_20d": "beta_20d",
        "beta_60d": "beta_60d",
        "beta_120d": "beta_120d",
        "stock_risk_source_map": "stock_risk_source_map",
        "stock_risk_missing_fields": "stock_risk_missing_fields",
        "VIX": "vix",
        "VKOSPI": "vkospi",
        "EPS": "eps",
        "PSR": "psr",
        "CAR_3": "car_3",
        "CAR_5": "car_5",
        "기관_순매매": "inst_net_buy",
        "외국인_순매매": "foreign_net_buy",
        "보유주수": "foreign_holding_shares",
        "보유율_%": "foreign_holding_pct",
    }

    df = df.rename(columns=rename_dict)

    if not pd.isna(shares) and "close" in df.columns:
        df["market_cap"] = df["close"] * shares
    else:
        df["market_cap"] = np.nan

    return df