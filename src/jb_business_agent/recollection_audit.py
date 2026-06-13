from __future__ import annotations

"""Create an official-source recollection plan for JB Business Agent outputs.

The audit reads the latest JB Business artifacts and separates:
- collected/usable FISIS samples
- FISIS source_refs whose sample rows are empty
- unsupported or optional FISIS classification combinations
- missing Specialist Agent summaries that must be recollected by their owners
- manual linkage cases such as JB Investment

It does not invent values and it does not make final approval decisions.
"""

import argparse
import json
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

try:
    from common.data_paths import DATA_DIR, normalize_field_name, safe_name, company_root as canonical_company_root
except Exception:  # pragma: no cover
    DATA_DIR = Path.cwd() / "data"

    def normalize_field_name(value: Any = None, default: str = "반도체") -> str:
        return str(value or default or "반도체")

    def safe_name(value: Any, default: str = "output") -> str:
        text = str(value or "").strip().replace("/", "_").replace("\\", "_")
        return text or default


AUDIT_VERSION = "jb_business_recollection_audit_v1.1.4_group_strategy_aware"
DEFAULT_FIELD = "반도체"
AFFILIATES = [
    "전북은행",
    "광주은행",
    "JB우리캐피탈",
    "JB자산운용",
    "JB인베스트먼트",
    "JB금융지주",
]

AGENT_OFFICIAL_SOURCES: dict[str, str] = {
    "risk": "DART/OpenDART 감사보고서·사업보고서, KRX 거래정지/관리종목/불성실공시, 금융감독원/거래소 공시",
    "credit_collateral": "DART 사업보고서·분기보고서 주석의 담보제공자산, 지급보증, 우발부채, 차입약정",
    "customer_contract": "DART 사업보고서 주요 고객/수주/매출채권 주석, 단일판매·공급계약 공시, 수주잔고 공시",
    "facility_leasing": "DART CAPEX·유형자산·주요사항보고서, 조달청 나라장터/G2B 가격정보·입찰공고, 회사 IR",
    "liquidity": "KRX 일별 시세·거래대금·거래량·상장주식수·시가총액, KRX 공식 데이터 기반 pykrx 수집",
    "tech": "KIPRIS Plus 특허/실용신안, 청구항, 인용, 패밀리, 권리상태",
    "valuation": "DART CB/BW/유상증자/주식의 총수 현황, KRX 시총/주가, Valuation workbook",
    "finance": "DART/OpenDART 재무제표, 현금흐름표, 차입금·사채·금융비용 주석",
    "macro": "한국은행 ECOS, KRX/금융시장 지표, 산업통상자원부·관세청 수출입 통계, 반도체 업황 공식 통계",
}

FISIS_RECOLLECTION_METHODS: dict[str, str] = {
    "전북은행": "FISIS companySearch(partDiv=A)에서 financeCd=0010022/전북은행을 선택한 뒤 SA003, SA004, SA021, SA022, SA023, SA024, SA029~SA033, SA014, SA018, SA040, SA041, SA044~SA047 statisticsInfoSearch를 재호출한다. 유형별 대출채권은 list_nm뿐 아니라 account_nm의 기업여신/중소기업대출/대출채권/원화대출금 계정까지 확인한다.",
    "광주은행": "FISIS companySearch(partDiv=A)에서 financeCd=0010019/광주은행을 선택한 뒤 전북은행과 동일한 은행권 listNo 및 account_nm 키워드로 재호출한다.",
    "JB우리캐피탈": "FISIS companySearch(partDiv=T)에서 financeCd=0010267/제이비우리캐피탈㈜를 직접 sample로 선택한다. K/N/C는 직접 sample이 아니라 리스·신기술금융·신용카드 업권 sector context로 유지한다. ST/SK/SC 계열 재무상태·자산건전성·대출운용 표는 source_ref와 sample row를 분리한다.",
    "JB자산운용": "FISIS companySearch(partDiv=G)에서 financeCd=0011974/제이비자산운용을 유지한다. v1.4.3 기준 SG202 재무상태와 SG038/SG025/SG033 관련 최신 표를 우선 사용한다. SG205 및 SG208/SG102/SG002/SG004처럼 최신 관련 표로 대체 해결된 empty 표는 반복 재호출하지 않는다. 최신 관련 표까지 비면 금융투자협회 전자공시, DART/OpenDART, JB금융그룹 IR/사업보고서로 보완한다.",
    "JB인베스트먼트": "FISIS 직접 target이 아니다. Tech, Customer Contract, Valuation, Liquidity, Risk Agent 결과와 KIPRIS/DART/KRX 공식 출처를 JB Business Intake에 연결한다.",
    "JB금융지주": "FISIS companySearch(partDiv=L)에서 financeCd=0013406/JB금융지주를 유지한다. SL003, SL004, SL006, SL007, SL008, SL009, SL026을 우선 사용한다. L-D/G-P처럼 FISIS 공식 권역/분류에서 지원하지 않는 조합은 반복 재호출하지 않고 notes/official fallback으로만 보존하며 DART/OpenDART·JB금융그룹 IR로 보완한다.",
}


