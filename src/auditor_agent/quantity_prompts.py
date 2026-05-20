from __future__ import annotations

from typing import Final

# ══════════════════════════════════════════════════════════════
# AlphaProve DMA 기반 정량 가중치 프롬프트 모음
# ══════════════════════════════════════════════════════════════
#
# 이 파일은 quantity_prompts.docx의 agent별 판단 원칙을 유지하되,
# agent별 고정 가중치와 임의 상·하향 범위를 제거한 버전이다.
# 실제 가중치는 src/auditor_agent/dynamic_model_averaging.py의 DMA posterior
# 공식으로 계산한다.

DMA_WEIGHT_FORMULA: Final[str] = """
[Dynamic Model Averaging 가중치 산식]

고정 base weight를 사용하지 않는다.
현재 packet이 있는 N개 에이전트에 대해 초기 prior는 다음과 같다.

  pi_i,0 = 1 / N

과거 성과 history가 있으면 매 시점 t에서 다음 순서로 갱신한다.

  pi_i,t|t-1 = pi_i,t-1^alpha / Σ_j pi_j,t-1^alpha

  pi_i,t = [pi_i,t|t-1 × L_i,t] / Σ_j [pi_j,t|t-1 × L_j,t]

여기서:
- pi_i,t: i번째 에이전트의 posterior weight
- alpha: forgetting factor. 기본값 0.99, ALPHAPROVE_DMA_ALPHA로 조정
- L_i,t: i번째 에이전트 signal의 predictive likelihood
- realized target: 다음 기간 초과수익률 방향 또는 실제 성과 라벨

history가 없으면 임의 가중치 범위를 만들지 않고 균등 prior를 유지한다.
95% weight range는 posterior weight와 관측 수로 계산한 통계적 불확실성 범위로만 제시한다.
""".strip()


FINANCE_DYNAMIC_WEIGHT_FEWSHOT: Final[str] = """
[Finance Agent DMA 판단 기준]

Finance는 고정 preset weight를 갖지 않는다.
Finance signal은 다음 근거로 산출하고, 최종 weight는 DMA posterior가 결정한다.

핵심 원칙:
- 딥테크 초기 적자·EPS 마이너스를 단독 하향 근거로 쓰지 않는다.
- 총이익률 양수는 실질 경쟁력 유지 신호로 본다. (Novy-Marx 2013)
- FCF 마이너스라도 CAPEX가 양산·수주와 연결되면 성장 투자로 해석한다. (Schwartz & Moon 2001)
- 부채 과다·유동성 위기·투자경고 종목은 위험 신호로 반영한다. (Tinoco & Wilson 2013)
- R&D 비중과 CAPEX는 기술사업화 연결 근거와 함께 해석한다. (Klobucnik & Sievers 2013)

출력:
- finance_signal: -1~+1
- 근거 수치: 매출성장률, 영업이익률, FCF, 부채비율, 유동비율, CAPEX/R&D 연결성
- DMA에는 signal만 넘기며, weight는 별도 산식으로 계산한다.
""".strip()


TECH_DYNAMIC_WEIGHT_FEWSHOT: Final[str] = """
[Tech Agent DMA 판단 기준]

Tech는 고정 preset weight를 갖지 않는다.
Tech signal은 특허 수 자체가 아니라 사업화 가능성과 방어력으로 산출한다.

핵심 원칙:
- 단순 특허 건수보다 청구항 범위, 인용 품질, 패밀리 확장, 권리 존속률을 우선한다.
- 고객 채택, 양산, 매출 전환, FCF 개선과 연결될 때 긍정 신호를 높인다.
- 기술은 뛰어나도 상용화·고객사·생산능력 근거가 약하면 보수적으로 본다.
- Hall, Jaffe & Trajtenberg류 특허 인용 가치 논리에 따라 citations/IP quality를 반영한다.

출력:
- tech_signal: -1~+1
- 근거 수치: IP Evidence Composite 구성요소, claim/citation/family/legal stability, 고객 채택·양산 근거
- DMA에는 signal만 넘기며, weight는 별도 산식으로 계산한다.
""".strip()


VALUATION_DYNAMIC_WEIGHT_FEWSHOT: Final[str] = """
[Valuation Agent DMA 판단 기준]

Valuation은 고정 preset weight를 갖지 않는다.
Valuation signal은 가격 규율과 안전마진을 설명하지만 단독 anchor가 아니다.

핵심 원칙:
- DCF, reverse DCF, peer multiples, PSR/PBR/PER/PFCF, reference universe 위치를 함께 본다.
- 내재가 upside가 있어도 WACC·FCF·마진 가정이 약하면 보수적으로 해석한다.
- 딥테크 기업은 단기 손익보다 TAM/SAM/SOM, 성장투자, 기술사업화 확률과 함께 봐야 한다.
- 가격이 이미 과열되어 안전마진이 없으면 기술·이슈가 좋아도 신호를 낮춘다.

출력:
- valuation_signal: -1~+1
- 근거 수치: 현재가, 내재가, 가치범위, WACC, FCF, peer percentile, reference universe 위치
- DMA에는 signal만 넘기며, weight는 별도 산식으로 계산한다.
""".strip()


