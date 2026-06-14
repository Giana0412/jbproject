"""
DMA 가중치 시각화 & 인터랙티브 슬라이더 대시보드
"""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np




def _load_dma_weights() -> dict:
    candidates = [
        Path.cwd() / "data" / "반도체" / "_sector_common" / "evaluation" / "dma_posterior_weights.json",
    ]
    for p in candidates:
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    return {}


def _load_company_payload(sector: str, company: str) -> dict:
    path = Path.cwd() / "data" / sector / company / "chair" / "chair_dashboard_payload.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _compute_signal(signals: dict, weights: dict, hard_gate: bool) -> float:
    total = sum(signals.get(k, 0) * weights.get(k, 0) for k in weights)
    used  = sum(weights.get(k, 0) for k in weights if k in signals) or 1.0
    signal = total / used
    if hard_gate:
        signal = min(signal, -0.20)
    return round(signal, 4)


def _signal_label(s: float) -> str:
    if s >= 0.2:  return "승인"
    if s > 0.0:   return "조건부"
    if s > -0.2:  return "유보"
    return "부결"


def _label_color(label: str) -> str:
    return {"승인": "🟢", "조건부": "🟡", "유보": "🟠", "부결": "🔴"}.get(label, "⚪")


def render_dma_dashboard() -> None:
    st.markdown("## DMA 가중치 분석")

    dma_data = _load_dma_weights()
    pf = dma_data.get("reports", {}).get("portfolio_fit", {})
    dma_weights_raw = pf.get("weights", {
        "liquidity": 0.25, "risk": 0.25, "market": 0.25, "valuation": 0.25
    })
    history_used = pf.get("history_used", False)

    if history_used:
        st.success(f"✅ DMA 백테스팅 기반 가중치 적용 중 (as_of: {dma_data.get('as_of', '-')})")
    else:
        st.warning("⚠️ 히스토리 데이터 없음 — Equal Weight 상태")

    st.markdown("---")

    # ── 슬라이더 ──────────────────────────────────────
    st.markdown("### 가중치 조절")
    st.caption("슬라이더를 조절해 DMA 가중치를 직접 설정하고 신호 변화를 확인하세요.")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("**DMA 가중치 (백테스팅 기반)**")
        liq_dma = st.slider("liquidity (DMA)", 0.0, 1.0, float(dma_weights_raw.get("liquidity", 0.278)), 0.01, key="liq_dma")
        rsk_dma = st.slider("risk (DMA)",      0.0, 1.0, float(dma_weights_raw.get("risk", 0.363)),      0.01, key="rsk_dma")
        mkt_dma = st.slider("market (DMA)",    0.0, 1.0, float(dma_weights_raw.get("market", 0.061)),    0.01, key="mkt_dma")
        val_dma = st.slider("valuation (DMA)", 0.0, 1.0, float(dma_weights_raw.get("valuation", 0.298)), 0.01, key="val_dma")

        total_dma = liq_dma + rsk_dma + mkt_dma + val_dma
        if total_dma > 0:
            dma_weights = {
                "liquidity": liq_dma / total_dma,
                "risk":      rsk_dma / total_dma,
                "market":    mkt_dma / total_dma,
                "valuation": val_dma / total_dma,
            }
        else:
            dma_weights = {"liquidity": 0.25, "risk": 0.25, "market": 0.25, "valuation": 0.25}

        st.caption(f"합계: {total_dma:.2f} → 자동 정규화됨")

    with col2:
        st.markdown("**고정 가중치 (베이스라인)**")
        liq_fix = st.slider("liquidity (고정)", 0.0, 1.0, 0.25, 0.01, key="liq_fix")
        rsk_fix = st.slider("risk (고정)",      0.0, 1.0, 0.25, 0.01, key="rsk_fix")
        mkt_fix = st.slider("market (고정)",    0.0, 1.0, 0.25, 0.01, key="mkt_fix")
        val_fix = st.slider("valuation (고정)", 0.0, 1.0, 0.25, 0.01, key="val_fix")

        total_fix = liq_fix + rsk_fix + mkt_fix + val_fix
        if total_fix > 0:
            fixed_weights = {
                "liquidity": liq_fix / total_fix,
                "risk":      rsk_fix / total_fix,
                "market":    mkt_fix / total_fix,
                "valuation": val_fix / total_fix,
            }
        else:
            fixed_weights = {"liquidity": 0.25, "risk": 0.25, "market": 0.25, "valuation": 0.25}

        st.caption(f"합계: {total_fix:.2f} → 자동 정규화됨")

    st.markdown("---")

    # ── 기업별 실시간 신호 ─────────────────────────────
    st.markdown("### 기업별 실시간 신호 비교")

    companies = {
        "네패스":    {"ticker": "033640", "sector": "반도체"},
        "한미반도체": {"ticker": "042700", "sector": "반도체"},
    }

    results = []
    for company, info in companies.items():
        payload = _load_company_payload(info["sector"], company)
        if not payload:
            continue
        signals = {item["agent"]: float(item["domain_signal"]) for item in payload.get("agent_analysis_results", [])}
        actual  = payload.get("company_overview_and_overall_opinion", {}).get("decision_label", "-")
        hg      = signals.get("risk", 0) <= -0.60

        fix_s = _compute_signal(signals, fixed_weights, hard_gate=False)
        dma_s = _compute_signal(signals, dma_weights,   hard_gate=False)
        fix_hg = _compute_signal(signals, fixed_weights, hard_gate=hg)
        dma_hg = _compute_signal(signals, dma_weights,   hard_gate=hg)

        results.append({
            "기업": company, "실제결론": actual,
            "고정 신호": fix_s, "DMA 신호": dma_s,
            "고정 방향": _label_color(_signal_label(fix_s)) + " " + _signal_label(fix_s),
            "DMA 방향":  _label_color(_signal_label(dma_s)) + " " + _signal_label(dma_s),
            "hard_gate": hg,
        })

    if results:
        cols = st.columns(len(results))
        for col, r in zip(cols, results):
            with col:
                st.markdown(f"**{r['기업']}**")
                st.caption(f"실제: {r['실제결론']}")
                m1, m2 = st.columns(2)
                m1.metric("고정 신호", f"{r['고정 신호']:.3f}", r["고정 방향"])
                m2.metric("DMA 신호",  f"{r['DMA 신호']:.3f}",  r["DMA 방향"])
                if r["hard_gate"]:
                    st.caption("⚡ hard gate 작동 중 (risk ≤ -0.60)")

    st.markdown("---")

    # ── 가중치 비교 figure ────────────────────────────
    st.markdown("### 가중치 비교 차트")

    plt.rcParams['font.family'] = 'Nanum Gothic'
    plt.rcParams['axes.unicode_minus'] = False

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    fig.patch.set_facecolor('#FAFAFA')

    components = ['liquidity', 'risk', 'market', 'valuation']
    x = np.arange(len(components))
    w = 0.35

    # 가중치 비교
    ax1 = axes[0]
    fix_vals = [fixed_weights[c] for c in components]
    dma_vals = [dma_weights[c]   for c in components]
    ax1.bar(x - w/2, fix_vals, w, label='고정', color='#B4B2A9')
    ax1.bar(x + w/2, dma_vals, w, label='DMA',  color='#378ADD')
    ax1.set_xticks(x)
    ax1.set_xticklabels(components, fontsize=10)
    ax1.set_title('Portfolio Fit 가중치 비교', fontsize=12, fontweight='bold')
    ax1.set_ylim(0, 0.6)
    ax1.legend()
    ax1.spines['top'].set_visible(False)
    ax1.spines['right'].set_visible(False)
    ax1.set_facecolor('#FAFAFA')

    # 신호값 비교
    ax2 = axes[1]
    if results:
        comp_names = [r['기업'] for r in results]
        fix_sigs   = [r['고정 신호'] for r in results]
        dma_sigs   = [r['DMA 신호']  for r in results]
        xc = np.arange(len(comp_names))
        ax2.bar(xc - w/2, fix_sigs, w, label='고정', color='#B4B2A9')
        ax2.bar(xc + w/2, dma_sigs, w, label='DMA',  color='#378ADD')
        ax2.axhline(0, color='black', linewidth=0.8, linestyle='--', alpha=0.4)
        ax2.set_xticks(xc)
        ax2.set_xticklabels(comp_names, fontsize=10)
        ax2.set_title('신호값 비교 (hard gate 제외)', fontsize=12, fontweight='bold')
        ax2.legend()
        ax2.spines['top'].set_visible(False)
        ax2.spines['right'].set_visible(False)
        ax2.set_facecolor('#FAFAFA')

    plt.tight_layout()
    st.pyplot(fig)
    plt.close()