@dataclass
class RecollectionItem:
    priority: str
    affiliate: str
    category: str
    item: str
    status: str
    severity: str
    recollection_needed: bool
    owner_agent: str
    official_source: str
    official_recollection_method: str
    evidence: str = ""


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    raw = path.read_bytes()
    for enc in ("utf-8", "utf-8-sig", "cp949", "euc-kr"):
        try:
            return json.loads(raw.decode(enc))
        except Exception:
            continue
    return {}


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _field_dir(field: str) -> Path:
    return DATA_DIR / safe_name(normalize_field_name(field or DEFAULT_FIELD, DEFAULT_FIELD), DEFAULT_FIELD)


def _company_root(company_dir: str, field: str) -> Path:
    try:
        return canonical_company_root(company_dir, field=field, create=True)
    except Exception:
        return _field_dir(field) / safe_name(company_dir, company_dir or "company")


def _find_company_root(company_dir: str, field: str) -> Path:
    canonical = _company_root(company_dir, field)
    if canonical.exists():
        return canonical
    safe_company = safe_name(company_dir, company_dir or "company")
    candidates = []
    try:
        candidates.append(_field_dir(field) / safe_company)  # legacy slug folder
    except Exception:
        pass
    candidates.extend(sorted(DATA_DIR.glob(f"*/{safe_company}")))
    for candidate in candidates:
        if (candidate / "jb_business").exists():
            return candidate
    return canonical


def _artifact_paths(company_dir: str, field: str, out_dir: str | None = None) -> dict[str, Path]:
    if out_dir:
        jb_dir = Path(out_dir)
    else:
        jb_dir = _find_company_root(company_dir, field) / "jb_business"
    return {
        "jb_dir": jb_dir,
        "financial_statistics_results": jb_dir / "financial_statistics_results.json",
        "intake_bundle": jb_dir / "intake" / "jb_business_intake_bundle.json",
        "agent_packet": jb_dir / "jb_business_agent_packet.json",
        "recollection_dir": jb_dir / "recollection",
    }


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _priority_key(priority: str) -> int:
    order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "P4": 4, "INFO": 9}
    return order.get(priority, 8)


def _official_source_for_agent(agent: str) -> str:
    return AGENT_OFFICIAL_SOURCES.get(agent, "공식 공시/감독기관 자료")


def _method_for_missing_agent(affiliate: str, agent: str) -> str:
    source = _official_source_for_agent(agent)
    if agent == "risk":
        return f"{source}에서 감사의견, 계속기업 불확실성, 소송·제재, 거래정지, 관리종목, 불성실공시를 수집해 Risk Agent summary를 재생성한다."
    if agent == "credit_collateral":
        return f"{source}에서 담보제공자산, 지급보증, 우발부채, 차입약정, 담보권 설정 가능성을 수집해 Credit & Collateral summary를 재생성한다."
    if agent == "customer_contract":
        return f"{source}에서 주요 고객, 수주잔고, 단일판매·공급계약, 매출채권 회수위험을 수집해 Customer Contract summary를 재생성한다."
    if agent == "facility_leasing":
        return f"{source}에서 CAPEX 계획, 장비 목록, 설비투자 목적, G2B 가격/입찰 참고자료, 잔존가치 proxy를 수집해 Facility & Leasing summary를 재생성한다."
    if agent == "liquidity":
        return f"{source}에서 일평균 거래대금, 거래량, 회전율, 시가총액, 상장주식수, 변동성, 편입 가능 한도를 수집해 Liquidity summary를 재생성한다."
    return f"{source} 기반으로 {agent} summary를 재생성하고 JB Business Intake에 연결한다."


