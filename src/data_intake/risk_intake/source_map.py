from __future__ import annotations

"""Source map for JB Future Deal Screening AI Risk Intake.

The Risk lane is company-level, not affiliate-level.  It collects hard-gate
risk evidence for the 30 semiconductor universe companies and later hands the
results to JB Business Agent, Auditor Step 3/4, and Chair.
"""

from dataclasses import asdict, dataclass, field
from typing import Any


RISK_INTAKE_VERSION = "risk_intake_v1.20_internal_control_no_weakness_guard"
RISK_SOURCE_MAP_VERSION = "risk_source_map_v1.20_internal_control_no_weakness_guard"


@dataclass(frozen=True)
class RiskSourceTarget:
    metric_key: str
    korean_name: str
    source_family: str
    exact_location: list[str]
    extraction_strategy: list[str]
    positive_keywords: list[str] = field(default_factory=list)
    negative_keywords: list[str] = field(default_factory=list)
    hard_gate_keywords: list[str] = field(default_factory=list)
    expected_use: list[str] = field(default_factory=list)
    owner_boundary: str = "risk_intake_collects_company_level_hard_gate_evidence_only"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


RISK_SOURCE_TARGETS: list[RiskSourceTarget] = [
    RiskSourceTarget(
        metric_key="audit_opinion",
        korean_name="감사의견",
        source_family="DART 감사보고서 / 연결감사보고서 / 사업보고서",
        exact_location=[
            "OpenDART list.json에서 report_nm에 '감사보고서', '연결감사보고서', '사업보고서'가 포함된 공시",
            "OpenDART document.xml 원문 내 '감사의견', '감사인의 의견', '독립된 감사인의 감사보고서' 주변 본문",
            "사업보고서 본문 내 감사인의 감사의견, 내부회계관리제도 관련 단락",
        ],
        extraction_strategy=[
            "감사보고서/연결감사보고서/사업보고서는 원천 문서 후보로 수집하되, 제목 자체를 risk event로 계산하지 않는다.",
            "document.xml 원문을 평문으로 변환한 뒤 audit opinion 관련 keyword window를 추출한다.",
            "적정의견은 정상 확인 신호로 저장하고, 한정/부적정/의견거절/감사보고서 제출 지연만 caution 이상으로 분류한다.",
            "v1.8부터 ISA 705 기준의 실제 변형의견 값이 구조화되어 확인될 때만 hard_gate 후보로 두고, DART 본문 snippet의 회계정책 예시·표 헤더는 elevated/watch로 제한한다.",
            "내부회계관리제도 비적정 등 여부가 미해당/미기재/-인 표준 확인 문구는 watch로만 저장하고 key_risks에 올리지 않는다.",
            "실제 내부회계관리제도 비적정, 중대한 취약점, 유의적 미비점 문구가 확인될 때만 elevated 이상으로 분류한다.",
        ],
        positive_keywords=["적정의견", "적정 의견", "중요성의 관점에서 공정하게 표시"],
        negative_keywords=["한정의견", "부적정의견", "의견거절", "감사의견 거절", "내부회계관리제도 비적정", "중대한 취약점", "유의적 미비점"],
        hard_gate_keywords=["부적정", "의견거절", "한정의견"],
        expected_use=[
            "은행/캐피탈 여신 hard gate",
            "자산운용 포트폴리오 편입 제외 또는 편입 한도 축소 근거",
            "JB금융지주 평판·규제 리스크 관제 근거",
        ],
    ),
    RiskSourceTarget(
        metric_key="going_concern",
        korean_name="계속기업 불확실성",
        source_family="DART 감사보고서 / 사업보고서",
        exact_location=[
            "감사보고서 본문 내 '계속기업', '계속기업 관련 중요한 불확실성', '중요한 불확실성' 단락",
            "사업보고서 재무제표 주석 중 계속기업 가정 또는 유동성 위험 관련 주석",
        ],
        extraction_strategy=[
            "감사보고서와 사업보고서 원문에서 계속기업 keyword window를 추출한다.",
            "단순한 표준 문구의 '계속기업'은 watch 후보로만 저장하고, '계속기업 관련 중요한 불확실성', '존속능력에 유의적 의문' 등 실제 위험 문구가 있을 때만 caution/hard_gate로 분류한다.",
            "v1.8부터 ISA 570 기준의 실제 material uncertainty 값이 구조화되어 확인될 때만 hard_gate 후보로 두고, 표 헤더와 해당사항 없음/미해당/- 문맥은 neutral/watch로 처리한다.",
        ],
        negative_keywords=["계속기업", "중요한 불확실성", "존속능력", "유동성 위험"],
        hard_gate_keywords=["계속기업 관련 중요한 불확실성", "계속기업으로서의 존속능력"],
        expected_use=[
            "여신 취급 부적합/보완요청 판단의 핵심 hard gate",
            "자산운용·인베스트먼트 중대 리스크 flag",
        ],
    ),
    RiskSourceTarget(
        metric_key="litigation",
        korean_name="소송·분쟁",
        source_family="DART 사업보고서 / 주요사항보고서 / 수시공시",
        exact_location=[
            "사업보고서 주석 및 본문 내 '우발부채와 약정사항', '소송', '분쟁', '피소', '우발채무' 단락",
            "DART 공시목록 report_nm 중 '소송', '분쟁', '손해배상', '횡령', '배임' 관련 공시",
        ],
        extraction_strategy=[
            "사업보고서/감사보고서 document.xml 본문에서 소송·우발부채 keyword window를 추출한다.",
            "DART 전체 공시목록에서 소송/횡령/배임/분쟁 관련 report_nm을 event로 저장한다.",
            "v1.8부터 DART 사건 공시 제목 또는 구조화된 기재여부 예/있음일 때만 hard_gate 후보로 두고, 기재여부 아니오/없음과 과거 대손충당금 주석은 제외한다.",
            "v1.11부터 지급수단별ㆍ지급기간별 지급금액 및 분쟁조정기구에 관한 사항은 하도급 정기 공시로 보고 실제 소송·분쟁 event가 아니면 watch로 제한한다.",
        ],
        negative_keywords=["소송", "분쟁", "피소", "손해배상", "우발부채", "우발채무", "횡령", "배임"],
        hard_gate_keywords=["횡령", "배임", "중대한 소송", "상장적격성"],
        expected_use=[
            "은행/캐피탈 보완자료 요청",
            "자산운용·인베스트먼트 중대 사건 리스크",
            "JB금융지주 평판 리스크",
        ],
    ),
    RiskSourceTarget(
        metric_key="sanction",
        korean_name="제재·과징금·벌금",
        source_family="DART 사업보고서 / 수시공시 / KRX 공시",
        exact_location=[
            "사업보고서 본문 내 '제재현황', '제재', '과징금', '벌금', '행정처분' 단락",
            "DART 공시목록 report_nm 중 '제재', '과징금', '벌금', '행정처분', '불성실공시법인지정' 관련 공시",
        ],
        extraction_strategy=[
            "사업보고서 document.xml 본문에서 제재/과징금 keyword window를 추출한다.",
            "'제재 등과 관련된 사항' 같은 목차/섹션 제목은 source_ref/watch로만 저장하고 caution으로 올리지 않는다.",
            "과징금·벌금·행정처분·시정명령·영업정지·기소·고발·부과·처분 등 실제 제재 행위 문구가 있을 때만 elevated 이상으로 분류한다.",
            "v1.9부터 불성실공시법인지정예고는 elevated로 두고, 불성실공시법인지정 확정 공시만 hard_gate로 분류한다.",
            "v1.10부터 제목에 종속회사의주요경영사항/종속회사/자회사/해외시장이 포함된 영업정지는 모회사 본체 직접 hard_gate가 아니라 subsidiary_material_event/elevated로 분류한다.",
            "v1.11부터 유무기소재·무기소재·소재 LAB장처럼 단어 내부에 포함된 '기소'는 실제 형사기소·검찰·공소·고소/고발 문맥이 없으면 watch로 제한한다.",
            "'해당사항 없음', '미해당', '기재할 사항이 없습니다' 등 부정 문맥은 no adverse evidence로 해석한다.",
        ],
        negative_keywords=["제재", "과징금", "벌금", "행정처분", "시정명령", "검찰", "기소", "고발", "과태료", "제재금", "부과", "처분"],
        hard_gate_keywords=["중대한 제재", "영업정지", "상장적격성", "불성실공시법인지정"],
        expected_use=[
            "법규준수·내부통제 정합성 점검",
            "JB금융지주 규제 리스크 관제",
        ],
    ),
    RiskSourceTarget(
        metric_key="unfaithful_disclosure",
        korean_name="불성실공시",
        source_family="KRX/KIND 불성실공시법인 지정 / DART·KIND 공시",
        exact_location=[
            "KIND 공시/시장조치 페이지의 '불성실공시법인지정' 관련 게시물",
            "DART list.json 전체 공시목록 report_nm 중 '불성실공시법인지정' 또는 '공시불이행/공시번복/공시변경' 관련 항목",
        ],
        extraction_strategy=[
            "DART 공시목록에서 불성실공시 관련 report_nm을 먼저 추출한다.",
            "KIND/거래소 페이지는 URL/source_ref와 page text snippet을 연결하고, v1.5부터 --fetch-kind-dynamic 또는 --kind-dynamic-file로 동적 테이블 Excel/CSV를 행 단위 매칭한다.",
            "v1.9부터 불성실공시법인지정예고는 hard_gate가 아니라 elevated로 두고, 불성실공시법인지정 확정 공시만 hard_gate로 분류한다.",
        ],
        negative_keywords=["불성실공시", "공시불이행", "공시번복", "공시변경", "벌점", "제재금"],
        hard_gate_keywords=["불성실공시법인지정", "거래정지", "관리종목"],
        expected_use=[
            "자산운용 편입 제외/한도축소",
            "은행·캐피탈 평판 리스크 점검",
        ],
    ),
    RiskSourceTarget(
        metric_key="trading_halt_warning",
        korean_name="거래정지·관리종목·투자주의/경고/위험",
        source_family="KRX/KIND 시장조치 / finance warning CSV",
        exact_location=[
            "KIND 투자주의/경고/위험종목 화면: https://kind.krx.co.kr/investwarn/investattentwarnrisky.do?method=investattentwarnriskyMain",
            "KIND/KRX 시장조치 화면의 관리종목 지정, 매매거래정지 및 재개, 상장폐지 관련 게시물",
            "프로젝트 로컬 data/_global_common/warning_data.csv 또는 사용자가 지정한 warning CSV",
        ],
        extraction_strategy=[
            "로컬 warning CSV가 있으면 종목코드/회사명 기준으로 투자주의·경고·위험 이력을 매칭한다.",
            "KIND page fetch가 가능한 경우 keyword snippet을 저장한다.",
            "v1.5부터 --fetch-kind-dynamic 또는 --kind-dynamic-file로 KIND 동적 테이블 Excel/CSV를 종목코드·회사명 기준으로 행 단위 검증한다.",
            "v1.8부터 종목코드 완전일치 또는 회사명 완전일치만 matched로 인정하고, 테스↔두산테스나 같은 부분문자열 오탐은 제외한다. 매칭이 없으면 오류가 아니라 verified_no_match로 기록한다.",
            "v1.9부터 액면분할·무상증자·주식분할/병합·전자등록 변경·단일판매공급계약 관련 거래정지는 기술적/절차적 거래정지로 보아 hard_gate에서 제외한다. 종속회사 해외증권시장 상장폐지는 모회사 직접 국내 상장폐지가 아니므로 elevated로 제한한다.",
        ],
        negative_keywords=["거래정지", "매매거래정지", "관리종목", "투자주의", "투자경고", "투자위험", "상장폐지"],
        hard_gate_keywords=["거래정지", "관리종목", "상장폐지", "투자위험"],
        expected_use=[
            "자산운용 포트폴리오 편입 hard gate",
            "JB금융지주 평판·시장 리스크 관제",
        ],
    ),
    RiskSourceTarget(
        metric_key="restatement_correction_events",
        korean_name="회계오류·정정공시·재무제표 재작성",
        source_family="DART 정정공시 / 정기보고서 정정 / 감사보고서 정정 / 주요사항보고서 정정",
        exact_location=[
            "OpenDART list.json에서 report_nm에 '[기재정정]', '[첨부정정]', '정정신고', '재무제표 정정', '사업보고서 정정', '감사보고서 정정'이 포함된 공시",
            "정기보고서·감사보고서·재무제표·주요사항보고서 핵심 조건이 정정된 경우 해당 공시 제목과 document.xml 본문",
            "전환사채권 발행결정, 신주인수권부사채권 발행결정, 유상증자 결정 등 투자조건 공시가 정정된 경우 정정공시 제목 및 본문",
        ],
        extraction_strategy=[
            "Li·Park·Wynn의 재무제표 재작성 연구에 따라 restatement는 내부통제 취약성과 결합될 때 재무보고 신뢰성 및 투자자 반응에 영향을 주는 정보품질 리스크로 본다.",
            "Beneish·Billings·Hodder의 내부통제 취약점 연구에 따라 reporting credibility와 information uncertainty를 높일 수 있는 공시 품질 사건만 별도 metric으로 수집한다.",
            "모든 '[기재정정]'을 위험으로 올리지 않고, 단순 첨부 교체·일반 일정 정정·표기 정정은 watch로 둔다.",
            "주주총회소집공고, 주주총회소집결의, 의결권대리행사권유참고서류, 주식등의대량보유상황보고서, 주식매수선택권부여에관한신고처럼 정례·절차성 정정은 watch로 제한한다.",
            "DART document.xml 본문에서 단순히 '사업보고서 / 재작성', '분기보고서 / 재작성', '정정 전', '정정 후'처럼 잡힌 snippet은 원 공시의 본문 조각 또는 재렌더링성 중복 evidence로 보고 watch로 둔다. 본문 snippet은 회계오류, 오류수정, 수정재무제표, 감사보고서 정정, 내부회계관리제도 비적정, 매출액또는손익구조 등 강한 문맥이 있을 때만 elevated로 둔다. document_text_snippet 분류 시에는 snippet 본문뿐 아니라 생성된 이벤트 제목(report_nm / keyword)을 함께 평가한다. 또한 metric summary 계산 직전 최종 post-filter를 한 번 더 적용해 제목에만 남는 '/ 재작성', '/ 정정 전', '/ 정정 후' 패턴이 이후 흐름에서 elevated로 덮이지 않도록 watch로 강제한다. 특히 document_text_snippet의 '/ 정정 전', '/ 정정 후'는 감사보고서제출 같은 강한 키워드가 함께 있어도 본문 조각으로 보아 예외 없이 watch로 분류한다.",
            "재무제표 수치, 사업보고서·분기/반기보고서·감사보고서 공식 정정, 내부회계관리제도, 감사의견, 횡령·배임, 영업정지, 불성실공시, 전환사채/신주인수권부사채/유상증자 등 핵심 조건 정정은 elevated로 분류한다.",
            "정정공시 자체만으로 hard_gate를 만들지 않는다. hard_gate는 기존 metric의 실제 변형의견, 횡령·배임, 모회사 직접 영업정지 등 확정 사건 rulebook을 따른다.",
        ],
        negative_keywords=[
            "기재정정", "첨부정정", "정정신고", "재무제표 정정", "사업보고서 정정", "감사보고서 정정",
            "분기보고서 정정", "반기보고서 정정", "재작성", "재공시", "수정재무제표",
        ],
        hard_gate_keywords=[],
        expected_use=[
            "재무보고 신뢰성 및 정보품질 리스크 보조 신호",
            "은행·캐피탈 여신심사 시 자료 신뢰성 검토",
            "자산운용·인베스트먼트 편입/투자조건 재검증 필요 여부",
            "Auditor Step 1 Data Integrity Check와 Step 3 Policy/Affiliate Fit의 보조 evidence",
        ],
    ),

    RiskSourceTarget(
        metric_key="internal_control_weakness_events",
        korean_name="내부회계관리제도 실제 취약점",
        source_family="DART 감사보고서 / 사업보고서 / 내부회계관리제도 운영실태보고서",
        exact_location=[
            "OpenDART list.json에서 report_nm에 '사업보고서', '감사보고서제출', '내부회계관리제도 운영실태보고서'가 포함된 공시",
            "OpenDART document.xml 원문 내 '내부회계관리제도', '내부통제', '중대한 취약점', '유의적 미비점', '비적정' 주변 본문",
            "감사보고서·사업보고서의 내부회계관리제도 감사(검토)의견, 운영실태보고서, 내부통제 취약점 관련 단락",
        ],
        extraction_strategy=[
            "Donelson·Ege·McInnis의 연구에 따라 내부통제 중대한 취약점은 향후 재무보고 부정 적발 가능성과 연결되는 별도 위험 신호로 수집한다.",
            "Zhou의 주가 급락 위험 연구에 따라 내부통제 취약점은 정보생산 시스템의 품질 저하와 bad news hoarding 가능성을 높이는 정보위험 신호로 수집한다.",
            "Beneish·Billings·Hodder의 정보불확실성 연구에 따라 내부통제 취약점 공시는 reporting credibility와 information uncertainty를 높일 수 있는 공시 품질 사건으로 분리한다.",
            "'내부회계관리제도 비적정', '검토의견 비적정', '감사의견 비적정', '중대한 취약점이 발견', '중요한 취약점이 발견', '유의적 미비점이 발견', '내부통제 취약점이 발견', '효과적으로 설계되어 운영되고 있지 않음'처럼 실제 부정 의견·취약점 문구가 있을 때만 elevated로 분류한다.",
            "'중요한 취약점'이라는 단어만으로 elevated를 만들지 않고, 발견·존재·식별·비적정·운영되고 있지 않음·시정조치 필요 같은 부정 문맥이 함께 있을 때만 elevated로 둔다.",
            "'중요한 취약점은 발견되지 않았으며', '중요성의 관점에서 효과적으로 설계되어 운영', '효과적으로 가동', '중요한취약점 -', '시정조치계획 등 -', '비적정 등 여부 미해당', '해당사항 없음', '미기재'처럼 부정 사실이 없음을 나타내는 표준 확인 문구는 watch로만 보관한다.",
            "내부회계관리제도 운영실태보고서라는 제목 자체는 원천 문서 source_ref로는 의미가 있지만, 실제 취약점 문구가 없으면 elevated로 올리지 않는다.",
            "이 metric은 hard_gate를 직접 만들지 않는다. hard_gate는 기존 감사의견·횡령배임·시장조치 등 확정 사건 rulebook을 따른다.",
        ],
        negative_keywords=[
            "내부회계관리제도 비적정", "내부회계관리제도 검토의견 비적정", "내부회계관리제도 감사의견 비적정",
            "중대한 취약점이 발견", "중요한 취약점이 발견", "유의적 미비점이 발견", "중대한 미비점이 발견",
            "내부통제 취약점이 발견", "효과적으로 설계되어 운영되고 있지", "시정조치 필요", "내부회계관리제도 운영실태보고서", "내부회계관리제도 운영보고서",
        ],
        hard_gate_keywords=[],
        expected_use=[
            "재무보고 신뢰성 및 정보품질 리스크 보조 신호",
            "은행·캐피탈 여신심사 시 자료 신뢰성·내부통제 취약점 검토",
            "자산운용·인베스트먼트 편입/투자조건 재검증 필요 여부",
            "Auditor Step 1 Data Integrity Check와 Step 3 Policy/Affiliate Fit의 보조 evidence",
        ],
    ),
    RiskSourceTarget(
        metric_key="financing_overhang_events",
        korean_name="CB/BW/유상증자 등 투자조건·희석 이벤트",
        source_family="DART 주요사항보고서",
        exact_location=[
            "DART list.json report_nm 중 '전환사채권 발행결정', '신주인수권부사채권 발행결정', '유상증자 결정', '주식매수선택권부여'",
            "주식의 총수 현황은 Valuation Agent가 희석률 산식에 활용하므로 Risk Intake는 이벤트 존재와 source_ref를 저장한다.",
        ],
        extraction_strategy=[
            "DART 주요사항보고서/발행공시 목록에서 희석 이벤트 report_nm을 event로 저장한다.",
            "전환가능주식수·희석률 계산은 Valuation Agent에 넘기고 Risk Intake는 hard event source_ref를 제공한다.",
        ],
        negative_keywords=["전환사채", "신주인수권부사채", "유상증자", "제3자배정", "주식매수선택권", "CB", "BW"],
        hard_gate_keywords=["대규모 유상증자", "전환사채권 발행결정", "신주인수권부사채권 발행결정"],
        expected_use=[
            "JB인베스트먼트 투자조건·회수 가능성 검토",
            "Valuation Agent 희석률 산식의 source_ref",
        ],
    ),
]


