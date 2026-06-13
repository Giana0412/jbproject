# Liquidity Agent README

`liquidity_agent`는 Liquidity Intake가 만든 유동성 원천 데이터를 읽어 JB자산운용 관점의 포트폴리오 편입 가능성 보조 의견을 생성한다. 이 Agent는 최종 편입 승인/부결을 확정하지 않고, `domain_label`, `domain_signal`, `metric_snapshots`, `claims`, `evidences`, `required_followups`를 Auditor와 JB Business Agent에 넘긴다.

## 역할 경계

| 담당 | 비담당 |
|---|---|
| ADV, 거래량, 회전율, 시총, 상장주식수, 상장시장 해석 | PER/PBR/EV/EBITDA 등 valuation 판단 |
| 편입한도와 유동성 소화가능성 해석 | 최종 포트폴리오 편입 확정 |
| 스프레드 proxy, Amihud, zero-return, zero-volume, Liu, stress 해석 | 관리종목·소송·공시 리스크 수집 |
| universe 내 유동성 rank/percentile 해석 | Auditor/Chair 최종 라벨 확정 |

## 입력 파일

```text
data/반도체/<기업명>/liquidity/intake/liquidity_intake_manifest.json
data/반도체/_sector_common/liquidity/liquidity_universe_rank.csv
data/반도체/_sector_common/liquidity/liquidity_universe_rank.json
```

`liquidity_universe_rank`가 아직 없으면 기업별 manifest만으로 packet을 만들 수 있지만, 후보군 내 상대 순위 해석은 제한된다.

## 출력 파일

```text
data/반도체/<기업명>/liquidity/liquidity_agent_packet.json
data/반도체/<기업명>/liquidity/liquidity_agent_packet.md
data/반도체/<기업명>/liquidity/liquidity_agent_summary.json
```

호환 목적의 파일명이 별도로 생성될 수 있다.

```text
data/반도체/<기업명>/liquidity/<company_dir>_liquidity_agent_packet.json
```

## 판단 metric

| metric group | 포함 항목 | 해석 |
|---|---|---|
| `liquidity_depth` | ADV20/60, 거래량, 회전율 | 거래가 충분히 발생하는가 |
| `market_accessibility` | 시총, 상장시장, 상장주식수, 종목코드 | 포트폴리오 편입 가능한 상장시장 접근성 |
| `spread_cost_proxy` | HLC spread proxy | 체결비용과 가격충격 가능성 |
| `position_capacity` | ADV × participation_rate | 내부 참여율 한도 기준 편입 가능 금액 |
| `liquidity_absorption` | 압력지수, 변동성 조정 capacity, 1% 시총 매매 소요일 | 대규모 편입 또는 분할매수 필요성 |
| `literature_liquidity` | Amihud, zero-return, zero-volume, Liu, stress | 논문형 비유동성·거래비용 proxy |
| `universe_rank` | composite rank/percentile | 30개 후보군 내 상대 위치 |

## domain_label 정책

| label | 의미 |
|---|---|
| `positive` | 거래대금·capacity·rank가 충분하고, 비유동성 proxy가 낮음 |
| `neutral` | 편입 검토는 가능하나 일부 비용·변동성 확인 필요 |
| `caution` | 편입 비중 제한, 분할매수, 추가 유동성 검증 필요 |
| `critical` | 유동성 부족 또는 소화압력이 커서 단독 편입 판단에 큰 제약 |
| `insufficient` | 원천 데이터 부족으로 판단 유보 |

## 실행 명령

```powershell
$field = ([char]0xBC18).ToString() + ([char]0xB3C4).ToString() + ([char]0xCCB4).ToString()
python main.py liquidity --company-dir nepes --company "네패스" --field $field
python main.py liquidity-all --field $field --allow-failures
```

## 검증 명령

```powershell
python -X utf8 -c "import json; from pathlib import Path; p=Path('data/반도체/네패스/liquidity/liquidity_agent_packet.json'); d=json.load(open(p,encoding='utf-8')); print(d.get('status'), d.get('domain_label'), d.get('domain_signal')); print([m.get('name') for m in d.get('metric_snapshots',[])])"
```

전체 실행 후에는 다음 집계 파일을 확인한다.

```text
data/반도체/_sector_common/liquidity/liquidity_agent_universe_summary.csv
data/반도체/_sector_common/liquidity/liquidity_agent_universe_summary.json
data/반도체/_sector_common/liquidity/liquidity_agent_universe_summary.md
```