def _add_financial_alignment_items(items: list[RecollectionItem], packet: Mapping[str, Any]) -> None:
    alignment = _as_dict(packet.get("financial_statistics_alignment"))
    for affiliate in AFFILIATES:
        data = _as_dict(alignment.get(affiliate))
        if not data:
            items.append(
                RecollectionItem(
                    priority="P0",
                    affiliate=affiliate,
                    category="fisis_alignment_missing",
                    item="financial_statistics_alignment 없음",
                    status="official_fallback_required",
                    severity="HIGH",
                    recollection_needed=True,
                    owner_agent="JB Business Agent",
                    official_source="금융통계정보시스템/FISIS Open API",
                    official_recollection_method=FISIS_RECOLLECTION_METHODS.get(affiliate, "FISIS 공식 API로 재수집한다."),
                    evidence="packet.financial_statistics_alignment에 계열사 entry가 없음",
                )
            )
            continue
        status = str(data.get("alignment_status") or "")
        sample_count = int(data.get("statistics_sample_count") or 0)
        usable_count = int(data.get("usable_sample_summary_count") or 0)
        if status == "planned_but_results_missing" or (sample_count == 0 and not data.get("manual_reference_only")):
            items.append(
                RecollectionItem(
                    priority="P0" if affiliate in {"전북은행", "광주은행", "JB우리캐피탈"} else "P1",
                    affiliate=affiliate,
                    category="fisis_results_missing",
                    item=f"{data.get('business_lens') or affiliate} FISIS result/source_ref 부족",
                    status="planned_but_results_missing",
                    severity="HIGH" if affiliate in {"전북은행", "광주은행", "JB우리캐피탈"} else "MEDIUM",
                    recollection_needed=True,
                    owner_agent="JB Business Agent",
                    official_source="금융통계정보시스템/FISIS Open API",
                    official_recollection_method=FISIS_RECOLLECTION_METHODS.get(affiliate, "FISIS 공식 API로 재수집한다."),
                    evidence="; ".join(str(x) for x in _as_list(data.get("data_gaps"))) or status,
                )
            )
        elif usable_count > 0:
            items.append(
                RecollectionItem(
                    priority="INFO",
                    affiliate=affiliate,
                    category="fisis_collected",
                    item=f"FISIS usable compact sample {usable_count}건",
                    status="collected_usable",
                    severity="INFO",
                    recollection_needed=False,
                    owner_agent="JB Business Agent",
                    official_source="금융통계정보시스템/FISIS Open API",
                    official_recollection_method="재수집 우선순위는 낮다. 다만 sample_truncated=true인 표는 필요 시 --max-rows를 늘려 최신 확정 분기 전체 row를 다시 확인한다.",
                    evidence=f"statistics_sample_count={sample_count}, usable_sample_summary_count={usable_count}",
                )
            )
        if data.get("manual_reference_only"):
            items.append(
                RecollectionItem(
                    priority="INFO",
                    affiliate=affiliate,
                    category="manual_agent_output_linkage",
                    item="FISIS 직접 target 아님",
                    status="manual_agent_output_linkage",
                    severity="INFO",
                    recollection_needed=False,
                    owner_agent="JB Business Agent",
                    official_source="KIPRIS Plus, DART/OpenDART, KRX, Specialist Agent outputs",
                    official_recollection_method=FISIS_RECOLLECTION_METHODS.get(affiliate, "전담 Agent output을 연결한다."),
                    evidence="manual_reference_only=true",
                )
            )
        for sample in _as_list(data.get("sample_summaries")):
            s = _as_dict(sample)
            sample_status = str(s.get("status") or "")
            list_no = str(s.get("list_no") or "")
            list_nm = str(s.get("list_nm") or "")
            if sample_status in {"official_source_ref_available_but_sample_empty", "official_api_call_not_usable"}:
                items.append(
                    RecollectionItem(
                        priority="P2",
                        affiliate=affiliate,
                        category="fisis_sample_empty",
                        item=f"{list_no} {list_nm}".strip(),
                        status=sample_status,
                        severity="MEDIUM",
                        recollection_needed=True,
                        owner_agent="JB Business Agent",
                        official_source="금융통계정보시스템/FISIS Open API + 공식 fallback",
                        official_recollection_method=FISIS_RECOLLECTION_METHODS.get(affiliate, "FISIS listNo 재시도 후 공식 fallback을 연결한다."),
                        evidence=f"sample_row_count={s.get('sample_row_count', 0)}, total_count={s.get('total_count', 0)}",
                    )
                )
            elif bool(s.get("sample_truncated")):
                items.append(
                    RecollectionItem(
                        priority="P3",
                        affiliate=affiliate,
                        category="fisis_sample_truncated",
                        item=f"{list_no} {list_nm}".strip(),
                        status="collected_usable_but_truncated",
                        severity="LOW",
                        recollection_needed=True,
                        owner_agent="JB Business Agent",
                        official_source="금융통계정보시스템/FISIS Open API",
                        official_recollection_method="동일 financeCd/listNo로 --max-rows 3000 이상 또는 기간 분할 재조회해 최신 확정 분기 row가 누락되지 않았는지 확인한다.",
                        evidence=f"sample_row_count={s.get('sample_row_count', 0)}, total_count={s.get('total_count', 0)}",
                    )
                )
        for gap in _as_list(data.get("data_gaps")):
            text = str(gap)
            if "statisticsListSearch no rows" in text:
                items.append(
                    RecollectionItem(
                        priority="P3",
                        affiliate=affiliate,
                        category="unsupported_fisis_category",
                        item=text,
                        status="unsupported_fisis_category",
                        severity="LOW",
                        recollection_needed=False,
                        owner_agent="JB Business Agent",
                        official_source="FISIS source_ref + DART/OpenDART + JB금융그룹 IR",
                        official_recollection_method="동일 조합을 반복 재호출하기보다 optional/warning으로 낮추고, 이미 수집된 지원 listNo 및 공식 공시 fallback으로 보완한다.",
                        evidence=text,
                    )
                )