OFFICIAL_RULEBOOK: list[dict[str, Any]] = [
    {
        "rule_id": "OPENDART_CORP_CODE_DISCLOSURE",
        "source_type": "official_api",
        "source_name": "금융감독원 OpenDART 고유번호/공시정보 API",
        "basis": "corp_code는 공시대상회사의 8자리 고유번호, stock_code는 상장회사 6자리 종목코드로 제공되므로, Risk Intake는 stock_code 완전일치로 corp_code를 해석한 뒤 공시목록과 document.xml을 수집한다.",
        "applied_to": ["dart_corp_code_mapping", "dart_disclosure_list_collection", "dart_document_text_extraction"],
        "implementation_rule": "stock_code는 zfill(6)으로 정규화하고, corp_code는 8자리 고유번호 완전일치 결과만 사용한다.",
    },
    {
        "rule_id": "ISA_705_MODIFIED_OPINION",
        "source_type": "audit_standard",
        "source_name": "ISA 705 Revised, Modifications to the Opinion in the Independent Auditor's Report",
        "basis": "변형의견은 qualified opinion, adverse opinion, disclaimer of opinion으로 구분된다. 따라서 감사의견 hard_gate는 실제 회사 감사의견 값이 한정/부적정/의견거절로 확인될 때만 허용한다.",
        "applied_to": ["audit_opinion"],
        "implementation_rule": "DART 본문 snippet의 회계정책 예시·대손충당금 기준 문구는 hard_gate에서 제외하고, 구조화된 실제 감사의견 값 또는 명시적 사건 공시가 있을 때만 hard_gate 후보로 둔다.",
    },
    {
        "rule_id": "ISA_570_GOING_CONCERN",
        "source_type": "audit_standard",
        "source_name": "ISA 570 Revised, Going Concern",
        "basis": "계속기업 관련 중요한 불확실성은 실제 material uncertainty가 감사보고서에 기재될 때 리스크 신호가 된다. 표 헤더만 있거나 값이 해당사항 없음이면 hard_gate가 아니다.",
        "applied_to": ["going_concern"],
        "implementation_rule": "계속기업 표 헤더와 해당사항 없음/미해당/-/미기재 문맥은 watch로 제한하고, 구조화된 실제 기재/존재 값만 hard_gate 후보로 둔다.",
    },
    {
        "rule_id": "KRX_KIND_MARKET_ACTION",
        "source_type": "official_market_disclosure",
        "source_name": "KRX KIND 투자유의사항·공시 검색",
        "basis": "KIND는 관리종목, 매매거래정지종목, 불성실공시법인, 투자주의/경고/위험종목 등 투자유의사항 메뉴를 제공한다. Risk Intake는 해당 동적 테이블에서 종목코드 또는 회사명 완전일치 행만 시장조치 evidence로 인정한다.",
        "applied_to": ["unfaithful_disclosure", "trading_halt_warning"],
        "implementation_rule": "부분문자열 매칭은 금지하고, row-level exact match가 없으면 verified_no_match로 기록한다. verified_no_match는 오류가 아니라 행 단위 검증 완료 후 미매칭 상태다. 액면분할·무상증자·주식분할/병합·전자등록 변경·단일판매공급계약 관련 거래정지와 종속회사 해외시장 상장폐지는 hard_gate가 아니라 watch/elevated로 처리한다.",
    },
    {
        "rule_id": "SUBSIDIARY_MATERIAL_EVENT_SCOPE_SPLIT",
        "source_type": "implementation_guardrail",
        "source_name": "종속회사/자회사 주요경영사항과 모회사 직접 hard-gate 분리 원칙",
        "basis": "DART 제목에 종속회사의주요경영사항, 종속회사, 자회사, 해외증권시장, 해외시장 등이 포함된 경우 해당 공시는 모회사 본체의 직접 영업정지·상장폐지와 동일하게 보지 않는다. 계열/종속회사 단위의 중요한 이벤트로 보되, 모회사 직접 hard_gate와 분리한다.",
        "applied_to": ["sanction", "trading_halt_warning"],
        "implementation_rule": "영업정지/상장폐지/시장조치 제목에 종속회사·자회사·해외시장 marker가 있으면 issuer_direct_hard_gate가 아니라 subsidiary_material_event로 기록하고 elevated로 제한한다. 모회사 본체 직접 영업정지, 국내 상장폐지, 관리종목 지정, 상장적격성 실질심사는 hard_gate를 유지한다.",
    },

    {
        "rule_id": "REGULAR_DISCLOSURE_AND_KEYWORD_NOISE_FILTER",
        "source_type": "implementation_guardrail",
        "source_name": "정기공시·단어 내부 키워드 오탐 제거 원칙",
        "basis": "DART 공시 제목과 사업보고서 본문에는 실제 분쟁·제재 사건이 아니라 정기 하도급 공시명, 임원 직무명, 소재 분야명처럼 리스크 키워드를 포함하는 일반 문구가 존재한다. 키워드가 포함되어도 실제 사건 문맥이 아니면 risk evidence로 승격하지 않는다.",
        "applied_to": ["litigation", "sanction"],
        "implementation_rule": "지급수단별ㆍ지급기간별 지급금액 및 분쟁조정기구에 관한 사항은 실제 소송·분쟁 event가 아니라 정기 공시로 보아 watch로 둔다. 유무기소재·무기소재·소재 LAB장 등의 단어 내부 '기소'는 검찰·공소·고소/고발·혐의·수사 등 실제 형사기소 문맥이 없으면 watch로 처리한다.",
    },

    {
        "rule_id": "RESTATEMENT_CORRECTION_INFORMATION_QUALITY",
        "source_type": "accounting_research_rule",
        "source_name": "Investor reactions to restatements conditional on disclosure of internal control weaknesses / Internal Control Weaknesses and Information Uncertainty",
        "basis": "재무제표 재작성과 내부통제 취약점 공시는 재무보고 신뢰성, 정보불확실성, 투자자 반응에 영향을 주는 사건으로 해석된다. 따라서 Risk Intake는 정정공시와 재작성 관련 공시를 별도 정보품질 리스크 metric으로 수집한다.",
        "applied_to": ["restatement_correction_events", "audit_opinion", "sanction", "litigation"],
        "implementation_rule": "정정공시는 hard_gate가 아니라 정보품질 보조 신호로 수집한다. 재무제표·감사보고서·정기보고서·내부회계·감사의견·CB/BW·유상증자·합병 등 핵심 조건 정정은 elevated로 두되, 주주총회·의결권대리·대량보유·주식매수선택권·단순 첨부/표기/일정 정정과 DART document_text_snippet의 재렌더링성 '재작성'·'정정 전'·'정정 후' 조각은 최종 events 저장 직전 post-filter에서도 watch로 강제 분류한다. 공식 disclosure_title_keyword의 [첨부정정]감사보고서제출은 elevated로 유지하지만, document_text_snippet의 감사보고서제출 / 정정 전·후는 watch로 강제한다.",
    },

    {
        "rule_id": "INTERNAL_CONTROL_WEAKNESS_ACTUAL_DEFICIENCY",
        "source_type": "accounting_research_rule",
        "source_name": "Material Weaknesses in Internal Control and Financial Reporting Fraud / Material Weakness in Internal Control and Stock Price Crash Risk / Internal Control Weaknesses and Information Uncertainty",
        "basis": "내부통제 중대한 취약점은 재무보고 부정 위험, 주가 급락 위험, reporting credibility 저하 및 information uncertainty 증가와 연결되는 정보품질 리스크로 해석된다. 따라서 Risk Intake는 표준 내부회계 확인 문구가 아니라 실제 비적정·중대한 취약점·유의적 미비점 문구를 별도 metric으로 수집한다.",
        "applied_to": ["internal_control_weakness_events", "audit_opinion", "restatement_correction_events"],
        "implementation_rule": "내부회계관리제도 비적정, 검토의견 비적정, 감사의견 비적정, 중대한/중요한 취약점이 발견·존재·식별·보고된 문맥, 유의적 미비점이 발견된 문맥, 효과적으로 설계·운영되고 있지 않음, 시정조치 필요 문맥만 elevated로 분류한다. '중요한 취약점'이라는 컬럼명·키워드만으로 elevated를 만들지 않으며, 발견되지 않았음/효과적으로 설계되어 운영/효과적으로 가동/중요한취약점 '-' / 시정조치계획 '-' / 해당사항 없음/미해당/미기재는 watch로 기록한다. 운영실태보고서 제목 자체는 source_ref로만 취급하고 실제 취약점 문구가 없으면 elevated로 승격하지 않는다. 이 metric 자체는 hard_gate를 만들지 않는다.",
    },
    {
        "rule_id": "TECHNICAL_TRADING_HALT_EXCLUSION",
        "source_type": "implementation_guardrail",
        "source_name": "KRX/DART 거래정지 사유 정밀 분리 원칙",
        "basis": "주권매매거래정지 공시에는 관리종목·상장폐지 등 부정적 시장조치뿐 아니라 액면분할, 무상증자, 주식분할/병합, 전자등록 변경, 단일판매·공급계약 등 일시적 권리처리·공시처리 목적의 기술적 정지도 포함될 수 있다.",
        "applied_to": ["trading_halt_warning"],
        "implementation_rule": "거래정지 제목에 기술적 사유가 함께 있으면 hard_gate에서 제외하고 watch로 둔다. 국내 상장폐지·상장적격성 실질심사·관리종목 지정·투자위험종목처럼 부정적 시장조치가 명시된 경우에만 hard_gate로 둔다.",
    },
    {
        "rule_id": "UNFAITHFUL_DISCLOSURE_NOTICE_SPLIT",
        "source_type": "implementation_guardrail",
        "source_name": "불성실공시법인 지정예고와 지정 확정 분리 원칙",
        "basis": "불성실공시법인지정예고는 확정 지정 전 단계이므로 즉시 hard_gate로 확정하지 않고, 실제 불성실공시법인지정 확정 공시만 hard_gate로 분류한다.",
        "applied_to": ["unfaithful_disclosure", "sanction"],
        "implementation_rule": "제목에 지정예고/예고가 포함되면 elevated로 두고, 예고가 없는 불성실공시법인지정 확정 공시만 hard_gate로 둔다.",
    },
    {
        "rule_id": "DISCLOSURE_TITLE_EVENT_ONLY_HARD_GATE",
        "source_type": "implementation_guardrail",
        "source_name": "공식 공시 제목/구조화 값 우선 원칙",
        "basis": "사업보고서 본문에는 회계정책, 표 헤더, 과거 주석, 부정 문맥이 혼재하므로 키워드 존재만으로 hard_gate를 확정하지 않는다.",
        "applied_to": ["litigation", "sanction", "financing_overhang_events"],
        "implementation_rule": "DART document_text_snippet은 hard_gate를 만들지 않고 watch/elevated로 제한한다. hard_gate는 실제 사건 공시 제목, KIND/KRX 시장조치 행, 구조화된 실제 값에 한정한다.",
    },
]


def get_source_map() -> dict[str, Any]:
    return {
        "source_map_version": RISK_SOURCE_MAP_VERSION,
        "agent": "risk",
        "intake": "risk_intake",
        "owner_boundary": "30개 반도체 universe 기업의 회사별 hard-gate risk evidence 수집. 5개 JB 계열사의 자체 리스크를 수집하지 않는다.",
        "targets": [target.to_dict() for target in RISK_SOURCE_TARGETS],
        "official_rulebook": OFFICIAL_RULEBOOK,
    }
