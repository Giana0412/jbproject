#회사별 민감도 매핑 로직

"""
company_macro_sensitivity.py
────────────────────────────────────────────────────────────────────────────
역할
    README §2 "company macro sensitivity" / §3-3 "회사별 민감도 매핑" 구현.

    Macro Agent는 금리·환율·반도체 cycle·공급망 신호의 '원시 값'을
    그대로 각 에이전트에 전달하지 않는다.
    회사가 속한 반도체 세부 분야(segment)마다 같은 신호도 영향 크기·방향이
    다르기 때문에, 이 모듈이 신호별 민감도 가중치를 곱해
    '회사 보정 계수(adjusted_score)'를 산출한다.

흐름
    1. company.yaml 또는 _sector_common 템플릿에서 segment 확인
    2. SEGMENT_SENSITIVITY_DEFAULTS 로 기본 가중치 조회
    3. company_macro_sensitivity_template.csv 가 있으면 override 적용
    4. 원시 macro 신호(dict)를 받아 가중 합산 → adjusted_score 반환
    5. 결과를 macro_agent_packet 에 병합할 수 있는 dict로 직렬화

산출물 연계
    runner.py → collect → normalize → **sensitivity_apply** → schema → output
    company_macro_sensitivity_apply() 를 runner.py 에서 호출하면 된다.
"""

from __future__ import annotations

import csv
import json
import logging
import math
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# 1. 반도체 세부 분야(segment) 정의
# ─────────────────────────────────────────────────────────────────────────────

VALID_SEGMENTS = {
    "memory",       # DRAM / NAND — 삼성전자 반도체, SK하이닉스, 마이크론
    "foundry",      # 수탁 파운드리 — TSMC, DB하이텍
    "fabless",      # 설계 전문 — 퀄컴, 엔비디아, 리벨리온
    "idc",          # 종합 IDM — 인텔, TI, 인피니언
    "equipment",    # 장비 — ASML, AMAT, 원익IPS
    "materials",    # 소재 — SK머티리얼즈, 솔브레인
    "osat",         # 후공정 패키징·테스트 — ASE, 하나마이크론
    "system_semi",  # 시스템 반도체(AP/SoC 등) — 삼성 LSI, 애플 실리콘
}

# ─────────────────────────────────────────────────────────────────────────────
# 2. 신호 축(axis) 정의 — README §5 평가 지표와 1:1 대응
# ─────────────────────────────────────────────────────────────────────────────

SIGNAL_AXES = {
    # axis_key        : (설명,                              신호 방향 주석)
    "rate_hike":      ("기준금리·시장금리 상승",            "상승 = 부담"),
    "fx_usd_krw":     ("원/달러 환율 상승",                 "상승 = 수출기업 수익↑"),
    "cycle_score":    ("반도체 업황 cycle score",           "상승 = 업황 개선"),
    "supply_risk":    ("소재·장비 공급망 제약",              "상승 = 리스크↑"),
    "market_regime":  ("시장 지수 변동성·방향",             "상승 = 리스크-off"),
}

# ─────────────────────────────────────────────────────────────────────────────
# 3. 세그먼트별 기본 민감도 가중치
#    값의 의미: 해당 신호 1단위 변화가 이 세그먼트 기업에 미치는 상대적 영향
#    양수 = 신호 상승 → 기업에 우호적, 음수 = 신호 상승 → 기업에 불리
#    절댓값이 클수록 민감도 높음 (범위 권고: -1.0 ~ +1.0)
# ─────────────────────────────────────────────────────────────────────────────

SEGMENT_SENSITIVITY_DEFAULTS: dict[str, dict[str, float]] = {
    "memory": {
        "rate_hike":    -0.5,   # 자본집약적 → 금리 상승 부담 큼
        "fx_usd_krw":  +0.7,   # 달러 매출 비중 높아 환율 상승 수혜
        "cycle_score": +0.9,   # 업황 직접 연동 (가장 민감)
        "supply_risk": -0.4,   # 희소가스·소재 의존도 높음
        "market_regime": -0.3,
    },
    "foundry": {
        "rate_hike":    -0.4,
        "fx_usd_krw":  +0.6,
        "cycle_score": +0.6,
        "supply_risk": -0.5,   # 장비 lead-time 리스크
        "market_regime": -0.2,
    },
    "fabless": {
        "rate_hike":    -0.3,   # 자산 경량 → 금리 영향 상대적으로 낮음
        "fx_usd_krw":  +0.4,
        "cycle_score": +0.7,
        "supply_risk": -0.2,   # 직접 생산 없음
        "market_regime": -0.4,  # 밸류에이션 프리미엄 → 금리·시장에 민감
    },
    "idc": {
        "rate_hike":    -0.5,
        "fx_usd_krw":  +0.3,
        "cycle_score": +0.5,
        "supply_risk": -0.6,   # 자체 fab + 소재 동시 노출
        "market_regime": -0.3,
    },
    "equipment": {
        "rate_hike":    -0.3,
        "fx_usd_krw":  +0.5,
        "cycle_score": +0.4,   # 선행 지표 — cycle 피크 이후 수주 감소
        "supply_risk": -0.3,
        "market_regime": -0.2,
    },
    "materials": {
        "rate_hike":    -0.2,
        "fx_usd_krw":  +0.6,
        "cycle_score": +0.5,
        "supply_risk": +0.3,   # 공급 제약 심화 → 소재 기업 가격 협상력 ↑
        "market_regime": -0.2,
    },
    "osat": {
        "rate_hike":    -0.3,
        "fx_usd_krw":  +0.4,
        "cycle_score": +0.6,
        "supply_risk": -0.3,
        "market_regime": -0.2,
    },
    "system_semi": {
        "rate_hike":    -0.4,
        "fx_usd_krw":  +0.5,
        "cycle_score": +0.6,
        "supply_risk": -0.3,
        "market_regime": -0.4,
    },
}