def _add_missing_specialist_items(items: list[RecollectionItem], packet: Mapping[str, Any]) -> None:
    seen: set[tuple[str, str, str]] = set()
    for gap in _as_list(packet.get("data_gaps")):
        text = str(gap)
        if "agent '" not in text or "summary 없음" not in text:
            continue
        affiliate = text.split(":", 1)[0].strip()
        try:
            agent = text.split("agent '", 1)[1].split("'", 1)[0].strip()
        except Exception:
            agent = "unknown"
        relation = "required" if "required agent" in text else "supporting"
        key = (affiliate, agent, relation)
        if key in seen:
            continue
        seen.add(key)
        is_required = relation == "required"
        if agent == "risk":
            priority = "P1"
        elif agent in {"credit_collateral", "customer_contract", "facility_leasing", "liquidity"} and is_required:
            priority = "P1"
        else:
            priority = "P2"
        items.append(
            RecollectionItem(
                priority=priority,
                affiliate=affiliate,
                category="missing_specialist_summary",
                item=f"{agent} summary 없음 ({relation})",
                status="missing_specialist_summary",
                severity="HIGH" if is_required else "MEDIUM",
                recollection_needed=True,
                owner_agent=agent,
                official_source=_official_source_for_agent(agent),
                official_recollection_method=_method_for_missing_agent(affiliate, agent),
                evidence=text,
            )
        )



def _agent_display_name(agent: str) -> str:
    names = {
        "risk": "Risk Agent",
        "credit_collateral": "Credit & Collateral Agent",
        "customer_contract": "Customer Contract Agent",
        "facility_leasing": "Facility & Leasing Agent",
        "liquidity": "Liquidity Agent",
        "tech": "Tech/IP Agent",
        "valuation": "Valuation Agent",
        "finance": "Finance Agent",
        "macro": "Macro Agent",
    }
    return names.get(agent, agent)


def _summarize_items(items: Sequence[RecollectionItem], *, priority: str | None = None, status: str | None = None, category: str | None = None) -> list[RecollectionItem]:
    selected: list[RecollectionItem] = []
    for item in items:
        if priority is not None and item.priority != priority:
            continue
        if status is not None and item.status != status:
            continue
        if category is not None and item.category != category:
            continue
        selected.append(item)
    return selected