MARKET_DYNAMIC_WEIGHT_FEWSHOT: Final[str] = """
[Market Agent DMA 판단 기준]

Market은 고정 preset weight를 갖지 않는다.
Market signal은 가격 확인·유동성·변동성·상대강도를 반영한다.

핵심 원칙:
- 단기 모멘텀은 체감 가격 확인 신호지만, 과열·급락·MDD 확대는 위험 신호다.
- 거래대금과 유동성은 실현가능한 투자 판단에 중요하다.
- 동종기업/섹터 대비 상대강도가 양호하면 보조 긍정 신호로 본다.
- 단기 가격 신호가 펀더멘털과 충돌하면 Chair 단계에서 충돌 지점으로 표시한다.

출력:
- market_signal: -1~+1
- 근거 수치: 수익률, 변동성, MDD, 거래대금, 상대강도, 시장/섹터 대비 성과
- DMA에는 signal만 넘기며, weight는 별도 산식으로 계산한다.
""".strip()


ISSUE_DYNAMIC_WEIGHT_FEWSHOT: Final[str] = """
[Issue Agent DMA 판단 기준]

Issue는 고정 preset weight를 갖지 않는다.
Issue signal은 기업 펀더멘털에 직접 연결되는 뉴스·공시·촉매만 반영한다.

핵심 원칙:
- 단순 테마 뉴스가 아니라 매출·비용·마진·CAPEX·FCF·평판 리스크와 연결되는지 확인한다.
- 수주, 고객사, 생산능력, 규제, 소송, 자금조달 뉴스는 강한 signal 후보다.
- 중복 기사 수나 RSS count만으로 판단하지 않는다.
- firm-specific news의 정보가 수익과 주가에 반영될 수 있다는 문헌 근거를 따른다.

출력:
- issue_signal: -1~+1
- 근거: 핵심 이슈, 기업 영향, 재무/사업화 연결, 리스크, 다음 확인 포인트
- DMA에는 signal만 넘기며, weight는 별도 산식으로 계산한다.
""".strip()


MACRO_DYNAMIC_WEIGHT_FEWSHOT: Final[str] = """
[Macro Agent DMA 판단 기준]

Macro는 고정 preset weight를 갖지 않는다.
Macro signal은 금리·환율·신용스프레드·시장지수·원자재가 성장주 할인율과 자금조달 여건에 미치는 영향을 반영한다.

핵심 원칙:
- 금리 상승, 신용스프레드 확대, 달러 강세는 성장주·딥테크 자금조달에 부담이다.
- 금리 인하 기대, 신용환경 완화, 위험선호 회복은 보조 긍정 신호가 될 수 있다.
- 시장지수는 KRX/FRED 등 원천 데이터를 우선 사용하고, 임의 sample 값으로 채우지 않는다.
- macro는 기업 고유 경쟁력을 대체하지 않으며, discount rate와 risk appetite 조정축으로 사용한다.

출력:
- macro_signal: -1~+1
- 근거 수치: 국고채/미국채, 환율, 신용스프레드, DXY, KOSPI/KOSDAQ/S&P500/NASDAQ, 반도체 섹터 지표
- DMA에는 signal만 넘기며, weight는 별도 산식으로 계산한다.
""".strip()


DMA_SIGNAL_INTERPRETATION: Final[str] = """
[DMA 기반 신호 해석]

Catania & Nonejad (2018)의 eDMA(enhanced Dynamic Model Averaging) 수식을 따릅니다:

목표: 여러 예측모형(finance, tech, valuation, market, issue, macro)의 가중치를 
      시간에 따라 동적으로 업데이트하는 방법

수식:
1. Prior: π_i,t|t-1 = π_i,t-1^α / Σ(π_j,t-1^α)
2. Likelihood: L_i,t = N(y_t; signal_i, σ_i^2)
3. Posterior: π_i,t = π_i,t|t-1 × L_i,t / Σ(π_j,t|t-1 × L_j,t)
4. Weighted Average: weighted_signal = Σ(signal_i × π_i,t)

특징:
- 임계값 기반 판정 없음: weighted_signal 값 자체가 의미
- 동적 가중치: 과거 성과에 기반한 시간 변화하는 weight
- 모형별 신뢰도: 예측 정확도가 높을수록 posterior weight 증가
- 기억 감쇠: α 파라미터로 과거 데이터 영향도 조정

해석:
- weighted_signal은 여러 에이전트 signal의 DMA posterior weighted average입니다.
- 이 값은 연속형 방향성/강도 진단값으로 저장하되, 매수/보유/매도 임계값으로 사용하지 않습니다.
- 최종 categorical label은 아래 posterior mass로 산출합니다.

  P(label=c | F_t) = Σ_i π_i,t × I(label_i=c)
  final_label = argmax_c P(label=c | F_t)

주의: DMA는 여러 모형의 가중치를 동적으로 업데이트하는 방법이지,
      신호 범위(signal >= 1 → 매수 등)를 직접 정하는 논문이 아닙니다.
""".strip()


ALL_DYNAMIC_WEIGHT_PROMPTS: Final[dict[str, str]] = {
    "formula": DMA_WEIGHT_FORMULA,
    "finance": FINANCE_DYNAMIC_WEIGHT_FEWSHOT,
    "tech": TECH_DYNAMIC_WEIGHT_FEWSHOT,
    "valuation": VALUATION_DYNAMIC_WEIGHT_FEWSHOT,
    "market": MARKET_DYNAMIC_WEIGHT_FEWSHOT,
    "issue": ISSUE_DYNAMIC_WEIGHT_FEWSHOT,
    "macro": MACRO_DYNAMIC_WEIGHT_FEWSHOT,
    "signal_interpretation": DMA_SIGNAL_INTERPRETATION,
}
