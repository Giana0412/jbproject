# Liquidity Intake

JB Future Deal Screening AI의 Liquidity Intake입니다.

- 목적: JB자산운용 포트폴리오 편입 가능성 검토에 필요한 거래대금, 거래량, 변동성, MDD, 베타, 편입 가능 금액을 수집합니다.
- 1차 공식 원천: KRX 데이터(pykrx)
- 보조 원천: yfinance, 기존 Finance Intake 주가 CSV(`data/반도체/<기업명>/finance/<기업명>_주식.csv`)
- Router bridge: `jb_affiliate_router/jb_affiliate_routing_context.json`을 읽어 manifest에 연결합니다.
- 최종 승인/조건부 승인/유보/부결 판단은 하지 않습니다.