def _build_first_actions(
    items: Sequence[RecollectionItem],
    *,
    by_priority: Mapping[str, int],
    by_status: Mapping[str, int],
    financial_statistics_client_version: str = "",
) -> list[str]:
    """Create first_actions from the actual audit result, not from stale templates."""
    actions: list[str] = []

    p0_items = _summarize_items(items, priority="P0")
    if p0_items:
        affiliates = sorted({item.affiliate for item in p0_items})
        actions.append(
            "P0 긴급 항목 {count}건부터 처리한다: {affiliates}. 해당 항목은 FISIS/source_ref 또는 필수 JB Business 산출물이 missing이므로 공식 API 재수집 후 Intake와 JB Business Agent packet을 다시 생성한다.".format(
                count=len(p0_items),
                affiliates=", ".join(affiliates),
            )
        )
    else:
        version_text = financial_statistics_client_version or "current FISIS"
        actions.append(
            f"P0 긴급 FISIS missing 항목은 현재 없다. 최신 {version_text} 결과 기준 전북은행·광주은행·JB우리캐피탈·JB자산운용·JB금융지주의 핵심 FISIS compact sample은 수집 완료로 보고, P1 Specialist summary 보강부터 진행한다."
        )

    missing_specialists = _summarize_items(items, status="missing_specialist_summary")
    if missing_specialists:
        p1_missing = [item for item in missing_specialists if item.priority == "P1"]
        p2_missing = [item for item in missing_specialists if item.priority == "P2"]

        def _owner_count_text(selected: Sequence[RecollectionItem]) -> str:
            owner_counts: dict[str, int] = {}
            for item in selected:
                owner_counts[item.owner_agent] = owner_counts.get(item.owner_agent, 0) + 1
            return ", ".join(
                f"{_agent_display_name(owner)} {count}건"
                for owner, count in sorted(owner_counts.items(), key=lambda kv: (-kv[1], kv[0]))
            )

        if p1_missing:
            p1_owner_text = _owner_count_text(p1_missing)
            if p2_missing:
                p2_owner_text = _owner_count_text(p2_missing)
                actions.append(
                    "P1 required missing_specialist_summary {p1_count}건을 먼저 공식 출처로 재수집한다. 우선순위는 Risk → Credit & Collateral → Facility & Leasing → Customer Contract → Liquidity 순이며, 현재 P1 주요 누락은 {p1_owners}이다. 이후 P2 supporting missing_specialist_summary {p2_count}건을 후속 보강한다{p2_detail}.".format(
                        p1_count=len(p1_missing),
                        p1_owners=p1_owner_text or "없음",
                        p2_count=len(p2_missing),
                        p2_detail=(f". P2 세부 누락은 {p2_owner_text}" if p2_owner_text else ""),
                    )
                )
            else:
                actions.append(
                    "P1 required missing_specialist_summary {p1_count}건을 공식 출처로 재수집한다. 우선순위는 Risk → Credit & Collateral → Facility & Leasing → Customer Contract → Liquidity 순이며, 현재 P1 주요 누락은 {p1_owners}이다.".format(
                        p1_count=len(p1_missing),
                        p1_owners=p1_owner_text or "없음",
                    )
                )
        else:
            owner_text = _owner_count_text(missing_specialists)
            actions.append(
                "P1 required missing_specialist_summary는 현재 없다. P2 supporting missing_specialist_summary {count}건을 후속 보강한다. 세부 누락은 {owners}이다.".format(
                    count=len(missing_specialists),
                    owners=owner_text or "없음",
                )
            )

    fallback_items = _summarize_items(items, status="official_fallback_required")
    if fallback_items:
        fallback_text = "; ".join(f"{item.affiliate}: {item.item}" for item in fallback_items[:4])
        actions.append(
            "official_fallback_required {count}건은 JB Business Agent가 직접 보강한다. 대상: {targets}. 국가법령정보센터, 금융위/금감원 규정, JB금융그룹 IR/지배구조/ESG 문서로 보완한 뒤 law_targets.py와 law_api_client 산출물을 갱신한다.".format(
                count=len(fallback_items),
                targets=fallback_text,
            )
        )

    empty_items = _summarize_items(items, category="fisis_sample_empty")
    if empty_items:
        targets = "; ".join(f"{item.affiliate} {item.item}" for item in empty_items[:5])
        actions.append(
            "FISIS sample_empty {count}건은 최신 관련 listNo 재시도 후에도 비면 공식 fallback으로 넘긴다. 대상: {targets}. 단, v1.4.3에서 이미 해결된 SG205/SG208/SG102/SG002/SG004는 unresolved로 다시 올리지 않는다.".format(
                count=len(empty_items),
                targets=targets,
            )
        )

    unsupported_items = _summarize_items(items, category="unsupported_fisis_category")
    if unsupported_items:
        actions.append(
            "unsupported_fisis_category {count}건은 반복 재호출하지 않는다. FISIS 공식 미지원 조합은 notes/INFO로 보존하고, 이미 수집된 지원 listNo와 DART/OpenDART·JB금융그룹 IR fallback으로만 보완한다.".format(
                count=len(unsupported_items)
            )
        )

    truncated_items = _summarize_items(items, status="collected_usable_but_truncated")
    if truncated_items:
        targets = "; ".join(f"{item.affiliate} {item.item}" for item in truncated_items[:5])
        actions.append(
            "P3 collected_usable_but_truncated {count}건은 실패가 아니라 completeness 확인 대상이다. {targets}는 --max-rows 상향 또는 최신 기간 분할 재조회로 최신 확정 분기 row 누락 여부만 확인한다.".format(
                count=len(truncated_items),
                targets=targets,
            )
        )

    collected_count = int(by_status.get("collected_usable", 0) or 0)
    manual_count = int(by_status.get("manual_agent_output_linkage", 0) or 0)
    if collected_count or manual_count:
        actions.append(
            "INFO 항목은 재수집 대상이 아니다. collected_usable {collected}건과 manual_agent_output_linkage {manual}건은 현재 JB Business Intake 연결 상태를 유지하되, 다른 Specialist summary가 들어온 뒤 packet만 재생성한다.".format(
                collected=collected_count,
                manual=manual_count,
            )
        )

    if not actions:
        actions.append("현재 audit에서 즉시 재수집할 항목이 없다. 산출물 버전과 source_ref만 보존하고 Auditor/Chair handoff로 넘긴다.")
    return actions