# ─────────────────────────────────────────────────────────────────────────────
# 4. 데이터 클래스
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class CompanySensitivityProfile:
    """회사 1개의 민감도 프로파일."""
    company_dir: str
    segment: str
    weights: dict[str, float]           # axis → weight (override 반영 후)
    override_source: str = "default"    # "default" | "template_csv" | "external"
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class MacroSensitivityResult:
    """민감도 보정을 거친 최종 산출물."""
    company_dir: str
    segment: str
    raw_signals: dict[str, float]           # 입력 원시 신호
    weighted_signals: dict[str, float]      # 신호 × 가중치
    adjusted_score: float                   # 가중 합산 (최종 보정 계수)
    score_normalized: float                 # -1 ~ +1 정규화
    signal_direction: dict[str, str]        # axis → "positive"/"negative"/"neutral"
    profile_used: dict                      # 사용된 프로파일 snapshot
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


# ─────────────────────────────────────────────────────────────────────────────
# 5. 템플릿 CSV 로더
#    경로: data/반도체/_sector_common/company_macro_sensitivity_template.csv
#    컬럼: company_dir, segment, rate_hike, fx_usd_krw, cycle_score,
#           supply_risk, market_regime, notes
# ─────────────────────────────────────────────────────────────────────────────

def load_sensitivity_template(template_path: Path) -> dict[str, dict]:
    """
    CSV 템플릿을 읽어 {company_dir: {axis: weight, ...}} 형태로 반환.
    파일이 없으면 빈 dict를 반환하고 경고만 남긴다.
    """
    if not template_path.exists():
        log.warning(
            "sensitivity template not found: %s — default weights will be used",
            template_path,
        )
        return {}

    overrides: dict[str, dict] = {}
    axes = list(SIGNAL_AXES.keys())

    with open(template_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            company_dir = row.get("company_dir", "").strip()
            if not company_dir:
                continue
            weights = {}
            for ax in axes:
                raw = row.get(ax, "").strip()
                if raw:
                    try:
                        weights[ax] = float(raw)
                    except ValueError:
                        log.warning(
                            "invalid weight '%s' for %s/%s — skipping",
                            raw, company_dir, ax,
                        )
            overrides[company_dir] = {
                "segment": row.get("segment", "").strip(),
                "weights": weights,
                "notes":   row.get("notes", "").strip(),
            }

    log.info("sensitivity template loaded: %d companies from %s", len(overrides), template_path)
    return overrides


# ─────────────────────────────────────────────────────────────────────────────
# 6. 프로파일 빌더
# ─────────────────────────────────────────────────────────────────────────────

def build_sensitivity_profile(
    company_dir: str,
    segment: str,
    template_overrides: dict[str, dict] | None = None,
) -> CompanySensitivityProfile:
    """
    segment 기본값에 template override를 병합해 프로파일을 반환.

    Parameters
    ----------
    company_dir : str
        _company_common/company.yaml 의 company_dir 값
    segment : str
        VALID_SEGMENTS 중 하나
    template_overrides : dict, optional
        load_sensitivity_template() 결과
    """
    if segment not in VALID_SEGMENTS:
        log.warning(
            "unknown segment '%s' for %s — falling back to 'memory'", segment, company_dir
        )
        segment = "memory"

    # 기본 가중치 복사
    weights = dict(SEGMENT_SENSITIVITY_DEFAULTS[segment])
    override_source = "default"
    notes = ""

    # template override 병합
    if template_overrides and company_dir in template_overrides:
        ov = template_overrides[company_dir]
        # segment override
        if ov.get("segment") and ov["segment"] in VALID_SEGMENTS:
            segment = ov["segment"]
            weights = dict(SEGMENT_SENSITIVITY_DEFAULTS[segment])  # 재기준

        # 축별 override
        for ax, w in ov.get("weights", {}).items():
            if ax in SIGNAL_AXES:
                weights[ax] = w

        override_source = "template_csv"
        notes = ov.get("notes", "")
        log.info("sensitivity override applied for %s from template", company_dir)

    return CompanySensitivityProfile(
        company_dir=company_dir,
        segment=segment,
        weights=weights,
        override_source=override_source,
        notes=notes,
    )


# ─────────────────────────────────────────────────────────────────────────────
# 7. 민감도 보정 적용 (핵심 함수)
# ─────────────────────────────────────────────────────────────────────────────

def apply_sensitivity(
    profile: CompanySensitivityProfile,
    raw_signals: dict[str, float],
) -> MacroSensitivityResult:
    """
    원시 신호에 프로파일 가중치를 곱해 adjusted_score를 산출한다.

    Parameters
    ----------
    profile : CompanySensitivityProfile
    raw_signals : dict
        normalizer.py 가 출력하는 {axis: float} 신호.
        값 범위는 -1 ~ +1 정규화된 상태를 권장하지만 강제하지 않는다.

    Returns
    -------
    MacroSensitivityResult
    """
    warnings: list[str] = []
    weighted: dict[str, float] = {}
    directions: dict[str, str] = {}

    for ax in SIGNAL_AXES:
        raw_val = raw_signals.get(ax)
        weight  = profile.weights.get(ax, 0.0)

        if raw_val is None:
            warnings.append(f"missing signal axis: {ax} — treated as 0")
            raw_val = 0.0

        w_val = raw_val * weight
        weighted[ax] = round(w_val, 6)

        # 방향 판정
        if w_val > 0.05:
            directions[ax] = "positive"
        elif w_val < -0.05:
            directions[ax] = "negative"
        else:
            directions[ax] = "neutral"

    adjusted_score = round(sum(weighted.values()), 6)

    # -1 ~ +1 정규화 (이론 최대 = 모든 축 weight 절댓값 합)
    max_possible = sum(abs(w) for w in profile.weights.values())
    score_normalized = (
        round(adjusted_score / max_possible, 6) if max_possible > 0 else 0.0
    )
    # clamp
    score_normalized = max(-1.0, min(1.0, score_normalized))

    return MacroSensitivityResult(
        company_dir=profile.company_dir,
        segment=profile.segment,
        raw_signals={k: raw_signals.get(k, 0.0) for k in SIGNAL_AXES},
        weighted_signals=weighted,
        adjusted_score=adjusted_score,
        score_normalized=score_normalized,
        signal_direction=directions,
        profile_used=profile.to_dict(),
        warnings=warnings,
    )


# ─────────────────────────────────────────────────────────────────────────────
# 8. 퍼블릭 진입점 — runner.py 에서 이 함수만 호출하면 된다
# ─────────────────────────────────────────────────────────────────────────────

def company_macro_sensitivity_apply(
    company_dir: str,
    segment: str,
    raw_signals: dict[str, float],
    template_path: Path | str | None = None,
) -> dict[str, Any]:
    """
    runner.py 에서 호출하는 단일 진입점.

    Parameters
    ----------
    company_dir : str
    segment     : str  (VALID_SEGMENTS 중 하나)
    raw_signals : dict  {axis: float}  — normalizer 출력
    template_path : Path | None
        None 이면 기본 가중치만 사용.
        경로가 있으면 CSV override 적용.

    Returns
    -------
    dict  — macro_agent_packet 에 바로 병합 가능한 구조
    {
        "sensitivity_profile":  {...},
        "adjusted_score":       float,
        "score_normalized":     float,
        "weighted_signals":     {...},
        "signal_direction":     {...},
        "warnings":             [...],
    }
    """
    overrides = {}
    if template_path is not None:
        overrides = load_sensitivity_template(Path(template_path))

    profile = build_sensitivity_profile(company_dir, segment, overrides)
    result  = apply_sensitivity(profile, raw_signals)

    log.info(
        "[%s | %s] adjusted_score=%.4f  normalized=%.4f  warnings=%d",
        company_dir, segment,
        result.adjusted_score, result.score_normalized, len(result.warnings),
    )

    return {
        "sensitivity_profile": result.profile_used,
        "adjusted_score":      result.adjusted_score,
        "score_normalized":    result.score_normalized,
        "weighted_signals":    result.weighted_signals,
        "signal_direction":    result.signal_direction,
        "warnings":            result.warnings,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 9. 배치 헬퍼 — 30개 기업 일괄 처리용
# ─────────────────────────────────────────────────────────────────────────────

def batch_sensitivity_apply(
    companies: list[dict[str, str]],
    raw_signals_map: dict[str, dict[str, float]],
    template_path: Path | str | None = None,
) -> dict[str, dict]:
    """
    companies : [{"company_dir": "...", "segment": "..."}, ...]
    raw_signals_map : {company_dir: {axis: float}}
        공통 macro 신호를 모든 기업에 쓰려면 company_dir="__global__" 으로
        raw_signals_map["__global__"] 에 넣으면 된다.

    Returns
    -------
    {company_dir: sensitivity_result_dict}
    """
    overrides = {}
    if template_path is not None:
        overrides = load_sensitivity_template(Path(template_path))

    results: dict[str, dict] = {}
    global_signals = raw_signals_map.get("__global__", {})

    for co in companies:
        cd  = co["company_dir"]
        seg = co.get("segment", "memory")
        signals = raw_signals_map.get(cd, global_signals)

        profile = build_sensitivity_profile(cd, seg, overrides)
        res     = apply_sensitivity(profile, signals)
        results[cd] = res.to_dict()

    log.info("batch sensitivity done: %d companies", len(results))
    return results


# ─────────────────────────────────────────────────────────────────────────────
# 10. 템플릿 CSV 생성 헬퍼 (최초 세팅용)
# ─────────────────────────────────────────────────────────────────────────────

def generate_template_csv(
    output_path: Path | str,
    companies: list[dict[str, str]] | None = None,
) -> None:
    """
    company_macro_sensitivity_template.csv 초안을 생성한다.
    companies: [{"company_dir": "...", "segment": "..."}]
    지정하지 않으면 각 세그먼트 기본값만 1행씩 예시로 작성한다.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    axes = list(SIGNAL_AXES.keys())
    fieldnames = ["company_dir", "segment"] + axes + ["notes"]

    rows = []
    if companies:
        for co in companies:
            seg = co.get("segment", "memory")
            defaults = SEGMENT_SENSITIVITY_DEFAULTS.get(seg, {})
            row = {
                "company_dir": co["company_dir"],
                "segment":     seg,
                "notes":       "",
            }
            row.update({ax: defaults.get(ax, "") for ax in axes})
            rows.append(row)
    else:
        # 세그먼트별 예시 1행
        for seg in VALID_SEGMENTS:
            defaults = SEGMENT_SENSITIVITY_DEFAULTS.get(seg, {})
            row = {
                "company_dir": f"example_{seg}",
                "segment":     seg,
                "notes":       "기본값 예시 — 실제 값으로 교체하세요",
            }
            row.update({ax: defaults.get(ax, "") for ax in axes})
            rows.append(row)

    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    log.info("template CSV generated: %s (%d rows)", output_path, len(rows))
    print(f"[sensitivity] template CSV → {output_path}")


# ─────────────────────────────────────────────────────────────────────────────
# 11. 단독 실행 — 빠른 동작 확인용
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import pprint
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    # ── 예시 신호 (normalizer 출력 가정, -1~+1) ──────────────────────────────
    example_signals = {
        "rate_hike":    +0.3,   # 금리 소폭 상승
        "fx_usd_krw":  +0.6,   # 환율 상승 (달러 강세)
        "cycle_score": +0.5,   # 업황 회복세
        "supply_risk": -0.2,   # 공급망 소폭 완화
        "market_regime": -0.1, # 시장 중립
    }

    # ── 단일 기업 테스트 ──────────────────────────────────────────────────────
    print("\n" + "="*60)
    print("단일 기업 테스트: SK하이닉스 (memory)")
    print("="*60)
    result = company_macro_sensitivity_apply(
        company_dir="skhynix",
        segment="memory",
        raw_signals=example_signals,
    )
    pprint.pprint(result)

    # ── 배치 테스트 ──────────────────────────────────────────────────────────
    print("\n" + "="*60)
    print("배치 테스트: 3개 기업")
    print("="*60)
    batch_result = batch_sensitivity_apply(
        companies=[
            {"company_dir": "skhynix",   "segment": "memory"},
            {"company_dir": "samsung_lsi", "segment": "system_semi"},
            {"company_dir": "wonik_ips",  "segment": "equipment"},
        ],
        raw_signals_map={"__global__": example_signals},
    )
    for cd, r in batch_result.items():
        print(f"\n[{cd}] score={r['adjusted_score']:.4f}  "
              f"normalized={r['score_normalized']:.4f}  "
              f"directions={r['signal_direction']}")

    # ── 템플릿 CSV 생성 ──────────────────────────────────────────────────────
    generate_template_csv(
        "data/반도체/_sector_common/company_macro_sensitivity_template.csv"
    )