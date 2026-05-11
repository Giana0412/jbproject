from __future__ import annotations

from typing import Any

from .utils import pct, to_float


def _fmt_money(v: Any) -> str:
    num = to_float(v)
    if num is None:
        return "확인 제한"
    return f"{num/100_000_000:,.1f}억원"


def _fmt_price(v: Any) -> str:
    num = to_float(v)
    if num is None:
        return "확인 제한"
    return f"{num:,.0f}원"


def _fmt_score(v: Any) -> str:
    num = to_float(v)
    if num is None:
        return "확인 제한"
    return f"{num:.1f}/100"


def build_report(company: str, company_dir: str, metrics: dict[str, Any], validation: dict[str, Any]) -> str:
    wacc = metrics.get("wacc", {})
    dcf = metrics.get("dcf", {})
    ml = metrics.get("ml_overlay", {})
    peer = metrics.get("peer_comps", {})
    price = metrics.get("price_summary", {}) or {}
    lines = [
        f"# {company} 독립 Valuation Agent 리포트",
        "",
        "## 1. 역할과 차별점",
        "이 보고서는 finance_agent 산출물을 사용하지 않고, Valuation Agent 전용 intake 데이터(DART 재무제표, 주가, 발행주식 수, 피어 데이터, 모델링 가정)만으로 자동 생성한 보조 가치평가 산출물입니다.",
        "업로드한 파이낸셜 모델링 자료는 원천 데이터로 복사한 것이 아니라, DCF/WACC/Peer/Scenario/Dashboard 워크북 구조와 검증 체계로 코드화했습니다.",
        "",
        "## 2. 핵심 결과",
        f"- WACC: **{pct(wacc.get('wacc'))}**",
        f"- DCF 기업가치(EV): **{_fmt_money(dcf.get('enterprise_value'))}**",
        f"- DCF 지분가치: **{_fmt_money(dcf.get('equity_value'))}**",
        f"- 현재가: **{_fmt_price(price.get('latest_close') or dcf.get('latest_close'))}**",
        f"- DCF 내재주가: **{_fmt_price(dcf.get('implied_price'))}**",
        f"- 현재가 대비 괴리율: **{pct(dcf.get('upside_downside_pct'))}**",
        f"- 1년 수익률 / MDD / 변동성: **{pct(price.get('return_1y'))} / {pct(price.get('mdd'))} / {pct(price.get('volatility_annualized'))}**",
        f"- 시가총액 / 발행주식 수 / 20일 평균 거래대금: **{_fmt_money(price.get('market_cap'))} / {price.get('shares_outstanding', '확인 제한')}주 / {_fmt_money(price.get('avg_trading_value_20d'))}**",
        f"- Peer 수: **{peer.get('peer_count', '확인 제한')}개**",
        f"- ML 보조 가치평가 품질: **{ml.get('label_kr') or ml.get('label', '확인 제한')}** ({_fmt_score(ml.get('composite_score'))})",
        f"- 검증 상태: **{validation.get('status')}**",
        "",
        "## 3. 자동 생성 워크북 구조",
        "- 00_대시보드: 투자자용 요약 카드, 가치평가 핵심 결과, 차트",
        "- 01_사용안내~05_정규재무제표: 출처, 원천 데이터, 전처리 재무제표",
        "- 04_주가_데이터: 종가, 이동평균, 수익률, 드로다운, 롤링 변동성, 기술적 보조지표",
        "- 06_핵심비율~10_피어비교: 수익성·안정성·현금흐름·상대가치 분석",
        "- 11_ML_보조판단~16_모델링_설계: ML overlay, 민감도, 검증 체크, 대시보드 payload, 설계 archetype",
        "",
        "## 4. Chair 반영 원칙",
        "기존 5개 에이전트 가중합에는 포함하지 않고, 최종 리포트의 보조 가치평가·대시보드 다운로드 근거로만 사용합니다.",
        "",
        "## 5. 주요 검증/주의사항",
    ]
    issues = validation.get("issues") or []
    if issues:
        for item in issues[:10]:
            lines.append(f"- [{item.get('severity')}] {item.get('code')}: {item.get('message')}")
    else:
        lines.append("- 주요 validation warning 없음")
    return "\n".join(lines) + "\n"