def _add_internal_control_items(items: list[RecollectionItem], packet: Mapping[str, Any]) -> None:
    law_alignment = _as_dict(packet.get("law_policy_alignment"))
    missing_internal = []
    required_groups = {
        "금융지주회사감독규정": ("금융지주회사감독규정", "금융지주회사 감독규정"),
        "금융회사의 지배구조에 관한 법률": ("금융회사의 지배구조에 관한 법률", "금융회사지배구조감독규정", "금융회사 지배구조"),
        "금융소비자 보호": ("금융소비자 보호에 관한 법률", "금융소비자 보호에 관한 감독규정", "금융소비자보호"),
        "내부통제": ("내부통제", "내부통제기준", "위험관리기준", "준법감시"),
    }
    serialized_values = [json.dumps(value, ensure_ascii=False) for value in law_alignment.values()]
    for display_name, candidates in required_groups.items():
        found = any(any(candidate in serialized for candidate in candidates) for serialized in serialized_values)
        if not found:
            missing_internal.append(display_name)
    if missing_internal:
        items.append(
            RecollectionItem(
                priority="P2",
                affiliate="JB금융지주",
                category="internal_control_policy_gap",
                item="내부통제·지배구조·금융소비자보호 보강 target",
                status="official_fallback_required",
                severity="MEDIUM",
                recollection_needed=True,
                owner_agent="JB Business Agent",
                official_source="국가법령정보센터 Open API, 금융위원회/금융감독원 규정, JB금융그룹 지배구조·ESG·IR 공식 문서",
                official_recollection_method="law_targets.py에 금융지주회사감독규정, 금융회사의 지배구조에 관한 법률/시행령, 금융회사지배구조감독규정, 금융소비자 보호에 관한 법률/감독규정 target을 보강하고 law_api_client를 재실행한다.",
                evidence="missing targets: " + ", ".join(missing_internal),
            )
        )


def _add_group_strategy_items(items: list[RecollectionItem], packet: Mapping[str, Any]) -> None:
    alignment = _as_dict(packet.get("group_strategy_alignment"))
    holding = _as_dict(alignment.get("JB금융지주"))
    if holding.get("has_usable_source_ref"):
        refs = _as_list(holding.get("source_refs"))
        items.append(
            RecollectionItem(
                priority="INFO",
                affiliate="JB금융지주",
                category="group_strategy_collected",
                item=f"그룹 전략성 public disclosure source_ref {len(refs)}건",
                status="collected_public_disclosure",
                severity="INFO",
                recollection_needed=False,
                owner_agent="JB Business Agent",
                official_source="JB금융그룹 공식 IR/공시/사업보고서/지배구조/ESG 공개문서",
                official_recollection_method="재수집 대상이 아니다. group_strategy_results.json을 유지하고 Specialist summary가 보강되면 JB Business Intake/Agent만 재생성한다.",
                evidence="group_strategy_alignment.JB금융지주.has_usable_source_ref=true",
            )
        )
    else:
        items.append(
            RecollectionItem(
                priority="P2",
                affiliate="JB금융지주",
                category="group_strategy_gap",
                item="그룹 전략성·기업금융·투자사업 연결성 public disclosure source_ref 없음",
                status="official_fallback_required",
                severity="MEDIUM",
                recollection_needed=True,
                owner_agent="JB Business Agent",
                official_source="JB금융그룹 공식 IR/공시/사업보고서/지배구조/ESG 공개문서",
                official_recollection_method="python -m jb_business_agent.group_strategy_client --company-dir <company_dir> --company <company> --field <field> --json 으로 group_strategy_results.json을 생성한 뒤 Intake/Agent를 재생성한다.",
                evidence="group_strategy_alignment missing or has_usable_source_ref=false",
            )
        )

def build_recollection_plan(
    *,
    company_dir: str,
    company: str,
    field: str,
    financial_statistics_results: Mapping[str, Any],
    intake_bundle: Mapping[str, Any],
    agent_packet: Mapping[str, Any],
) -> dict[str, Any]:
    items: list[RecollectionItem] = []
    _add_financial_alignment_items(items, agent_packet)
    _add_group_strategy_items(items, agent_packet)
    _add_missing_specialist_items(items, agent_packet)
    _add_internal_control_items(items, agent_packet)

    unique: list[RecollectionItem] = []
    seen: set[tuple[str, str, str, str]] = set()
    for item in items:
        key = (item.affiliate, item.category, item.item, item.status)
        if key not in seen:
            unique.append(item)
            seen.add(key)
    unique.sort(key=lambda x: (_priority_key(x.priority), x.affiliate, x.category, x.item))

    by_priority: dict[str, int] = {}
    by_status: dict[str, int] = {}
    by_affiliate: dict[str, int] = {}
    for item in unique:
        by_priority[item.priority] = by_priority.get(item.priority, 0) + 1
        by_status[item.status] = by_status.get(item.status, 0) + 1
        by_affiliate[item.affiliate] = by_affiliate.get(item.affiliate, 0) + 1

    first_actions = _build_first_actions(
        unique,
        by_priority=by_priority,
        by_status=by_status,
        financial_statistics_client_version=str(financial_statistics_results.get("client_version") or ""),
    )

    return {
        "audit": "jb_business_recollection_plan",
        "audit_version": AUDIT_VERSION,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "company_dir": company_dir,
        "company": company,
        "field": field,
        "source_artifact_status": {
            "agent_packet_status": agent_packet.get("status"),
            "agent_packet_generated_at": agent_packet.get("generated_at"),
            "financial_statistics_client_version": financial_statistics_results.get("client_version"),
            "financial_statistics_network_mode": financial_statistics_results.get("network_mode"),
            "intake_readiness": intake_bundle.get("intake_readiness"),
            "specialist_coverage": _as_dict(agent_packet.get("dma_inputs")).get("data_coverage"),
            "missing_critical_count": _as_dict(agent_packet.get("dma_inputs")).get("missing_critical_count"),
        },
        "summary": {
            "total_items": len(unique),
            "recollection_needed_count": sum(1 for item in unique if item.recollection_needed),
            "by_priority": by_priority,
            "by_status": by_status,
            "by_affiliate": by_affiliate,
        },
        "first_actions": first_actions,
        "recollection_items": [asdict(item) for item in unique],
    }


def _markdown_table(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    header = "| 우선순위 | 계열사 | 구분 | 항목 | 상태 | 재수집 | 공식 방법 | 담당 |"
    sep = "|---|---|---|---|---|---|---|---|"
    lines = [header, sep]
    for row in rows:
        method = str(row.get("official_recollection_method") or "").replace("|", "/")
        if len(method) > 110:
            method = method[:107] + "..."
        lines.append(
            "| {priority} | {affiliate} | {category} | {item} | {status} | {need} | {method} | {owner} |".format(
                priority=row.get("priority", ""),
                affiliate=str(row.get("affiliate", "")).replace("|", "/"),
                category=str(row.get("category", "")).replace("|", "/"),
                item=str(row.get("item", "")).replace("|", "/"),
                status=str(row.get("status", "")).replace("|", "/"),
                need="예" if row.get("recollection_needed") else "아니오",
                method=method,
                owner=str(row.get("owner_agent", "")).replace("|", "/"),
            )
        )
    return lines


def to_markdown(plan: Mapping[str, Any]) -> str:
    summary = _as_dict(plan.get("summary"))
    source = _as_dict(plan.get("source_artifact_status"))
    items = [_as_dict(x) for x in _as_list(plan.get("recollection_items"))]
    lines = [
        "# JB Business Recollection Plan",
        "",
        f"- audit_version: {plan.get('audit_version', '')}",
        f"- generated_at: {plan.get('generated_at', '')}",
        f"- company_dir: {plan.get('company_dir', '')}",
        f"- company: {plan.get('company', '')}",
        f"- field: {plan.get('field', '')}",
        "",
        "## Source artifact status",
        f"- agent_packet_status: {source.get('agent_packet_status', '')}",
        f"- agent_packet_generated_at: {source.get('agent_packet_generated_at', '')}",
        f"- financial_statistics_client_version: {source.get('financial_statistics_client_version', '')}",
        f"- financial_statistics_network_mode: {source.get('financial_statistics_network_mode', '')}",
        f"- specialist_coverage: {source.get('specialist_coverage', '')}",
        f"- missing_critical_count: {source.get('missing_critical_count', '')}",
        "",
        "## Summary",
        f"- total_items: {summary.get('total_items', 0)}",
        f"- recollection_needed_count: {summary.get('recollection_needed_count', 0)}",
        f"- by_priority: `{json.dumps(summary.get('by_priority', {}), ensure_ascii=False)}`",
        f"- by_status: `{json.dumps(summary.get('by_status', {}), ensure_ascii=False)}`",
        "",
        "## First actions",
    ]
    lines.extend(f"{idx}. {action}" for idx, action in enumerate(_as_list(plan.get("first_actions")), start=1))
    lines.extend(["", "## Recollection items"])
    lines.extend(_markdown_table(items))
    lines.extend(["", "## Notes", "- JB Business Agent는 최종 판단을 확정하지 않는다.", "- 공식 출처에서 비어 있는 값은 임의로 채우지 않고 unsupported/sample_empty/manual_linkage 상태로 넘긴다."])
    return "\n".join(lines) + "\n"


def run_recollection_audit(
    *,
    company_dir: str,
    company: str,
    field: str = DEFAULT_FIELD,
    out_dir: str | None = None,
    write_files: bool = True,
) -> dict[str, Any]:
    paths = _artifact_paths(company_dir, field, out_dir)
    financial = _read_json(paths["financial_statistics_results"])
    intake = _read_json(paths["intake_bundle"])
    packet = _read_json(paths["agent_packet"])
    plan = build_recollection_plan(
        company_dir=company_dir,
        company=company,
        field=field,
        financial_statistics_results=financial,
        intake_bundle=intake,
        agent_packet=packet,
    )
    if write_files:
        out = paths["recollection_dir"]
        json_path = out / "jb_business_recollection_plan.json"
        md_path = out / "jb_business_recollection_plan.md"
        _write_json(json_path, plan)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(to_markdown(plan), encoding="utf-8")
        plan["output_files"] = {
            "recollection_plan_json": str(json_path),
            "recollection_plan_md": str(md_path),
        }
    return plan


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build JB Business official recollection plan")
    parser.add_argument("--company-dir", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--field", default=DEFAULT_FIELD)
    parser.add_argument("--out-dir", default=None)
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    plan = run_recollection_audit(
        company_dir=args.company_dir,
        company=args.company,
        field=args.field,
        out_dir=args.out_dir,
        write_files=not args.no_write,
    )
    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
    else:
        print(to_markdown(plan))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
