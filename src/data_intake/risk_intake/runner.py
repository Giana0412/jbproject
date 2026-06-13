from __future__ import annotations

import argparse
import csv
import html
import json
import os
import re
import shutil
import tempfile
import time
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from datetime import datetime
from io import BytesIO, StringIO
from pathlib import Path
from typing import Any, Iterable, Sequence

import pandas as pd
import requests
from bs4 import BeautifulSoup

from common.data_paths import (
    DATA_DIR,
    company_agent_dir,
    company_config_path,
    company_name as resolve_company_name,
    company_slug,
    decode_escaped_unicode,
    field_agent_dir,
    field_common_dir,
    normalize_field_name,
)
try:
    from common.data_paths import rel_project_path
except Exception:  # pragma: no cover
    def rel_project_path(value, *, root=None):
        try:
            return str(Path(value).resolve().relative_to((root or Path.cwd()).resolve()))
        except Exception:
            return str(value)
from data_intake.risk_intake.source_map import RISK_INTAKE_VERSION, get_source_map

AGENT_NAME = "risk"
INTAKE_NAME = "risk_intake"
DISPLAY_NAME = "Risk Intake"
SOURCE_AUTHORITY_SCORE = {
    "dart_api_document": 0.95,
    "dart_api_list": 0.90,
    "kind_public_page": 0.85,
    "kind_dynamic_table": 0.92,
    "kind_dynamic_selenium": 0.90,
    "local_warning_csv": 0.80,
    "source_ref_only": 0.60,
}

DART_BASE = "https://opendart.fss.or.kr/api"
DEFAULT_START_DATE = "20210101"
DEFAULT_END_DATE = datetime.now().strftime("%Y%m%d")
DEFAULT_MAX_DISCLOSURES = 120
DEFAULT_MAX_DOCUMENTS = 8
DEFAULT_MAX_SNIPPETS = 8
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DART_CORP_CODE_CACHE_CSV = DATA_DIR / "_global_common" / "dart_corp_code_cache.csv"
DART_GLOBAL_CORP_CODES_CSV = DATA_DIR / "_global_common" / "corp_codes.csv"
DART_CORP_CODE_CACHE_JSON = DATA_DIR / "_global_common" / "dart_corp_code_cache.json"
BUNDLED_FINANCE_CORP_CODES_CSV = PROJECT_ROOT / "src" / "data_intake" / "finance_intake" / "corp_codes.csv"


# 공시 제목(report_nm)만으로 risk event를 만들 수 있는 항목만 둔다.
# 감사보고서/사업보고서라는 제목 자체는 원천 문서 후보(source_ref)일 뿐
# 감사의견/계속기업 리스크 evidence가 아니다. v1.2부터 제목 기반 오탐을
# 막기 위해 audit_opinion/going_concern은 여기서 제외하고 본문 snippet으로만
# risk evidence를 생성한다. 단, 감사보고서 제출 지연은 별도 special title event로 처리한다.
REPORT_KEYWORD_BUCKETS: dict[str, list[str]] = {
    "restatement_correction_events": [
        "기재정정", "첨부정정", "정정신고", "재무제표 정정", "사업보고서 정정", "감사보고서 정정",
        "분기보고서 정정", "반기보고서 정정", "재작성", "수정재무제표",
    ],
    "internal_control_weakness_events": [
        "내부회계관리제도 비적정", "내부회계관리제도 검토의견 비적정", "내부회계관리제도 감사의견 비적정",
        "중대한 취약점", "중요한 취약점", "유의적 미비점", "중대한 미비점",
        "내부통제 취약점", "내부회계관리제도 운영실태보고서", "내부회계관리제도 운영보고서",
    ],
    "litigation": ["소송", "분쟁", "손해배상", "피소", "횡령", "배임"],
    "sanction": ["제재", "과징금", "벌금", "행정처분", "영업정지", "불성실공시"],
    "unfaithful_disclosure": ["불성실공시", "공시불이행", "공시번복", "공시변경"],
    "trading_halt_warning": ["거래정지", "매매거래정지", "관리종목", "상장폐지", "투자주의", "투자경고", "투자위험"],
    "financing_overhang_events": ["전환사채", "신주인수권부사채", "유상증자", "제3자배정", "주식매수선택권"],
}

# 문서 후보 선정용 키워드. metric event로 계산하지 않는다.
DART_DOCUMENT_CANDIDATE_KEYWORDS = ["감사보고서", "연결감사보고서", "사업보고서", "분기보고서", "반기보고서"]
SPECIAL_TITLE_EVENTS: list[dict[str, Any]] = [
    {
        "metric_key": "audit_opinion",
        "keywords": ["감사보고서 제출 지연", "감사보고서제출 지연"],
        "risk_level": "elevated",
        "event_type": "audit_report_submission_delay",
    }
]

TEXT_KEYWORD_BUCKETS: dict[str, list[str]] = {
    "restatement_correction_events": [
        "기재정정", "첨부정정", "정정신고", "재무제표 정정", "사업보고서 정정", "감사보고서 정정",
        "분기보고서 정정", "반기보고서 정정", "재작성", "수정재무제표", "정정 전", "정정 후",
    ],
    "internal_control_weakness_events": [
        "내부회계관리제도", "내부통제", "내부회계관리제도 비적정", "내부회계관리제도 검토의견 비적정",
        "내부회계관리제도 감사의견 비적정", "중대한 취약점", "중요한 취약점", "유의적 미비점",
        "중대한 미비점", "내부통제 취약점", "내부회계관리제도 운영실태보고서", "내부회계관리제도 운영보고서",
    ],
    "audit_opinion": ["감사의견", "감사인의 의견", "적정의견", "한정의견", "부적정의견", "의견거절", "내부회계관리제도"],
    "going_concern": ["계속기업", "계속기업 관련 중요한 불확실성", "중요한 불확실성", "존속능력", "유동성 위험"],
    "litigation": ["소송", "분쟁", "피소", "손해배상", "우발부채", "우발채무", "횡령", "배임"],
    "sanction": ["제재", "과징금", "벌금", "행정처분", "시정명령", "검찰", "기소", "영업정지"],
    "unfaithful_disclosure": ["불성실공시", "공시불이행", "공시번복", "공시변경", "벌점", "제재금"],
    "trading_halt_warning": ["거래정지", "매매거래정지", "관리종목", "투자주의", "투자경고", "투자위험", "상장폐지"],
    "financing_overhang_events": ["전환사채", "신주인수권부사채", "유상증자", "제3자배정", "주식매수선택권", "전환가액", "행사가액"],
}

HARD_GATE_KEYWORDS = [
    "의견거절", "부적정", "한정의견", "계속기업 관련 중요한 불확실성", "거래정지", "관리종목", "상장폐지",
    "불성실공시법인지정", "횡령", "배임", "영업정지", "투자위험",
]

AUDIT_HARD_GATE_PATTERNS = [
    "의견거절", "감사의견 거절", "부적정의견", "부적정 의견"
]
AUDIT_ELEVATED_PATTERNS = [
    "한정의견", "한정 의견", "감사범위 제한"
]
# 내부회계관리제도는 감사보고서 표에 대부분 포함되지만,
# "비적정 등 여부 미해당/미기재/-" 같은 표준 확인 문구는 실제 리스크가 아니다.
# v1.4부터 내부회계관리제도 표준 문구와 실제 비적정/취약점 문구를 분리한다.
INTERNAL_CONTROL_ADVERSE_PATTERNS = [
    "내부회계관리제도 비적정",
    "내부회계관리제도 감사의견 비적정",
    "내부회계관리제도 검토의견 비적정",
    "내부회계관리제도 감사(검토)의견 비적정",
    "중대한 취약점",
    "중요한 취약점",
    "유의적 미비점",
    "중대한 미비점",
]
INTERNAL_CONTROL_NO_ADVERSE_PATTERNS = [
    "내부회계관리제도 감사(검토)의견 비적정 등 여부 미해당",
    "내부회계관리제도 감사(검토)의견 비적정 등 여부 -",
    "내부회계관리제도 감사(검토)의견 비적정 등 여부 미기재",
    "내부회계관리제도 검토의견 비적정 등 여부 미해당",
    "내부회계관리제도 검토의견 비적정 등 여부 -",
    "내부회계관리제도 감사의견 비적정 등 여부 미해당",
    "내부회계관리제도 감사의견 비적정 등 여부 -",
    "비적정 등 여부 미해당",
    "비적정 등 여부 미기재",
    "비적정 등 여부 -",
]

# 내부회계관리제도 실제 취약점 metric은 audit_opinion의 보조 필터가 아니라
# 별도 정보품질 리스크 축으로 수집한다. 표준 확인 문구는 watch, 실제
# 비적정·중대한 취약점·유의적 미비점만 elevated로 둔다.
INTERNAL_CONTROL_WEAKNESS_ADVERSE_PATTERNS = [
    # 실제 부정 의견·취약점 문맥. "중요한 취약점" 같은 단어만으로는 elevated 금지.
    "내부회계관리제도 비적정",
    "내부회계관리제도 감사의견 비적정",
    "내부회계관리제도 검토의견 비적정",
    "내부회계관리제도 감사(검토)의견 비적정",
    "내부회계관리제도 운영실태보고서 비적정",
    "검토의견 비적정",
    "감사의견 비적정",
    "중대한 취약점이 발견",
    "중대한취약점이발견",
    "중요한 취약점이 발견",
    "중요한취약점이발견",
    "유의적 미비점이 발견",
    "유의적미비점이발견",
    "중대한 미비점이 발견",
    "중대한미비점이발견",
    "내부통제 취약점이 발견",
    "내부통제취약점이발견",
    "내부회계관리제도 취약점이 발견",
    "내부회계관리제도취약점이발견",
    "재무보고 내부통제 취약점이 발견",
    "중대한 취약점이 존재",
    "중요한 취약점이 존재",
    "유의적 미비점이 존재",
    "내부통제 취약점이 존재",
    "중대한 취약점이 식별",
    "중요한 취약점이 식별",
    "유의적 미비점이 식별",
    "내부통제 취약점이 식별",
    "중대한 취약점이 보고",
    "중요한 취약점이 보고",
    "유의적 미비점이 보고",
    "내부통제 취약점이 보고",
    "효과적으로 설계되어 운영되고 있지",
    "효과적으로 운영되고 있지",
    "효과적으로 가동되고 있지",
    "시정조치 필요",
    "시정조치가 필요",
]
INTERNAL_CONTROL_WEAKNESS_WATCH_PATTERNS = [
    "내부회계관리제도 운영실태보고서",
    "내부회계관리제도 운영보고서",
    "내부회계관리제도 검토보고서",
    "내부회계관리제도 감사보고서",
    "내부회계관리제도",
    "내부통제",
]
# 실제 취약점이 없거나 효과적 운영을 확인하는 문구.
# 이 목록은 adverse list보다 먼저 적용되어야 한다.
INTERNAL_CONTROL_WEAKNESS_NO_ADVERSE_PATTERNS = [
    "비적정 등 여부 미해당",
    "비적정 등 여부 미기재",
    "비적정 등 여부 -",
    "비적정등여부미해당",
    "비적정등여부미기재",
    "비적정등여부-",
    "해당사항 없음",
    "해당사항없음",
    "미해당",
    "미기재",
    "발견되지 않았",
    "발견되지않았",
    "발견되지 않",
    "발견되지않",
    "발견되지 아니",
    "발견되지아니",
    "발견된 사항 없음",
    "발견된사항없음",
    "중대한 취약점 없음",
    "중대한취약점없음",
    "중대한 취약점은 발견되지",
    "중대한취약점은발견되지",
    "중대한 취약점이 발견되지",
    "중대한취약점이발견되지",
    "중요한 취약점 없음",
    "중요한취약점없음",
    "중요한 취약점은 발견되지",
    "중요한취약점은발견되지",
    "중요한 취약점이 발견되지",
    "중요한취약점이발견되지",
    "유의적 미비점 없음",
    "유의적미비점없음",
    "유의적 미비점은 발견되지",
    "유의적미비점은발견되지",
    "유의적 미비점이 발견되지",
    "유의적미비점이발견되지",
    "내부통제 취약점 없음",
    "내부통제취약점없음",
    "내부통제 취약점은 발견되지",
    "내부통제취약점은발견되지",
    "내부통제 취약점이 발견되지",
    "내부통제취약점이발견되지",
    "내부회계관리제도 비적정 사항 없음",
    "내부회계관리제도비적정사항없음",
    "내부회계관리제도 취약점 없음",
    "내부회계관리제도취약점없음",
    "효과적으로 설계되어 운영",
    "효과적으로설계되어운영",
    "효과적으로 운영",
    "효과적으로운영",
    "효과적으로 가동",
    "효과적으로가동",
    "중요성의 관점에서 효과적으로 설계",
    "중요성의관점에서효과적으로설계",
    "중요성의 관점에서 효과적으로 운영",
    "중요성의관점에서효과적으로운영",
    "중요성의관점에서효과적으로설계되어운영",
    "중요한취약점-",
    "중대한취약점-",
    "유의적미비점-",
    "시정조치계획등-",
    "중요한취약점시정조치계획등--",
]
GOING_CONCERN_HARD_GATE_PATTERNS = [
    "계속기업 관련 중요한 불확실성",
    "계속기업으로서의 존속능력에 유의적 의문",
    "계속기업으로서의 존속능력에 중요한 의문",
    "존속능력에 유의적 의문",
    "존속능력에 중요한 의문",
    "계속기업 가정에 중요한 불확실성",
    "계속기업가정에 중요한 불확실성",
]
GOING_CONCERN_ELEVATED_PATTERNS = [
    "중요한 불확실성이 존재",
    "중요한 불확실성이 있습니다",
    "계속기업 불확실성",
    "유동성 위험으로 인하여 계속기업",
]
LITIGATION_ELEVATED_PATTERNS = ["소송", "분쟁", "피소", "손해배상", "계류", "중재"]
# 제재 항목은 사업보고서 목차/섹션 제목에 "제재 등과 관련된 사항"이
# 반복적으로 등장한다. v1.3부터는 실제 제재 사건 문장과 단순 섹션 존재를
# 구분한다. "제재" 단어 하나만으로 caution을 만들지 않는다.
SANCTION_ELEVATED_PATTERNS = [
    "과징금", "벌금", "행정처분", "시정명령", "영업정지", "기소",
    "고발", "검찰", "수사", "행정제재", "제재금", "과태료", "위반", "부과", "납부", "처분",
]
# v1.11: 정기 하도급 공시·단어 내부 오탐은 실제 분쟁/기소 evidence가 아니다.
REGULAR_DISCLOSURE_NOISE_PATTERNS = [
    "지급수단별ㆍ지급기간별지급금액및분쟁조정기구에관한사항",
    "지급수단별·지급기간별지급금액및분쟁조정기구에관한사항",
    "지급수단별지급기간별지급금액및분쟁조정기구에관한사항",
    "지급수단별 지급기간별 지급금액 및 분쟁조정기구에 관한 사항",
    "하도급법제13조의3",
    "하도급법 제13조의3",
]
MATERIAL_NAME_FALSE_POSITIVE_PATTERNS = [
    "유무기소재", "유무기 소재", "무기소재", "유기소재",
    "소재lab", "소재 lab", "소재LAB", "유무기소재lab", "유무기소재LAB",
]
PROSECUTION_CONTEXT_PATTERNS = [
    "불구속기소", "구속기소", "약식기소", "기소되었습니다", "기소됨", "기소처분",
    "검찰", "검찰청", "공소", "공소제기", "형사", "피고인", "고발", "고소",
    "혐의", "수사", "기소의견", "재판", "법원", "판결",
]
SANCTION_SECTION_ONLY_PATTERNS = [
    "제재 등과 관련된 사항",
    "제재등과관련된사항",
    "그 밖에 투자자 보호를 위하여 필요한 사항",
    "기타 투자자보호에 필요한 사항",
    "작성기준일 이후 발생한 주요사항",
]
NO_ADVERSE_EVIDENCE_PATTERNS = [
    "해당사항 없음", "해당 사항 없음", "해당사항없음", "해당사항이 없습니다",
    "해당 사항이 없습니다", "해당되지 않습니다", "미해당", "없습니다", "없음",
    "없 습니다", "기재할 사항이 없습니다", "중요한 사항은 없습니다",
    "발생한 사실이 없습니다", "부과받은 사실이 없습니다", "제재받은 사실이 없습니다",
]
UNFAITHFUL_HARD_GATE_PATTERNS = ["불성실공시법인지정"]
TRADING_HARD_GATE_PATTERNS = ["거래정지", "매매거래정지", "관리종목", "상장폐지", "투자위험"]
FINANCING_ELEVATED_PATTERNS = ["대규모 유상증자", "전환사채권 발행결정", "신주인수권부사채권 발행결정"]
FINANCIAL_RESTATEMENT_ELEVATED_PATTERNS = [
    "재무제표", "연결재무제표", "수정재무제표", "재작성", "사업보고서", "분기보고서", "반기보고서",
    "감사보고서", "감사의견", "내부회계", "주석", "재무상태표", "손익계산서", "현금흐름표",
]
CORE_CONDITION_RESTATEMENT_ELEVATED_PATTERNS = [
    "전환사채", "신주인수권부사채", "유상증자", "제3자배정", "주식매수선택권", "합병", "분할",
    "영업정지", "횡령", "배임", "불성실공시", "상장폐지", "관리종목", "거래정지", "매매거래정지",
]
CORRECTION_KEYWORDS = [
    "기재정정", "첨부정정", "정정신고", "재무제표정정", "사업보고서정정", "감사보고서정정",
    "분기보고서정정", "반기보고서정정", "재작성", "수정재무제표",
]
LOW_SEVERITY_CORRECTION_PATTERNS = [
    "첨부정정", "첨부서류", "첨부파일", "단순", "오탈자", "오기", "표기오류", "기재오류", "제출일", "공시서류", "파일정정",
]

# 정정공시 metric은 논문상 정보품질 리스크를 포착하기 위한 보조 축이다.
# 다만 DART 정정공시에는 주주총회/의결권/일정/단순 첨부 정정처럼
# 재무보고 신뢰성이나 핵심 투자조건을 직접 훼손하지 않는 정례·절차성 정정이 많다.
# v1.14부터 절차성 정정과 document_text_snippet의 재렌더링성 재작성/정정 전·후 조각은 watch로 제한한다.
RESTATEMENT_LOW_SEVERITY_TITLE_PATTERNS = [
    "주주총회소집공고", "주주총회소집결의", "주주총회결과",
    "의결권대리행사권유참고서류", "의결권대리행사권유",
    "주식등의대량보유상황보고서", "주식등대량보유상황보고서", "대량보유상황보고서",
    "임원ㆍ주요주주특정증권등소유상황보고서", "임원주요주주특정증권등소유상황보고서",
    "최대주주등소유주식변동신고서", "주식소유상황보고서",
    "주식매수선택권부여에관한신고", "주식매수선택권부여",
    "기업설명회", "IR자료", "투자설명서",
]

RESTATEMENT_TECHNICAL_OR_PROCEDURAL_PATTERNS = [
    "주권매매거래정지(무상증자", "주권매매거래정지(액면분할",
    "주권매매거래정지(주식의병합", "주권매매거래정지(주식의분할",
    "전자등록변경", "전자등록말소", "단일판매공급계약",
]

# document.xml 본문에서 '재작성'이라는 단어만 잡힌 경우는
# DART HTML/XML 재가공 또는 본문 재렌더링 문구일 수 있어 elevated로 보지 않는다.
# 본문 snippet을 elevated로 유지하려면 아래처럼 실제 회계오류·재무제표 수정·감사/내부회계
# 정정 문맥이 함께 있어야 한다.
RESTATEMENT_STRONG_TEXT_CONTEXT_PATTERNS = [
    "회계오류", "오류수정", "전기오류", "전기오류수정",
    "수정재무제표", "재무제표수정", "재무제표재작성",
    "감사의견변경", "감사보고서정정",
    "내부회계관리제도", "내부회계관리제도비적정",
    "연결재무제표기준영업(잠정)실적", "매출액또는손익구조",
    "정정으로인한영향", "정정사항", "정정내용",
]

# DART document.xml에서 제목/목차/태그성 본문 조각으로 반복 포착되는 패턴이다.
# 이러한 이벤트는 원 공시 제목(disclosure_title_keyword)이 이미 evidence를 제공하거나,
# 실제 회계오류·수정재무제표 문맥 없이 "재작성"/"정정 전"/"정정 후"만 반복되는
# 재렌더링성 snippet일 수 있으므로 elevated가 아니라 watch로 둔다.
RESTATEMENT_DOCUMENT_SNIPPET_WATCH_PATTERNS = [
    "사업보고서/재작성", "분기보고서/재작성", "반기보고서/재작성", "감사보고서/재작성",
    "사업보고서/정정전", "사업보고서/정정후",
    "분기보고서/정정전", "분기보고서/정정후",
    "반기보고서/정정전", "반기보고서/정정후",
    "감사보고서/정정전", "감사보고서/정정후",
    "/재작성", "/정정전", "/정정후",
]

RESTATEMENT_DOCUMENT_SNIPPET_TRUE_RESTATEMENT_PATTERNS = [
    "회계오류", "오류수정", "전기오류", "전기오류수정",
    "수정재무제표", "재무제표수정", "재무제표재작성", "재무제표를재작성",
    "감사의견변경", "감사보고서정정", "내부회계관리제도비적정",
    "중대한취약점", "유의적미비점",
    "연결재무제표기준영업(잠정)실적", "매출액또는손익구조",
]

# 최종 events 저장 직전 post-filter에서 사용하는 강제 guard.
# document_text_snippet에서 제목에만 남는 "/ 재작성", "/ 정정 전", "/ 정정 후"는
# 실제 회계오류·수정재무제표·내부회계 비적정·감사의견·매출액/손익구조 문맥이 없으면
# 정보품질 보조 evidence로만 보관하고 elevated에서 제외한다.
RESTATEMENT_DOCUMENT_SNIPPET_FINAL_WATCH_TITLE_MARKERS = [
    "/ 재작성", "/재작성", "/ 정정 전", "/정정전", "/ 정정 후", "/정정후",
]
RESTATEMENT_DOCUMENT_SNIPPET_FINAL_KEEP_ELEVATED_PATTERNS = [
    "회계오류", "오류수정", "수정재무제표", "내부회계관리제도 비적정",
    "내부회계관리제도비적정", "감사의견", "매출액또는손익구조",
]

# 재무보고 신뢰성 또는 투자조건 재검토와 직접 연결되는 공식 제목만 elevated 후보로 둔다.
RESTATEMENT_CORE_TITLE_PATTERNS = [
    "사업보고서", "분기보고서", "반기보고서", "감사보고서",
    "연결재무제표기준영업(잠정)실적", "매출액또는손익구조",
    "전환사채", "신주인수권부사채", "유상증자", "교환사채", "자기전환사채",
    "회사합병결정", "합병결정", "분할결정", "분할합병",
    "영업정지", "횡령", "배임", "불성실공시", "상장폐지", "관리종목",
]

KIND_SOURCE_REFS = [
    {
        "source_type": "kind_public_page",
        "reference_name": "KIND 투자주의·투자경고·투자위험종목",
        "official_url": "https://kind.krx.co.kr/investwarn/investattentwarnrisky.do?method=investattentwarnriskyMain",
        "risk_metrics": ["trading_halt_warning"],
        "notes": "동적 테이블은 Selenium/엑셀 다운로드 또는 로컬 warning CSV로 보강한다.",
    },
    {
        "source_type": "kind_public_page",
        "reference_name": "KIND 상장공시 검색 / 불성실공시·거래정지·관리종목 확인",
        "official_url": "https://kind.krx.co.kr/disclosure/todaydisclosure.do?method=searchTodayDisclosureMain",
        "risk_metrics": ["unfaithful_disclosure", "trading_halt_warning", "sanction"],
        "notes": "KIND 검색/시장조치 화면에서 불성실공시법인 지정, 매매거래정지, 관리종목 관련 게시물을 확인한다.",
    },
]

# KIND/KRX 동적 테이블 수집 대상. v1.5부터는 page text snippet뿐 아니라
# Selenium Excel 다운로드 또는 사용자가 내려받은 Excel/CSV를 행 단위로 파싱해
# 불성실공시·거래정지·관리종목·투자주의/경고/위험을 회사/종목코드 기준으로 확인한다.
KIND_DYNAMIC_TARGETS = [
    {
        "target_key": "invest_warning",
        "reference_name": "KIND 투자주의·투자경고·투자위험종목 동적 테이블",
        "official_url": "https://kind.krx.co.kr/investwarn/investattentwarnrisky.do?method=investattentwarnriskyMain",
        "risk_metrics": ["trading_halt_warning"],
    },
    {
        "target_key": "today_disclosure",
        "reference_name": "KIND 상장공시 검색 동적 테이블",
        "official_url": "https://kind.krx.co.kr/disclosure/todaydisclosure.do?method=searchTodayDisclosureMain",
        "risk_metrics": ["unfaithful_disclosure", "trading_halt_warning", "sanction"],
    },
]
KIND_DYNAMIC_FILE_PATTERNS = [
    "*KIND*.csv", "*KIND*.xlsx", "*KIND*.xls",
    "*kind*.csv", "*kind*.xlsx", "*kind*.xls",
    "*불성실*.csv", "*불성실*.xlsx", "*불성실*.xls",
    "*거래정지*.csv", "*거래정지*.xlsx", "*거래정지*.xls",
    "*관리종목*.csv", "*관리종목*.xlsx", "*관리종목*.xls",
    "*투자주의*.csv", "*투자주의*.xlsx", "*투자주의*.xls",
    "*투자경고*.csv", "*투자경고*.xlsx", "*투자경고*.xls",
    "*투자위험*.csv", "*투자위험*.xlsx", "*투자위험*.xls",
    "*시장조치*.csv", "*시장조치*.xlsx", "*시장조치*.xls",
]
KIND_DYNAMIC_SCAN_DIRS = [
    DATA_DIR / "_global_common" / "kind_dynamic",
    DATA_DIR / "_global_common" / "kind",
    DATA_DIR / "_global_common" / "krx_kind",
    DATA_DIR / "_global_common",
]



@dataclass
class SourceEvent:
    source_type: str
    metric_key: str
    event_type: str
    title: str
    date: str | None = None
    rcept_no: str | None = None
    report_nm: str | None = None
    official_url: str | None = None
    snippet: str | None = None
    matched_keywords: list[str] = field(default_factory=list)
    authority_score: float = 0.0
    risk_level: str = "watch"
    event_scope: str = "issuer_or_unknown"
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# -----------------------------------------------------------------------------
# Generic helpers
# -----------------------------------------------------------------------------


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _mask_key(value: str | None) -> str | None:
    if not value:
        return None
    raw = str(value)
    if len(raw) <= 7:
        return "***"
    return f"{raw[:3]}***{raw[-3:]}"


def _env_first(*names: str) -> str | None:
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    return None


def _safe_read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def _load_dotenv_once() -> None:
    """Load .env lightly without introducing a python-dotenv dependency."""
    for path in [PROJECT_ROOT / ".env", Path.cwd() / ".env"]:
        try:
            if not path.exists():
                continue
            for raw in path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
        except Exception:
            continue


def _candidate_company_keys(company_dir: str, company: str, stock_code: str | None = None) -> list[str]:
    keys: list[str] = []
    for value in [company, company_dir, stock_code or ""]:
        if value and str(value).strip() and str(value).strip() not in keys:
            keys.append(str(value).strip())
    try:
        slug = company_slug(company_dir or company or stock_code or "")
        if slug and slug not in keys:
            keys.append(slug)
    except Exception:
        pass
    try:
        cname = resolve_company_name(company_dir or company or stock_code or "")
        if cname and cname not in keys:
            keys.append(cname)
    except Exception:
        pass
    return keys


def _find_router_context(*, field: str, company_dir: str, company: str, stock_code: str | None = None) -> tuple[dict[str, Any], Path | None]:
    field = normalize_field_name(field)
    candidates: list[Path] = []
    for key in _candidate_company_keys(company_dir, company, stock_code):
        try:
            base = DATA_DIR / field / resolve_company_name(key)
            candidates.append(base / "jb_affiliate_router" / "jb_affiliate_routing_context.json")
            candidates.append(base / "jb_business" / "jb_affiliate_routing_context.json")
        except Exception:
            pass
        candidates.append(DATA_DIR / field / str(key) / "jb_affiliate_router" / "jb_affiliate_routing_context.json")
        candidates.append(DATA_DIR / field / str(key) / "jb_business" / "jb_affiliate_routing_context.json")
    seen: set[str] = set()
    for path in candidates:
        pkey = str(path)
        if pkey in seen:
            continue
        seen.add(pkey)
        payload = _safe_read_json(path)
        if payload:
            return payload, path
    return {}, None


def _router_summary(router: dict[str, Any], path: Path | None) -> dict[str, Any]:
    if not router:
        return {"status": "MISSING", "path": str(path) if path else "", "reason": "jb_affiliate_router output not found"}
    primary_role = router.get("primary_role") or router.get("upstream_deal_role_dma", {}).get("primary_role")
    primary_affiliates = router.get("primary_affiliates") or router.get("primary_affiliate_candidates") or []
    secondary_affiliates = router.get("secondary_affiliates") or router.get("secondary_affiliate_candidates") or []
    group_coordinators = router.get("group_coordinators") or router.get("group_coordinator") or []
    return {
        "status": "FOUND",
        "path": _to_rel(path) if path else "",
        "primary_role": primary_role,
        "primary_affiliates": primary_affiliates,
        "secondary_affiliates": secondary_affiliates,
        "group_coordinators": group_coordinators,
    }


def _build_risk_router_bridge(router_info: dict[str, Any]) -> dict[str, Any]:
    return {
        "bridge_version": "risk_intake_router_bridge_v1.0",
        "upstream_router_status": router_info.get("status"),
        "upstream_router_path": router_info.get("path"),
        "primary_role": router_info.get("primary_role"),
        "primary_affiliates": router_info.get("primary_affiliates") or [],
        "secondary_affiliates": router_info.get("secondary_affiliates") or [],
        "group_coordinators": router_info.get("group_coordinators") or [],
        "risk_output_scope": "company_level_hard_gate_evidence_only__no_final_approval_decision",
        "required_risk_evidence_focus": [
            "audit_opinion", "going_concern", "litigation", "sanction",
            "unfaithful_disclosure", "trading_halt_warning",
            "restatement_correction_events", "internal_control_weakness_events",
            "financing_overhang_events",
        ],
        "auditor_handoff": "Risk Intake evidence is routed to Risk Agent, Auditor hard-gate review, and Chair final opinion.",
    }


def _safe_read_yaml_like_company_config(slug: str) -> dict[str, Any]:
    path = company_config_path(slug, create_parent=False)
    if not path.exists():
        return {}
    try:
        import yaml  # type: ignore
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except UnicodeDecodeError:
        import yaml  # type: ignore
        return yaml.safe_load(path.read_text(encoding="utf-8-sig")) or {}
    except Exception:
        return {}


def _normalize_stock_code(value: Any) -> str:
    text = str(value or "").strip().replace(".0", "")
    digits = re.sub(r"\D", "", text)
    return digits.zfill(6) if digits else ""


def _plain_text_from_xml(xml_text: str) -> str:
    if not xml_text:
        return ""
    # OpenDART document.xml은 실제 XML 문서다. BeautifulSoup("lxml")은 HTML
    # parser로 처리되어 XMLParsedAsHTMLWarning을 발생시키므로 v1.2부터
    # XML parser를 우선 사용하고, 환경에 lxml XML parser가 없을 때만 fallback한다.
    try:
        soup = BeautifulSoup(xml_text, "xml")
        text = soup.get_text(" ")
    except Exception:
        try:
            soup = BeautifulSoup(xml_text, "html.parser")
            text = soup.get_text(" ")
        except Exception:
            text = re.sub(r"<[^>]+>", " ", xml_text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _keyword_hits(text: str, keywords: Iterable[str]) -> list[str]:
    found: list[str] = []
    lowered = text.lower()
    for kw in keywords:
        if not kw:
            continue
        if kw.lower() in lowered:
            found.append(kw)
    return found


def _contains_any(text: str, patterns: Iterable[str]) -> bool:
    return any(pat and pat in text for pat in patterns)


def _compact_text(text: str) -> str:
    return re.sub(r"\s+", "", str(text or ""))


def _has_no_adverse_evidence(text: str) -> bool:
    compact = _compact_text(text)
    return _contains_any(compact, [_compact_text(p) for p in NO_ADVERSE_EVIDENCE_PATTERNS])


def _is_internal_control_standard_watch(text: str) -> bool:
    """내부회계관리제도 표준 확인 문구의 오탐 여부를 판단한다.

    감사보고서 제출 공시에는 내부회계관리제도 항목이 표준 표 형태로
    반복된다. `비적정 등 여부 미해당`, `비적정 등 여부 -` 등은
    실제 비적정 사건이 아니라 확인 결과가 없다는 뜻이므로 key_risks에
    올리지 않는다. 반대로 `중대한 취약점`, `유의적 미비점`, 실제
    `비적정` 의견이 부정 문맥 없이 확인되면 elevated로 남긴다.
    """
    compact = _compact_text(text)
    if "내부회계관리제도" not in compact and "비적정등여부" not in compact:
        return False
    if _contains_any(compact, [_compact_text(p) for p in INTERNAL_CONTROL_NO_ADVERSE_PATTERNS]):
        return True
    if _has_no_adverse_evidence(text) and "비적정등여부" in compact:
        return True
    # DART 표에서 미해당/미기재 또는 대시가 뒤따르는 경우를 추가 방어한다.
    if "비적정등여부" in compact and any(token in compact for token in ["미해당", "미기재", "해당사항없음", "--", "－", "-"]):
        actual = _contains_any(compact, [_compact_text(p) for p in INTERNAL_CONTROL_ADVERSE_PATTERNS])
        if not actual or _has_no_adverse_evidence(text):
            return True
    return False


def _has_internal_control_adverse_evidence(text: str) -> bool:
    compact = _compact_text(text)
    if _is_internal_control_standard_watch(text):
        return False
    return _contains_any(compact, [_compact_text(p) for p in INTERNAL_CONTROL_ADVERSE_PATTERNS])


def _has_internal_control_no_weakness_evidence(text: str) -> bool:
    """내부회계관리제도 관련 문구 중 실제 취약점이 없음을 나타내는 문맥."""
    compact = _compact_text(text)
    # "효과적으로 운영"은 보통 no-adverse 문구지만,
    # "효과적으로 운영되고 있지 않다"는 실제 부정 문맥이므로 먼저 예외 처리한다.
    operational_adverse = [
        "효과적으로 설계되어 운영되고 있지",
        "효과적으로 운영되고 있지",
        "효과적으로 가동되고 있지",
        "설계되어 운영되고 있지",
        "운영되고 있지",
        "시정조치 필요",
        "시정조치가 필요",
    ]
    if _contains_any(compact, [_compact_text(p) for p in operational_adverse]):
        return False
    if _is_internal_control_standard_watch(text) or _has_no_adverse_evidence(text):
        return True
    if _contains_any(compact, [_compact_text(p) for p in INTERNAL_CONTROL_WEAKNESS_NO_ADVERSE_PATTERNS]):
        return True
    # 표 형식에서 중요한취약점/시정조치계획 등이 '-'로 연결되는 경우 방어.
    if ("중요한취약점" in compact or "중대한취약점" in compact or "유의적미비점" in compact) and any(
        marker in compact for marker in ["--", "- -", "－", "없음", "미해당", "미기재"]
    ):
        if not _contains_any(compact, [_compact_text(p) for p in INTERNAL_CONTROL_WEAKNESS_ADVERSE_PATTERNS]):
            return True
    return False


def _has_actual_internal_control_weakness_evidence(text: str) -> bool:
    """내부회계관리제도 실제 취약점만 별도 metric의 elevated 후보로 인정한다.

    논문 기반 적용 원칙:
    - Material weakness / significant deficiency / adverse ICFR opinion은 재무보고
      신뢰성·부정위험·정보불확실성 리스크 신호다.
    - 다만 '발견되지 않았음', '효과적으로 설계·운영', '중요한취약점 -' 같은
      no-adverse 문맥은 실제 취약점이 아니므로 watch로만 남긴다.
    - '중요한 취약점'이라는 단어만으로 elevated를 만들지 않고, 발견/존재/식별/비적정/
      효과적으로 운영되고 있지 않음 등 부정 문맥이 함께 있을 때만 elevated로 둔다.
    """
    compact = _compact_text(text)
    if _has_internal_control_no_weakness_evidence(text):
        return False
    return _contains_any(compact, [_compact_text(p) for p in INTERNAL_CONTROL_WEAKNESS_ADVERSE_PATTERNS])


def _is_internal_control_weakness_watch_context(text: str) -> bool:
    """내부회계관리제도 관련 원천 확인 문구이나 실제 취약점은 아닌 경우."""
    compact = _compact_text(text)
    if _has_actual_internal_control_weakness_evidence(text):
        return False
    if _has_internal_control_no_weakness_evidence(text):
        return True
    return _contains_any(compact, [_compact_text(p) for p in INTERNAL_CONTROL_WEAKNESS_WATCH_PATTERNS])


def _is_sanction_section_only(text: str) -> bool:
    """제재 metric의 섹션 제목/목차 오탐 여부를 판단한다.

    사업보고서에는 실제 제재가 없어도 "제재 등과 관련된 사항"이라는
    목차 또는 섹션명이 반복된다. 이 경우 source_ref/watch로는 의미가 있지만
    caution/elevated risk evidence가 아니다.
    "과징금 부과", "영업정지 처분"처럼 실제 행정행위가 같이 있으면
    section-only로 보지 않는다.
    """
    compact = _compact_text(text)
    section_hit = _contains_any(compact, [_compact_text(p) for p in SANCTION_SECTION_ONLY_PATTERNS])
    if not section_hit:
        return False
    actual_hit = _contains_any(compact, [_compact_text(p) for p in SANCTION_ELEVATED_PATTERNS])
    return not actual_hit or _has_no_adverse_evidence(text)



def _window_contains_no_adverse(text: str, keyword: str, *, window: int = 90) -> bool:
    """keyword 주변에 없음/아니오/미해당 문맥이 있는지 확인한다."""
    if not text or not keyword:
        return False
    compact_text = _compact_text(text)
    compact_key = _compact_text(keyword)
    idx = compact_text.find(compact_key)
    if idx < 0:
        return False
    local = compact_text[max(0, idx - window): idx + len(compact_key) + window]
    return _contains_any(local, [_compact_text(p) for p in NO_ADVERSE_EVIDENCE_PATTERNS] + ["아니오", "부", "N", "NO"])


def _is_audit_policy_example_context(text: str) -> bool:
    """감사의견 부적정/의견거절이 회사 감사의견이 아니라 회계정책·대손 기준 예시인지 확인한다."""
    compact = _compact_text(text)
    policy_markers = [
        "대손충당금", "회수불가능채권", "회수불가능", "대손처리", "대손설정",
        "거래처가아래와같은상태", "아래와같은상태", "채권을회수불가능채권으로분류",
        "부적정이거나의견거절인경우", "부적정또는의견거절인경우",
    ]
    adverse = ["의견거절", "부적정", "한정의견"]
    return _contains_any(compact, policy_markers) and _contains_any(compact, adverse)


def _has_actual_adverse_audit_opinion(text: str) -> bool:
    """실제 감사의견 값이 한정/부적정/의견거절인지 보수적으로 판단한다."""
    compact = _compact_text(text)
    if _is_internal_control_standard_watch(text) or _is_audit_policy_example_context(text) or _has_no_adverse_evidence(text):
        return False
    # 표/문장 안에서 감사의견 값으로 직접 나타나는 경우만 인정한다.
    patterns = [
        r"감사의견(?:등)?[-:：ㆍ·]?(?:한정의견|한정|부적정의견|부적정|의견거절)",
        r"감사인의의견(?:은|이|:)?.{0,25}(?:한정의견|부적정의견|의견거절)",
        r"(?:연결)?감사보고서.{0,80}(?:한정의견|부적정의견|의견거절)",
    ]
    return any(re.search(p, compact) for p in patterns)


def _has_actual_going_concern_uncertainty(text: str) -> bool:
    """계속기업 관련 중요한 불확실성이 실제 존재하는 문맥인지 확인한다."""
    compact = _compact_text(text)
    if _has_no_adverse_evidence(text):
        return False
    # 표 헤더 + 해당사항 없음 조합은 오탐이다.
    if "계속기업관련중요한불확실성" in compact and _contains_any(compact, ["해당사항없음", "미해당", "미기재", "해당없음", "---"]):
        return False
    positive_patterns = [
        "계속기업관련중요한불확실성이존재",
        "계속기업관련중요한불확실성이있",
        "계속기업으로서의존속능력에유의적의문",
        "계속기업으로서의존속능력에중요한의문",
        "존속능력에유의적의문",
        "존속능력에중요한의문",
        "계속기업가정에중요한불확실성",
        "계속기업가정의중요한불확실성",
    ]
    return _contains_any(compact, positive_patterns)


def _has_actual_litigation_hard_gate(text: str, *, event_type: str = "") -> bool:
    """횡령/배임/상장적격성 등이 실제 사건인지, '아니오' 표준 문구인지 구분한다."""
    compact = _compact_text(text)
    if _has_no_adverse_evidence(text):
        return False
    no_patterns = [
        "횡령ㆍ배임사항기재여부아니오", "횡령·배임사항기재여부아니오",
        "횡령배임사항기재여부아니오", "횡령배임사항기재여부없음",
        "횡령ㆍ배임사항기재여부해당사항없음", "횡령배임사항기재여부해당사항없음",
    ]
    if _contains_any(compact, no_patterns):
        return False
    if event_type == "disclosure_title_keyword" and _contains_any(compact, ["횡령", "배임", "상장적격성", "실질심사"]):
        return True
    # 본문 snippet은 실제 현재 사건으로 보기 어려운 과거 주석이 많으므로 hard_gate를 매우 제한한다.
    if _contains_any(compact, ["상장적격성실질심사", "상장폐지사유", "거래정지"]):
        return True
    return False


def _is_trading_accounting_risk_context(text: str) -> bool:
    """투자위험/위험 키워드가 거래정지·투자위험종목이 아니라 회계 위험관리 문맥인지 확인한다."""
    compact = _compact_text(text)
    accounting_markers = [
        "위험회피회계", "외화위험", "회피대상위험", "위험관리목적", "위험회피수단",
        "파생상품및위험관리", "금융위험관리", "신용위험", "유동성위험", "시장위험",
    ]
    return _contains_any(compact, accounting_markers)


def _is_technical_trading_halt_context(text: str) -> bool:
    """시장조치성 hard-gate가 아닌 기술적/절차적 매매거래정지 사유를 구분한다.

    무상증자, 액면분할, 주식병합·분할, 전자등록 변경·말소, 변경상장,
    단일판매·공급계약 등은 DART/KRX 공시 제목에 '주권매매거래정지'가
    포함되더라도 관리종목·상장폐지·불성실공시와 같은 부정적 hard-gate가
    아니라 일시적 공시/권리처리 이벤트로 분류한다.
    """
    compact = _compact_text(text)
    if not _contains_any(compact, ["거래정지", "매매거래정지", "주권매매거래정지"]):
        return False
    if _contains_any(compact, ["거래정지해제", "매매거래정지해제", "주권매매거래정지해제"]):
        return True
    technical_markers = [
        "무상증자", "유상증자", "액면분할", "액면병합", "주식분할", "주식병합",
        "주식의병합", "주식의분할", "병합분할", "전자등록변경", "전자등록말소",
        "변경상장", "신주인수권", "권리락", "배당락", "단일판매공급계약",
        "단일판매ㆍ공급계약", "단일판매·공급계약", "공급계약",
    ]
    return _contains_any(compact, technical_markers)


def _is_subsidiary_or_overseas_market_event(text: str) -> bool:
    """모회사 본체의 국내 상장폐지/거래정지 hard-gate가 아닌 종속회사·해외시장 이벤트인지 확인한다."""
    compact = _compact_text(text)
    subsidiary_markers = ["종속회사의주요경영사항", "종속회사", "자회사", "해외증권시장", "해외시장"]
    return _contains_any(compact, subsidiary_markers)


def _infer_event_scope(text: str, *, event_type: str = "") -> str:
    """공시 이벤트가 모회사 직접 사건인지, 종속회사/해외시장 사건인지, 기술적 절차 사건인지 구분한다.

    v1.10 원칙:
    - issuer_direct_hard_gate: 모회사 본체에 직접 적용되는 영업정지/횡령·배임/국내 상장폐지/관리종목 등
    - subsidiary_material_event: 종속회사·자회사·해외증권시장 관련 주요경영사항
    - technical_or_procedural_market_action: 무상증자·액면분할·전자등록 변경 등 기술적 거래정지
    - document_context: 사업보고서/감사보고서 본문 snippet의 확인 문맥
    """
    if event_type == "document_text_snippet":
        return "document_context"
    if _is_subsidiary_or_overseas_market_event(text):
        return "subsidiary_material_event"
    if _is_technical_trading_halt_context(text):
        return "technical_or_procedural_market_action"
    return "issuer_direct_or_market_event"


def _is_unfaithful_disclosure_notice_only(text: str) -> bool:
    """불성실공시법인지정 확정 전 예고/지정예고는 hard-gate가 아니라 elevated로 둔다."""
    compact = _compact_text(text)
    notice_markers = ["불성실공시법인지정예고", "지정예고", "예고"]
    return "불성실공시" in compact and _contains_any(compact, notice_markers)


def _is_confirmed_unfaithful_disclosure(text: str) -> bool:
    """불성실공시법인지정 확정 공시인지 확인한다. 지정예고는 제외한다."""
    compact = _compact_text(text)
    if _is_unfaithful_disclosure_notice_only(text):
        return False
    return "불성실공시법인지정" in compact


def _is_confirmed_market_action_hard_gate(text: str) -> bool:
    """거래정지·관리종목·상장폐지 중 실제 hard-gate로 볼 수 있는 시장조치인지 확인한다."""
    compact = _compact_text(text)
    if _is_trading_accounting_risk_context(text) or _is_technical_trading_halt_context(text):
        return False
    if _contains_any(compact, ["상장폐지", "상장폐지결정", "상장적격성", "실질심사"]):
        return not _is_subsidiary_or_overseas_market_event(text)
    if _contains_any(compact, ["관리종목지정", "관리종목"]):
        return True
    # 일반 거래정지는 기술적 정지와 부정적 정지를 구분하기 어렵기 때문에,
    # 확인된 부정 사유가 함께 있을 때만 hard_gate로 둔다.
    if _contains_any(compact, ["거래정지", "매매거래정지", "주권매매거래정지"]):
        adverse_reasons = [
            "상장폐지", "상장적격성", "실질심사", "회생절차", "파산", "부도",
            "횡령", "배임", "불성실공시법인지정", "관리종목", "감사의견거절",
            "부적정의견", "한정의견", "투자위험종목",
        ]
        return _contains_any(compact, adverse_reasons)
    if _contains_any(compact, ["투자위험종목", "투자위험"]):
        return True
    return False


def _is_company_exact_match(value: Any, company: str) -> bool:
    if not company:
        return False
    val = _compact_text(value)
    comp = _compact_text(company)
    return bool(val and comp and val == comp)


def _is_regular_payment_dispute_disclosure(text: str) -> bool:
    """하도급법상 정기 공시 제목의 '분쟁조정기구'는 실제 소송·분쟁 사건 evidence가 아니다."""
    compact = _compact_text(text)
    return _contains_any(compact, [_compact_text(p) for p in REGULAR_DISCLOSURE_NOISE_PATTERNS])


def _has_actual_prosecution_context(text: str) -> bool:
    """'기소'가 실제 형사·검찰 문맥인지 확인한다. '유무기소재' 같은 단어 내부 매칭은 제외한다."""
    compact = _compact_text(text)
    if not _contains_any(compact, ["기소", "검찰", "고발", "고소", "혐의", "수사"]):
        return False
    if _contains_any(compact, [_compact_text(p) for p in MATERIAL_NAME_FALSE_POSITIVE_PATTERNS]) and not _contains_any(compact, [_compact_text(p) for p in PROSECUTION_CONTEXT_PATTERNS]):
        return False
    return _contains_any(compact, [_compact_text(p) for p in PROSECUTION_CONTEXT_PATTERNS])


def _is_sanction_keyword_noise_context(text: str) -> bool:
    """제재/기소 키워드가 실제 제재 사건이 아닌 직무명·소재명·정기공시 문맥인지 확인한다."""
    compact = _compact_text(text)
    if _is_regular_payment_dispute_disclosure(text):
        return True
    if _contains_any(compact, [_compact_text(p) for p in MATERIAL_NAME_FALSE_POSITIVE_PATTERNS]) and "기소" in compact and not _has_actual_prosecution_context(text):
        return True
    return False


def _has_correction_marker(text: str) -> bool:
    compact = _compact_text(text)
    return _contains_any(compact, [_compact_text(p) for p in CORRECTION_KEYWORDS]) or "정정" in compact


def _is_low_severity_correction_context(text: str, event_type: str = "") -> bool:
    """정례·절차성 정정공시인지 확인한다.

    Li·Park·Wynn 및 Beneish·Billings·Hodder의 연구 흐름은 재무제표 재작성과
    내부통제 취약점이 정보품질 리스크임을 뒷받침하지만, 모든 DART 정정공시를
    동일한 위험으로 보는 것은 과대분류다. 따라서 주주총회/의결권/대량보유/
    주식매수선택권/기술적 거래정지/단순 첨부·표기 정정은 watch로 제한한다.
    단, 감사보고서·사업보고서·분기/반기보고서·재무제표·주요사항보고서 자체의
    정정은 단순 첨부정정이라는 단어가 있어도 별도 core 판단에 넘긴다.
    """
    compact = _compact_text(text)

    # 명백한 정례·절차성 공시 제목은 watch로 제한한다.
    if _contains_any(compact, [_compact_text(p) for p in RESTATEMENT_LOW_SEVERITY_TITLE_PATTERNS]):
        return True
    if _contains_any(compact, [_compact_text(p) for p in RESTATEMENT_TECHNICAL_OR_PROCEDURAL_PATTERNS]):
        return True

    # 첨부정정은 단순 파일 교체일 수 있지만, 감사/정기/주요사항보고서 자체는 core 판단으로 넘긴다.
    material_report_markers = [
        "감사보고서", "사업보고서", "분기보고서", "반기보고서", "재무제표", "주요사항보고서",
    ]
    if "첨부정정" in compact and _contains_any(compact, [_compact_text(p) for p in material_report_markers]):
        return False

    other_low_patterns = [
        p for p in LOW_SEVERITY_CORRECTION_PATTERNS if p != "첨부정정"
    ] + ["첨부정정"]
    return _contains_any(compact, [_compact_text(p) for p in other_low_patterns])


def _is_restatement_document_snippet_noise(text: str, event_type: str = "") -> bool:
    """document.xml 본문 조각 중 재작성/정정 전·후 중복 이벤트를 watch로 내린다.

    이 함수는 정정공시 metric의 과대분류를 막기 위한 보수적 필터다.
    공식 공시 제목에서 [기재정정]사업보고서, [기재정정]감사보고서,
    [기재정정]주요사항보고서(전환사채/유상증자/합병 등)가 잡히면
    disclosure_title_keyword 단계에서 elevated로 유지한다.
    반면 document_text_snippet에서 단순히 "사업보고서 / 재작성" 또는
    "정정 전/정정 후"가 반복되면 원 공시의 본문 조각이므로 watch로 제한한다.
    """
    if event_type != "document_text_snippet":
        return False

    compact = _compact_text(text)

    # 실제 회계오류·수정재무제표·내부회계 비적정 등 강한 문맥이면 noise로 보지 않는다.
    if _contains_any(compact, [_compact_text(p) for p in RESTATEMENT_DOCUMENT_SNIPPET_TRUE_RESTATEMENT_PATTERNS]):
        return False

    if _contains_any(compact, [_compact_text(p) for p in RESTATEMENT_DOCUMENT_SNIPPET_WATCH_PATTERNS]):
        return True

    # document snippet에서 "재작성"만 있고 정정신고/재무제표정정/감사보고서정정 같은
    # 강한 정정 문맥이 없으면 재렌더링성 snippet으로 간주한다.
    if "재작성" in compact and not _contains_any(compact, [_compact_text(p) for p in [
        "재무제표정정", "감사보고서정정", "정정신고", "수정재무제표", "회계오류", "오류수정"
    ]]):
        return True

    # 정정 전/정정 후 조각은 원 공시 제목과 중복되는 본문 evidence이므로 watch로 제한한다.
    if ("정정전" in compact or "정정후" in compact) and not _contains_any(compact, [_compact_text(p) for p in [
        "재무제표정정", "감사보고서정정", "수정재무제표", "회계오류", "오류수정"
    ]]):
        return True

    return False


def _is_core_restatement_correction_context(text: str, event_type: str = "") -> bool:
    """논문 기반 정보품질 리스크로 볼 정정공시인지 구분한다.

    elevated는 다음 중 하나에 한정한다.
    1) 공식 공시 제목이 사업/반기/분기/감사보고서 정정이거나,
    2) 전환사채·신주인수권부사채·유상증자·합병 등 핵심 조건 정정이거나,
    3) document.xml 본문에서 실제 회계오류·재무제표 수정·감사/내부회계 정정
       문맥이 명시적으로 확인되는 경우.

    단순 '사업보고서 / 재작성'처럼 DART 문서 재렌더링 과정에서 반복되는
    본문 snippet은 watch로 둔다.
    """
    compact = _compact_text(text)
    if not _has_correction_marker(text):
        return False
    if _is_low_severity_correction_context(text, event_type=event_type):
        return False

    if _is_restatement_document_snippet_noise(text, event_type=event_type):
        return False

    # document_text_snippet은 제목 기반 공시보다 오탐 위험이 크므로
    # 실제 회계오류·수정재무제표·감사/내부회계 정정 같은 강한 문맥이 필요하다.
    if event_type == "document_text_snippet":
        return _contains_any(compact, [_compact_text(p) for p in RESTATEMENT_DOCUMENT_SNIPPET_TRUE_RESTATEMENT_PATTERNS])

    if _contains_any(compact, [_compact_text(p) for p in RESTATEMENT_CORE_TITLE_PATTERNS]):
        return True
    if _contains_any(compact, [_compact_text(p) for p in FINANCIAL_RESTATEMENT_ELEVATED_PATTERNS]) and not _is_low_severity_correction_context(text, event_type=event_type):
        return True
    if _contains_any(compact, [_compact_text(p) for p in CORE_CONDITION_RESTATEMENT_ELEVATED_PATTERNS]) and not _is_low_severity_correction_context(text, event_type=event_type):
        return True
    return False


def _should_force_restatement_document_snippet_watch(event: SourceEvent) -> bool:
    """최종 저장 직전 정정공시 document_text_snippet 중복 evidence를 watch로 강제한다.

    classifier 단계에서 이미 watch로 내려야 하지만, 이후 이벤트 생성·후처리 흐름에서
    사업보고서/감사보고서 관련 강한 키워드가 다시 elevated로 덮이는 것을 막기 위한
    최종 guard다.

    적용 조건은 사용자가 검증한 기준과 동일하다.
    - metric_key == restatement_correction_events
    - event_type == document_text_snippet
    - title에 / 재작성, / 정정 전, / 정정 후 계열 marker 존재
    - title+snippet+report_nm에 회계오류/오류수정/수정재무제표/내부회계관리제도 비적정/
      감사의견/매출액또는손익구조 같은 실제 core restatement 문맥이 없음
    """
    if event.metric_key != "restatement_correction_events":
        return False
    if event.event_type != "document_text_snippet":
        return False

    title = str(event.title or "")
    combined = " ".join([title, str(event.snippet or ""), str(event.report_nm or "")])
    compact_title = _compact_text(title)
    compact_combined = _compact_text(combined)

    # 최우선 예외 없는 guard:
    # document_text_snippet의 "/ 정정 전", "/ 정정 후"는 공식 공시 제목이 아니라
    # DART document.xml 본문 안의 비교표/본문 조각이므로, 감사보고서제출 같은
    # 강한 키워드가 함께 있어도 elevated로 유지하지 않는다.
    # 단, disclosure_title_keyword의 [첨부정정]감사보고서제출은 이 함수의
    # event_type 조건에서 제외되므로 elevated로 유지된다.
    has_before_after_marker = _contains_any(
        compact_title,
        [_compact_text(p) for p in ["/ 정정 전", "/정정전", "/ 정정 후", "/정정후"]],
    )
    if has_before_after_marker:
        return True

    has_title_marker = _contains_any(
        compact_title,
        [_compact_text(p) for p in RESTATEMENT_DOCUMENT_SNIPPET_FINAL_WATCH_TITLE_MARKERS],
    )
    if not has_title_marker:
        return False

    has_true_restatement_context = _contains_any(
        compact_combined,
        [_compact_text(p) for p in RESTATEMENT_DOCUMENT_SNIPPET_FINAL_KEEP_ELEVATED_PATTERNS],
    )
    return not has_true_restatement_context


def _should_force_internal_control_weakness_watch(event: SourceEvent) -> bool:
    """내부회계관리제도 metric의 no-adverse 문구를 최종 저장 직전 watch로 강제한다.

    사업보고서 표에는 '중요한 취약점'이라는 컬럼명과 동시에 '-' 또는
    '발견되지 않았으며', '효과적으로 설계되어 운영' 같은 정상 확인 문구가 반복된다.
    이 경우 키워드가 있어도 실제 material weakness가 아니므로 elevated로 남기지 않는다.
    """
    if event.metric_key != "internal_control_weakness_events":
        return False
    combined = " ".join([str(event.title or ""), str(event.snippet or ""), str(event.report_nm or ""), " ".join(event.matched_keywords or [])])
    if _has_internal_control_no_weakness_evidence(combined):
        return True
    # 운영실태보고서/내부회계관리제도 관련 title/snippet만 있고 실제 부정 문맥이 없으면 watch.
    if not _has_actual_internal_control_weakness_evidence(combined) and _is_internal_control_weakness_watch_context(combined):
        return True
    return False


def _apply_final_event_post_filters(events: list[SourceEvent]) -> list[SourceEvent]:
    """Metric summary 계산 직전 적용하는 최종 오탐 방지 필터."""
    for event in events:
        if _should_force_restatement_document_snippet_watch(event):
            event.risk_level = "watch"
            raw = dict(event.raw or {})
            raw["post_filter_rule"] = "RESTATEMENT_DOCUMENT_SNIPPET_FINAL_WATCH_GUARD"
            raw["post_filter_reason"] = "document_text_snippet title contains /재작성 or /정정 전후; /정정 전후 is always watch for document snippets"
            event.raw = raw
        if _should_force_internal_control_weakness_watch(event):
            event.risk_level = "watch"
            raw = dict(event.raw or {})
            raw["post_filter_rule"] = "INTERNAL_CONTROL_NO_WEAKNESS_FINAL_WATCH_GUARD"
            raw["post_filter_reason"] = "internal control snippet says no weakness, effective operation, no adverse finding, or standard dash/none pattern"
            event.raw = raw
    return events


def _classify_event_risk(metric_key: str, text: str, keywords: Iterable[str] | None = None, *, event_type: str = "") -> str:
    """metric별 리스크 강도 분류.

    v1.17 공식 기준 기반 원칙:
    - hard_gate는 공식 공시 제목, KIND/KRX 행 단위 시장조치, 또는 구조화된 실제값에서만 허용한다.
    - DART 사업보고서/감사보고서 document_text_snippet은 표 헤더·회계정책·주석 문맥이 섞이므로 원칙적으로 hard_gate를 만들지 않고 elevated/watch로 둔다.
    - ISA 705의 변형의견(한정/부적정/의견거절), ISA 570의 계속기업 관련 중요한 불확실성, KRX/KIND 시장조치 항목을 hard-gate 후보군으로 삼되,
      실제 값/실제 사건이 확인되지 않으면 hard_gate로 승격하지 않는다.
    """
    raw = " ".join([str(text or ""), " ".join(str(k) for k in (keywords or [])), str(event_type or "")])
    compact = re.sub(r"\s+", "", raw)

    # 0) 회계오류·정정공시·재무제표 재작성: 논문 기반 정보품질 리스크 보조 metric.
    # 정정공시 자체만으로 hard_gate를 만들지 않고, 정정 대상이 재무제표/감사/주요사항보고서 핵심 조건이면 elevated,
    # 단순 첨부·표기·일정 정정은 watch로 둔다.
    if metric_key == "restatement_correction_events":
        if _is_low_severity_correction_context(raw, event_type=event_type):
            return "watch"
        if _is_restatement_document_snippet_noise(raw, event_type=event_type):
            return "watch"
        if _is_core_restatement_correction_context(raw, event_type=event_type):
            return "elevated"
        if _contains_any(compact, [_compact_text(p) for p in CORRECTION_KEYWORDS]) or "정정" in compact or "재작성" in compact:
            return "watch"
        return "watch"


    # 0-1) 내부회계관리제도 실제 취약점: 논문 기반 정보품질·부정위험 보조 metric.
    # 실제 비적정/중대한 취약점/유의적 미비점만 elevated로 두고, 표준 확인 문구나
    # 운영실태보고서 제목 자체는 watch로만 둔다. 이 metric 자체는 hard_gate를 만들지 않는다.
    if metric_key == "internal_control_weakness_events":
        if _has_actual_internal_control_weakness_evidence(raw):
            return "elevated"
        if _is_internal_control_weakness_watch_context(raw):
            return "watch"
        return "watch"

    # 1) 감사의견: document.xml snippet은 회계정책·표 헤더가 섞이므로 hard_gate 금지.
    # 실제 hard_gate는 구조화된 감사의견 값(audit_opinion_table_value) 또는 명시적 사건 공시로 제한한다.
    if metric_key == "audit_opinion":
        if "감사보고서제출지연" in compact:
            return "elevated"
        if _is_internal_control_standard_watch(raw) or _is_audit_policy_example_context(raw) or _has_no_adverse_evidence(raw):
            return "watch"
        if _has_actual_adverse_audit_opinion(raw):
            return "hard_gate" if event_type in {"audit_opinion_table_value", "disclosure_title_keyword"} else "elevated"
        if _has_internal_control_adverse_evidence(raw):
            return "elevated"
        if _contains_any(compact, [re.sub(r"\s+", "", p) for p in AUDIT_ELEVATED_PATTERNS]) and not _has_no_adverse_evidence(raw):
            return "elevated"
        return "watch"

    # 2) 계속기업: 표 헤더 + 해당사항 없음은 watch. 실제 존재 문구도 snippet에서는 elevated로만 둔다.
    # hard_gate는 별도 구조화 값(going_concern_table_value)으로 실제 '있음/존재/기재'가 파싱될 때만 허용한다.
    if metric_key == "going_concern":
        if _has_actual_going_concern_uncertainty(raw):
            return "hard_gate" if event_type == "going_concern_table_value" else "elevated"
        return "watch"

    # 3) 소송/횡령/배임: 공시 제목 자체가 사건이면 hard_gate. 보고서 snippet은 과거 주석·기재여부 아니오가 많으므로 elevated 이하.
    if metric_key == "litigation":
        if _is_regular_payment_dispute_disclosure(raw):
            return "watch"
        if _has_no_adverse_evidence(raw) or _contains_any(compact, ["기재여부아니오", "기재여부없음", "기재여부해당사항없음", "횡령배임사항기재여부아니오", "횡령ㆍ배임사항기재여부아니오"]):
            return "watch"
        if event_type == "disclosure_title_keyword" and _contains_any(compact, ["횡령", "배임", "상장적격성", "실질심사"]):
            return "hard_gate"
        if _contains_any(compact, ["횡령", "배임"]):
            if _contains_any(compact, ["대손충당금", "전액대손", "과거", "2009년", "2011년", "법원확정판결"]):
                return "watch"
            return "elevated"
        if _contains_any(compact, [re.sub(r"\s+", "", p) for p in LITIGATION_ELEVATED_PATTERNS]):
            return "elevated"
        return "watch"

    # 4) 제재: 공시 제목으로 확인된 영업정지는 hard_gate. 불성실공시 지정예고는 elevated, 지정 확정만 hard_gate.
    if metric_key == "sanction":
        if _is_sanction_keyword_noise_context(raw):
            return "watch"
        if _is_sanction_section_only(raw) or _has_no_adverse_evidence(raw):
            return "watch"
        if event_type == "disclosure_title_keyword":
            if "영업정지" in compact:
                # v1.10: 종속회사/자회사/해외시장 관련 영업정지는 모회사 본체 직접 hard_gate가 아니라
                # subsidiary_material_event로 분리하여 elevated로 제한한다.
                return "elevated" if _is_subsidiary_or_overseas_market_event(raw) else "hard_gate"
            if _is_confirmed_unfaithful_disclosure(raw) or _contains_any(compact, ["상장적격성", "실질심사"]):
                return "hard_gate"
            if _is_unfaithful_disclosure_notice_only(raw):
                return "elevated"
        if _contains_any(compact, [_compact_text(p) for p in SANCTION_ELEVATED_PATTERNS]):
            if "기소" in compact and not _has_actual_prosecution_context(raw):
                return "watch"
            return "elevated"
        return "watch"

    # 5) 불성실공시: 지정 확정은 hard_gate, 지정예고/공시번복 예고는 elevated.
    if metric_key == "unfaithful_disclosure":
        if _has_no_adverse_evidence(raw):
            return "watch"
        if event_type in {"kind_dynamic_table_row", "local_warning_csv_row", "disclosure_title_keyword"}:
            if _is_confirmed_unfaithful_disclosure(raw):
                return "hard_gate"
            if _is_unfaithful_disclosure_notice_only(raw):
                return "elevated"
        if _contains_any(compact, ["불성실공시", "공시불이행", "공시번복", "공시변경", "벌점", "제재금"]):
            return "elevated"
        return "watch"

    # 6) 거래정지/관리종목/투자주의경고위험: 기술적 거래정지와 종속회사/해외시장 이벤트는 hard_gate 제외.
    if metric_key == "trading_halt_warning":
        if _has_no_adverse_evidence(raw) or _is_trading_accounting_risk_context(raw):
            return "watch"
        if event_type == "document_text_snippet":
            return "watch"
        if event_type in {"kind_dynamic_table_row", "local_warning_csv_row", "disclosure_title_keyword"}:
            if _is_technical_trading_halt_context(raw):
                return "watch"
            if _contains_any(compact, ["상장폐지"]) and _is_subsidiary_or_overseas_market_event(raw):
                return "elevated"
            if _is_confirmed_market_action_hard_gate(raw):
                return "hard_gate"
            if _contains_any(compact, ["투자주의", "투자경고", "투자주의환기", "상장폐지", "거래정지", "매매거래정지", "관리종목"]):
                return "elevated"
        return "watch"

    # 7) 오버행/희석 이벤트는 Valuation Agent 계산 입력이다. Risk Intake에서는 hard_gate로 승격하지 않는다.
    if metric_key == "financing_overhang_events":
        if _contains_any(compact, [re.sub(r"\s+", "", p) for p in FINANCING_ELEVATED_PATTERNS]):
            return "elevated"
        if _contains_any(compact, ["전환사채", "신주인수권부사채", "유상증자", "제3자배정", "주식매수선택권"]):
            return "watch"
        return "watch"

    return "watch"

def _snippets(text: str, keywords: Iterable[str], limit: int = DEFAULT_MAX_SNIPPETS, window: int = 170) -> list[dict[str, Any]]:
    if not text:
        return []
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    lower = text.lower()
    for kw in keywords:
        if not kw:
            continue
        pos = lower.find(kw.lower())
        if pos < 0:
            continue
        start = max(0, pos - window)
        end = min(len(text), pos + len(kw) + window)
        snippet = text[start:end].strip()
        snippet = re.sub(r"\s+", " ", snippet)
        key = snippet[:120]
        if key not in seen:
            seen.add(key)
            out.append({"keyword": kw, "snippet": snippet})
        if len(out) >= limit:
            break
    return out


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_md(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _to_rel(path: Path | str) -> str:
    try:
        return rel_project_path(Path(path))
    except Exception:
        return str(path)


# -----------------------------------------------------------------------------
# Universe resolution
# -----------------------------------------------------------------------------


def _find_universe_csv(field: str) -> Path | None:
    candidates = [
        field_common_dir("universe", field=field, create=False) / "universe_30_semiconductor_20260514.csv",
        field_common_dir("universe", field=field, create=False) / "universe.csv",
    ]
    for base in [DATA_DIR / decode_escaped_unicode(field), DATA_DIR / "#Ubc18#Ub3c4#Uccb4"]:
        candidates.extend((base / "_sector_common" / "universe").glob("universe_30*.csv") if (base / "_sector_common" / "universe").exists() else [])
    for path in candidates:
        if path and path.exists():
            return path
    return None


def _read_universe_csv(path: Path) -> list[dict[str, Any]]:
    try:
        df = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    except UnicodeDecodeError:
        df = pd.read_csv(path, dtype=str, encoding="cp949")
    records: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        data = {str(k): ("" if pd.isna(v) else str(v)) for k, v in row.items()}
        slug = data.get("company_dir") or data.get("slug") or data.get("company_slug") or ""
        name = data.get("company") or data.get("company_name") or data.get("corp_name") or data.get("name") or ""
        stock = data.get("stock_code") or data.get("ticker6") or data.get("ticker") or data.get("종목코드") or ""
        stock = _normalize_stock_code(stock)
        if not slug and name:
            slug = company_slug(name)
        if not name and slug:
            name = resolve_company_name(slug)
        if slug or name or stock:
            records.append({"company_dir": slug or company_slug(name or stock), "company": name or resolve_company_name(slug or stock), "stock_code": stock, "raw": data})
    return records


def _resolve_company_meta(company_dir: str, company: str | None = None, stock_code: str | None = None, field: str = "반도체") -> dict[str, Any]:
    slug = company_slug(company_dir or company or stock_code or "unknown_company")
    cfg = _safe_read_yaml_like_company_config(slug)
    name = company or cfg.get("corp_name") or cfg.get("display_name") or cfg.get("output_name") or resolve_company_name(slug)
    stock = _normalize_stock_code(stock_code or cfg.get("stock_code") or "")
    ticker = str(cfg.get("ticker") or (f"{stock}.KQ" if stock else "")).strip()
    market = str(cfg.get("market") or "").strip()
    resolved_field = normalize_field_name(field or cfg.get("field") or cfg.get("industry_field") or "반도체")
    return {"company_dir": slug, "company": str(name), "stock_code": stock, "ticker": ticker, "market": market, "field": resolved_field, "config": cfg}



# -----------------------------------------------------------------------------
# DART corp-code resolver helpers
# -----------------------------------------------------------------------------


def _normalize_corp_name(value: Any) -> str:
    """DART corp_name 비교용 정규화.

    회사명으로 보조 매칭할 때 공백, 주식회사 표기, 특수 괄호 차이 때문에
    동일 기업을 놓치지 않도록 최소 정규화만 수행한다. 종목코드가 있으면
    종목코드 매칭을 최우선으로 사용한다.
    """
    text = str(value or "").strip()
    text = re.sub(r"\s+", "", text)
    text = text.replace("주식회사", "").replace("(주)", "").replace("㈜", "")
    return text.lower()


def _corp_row_from_mapping(row: dict[str, Any]) -> dict[str, str]:
    return {
        "corp_code": str(row.get("corp_code") or row.get("corpCode") or "").strip(),
        "corp_name": str(row.get("corp_name") or row.get("corpName") or row.get("name") or "").strip(),
        "stock_code": _normalize_stock_code(row.get("stock_code") or row.get("stockCode") or row.get("ticker") or ""),
        "modify_date": str(row.get("modify_date") or row.get("modifyDate") or "").strip(),
    }


def _read_corp_code_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    try:
        df = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    except UnicodeDecodeError:
        df = pd.read_csv(path, dtype=str, encoding="cp949")
    except Exception:
        return []
    rows: list[dict[str, str]] = []
    for _, raw in df.fillna("").iterrows():
        row = _corp_row_from_mapping({str(k): v for k, v in raw.items()})
        if row["corp_code"] and (row["corp_name"] or row["stock_code"]):
            rows.append(row)
    return rows


def _read_corp_code_json(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    rows: list[dict[str, str]] = []
    if isinstance(data, list):
        iterable = data
    elif isinstance(data, dict):
        iterable = list(data.values())
    else:
        iterable = []
    for item in iterable:
        if isinstance(item, dict):
            row = _corp_row_from_mapping(item)
            if row["corp_code"] and (row["corp_name"] or row["stock_code"]):
                rows.append(row)
    return rows


def _corp_code_cache_candidates(explicit_path: str | Path | None = None) -> list[Path]:
    candidates: list[Path] = []
    if explicit_path:
        candidates.append(Path(explicit_path))
    candidates.extend([
        DART_CORP_CODE_CACHE_CSV,
        DART_CORP_CODE_CACHE_JSON,
        DART_GLOBAL_CORP_CODES_CSV,
        PROJECT_ROOT / ".cache" / "dart" / "corp_code_map.json",
        PROJECT_ROOT / ".cache" / "dart" / "corp_codes.csv",
        BUNDLED_FINANCE_CORP_CODES_CSV,
    ])
    seen: set[str] = set()
    out: list[Path] = []
    for path in candidates:
        key = str(path.resolve()) if path.is_absolute() else str(path)
        if key not in seen:
            seen.add(key)
            out.append(path)
    return out


def _write_corp_code_cache(rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    DART_CORP_CODE_CACHE_CSV.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(DART_CORP_CODE_CACHE_CSV, index=False, encoding="utf-8-sig")
    # JSON은 종목코드/회사명 양쪽 lookup이 가능하도록 mapping으로 저장한다.
    mapping: dict[str, dict[str, str]] = {}
    for row in rows:
        if row.get("stock_code"):
            mapping[row["stock_code"]] = row
        if row.get("corp_name"):
            mapping[row["corp_name"]] = row
    DART_CORP_CODE_CACHE_JSON.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")

# -----------------------------------------------------------------------------
# DART client
# -----------------------------------------------------------------------------


class RiskDartClient:
    def __init__(
        self,
        api_key: str | None,
        *,
        timeout: int = 20,
        sleep_sec: float = 0.15,
        corp_code_cache_path: str | Path | None = None,
        refresh_corp_code_cache: bool = False,
    ):
        self.api_key = (api_key or "").strip()
        self.timeout = timeout
        self.sleep_sec = sleep_sec
        self.corp_code_cache_path = Path(corp_code_cache_path) if corp_code_cache_path else None
        self.refresh_corp_code_cache = bool(refresh_corp_code_cache)
        self._corp_cache: list[dict[str, str]] | None = None
        self.corp_cache_source: str | None = None
        self.corp_resolution_log: dict[str, Any] = {}

    def _get_json(self, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise RuntimeError("OpenDART API key is required for live JSON endpoint.")
        url = f"{DART_BASE}/{endpoint}"
        req_params = {"crtfc_key": self.api_key, **params}
        response = requests.get(url, params=req_params, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        return data

    def _get_zip(self, endpoint: str, params: dict[str, Any]) -> bytes:
        if not self.api_key:
            raise RuntimeError("OpenDART API key is required for live ZIP endpoint.")
        url = f"{DART_BASE}/{endpoint}"
        req_params = {"crtfc_key": self.api_key, **params}
        response = requests.get(url, params=req_params, timeout=self.timeout)
        response.raise_for_status()
        return response.content

    def _load_cached_corp_codes(self) -> tuple[list[dict[str, str]], str | None]:
        for path in _corp_code_cache_candidates(self.corp_code_cache_path):
            rows: list[dict[str, str]] = []
            if path.suffix.lower() == ".json":
                rows = _read_corp_code_json(path)
            elif path.suffix.lower() in {".csv", ".txt"}:
                rows = _read_corp_code_csv(path)
            if rows:
                return rows, str(path)
        return [], None

    def _download_corp_codes(self) -> tuple[list[dict[str, str]], str | None, str | None]:
        if not self.api_key:
            return [], None, "missing_api_key"
        try:
            raw = self._get_zip("corpCode.xml", {})
            bio = BytesIO(raw)
            if not zipfile.is_zipfile(bio):
                preview = raw[:300].decode("utf-8", errors="replace")
                return [], None, f"not_zip_response: {preview}"
            bio.seek(0)
            with zipfile.ZipFile(bio) as zf:
                xml_name = zf.namelist()[0]
                xml_bytes = zf.read(xml_name)
            root = ET.fromstring(xml_bytes)
            rows: list[dict[str, str]] = []
            for item in root.findall("list"):
                row = {
                    "corp_code": (item.findtext("corp_code") or "").strip(),
                    "corp_name": (item.findtext("corp_name") or "").strip(),
                    "stock_code": _normalize_stock_code(item.findtext("stock_code") or ""),
                    "modify_date": (item.findtext("modify_date") or "").strip(),
                }
                if row["corp_code"] and (row["corp_name"] or row["stock_code"]):
                    rows.append(row)
            if rows:
                _write_corp_code_cache(rows)
                return rows, str(DART_CORP_CODE_CACHE_CSV), None
            return [], None, "empty_corp_code_rows"
        except Exception as exc:
            return [], None, str(exc)[:500]

    def corp_codes(self) -> list[dict[str, str]]:
        if self._corp_cache is not None:
            return self._corp_cache

        download_error: str | None = None
        rows: list[dict[str, str]] = []
        source: str | None = None

        # 기본은 캐시/번들 corp_codes.csv를 우선 사용한다. 사용자 실행에서
        # OpenDART corpCode.xml 파싱 실패가 나더라도 033640 -> 00227333 같은
        # 핵심 매핑이 즉시 복구되도록 하기 위함이다.
        if not self.refresh_corp_code_cache:
            rows, source = self._load_cached_corp_codes()

        if not rows:
            rows, source, download_error = self._download_corp_codes()

        # live 다운로드가 실패했거나 refresh 결과가 비었으면 다시 로컬 캐시로 후퇴한다.
        if not rows:
            rows, source = self._load_cached_corp_codes()

        self._corp_cache = rows
        self.corp_cache_source = source
        self.corp_resolution_log = {
            "corp_code_cache_source": source,
            "corp_code_rows_count": len(rows),
            "live_download_error": download_error,
            "refresh_corp_code_cache": self.refresh_corp_code_cache,
        }
        return rows

    def find_corp_code(self, *, company: str, stock_code: str | None = None) -> str | None:
        stock = _normalize_stock_code(stock_code)
        rows = self.corp_codes()

        env_keys = []
        if stock:
            env_keys.append(f"DART_CORP_CODE_{stock}")
        if company:
            env_keys.append(f"DART_CORP_CODE_{company_slug(company).upper()}")
            env_keys.append(f"DART_CORP_CODE_{_normalize_corp_name(company).upper()}")
        for key in env_keys:
            value = os.getenv(key, "").strip()
            if value:
                self.corp_resolution_log.update({
                    "lookup_status": "success",
                    "lookup_source": "env",
                    "lookup_env_key": key,
                    "input_company": company,
                    "input_stock_code": stock,
                    "resolved_corp_code": value,
                })
                return value

        for row in rows:
            if stock and _normalize_stock_code(row.get("stock_code")) == stock:
                corp_code = row.get("corp_code") or None
                self.corp_resolution_log.update({
                    "lookup_status": "success",
                    "lookup_source": "stock_code",
                    "input_company": company,
                    "input_stock_code": stock,
                    "resolved_corp_code": corp_code,
                    "resolved_corp_name": row.get("corp_name"),
                    "resolved_stock_code": row.get("stock_code"),
                })
                return corp_code

        target_name = _normalize_corp_name(company)
        for row in rows:
            if target_name and _normalize_corp_name(row.get("corp_name")) == target_name:
                corp_code = row.get("corp_code") or None
                self.corp_resolution_log.update({
                    "lookup_status": "success",
                    "lookup_source": "corp_name_exact",
                    "input_company": company,
                    "input_stock_code": stock,
                    "resolved_corp_code": corp_code,
                    "resolved_corp_name": row.get("corp_name"),
                    "resolved_stock_code": row.get("stock_code"),
                })
                return corp_code

        for row in rows:
            row_name = _normalize_corp_name(row.get("corp_name"))
            if target_name and (target_name in row_name or row_name in target_name):
                corp_code = row.get("corp_code") or None
                self.corp_resolution_log.update({
                    "lookup_status": "success",
                    "lookup_source": "corp_name_fuzzy",
                    "input_company": company,
                    "input_stock_code": stock,
                    "resolved_corp_code": corp_code,
                    "resolved_corp_name": row.get("corp_name"),
                    "resolved_stock_code": row.get("stock_code"),
                })
                return corp_code

        self.corp_resolution_log.update({
            "lookup_status": "corp_code_not_found",
            "input_company": company,
            "input_stock_code": stock,
            "corp_code_cache_source": self.corp_cache_source,
            "corp_code_rows_count": len(rows),
        })
        return None

    def disclosure_list(self, *, corp_code: str, start_date: str, end_date: str, page_count: int = 100, pblntf_ty: str | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "corp_code": corp_code,
            "bgn_de": start_date,
            "end_de": end_date,
            "page_count": page_count,
            "page_no": 1,
        }
        if pblntf_ty:
            params["pblntf_ty"] = pblntf_ty
        rows: list[dict[str, Any]] = []
        for page_no in range(1, 6):
            params["page_no"] = page_no
            data = self._get_json("list.json", params)
            status = data.get("status")
            if status not in {"000", "013"}:
                raise RuntimeError(f"OpenDART list.json status={status}, message={data.get('message')}")
            items = data.get("list") or []
            rows.extend(items)
            if len(items) < page_count:
                break
            time.sleep(self.sleep_sec)
        return rows

    def document_text(self, rcept_no: str) -> str:
        content = self._get_zip("document.xml", {"rcept_no": rcept_no})
        with zipfile.ZipFile(BytesIO(content)) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith((".xml", ".html", ".htm", ".txt"))]
            if not names:
                return ""
            target = max(names, key=lambda n: zf.getinfo(n).file_size)
            raw = zf.read(target)
        text = raw.decode("utf-8", errors="replace")
        return _plain_text_from_xml(text)


# -----------------------------------------------------------------------------
# Collection functions
# -----------------------------------------------------------------------------


def _build_dart_source_ref(item: dict[str, Any]) -> dict[str, Any]:
    rcept_no = str(item.get("rcept_no") or "")
    return {
        "source_type": "dart_api_list",
        "rcept_no": rcept_no,
        "corp_code": item.get("corp_code"),
        "corp_name": item.get("corp_name"),
        "stock_code": item.get("stock_code"),
        "report_nm": item.get("report_nm"),
        "flr_nm": item.get("flr_nm"),
        "rcept_dt": item.get("rcept_dt"),
        "rm": item.get("rm"),
        "detail_url_public": f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcept_no}" if rcept_no else None,
    }


def _date_key(item: dict[str, Any]) -> str:
    return str(item.get("rcept_dt") or "00000000")


def _dedupe_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in items:
        rcept_no = str(item.get("rcept_no") or "")
        if not rcept_no or rcept_no in seen:
            continue
        seen.add(rcept_no)
        out.append(item)
    return out


def _select_document_candidates(rows: list[dict[str, Any]], *, max_documents: int) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """본문 수집 후보를 균형 있게 선택한다.

    v1.1에서는 감사보고서가 우선순위를 모두 차지해 최신 사업보고서가
    빠질 수 있었다. v1.2부터는 최신 감사보고서, 최신 사업보고서, 실제
    리스크 제목 공시를 나누어 담아 감사의견/계속기업/소송/제재/희석
    이벤트의 본문 evidence를 더 안정적으로 수집한다.
    """
    max_documents = max(1, int(max_documents or DEFAULT_MAX_DOCUMENTS))
    audit_docs: list[dict[str, Any]] = []
    business_docs: list[dict[str, Any]] = []
    risk_title_docs: list[dict[str, Any]] = []
    quarterly_docs: list[dict[str, Any]] = []

    for item in rows:
        name = str(item.get("report_nm") or "")
        if "감사보고서" in name or "연결감사보고서" in name:
            audit_docs.append(item)
        if "사업보고서" in name:
            business_docs.append(item)
        if "분기보고서" in name or "반기보고서" in name:
            quarterly_docs.append(item)
        if any(k in name for keys in REPORT_KEYWORD_BUCKETS.values() for k in keys):
            risk_title_docs.append(item)
        if any(evt_kw in name for spec in SPECIAL_TITLE_EVENTS for evt_kw in spec["keywords"]):
            risk_title_docs.append(item)

    audit_docs = sorted(_dedupe_items(audit_docs), key=_date_key, reverse=True)
    business_docs = sorted(_dedupe_items(business_docs), key=_date_key, reverse=True)
    risk_title_docs = sorted(_dedupe_items(risk_title_docs), key=_date_key, reverse=True)
    quarterly_docs = sorted(_dedupe_items(quarterly_docs), key=_date_key, reverse=True)

    audit_quota = min(len(audit_docs), max(3, max_documents // 2))
    business_quota = min(len(business_docs), max(2, max_documents // 3))

    selected: list[dict[str, Any]] = []
    selected.extend(audit_docs[:audit_quota])
    selected.extend(business_docs[:business_quota])
    selected.extend(risk_title_docs)
    if len(_dedupe_items(selected)) < max_documents:
        selected.extend(quarterly_docs[: max(0, max_documents - len(_dedupe_items(selected)))])

    selected = _dedupe_items(selected)[:max_documents]
    stats = {
        "audit_doc_candidates": len(audit_docs),
        "business_doc_candidates": len(business_docs),
        "risk_title_doc_candidates": len(risk_title_docs),
        "quarterly_doc_candidates": len(quarterly_docs),
        "selected_document_count": len(selected),
    }
    return selected, stats


def _collect_dart_events(
    *,
    client: RiskDartClient,
    company: str,
    corp_code: str,
    stock_code: str,
    start_date: str,
    end_date: str,
    max_disclosures: int,
    max_documents: int,
    max_snippets: int,
) -> tuple[list[SourceEvent], list[dict[str, Any]], dict[str, Any]]:
    raw_rows = client.disclosure_list(corp_code=corp_code, start_date=start_date, end_date=end_date, pblntf_ty=None)
    rows = raw_rows[:max_disclosures]
    events: list[SourceEvent] = []
    source_refs: list[dict[str, Any]] = []
    doc_candidate_pool: list[dict[str, Any]] = []

    for item in rows:
        report_nm = str(item.get("report_nm") or "")
        date = str(item.get("rcept_dt") or "")
        rcept_no = str(item.get("rcept_no") or "")
        src = _build_dart_source_ref(item)
        should_keep_source_ref = False

        # 1) 실제 공시 제목이 리스크 사건 자체를 의미하는 경우만 event로 만든다.
        for metric_key, keywords in REPORT_KEYWORD_BUCKETS.items():
            hits = _keyword_hits(report_nm, keywords)
            if hits:
                should_keep_source_ref = True
                risk_level = _classify_event_risk(metric_key, report_nm, hits, event_type="disclosure_title_keyword")
                events.append(SourceEvent(
                    source_type="dart_api_list",
                    metric_key=metric_key,
                    event_type="disclosure_title_keyword",
                    title=report_nm,
                    date=date,
                    rcept_no=rcept_no,
                    report_nm=report_nm,
                    official_url=src.get("detail_url_public"),
                    snippet=report_nm,
                    matched_keywords=hits,
                    authority_score=SOURCE_AUTHORITY_SCORE["dart_api_list"],
                    risk_level=risk_level,
                    event_scope=_infer_event_scope(report_nm, event_type="disclosure_title_keyword"),
                    raw=src,
                ))

        # 2) 감사보고서 제출 지연처럼 제목 자체가 감사 관련 이벤트인 특수 케이스.
        for spec in SPECIAL_TITLE_EVENTS:
            hits = _keyword_hits(report_nm, spec["keywords"])
            if hits:
                should_keep_source_ref = True
                events.append(SourceEvent(
                    source_type="dart_api_list",
                    metric_key=spec["metric_key"],
                    event_type=spec["event_type"],
                    title=report_nm,
                    date=date,
                    rcept_no=rcept_no,
                    report_nm=report_nm,
                    official_url=src.get("detail_url_public"),
                    snippet=report_nm,
                    matched_keywords=hits,
                    authority_score=SOURCE_AUTHORITY_SCORE["dart_api_list"],
                    risk_level=str(spec.get("risk_level") or "elevated"),
                    raw=src,
                ))

        # 3) 감사보고서/사업보고서/분·반기보고서는 source_ref와 본문 후보로만 보관한다.
        #    제목 자체를 audit_opinion/going_concern risk event로 세지 않는다.
        if should_keep_source_ref or any(k in report_nm for k in DART_DOCUMENT_CANDIDATE_KEYWORDS):
            source_refs.append(src)
            doc_candidate_pool.append(item)

    doc_candidates, doc_selection_stats = _select_document_candidates(doc_candidate_pool, max_documents=max_documents)
    doc_status: list[dict[str, Any]] = []

    for item in doc_candidates:
        rcept_no = str(item.get("rcept_no") or "")
        report_nm = str(item.get("report_nm") or "")
        if not rcept_no:
            continue
        try:
            text = client.document_text(rcept_no)
            if not text:
                doc_status.append({"rcept_no": rcept_no, "report_nm": report_nm, "status": "empty_document_text"})
                continue
            for metric_key, keywords in TEXT_KEYWORD_BUCKETS.items():
                snippets = _snippets(text, keywords, limit=max_snippets)
                for sn in snippets:
                    event_type = "document_text_snippet"
                    event_title = f"{report_nm} / {sn['keyword']}"
                    hits = _keyword_hits(sn["snippet"], keywords + HARD_GATE_KEYWORDS)

                    # 정정공시 metric은 document.xml 본문 조각에서 제목성 정보가 분리되어 있다.
                    # 예: event title은 "사업보고서 (2023.12) / 재작성"인데 snippet 본문에는
                    # "재작성" marker가 명확히 남지 않을 수 있다. 따라서 분류 시 event_title과
                    # snippet을 함께 넣어 document_text_snippet 재렌더링성 중복을 최우선으로 watch 처리한다.
                    classification_text = sn["snippet"]
                    if metric_key == "restatement_correction_events":
                        classification_text = f"{event_title} {sn['snippet']}"

                    risk_level = _classify_event_risk(metric_key, classification_text, hits or [sn["keyword"]], event_type=event_type)
                    if metric_key == "sanction" and risk_level == "watch" and (_is_sanction_section_only(sn["snippet"]) or _has_no_adverse_evidence(sn["snippet"])):
                        event_type = "section_or_no_adverse_evidence_snippet"
                    events.append(SourceEvent(
                        source_type="dart_api_document",
                        metric_key=metric_key,
                        event_type=event_type,
                        title=event_title,
                        date=str(item.get("rcept_dt") or ""),
                        rcept_no=rcept_no,
                        report_nm=report_nm,
                        official_url=f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcept_no}",
                        snippet=sn["snippet"],
                        matched_keywords=hits or [sn["keyword"]],
                        authority_score=SOURCE_AUTHORITY_SCORE["dart_api_document"],
                        risk_level=risk_level,
                        event_scope=_infer_event_scope(sn["snippet"], event_type=event_type),
                        raw={"source_ref": _build_dart_source_ref(item), "keyword": sn["keyword"]},
                    ))
            doc_status.append({"rcept_no": rcept_no, "report_nm": report_nm, "status": "text_extracted", "text_chars": len(text)})
        except Exception as exc:
            doc_status.append({"rcept_no": rcept_no, "report_nm": report_nm, "status": "document_fetch_failed", "error": str(exc)[:300]})
        time.sleep(client.sleep_sec)

    meta = {
        "corp_code": corp_code,
        "company": company,
        "stock_code": stock_code,
        "disclosure_rows_count": len(raw_rows),
        "used_disclosure_rows_count": len(rows),
        "document_candidates_count": len(doc_candidates),
        "document_selection_stats": doc_selection_stats,
        "document_status": doc_status,
    }
    return events, source_refs, meta


def _warning_csv_candidates(explicit: str | None = None) -> list[Path]:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    candidates.extend([
        DATA_DIR / "_global_common" / "warning_data.csv",
        DATA_DIR / "_global_common" / "투자경고종목.csv",
        DATA_DIR / "finance_data" / "warning_data" / "warning_data.csv",
        DATA_DIR / "투자경고종목.csv",
    ])
    seen: set[str] = set()
    out: list[Path] = []
    for path in candidates:
        key = str(path.resolve()) if path.is_absolute() else str(path)
        if key not in seen:
            seen.add(key)
            out.append(path)
    return out


def _collect_local_warning_events(*, company: str, stock_code: str, warning_csv: str | None = None) -> tuple[list[SourceEvent], list[dict[str, Any]], dict[str, Any]]:
    events: list[SourceEvent] = []
    refs: list[dict[str, Any]] = []
    meta = {"status": "not_found", "path": None, "matched_rows": 0}
    stock = _normalize_stock_code(stock_code)
    for path in _warning_csv_candidates(warning_csv):
        if not path.exists():
            continue
        try:
            df = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
        except UnicodeDecodeError:
            df = pd.read_csv(path, dtype=str, encoding="cp949")
        except Exception as exc:
            meta = {"status": "read_failed", "path": str(path), "error": str(exc)}
            continue
        cols = {c.strip(): c for c in df.columns}
        name_col = cols.get("회사명") or cols.get("종목명") or cols.get("company") or cols.get("company_name")
        code_col = cols.get("종목코드") or cols.get("stock_code") or cols.get("code")
        type_col = cols.get("구분") or cols.get("종목구분") or cols.get("warning_type") or cols.get("type")
        start_col = cols.get("지정일") or cols.get("일자") or cols.get("date") or cols.get("start_date")
        end_col = cols.get("해제일") or cols.get("end_date")
        note_col = cols.get("비고") or cols.get("note") or cols.get("reason")
        if not (name_col or code_col):
            continue
        matched = pd.DataFrame()
        if code_col and stock:
            tmp = df[df[code_col].map(_normalize_stock_code) == stock]
            matched = pd.concat([matched, tmp], ignore_index=True)
        if name_col and company:
            tmp = df[df[name_col].astype(str).str.contains(re.escape(company), na=False, regex=True)]
            matched = pd.concat([matched, tmp], ignore_index=True)
        if matched.empty:
            meta = {"status": "verified_no_match", "path": str(path), "matched_rows": 0}
            refs.append({"source_type": "local_warning_csv", "path": _to_rel(path), "status": "verified_no_match"})
            continue
        matched = matched.drop_duplicates()
        for _, row in matched.iterrows():
            wtype = str(row.get(type_col, "") if type_col else "").strip()
            date = str(row.get(start_col, "") if start_col else "").strip()
            end = str(row.get(end_col, "") if end_col else "").strip()
            note = str(row.get(note_col, "") if note_col else "").strip()
            title = " / ".join([x for x in [wtype, note] if x]) or "KIND warning CSV matched"
            hits = _keyword_hits(" ".join([wtype, note]), TEXT_KEYWORD_BUCKETS["trading_halt_warning"])
            events.append(SourceEvent(
                source_type="local_warning_csv",
                metric_key="trading_halt_warning",
                event_type="local_warning_csv_row",
                title=title,
                date=date,
                snippet=f"지정일={date}; 해제일={end}; 구분={wtype}; 비고={note}",
                matched_keywords=hits,
                authority_score=SOURCE_AUTHORITY_SCORE["local_warning_csv"],
                risk_level=_classify_event_risk("trading_halt_warning", " ".join([wtype, note]), hits or [wtype], event_type="local_warning_csv_row"),
                event_scope=_infer_event_scope(" ".join([wtype, note]), event_type="local_warning_csv_row"),
                raw={"path": _to_rel(path), "row": {str(k): str(v) for k, v in row.items()}},
            ))
        meta = {"status": "matched", "path": str(path), "matched_rows": len(matched)}
        refs.append({"source_type": "local_warning_csv", "path": _to_rel(path), "status": "matched", "matched_rows": len(matched)})
        break
    return events, refs, meta


def _fetch_kind_source_refs(*, fetch_pages: bool, timeout: int = 15) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    refs = []
    status_rows = []
    for src in KIND_SOURCE_REFS:
        row = dict(src)
        row["fetch_status"] = "source_ref_only"
        row["extraction_level"] = "source_ref_only"
        row["authority_score"] = SOURCE_AUTHORITY_SCORE["source_ref_only"]
        if fetch_pages:
            try:
                resp = requests.get(src["official_url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=timeout)
                resp.raise_for_status()
                resp.encoding = resp.encoding or "euc-kr"
                text = _plain_text_from_xml(resp.text)
                kw = sorted(set(sum([TEXT_KEYWORD_BUCKETS.get(k, []) for k in src.get("risk_metrics", [])], [])))
                snippets = _snippets(text, kw, limit=5)
                row["fetch_status"] = "success"
                row["extraction_level"] = "page_text_snippets" if snippets else "page_loaded_no_keyword_snippet"
                row["page_snippets"] = snippets
                row["authority_score"] = SOURCE_AUTHORITY_SCORE["kind_public_page"]
            except Exception as exc:
                row["fetch_status"] = "failed"
                row["error"] = str(exc)[:300]
        refs.append(row)
        status_rows.append({"reference_name": row.get("reference_name"), "fetch_status": row.get("fetch_status"), "extraction_level": row.get("extraction_level")})
    meta = {"target_count": len(KIND_SOURCE_REFS), "fetch_pages": fetch_pages, "status_rows": status_rows}
    return refs, meta



# -----------------------------------------------------------------------------
# KIND/KRX dynamic table collection
# -----------------------------------------------------------------------------


def _coerce_path_list(paths: Sequence[str] | str | None) -> list[str]:
    if not paths:
        return []
    if isinstance(paths, str):
        parts = re.split(r"[;,]", paths)
    else:
        parts = []
        for item in paths:
            parts.extend(re.split(r"[;,]", str(item)))
    return [p.strip().strip('"') for p in parts if p and p.strip()]


def _discover_kind_dynamic_files(kind_dynamic_files: Sequence[str] | str | None = None, kind_dynamic_dir: str | None = None) -> list[Path]:
    """KIND/거래소 동적 테이블에서 내려받은 CSV/XLS/XLSX 후보를 찾는다."""
    found: list[Path] = []
    for raw in _coerce_path_list(kind_dynamic_files):
        path = Path(raw)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        if path.exists() and path.is_file():
            found.append(path)
    scan_dirs: list[Path] = []
    if kind_dynamic_dir:
        p = Path(kind_dynamic_dir)
        scan_dirs.append(p if p.is_absolute() else PROJECT_ROOT / p)
    scan_dirs.extend(KIND_DYNAMIC_SCAN_DIRS)
    for directory in scan_dirs:
        if not directory.exists() or not directory.is_dir():
            continue
        for pattern in KIND_DYNAMIC_FILE_PATTERNS:
            found.extend(directory.glob(pattern))
    dedup: list[Path] = []
    seen: set[str] = set()
    for path in found:
        try:
            key = str(path.resolve())
        except Exception:
            key = str(path)
        if key not in seen and path.exists():
            seen.add(key)
            dedup.append(path)
    return dedup


def _read_kind_table_file(path: Path) -> list[pd.DataFrame]:
    """KIND Excel/CSV를 최대한 보수적으로 읽는다.

    KIND의 EXCEL 버튼은 실제 xls가 아니라 HTML table을 xls 확장자로
    내려주는 경우가 있어 read_excel 실패 시 read_html로 fallback한다.
    """
    suffix = path.suffix.lower()
    frames: list[pd.DataFrame] = []
    try:
        if suffix == ".csv":
            for enc in ["utf-8-sig", "cp949", "euc-kr", "utf-8"]:
                try:
                    df = pd.read_csv(path, dtype=str, encoding=enc)
                    frames.append(df)
                    return frames
                except Exception:
                    continue
        elif suffix in {".xlsx", ".xlsm"}:
            frames.append(pd.read_excel(path, dtype=str))
            return frames
        elif suffix == ".xls":
            try:
                frames.append(pd.read_excel(path, dtype=str))
                return frames
            except Exception:
                raw = path.read_bytes()
                for enc in ["cp949", "euc-kr", "utf-8", "utf-8-sig"]:
                    try:
                        tables = pd.read_html(StringIO(raw.decode(enc, errors="ignore")))
                        frames.extend([t.astype(str) for t in tables])
                        return frames
                    except Exception:
                        continue
    except Exception:
        pass
    return frames


def _normalize_col_name(name: Any) -> str:
    return re.sub(r"\s+", "", str(name or "").strip().lower())


def _row_text(row: pd.Series) -> str:
    parts = []
    for key, value in row.items():
        if pd.isna(value):
            continue
        text = str(value).strip()
        if not text or text.lower() == "nan":
            continue
        parts.append(f"{key}={text}")
    return " ; ".join(parts)


def _kind_row_matches_company(row: pd.Series, *, company: str, stock_code: str) -> bool:
    """KIND/KRX 동적 테이블 행을 기업과 매칭한다.

    v1.7부터 부분 문자열 매칭을 금지한다. 예: `테스`가 `두산테스나`에
    포함되어도 같은 회사가 아니다. 종목코드 완전일치 또는 회사명/종목명
    완전일치만 matched로 인정한다.
    """
    stock = _normalize_stock_code(stock_code)
    company_compact = _compact_text(company)

    code_cols = []
    name_cols = []
    for col, value in row.items():
        coln = _normalize_col_name(col)
        val = str(value or "").strip()
        if not val or val.lower() == "nan":
            continue
        if any(key in coln for key in ["종목코드", "단축코드", "stockcode", "stock_code", "code", "ticker"]):
            code_cols.append(val)
        if any(key in coln for key in ["회사명", "종목명", "corpname", "company", "name"]):
            name_cols.append(val)

    # 종목코드 컬럼이 있으면 6자리 정규화 후 완전일치만 허용한다.
    if stock:
        for val in code_cols:
            if _normalize_stock_code(val) == stock:
                return True

    # 회사명/종목명 컬럼도 완전일치만 허용한다. 부분 문자열 매칭 금지.
    if company_compact:
        for val in name_cols:
            if _compact_text(val) == company_compact:
                return True

    # 코드/회사명 컬럼이 없는 자유 텍스트 파일은 오탐 위험이 높아 자동 matched 처리하지 않는다.
    return False

def _infer_kind_metric_from_text(text: str, path_hint: str = "") -> str | None:
    raw = f"{text} {path_hint}"
    compact = _compact_text(raw)
    if _contains_any(compact, [_compact_text(x) for x in ["불성실공시법인지정", "불성실공시", "공시불이행", "공시번복", "공시변경"]]):
        return "unfaithful_disclosure"
    if _contains_any(compact, [_compact_text(x) for x in ["매매거래정지", "거래정지", "관리종목", "투자주의환기", "투자주의", "투자경고", "투자위험", "상장폐지"]]):
        return "trading_halt_warning"
    if _contains_any(compact, [_compact_text(x) for x in ["제재금", "벌점", "과징금", "과태료", "행정처분", "시정명령"]]):
        return "sanction"
    return None


def _kind_event_date(row: pd.Series) -> str | None:
    for col, value in row.items():
        coln = _normalize_col_name(col)
        if any(key in coln for key in ["일자", "일", "지정일", "공시일", "발생일", "date", "dt"]):
            text = str(value or "").strip()
            digits = re.sub(r"\D", "", text)
            if len(digits) >= 8:
                return digits[:8]
            if text:
                return text
    return None


def _kind_event_title(row: pd.Series, metric_key: str) -> str:
    priority_cols = ["제목", "공시제목", "보고서명", "구분", "유형", "조치내용", "사유", "비고", "종목명", "회사명"]
    values: list[str] = []
    for wanted in priority_cols:
        for col, value in row.items():
            if wanted in str(col):
                text = str(value or "").strip()
                if text and text.lower() != "nan" and text not in values:
                    values.append(text)
    if values:
        return " / ".join(values[:3])
    return f"KIND dynamic table matched: {metric_key}"


def _collect_kind_dynamic_from_files(
    *,
    company: str,
    stock_code: str,
    files: Sequence[Path],
) -> tuple[list[SourceEvent], list[dict[str, Any]], dict[str, Any]]:
    events: list[SourceEvent] = []
    refs: list[dict[str, Any]] = []
    table_count = 0
    row_count = 0
    matched_rows = 0
    errors: list[dict[str, Any]] = []
    for path in files:
        frames = _read_kind_table_file(path)
        if not frames:
            errors.append({"path": _to_rel(path), "error": "table_read_failed"})
            refs.append({"source_type": "kind_dynamic_table", "path": _to_rel(path), "status": "read_failed"})
            continue
        file_matched = 0
        for table_idx, df in enumerate(frames):
            if df is None or df.empty:
                continue
            table_count += 1
            df = df.fillna("")
            row_count += len(df)
            for _, row in df.iterrows():
                if not _kind_row_matches_company(row, company=company, stock_code=stock_code):
                    continue
                text = _row_text(row)
                metric_key = _infer_kind_metric_from_text(text, path.name)
                if not metric_key:
                    metric_key = "trading_halt_warning" if any(k in path.name for k in ["투자", "거래", "관리"]) else "unfaithful_disclosure"
                keywords = _keyword_hits(text, TEXT_KEYWORD_BUCKETS.get(metric_key, []))
                events.append(SourceEvent(
                    source_type="kind_dynamic_table",
                    metric_key=metric_key,
                    event_type="kind_dynamic_table_row",
                    title=_kind_event_title(row, metric_key),
                    date=_kind_event_date(row),
                    official_url=None,
                    snippet=text[:1200],
                    matched_keywords=keywords,
                    authority_score=SOURCE_AUTHORITY_SCORE["kind_dynamic_table"],
                    risk_level=_classify_event_risk(metric_key, text, keywords, event_type="kind_dynamic_table_row"),
                    event_scope=_infer_event_scope(text, event_type="kind_dynamic_table_row"),
                    raw={"path": _to_rel(path), "table_index": table_idx, "row": {str(k): str(v) for k, v in row.items()}},
                ))
                file_matched += 1
                matched_rows += 1
        refs.append({
            "source_type": "kind_dynamic_table",
            "path": _to_rel(path),
            "status": "matched" if file_matched else "verified_no_match",
            "matched_rows": file_matched,
            "table_count": len(frames),
        })
    status = "matched" if matched_rows else ("verified_no_match" if table_count else "no_table_loaded")
    meta = {"status": status, "mode": "files", "file_count": len(files), "table_count": table_count, "row_count": row_count, "matched_rows": matched_rows, "errors": errors[:10]}
    return events, refs, meta


def _latest_downloaded_files(download_dir: Path, since_ts: float) -> list[Path]:
    if not download_dir.exists():
        return []
    candidates = []
    for path in download_dir.iterdir():
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".csv", ".xls", ".xlsx", ".xlsm"}:
            continue
        try:
            if path.stat().st_mtime >= since_ts:
                candidates.append(path)
        except Exception:
            continue
    return sorted(candidates, key=lambda p: p.stat().st_mtime, reverse=True)


def _try_kind_selenium_downloads(
    *,
    company: str,
    stock_code: str,
    start_date: str,
    end_date: str,
    download_dir: str | None,
    headless: bool = True,
    timeout: int = 25,
    browser: str = "auto",
) -> tuple[list[Path], dict[str, Any]]:
    try:
        from selenium import webdriver  # type: ignore
        from selenium.webdriver.common.by import By  # type: ignore
    except Exception as exc:
        return [], {"status": "selenium_unavailable", "error": str(exc)[:300]}

    dl_dir = Path(download_dir) if download_dir else (DATA_DIR / "_global_common" / "kind_dynamic" / "downloads")
    if not dl_dir.is_absolute():
        dl_dir = PROJECT_ROOT / dl_dir
    dl_dir.mkdir(parents=True, exist_ok=True)

    prefs = {
        "download.default_directory": str(dl_dir.resolve()),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
    }

    def _build_chrome_options() -> Any:
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--window-size=1400,1000")
        options.add_experimental_option("prefs", prefs)
        return options

    def _build_edge_options() -> Any:
        options = webdriver.EdgeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--window-size=1400,1000")
        try:
            options.add_experimental_option("prefs", prefs)
        except Exception:
            pass
        return options

    def _start_driver() -> tuple[Any | None, dict[str, Any]]:
        requested = (browser or os.getenv("KIND_SELENIUM_BROWSER", "auto")).lower().strip()
        candidates = [requested] if requested in {"chrome", "edge"} else ["chrome", "edge"]
        attempts: list[dict[str, Any]] = []

        for candidate in candidates:
            if candidate == "chrome":
                try:
                    drv = webdriver.Chrome(options=_build_chrome_options())
                    attempts.append({"browser": "chrome", "method": "selenium_manager", "status": "success"})
                    return drv, {"browser": "chrome", "method": "selenium_manager", "attempts": attempts}
                except Exception as exc:
                    attempts.append({"browser": "chrome", "method": "selenium_manager", "status": "failed", "error": str(exc)[:500]})
                try:
                    from selenium.webdriver.chrome.service import Service as ChromeService  # type: ignore
                    from webdriver_manager.chrome import ChromeDriverManager  # type: ignore
                    drv = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=_build_chrome_options())
                    attempts.append({"browser": "chrome", "method": "webdriver_manager", "status": "success"})
                    return drv, {"browser": "chrome", "method": "webdriver_manager", "attempts": attempts}
                except Exception as exc:
                    attempts.append({"browser": "chrome", "method": "webdriver_manager", "status": "failed", "error": str(exc)[:500]})

            if candidate == "edge":
                try:
                    drv = webdriver.Edge(options=_build_edge_options())
                    attempts.append({"browser": "edge", "method": "selenium_manager", "status": "success"})
                    return drv, {"browser": "edge", "method": "selenium_manager", "attempts": attempts}
                except Exception as exc:
                    attempts.append({"browser": "edge", "method": "selenium_manager", "status": "failed", "error": str(exc)[:500]})
                try:
                    from selenium.webdriver.edge.service import Service as EdgeService  # type: ignore
                    from webdriver_manager.microsoft import EdgeChromiumDriverManager  # type: ignore
                    drv = webdriver.Edge(service=EdgeService(EdgeChromiumDriverManager().install()), options=_build_edge_options())
                    attempts.append({"browser": "edge", "method": "webdriver_manager", "status": "success"})
                    return drv, {"browser": "edge", "method": "webdriver_manager", "attempts": attempts}
                except Exception as exc:
                    attempts.append({"browser": "edge", "method": "webdriver_manager", "status": "failed", "error": str(exc)[:500]})

        return None, {"browser": requested, "method": "all_failed", "attempts": attempts}

    driver = None
    driver_meta: dict[str, Any] = {}
    status_rows: list[dict[str, Any]] = []
    downloaded: list[Path] = []
    try:
        driver, driver_meta = _start_driver()
        if driver is None:
            return [], {"status": "failed", "error": "Unable to start Chrome/Edge WebDriver", "driver": driver_meta, "status_rows": status_rows}
        for target in KIND_DYNAMIC_TARGETS:
            before = time.time()
            row: dict[str, Any] = {"reference_name": target["reference_name"], "url": target["official_url"], "status": "started"}
            try:
                driver.get(target["official_url"])
                time.sleep(1.5)
                script = """
                const startDate = arguments[0], endDate = arguments[1], company = arguments[2], stock = arguments[3];
                const inputs = Array.from(document.querySelectorAll('input'));
                function setVal(el, val) { try { el.focus(); el.value = val; el.dispatchEvent(new Event('input', {bubbles:true})); el.dispatchEvent(new Event('change', {bubbles:true})); } catch(e) {} }
                for (const el of inputs) {
                  const key = ((el.name||'') + ' ' + (el.id||'') + ' ' + (el.title||'') + ' ' + (el.placeholder||'') + ' ' + (el.className||'')).toLowerCase();
                  if (key.includes('from') || key.includes('start') || key.includes('begin') || key.includes('strt') || key.includes('시작')) setVal(el, startDate);
                  if (key.includes('to') || key.includes('end') || key.includes('종료')) setVal(el, endDate);
                  if (key.includes('company') || key.includes('corp') || key.includes('comnm') || key.includes('회사') || key.includes('종목명') || key.includes('searchvalue')) setVal(el, company);
                  if (key.includes('code') || key.includes('isu') || key.includes('종목코드')) setVal(el, stock);
                }
                return inputs.length;
                """
                driver.execute_script(script, start_date, end_date, company, stock_code)
                time.sleep(0.5)
                clicked_search = False
                for xpath in [
                    "//a[contains(normalize-space(.), '검색')]",
                    "//button[contains(normalize-space(.), '검색')]",
                    "//input[contains(@value, '검색')]",
                    "//*[contains(@onclick, 'search') or contains(@onclick, 'Search')][self::a or self::button or self::input]",
                ]:
                    try:
                        elem = driver.find_element(By.XPATH, xpath)
                        driver.execute_script("arguments[0].click();", elem)
                        clicked_search = True
                        break
                    except Exception:
                        continue
                time.sleep(2.0)
                clicked_excel = False
                for xpath in [
                    "//a[contains(translate(normalize-space(.), 'excel', 'EXCEL'), 'EXCEL')]",
                    "//button[contains(translate(normalize-space(.), 'excel', 'EXCEL'), 'EXCEL')]",
                    "//input[contains(translate(@value, 'excel', 'EXCEL'), 'EXCEL')]",
                    "//*[contains(translate(@onclick, 'excel', 'EXCEL'), 'EXCEL')][self::a or self::button or self::input]",
                    "//*[contains(@class, 'excel') or contains(@class, 'xls')][self::a or self::button or self::input]",
                ]:
                    try:
                        elem = driver.find_element(By.XPATH, xpath)
                        driver.execute_script("arguments[0].click();", elem)
                        clicked_excel = True
                        break
                    except Exception:
                        continue
                time.sleep(3.0)
                new_files = _latest_downloaded_files(dl_dir, before)
                downloaded.extend(new_files)
                if not new_files:
                    try:
                        tables = pd.read_html(StringIO(driver.page_source))
                        if tables:
                            html_path = dl_dir / f"kind_dynamic_{target['target_key']}_{stock_code or company}_{int(time.time())}.xls"
                            html_path.write_text(driver.page_source, encoding="utf-8")
                            downloaded.append(html_path)
                    except Exception:
                        pass
                row.update({"status": "success", "clicked_search": clicked_search, "clicked_excel": clicked_excel, "downloaded_files": [_to_rel(p) for p in _latest_downloaded_files(dl_dir, before)]})
            except Exception as exc:
                row.update({"status": "failed", "error": str(exc)[:500]})
            status_rows.append(row)
        dedup: list[Path] = []
        seen: set[str] = set()
        for path in downloaded:
            key = str(path.resolve())
            if key not in seen and path.exists():
                seen.add(key)
                dedup.append(path)
        return dedup, {"status": "success", "download_dir": str(dl_dir), "downloaded_file_count": len(dedup), "driver": driver_meta, "status_rows": status_rows}
    except Exception as exc:
        return downloaded, {"status": "failed", "error": str(exc)[:500], "driver": driver_meta, "status_rows": status_rows}
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass


def _collect_kind_dynamic_events(
    *,
    company: str,
    stock_code: str,
    start_date: str,
    end_date: str,
    fetch_kind_dynamic: bool,
    kind_dynamic_mode: str = "auto",
    kind_dynamic_files: Sequence[str] | str | None = None,
    kind_dynamic_dir: str | None = None,
    kind_download_dir: str | None = None,
    kind_headless: bool = True,
    kind_selenium_browser: str = "auto",
) -> tuple[list[SourceEvent], list[dict[str, Any]], dict[str, Any]]:
    if not fetch_kind_dynamic:
        return [], [], {"status": "not_run", "enabled": False}
    mode = (kind_dynamic_mode or "auto").lower().strip()
    base_files = _discover_kind_dynamic_files(kind_dynamic_files, kind_dynamic_dir)
    selenium_meta: dict[str, Any] = {"status": "not_run"}
    selenium_files: list[Path] = []
    if mode in {"auto", "selenium"}:
        selenium_files, selenium_meta = _try_kind_selenium_downloads(
            company=company,
            stock_code=stock_code,
            start_date=start_date,
            end_date=end_date,
            download_dir=kind_download_dir,
            headless=kind_headless,
            browser=kind_selenium_browser,
        )
    all_files = []
    seen: set[str] = set()
    for path in [*base_files, *selenium_files]:
        try:
            key = str(path.resolve())
        except Exception:
            key = str(path)
        if key not in seen and path.exists():
            seen.add(key)
            all_files.append(path)
    events, refs, file_meta = _collect_kind_dynamic_from_files(company=company, stock_code=stock_code, files=all_files)
    if file_meta.get("matched_rows", 0):
        status = "matched"
    elif all_files and file_meta.get("table_count", 0):
        status = "verified_no_match"
    elif selenium_meta.get("status") == "selenium_unavailable":
        status = "selenium_unavailable"
    elif selenium_meta.get("status") == "failed":
        status = "failed"
    else:
        status = "no_dynamic_table_file"
    meta = {"enabled": True, "status": status, "mode": mode, "local_candidate_file_count": len(base_files), "selenium": selenium_meta, **file_meta}
    return events, refs, meta


# -----------------------------------------------------------------------------
# Collection quality checks
# -----------------------------------------------------------------------------


def _build_quality_checks(collection_status: dict[str, Any], metrics: list[dict[str, Any]]) -> dict[str, Any]:
    dart = collection_status.get("dart") or {}
    metric_map = {str(m.get("name")): m for m in metrics}
    text_extracted_docs = [d for d in dart.get("document_status", []) if d.get("status") == "text_extracted"]
    sanction = metric_map.get("sanction") or {}
    unfaithful = metric_map.get("unfaithful_disclosure") or {}
    trading = metric_map.get("trading_halt_warning") or {}
    kind_dynamic = collection_status.get("kind_dynamic") or {}
    restatement = metric_map.get("restatement_correction_events") or {}
    icw = metric_map.get("internal_control_weakness_events") or {}

    def status(ok: bool, ok_label: str = "정상", fail_label: str = "확인필요") -> str:
        return ok_label if ok else fail_label

    return {
        "overall_collection_pipeline": {
            "status": status(dart.get("status") == "success"),
            "basis": "DART status가 success이면 corp_code, 공시목록, 본문 후보 수집이 연결된 상태로 본다.",
        },
        "dart_corp_code_mapping": {
            "status": status(bool(dart.get("corp_code") and (dart.get("corp_code_resolution") or {}).get("lookup_status") == "success")),
            "corp_code": dart.get("corp_code"),
            "resolved_corp_code": (dart.get("corp_code_resolution") or {}).get("resolved_corp_code"),
        },
        "dart_disclosure_list_collection": {
            "status": status(int(dart.get("used_disclosure_rows_count") or 0) > 0),
            "used_disclosure_rows_count": dart.get("used_disclosure_rows_count"),
            "disclosure_rows_count": dart.get("disclosure_rows_count"),
        },
        "dart_document_text_extraction": {
            "status": status(len(text_extracted_docs) > 0),
            "text_extracted_document_count": len(text_extracted_docs),
            "selected_document_count": (dart.get("document_selection_stats") or {}).get("selected_document_count"),
        },
        "risk_source_ref_collection": {
            "status": status(any(not bool((metric_map.get(k) or {}).get("missing")) for k in ["audit_opinion", "going_concern", "litigation", "sanction", "financing_overhang_events", "restatement_correction_events", "internal_control_weakness_events"])),
            "covered_metrics": [k for k in ["audit_opinion", "going_concern", "litigation", "sanction", "financing_overhang_events", "restatement_correction_events", "internal_control_weakness_events"] if not bool((metric_map.get(k) or {}).get("missing"))],
            "note": "감사의견/계속기업/소송/제재/희석 이벤트/정정공시/내부회계 실제 취약점 source_ref 또는 본문 watch snippet 수집 여부",
        },
        "restatement_correction_event_collection": {
            "status": "정상_정보품질_정정공시_evidence_확인" if not bool(restatement.get("missing")) else "정상_정정공시_직접_evidence_미검출",
            "value": restatement.get("value"),
            "risk_label": restatement.get("risk_label"),
            "hard_gate_count": restatement.get("hard_gate_count"),
            "elevated_count": restatement.get("elevated_count"),
            "note": "재무제표 재작성·정정공시는 내부통제 취약점 및 정보불확실성 연구에 따라 별도 정보품질 리스크로 수집한다. 단순 첨부/표기 정정은 watch로 제한하고, 재무제표·감사보고서·정기보고서·주요사항보고서 핵심 조건 정정은 elevated로 분류한다.",
        },
        "internal_control_weakness_event_collection": {
            "status": "정상_내부회계_실제취약점_evidence_확인" if not bool(icw.get("missing")) else "정상_내부회계_실제취약점_직접_evidence_미검출",
            "value": icw.get("value"),
            "risk_label": icw.get("risk_label"),
            "hard_gate_count": icw.get("hard_gate_count"),
            "elevated_count": icw.get("elevated_count"),
            "note": "내부회계관리제도 실제 취약점은 재무보고 부정위험·주가 급락위험·정보불확실성 연구에 따라 별도 정보품질 리스크로 수집한다. 비적정 등 여부 미해당/-/미기재 같은 표준 확인 문구는 watch로 제한하고, 실제 비적정·중대한 취약점·유의적 미비점만 elevated로 분류한다. hard_gate는 만들지 않는다.",
        },
        "unfaithful_disclosure_direct_evidence": {
            "status": "정상_직접_evidence_미검출" if bool(unfaithful.get("missing")) else "직접_evidence_확인",
            "value": unfaithful.get("value"),
            "interpretation": unfaithful.get("interpretation"),
        },
        "trading_halt_warning_direct_evidence": {
            "status": "정상_직접_evidence_미검출" if bool(trading.get("missing")) else "직접_evidence_확인",
            "value": trading.get("value"),
            "interpretation": trading.get("interpretation"),
        },
        "kind_dynamic_table_collection": {
            "status": (
                "정상_동적테이블_직접_evidence_확인" if kind_dynamic.get("status") == "matched"
                else "정상_동적테이블_행단위_검증_verified_no_match" if kind_dynamic.get("status") == "verified_no_match"
                else "미실행" if kind_dynamic.get("status") in {None, "not_run"}
                else "확인필요"
            ),
            "kind_dynamic_status": kind_dynamic.get("status"),
            "matched_rows": kind_dynamic.get("matched_rows"),
            "file_count": kind_dynamic.get("file_count"),
            "table_count": kind_dynamic.get("table_count"),
            "note": "KIND/KRX 동적 테이블 Excel/CSV 또는 Selenium 다운로드 결과를 종목코드·회사명 기준으로 행 단위 매칭한다.",
        },
        "sanction_actual_case_filter": {
            "status": "정상_섹션제목은_watch_처리" if int(sanction.get("elevated_count") or 0) == 0 and int(sanction.get("hard_gate_count") or 0) == 0 else "실제_제재_evidence_재검증필요",
            "value": sanction.get("value"),
            "risk_label": sanction.get("risk_label"),
            "hard_gate_count": sanction.get("hard_gate_count"),
            "elevated_count": sanction.get("elevated_count"),
            "note": "제재 등과 관련된 사항 같은 목차/섹션 제목은 caution으로 올리지 않고 watch/neutral로만 기록한다.",
        },
        "audit_internal_control_standard_phrase_filter": {
            "status": "정상_표준문구는_watch_처리",
            "note": "내부회계관리제도 비적정 등 여부가 미해당/미기재/-로 표시되는 표준 문구는 key_risks에 올리지 않고 watch로만 기록한다. 실제 비적정·중대한 취약점·유의적 미비점 문구가 있을 때만 elevated로 분류한다.",
        },
        "regular_disclosure_noise_filter": {
            "status": "정상_정기공시_단어내부오탐_watch처리",
            "note": "v1.11부터 지급수단별ㆍ지급기간별 지급금액 및 분쟁조정기구 공시는 실제 소송·분쟁 사건이 아니므로 watch로 제한한다. 유무기소재/무기소재/소재LAB장처럼 단어 내부에 포함된 '기소'도 실제 형사기소 문맥이 없으면 watch로 처리한다.",
        },
        "hard_gate_precision_filter": {
            "status": "정상_기술적거래정지_확정사건분리",
            "note": "v1.13 기준 hard_gate는 모회사 직접 횡령·배임혐의발생, 모회사 직접 영업정지, 국내 상장폐지/상장적격성 실질심사, 관리종목 지정, 불성실공시법인지정 확정, 실제 변형의견/계속기업 불확실성에 한정한다. 액면분할·무상증자·주식분할/병합·전자등록 변경·단일판매공급계약 관련 거래정지, 지정예고, 종속회사/자회사/해외시장 주요경영사항, 정기 하도급 공시, 단어 내부 기소 오탐은 hard_gate/elevated에서 제외 또는 완화한다.",
        },
    }


# -----------------------------------------------------------------------------
# Packet building
# -----------------------------------------------------------------------------


def _metric_summary(metric_key: str, events: list[SourceEvent]) -> dict[str, Any]:
    items = [e for e in events if e.metric_key == metric_key]
    hard = [e for e in items if e.risk_level == "hard_gate"]
    elevated = [e for e in items if e.risk_level == "elevated"]
    keywords = sorted({kw for e in items for kw in e.matched_keywords if kw})
    latest_date = max([e.date for e in items if e.date] or [None])
    if hard:
        interpretation = "hard_gate_risk_evidence_found"
        label = "critical"
        signal = -1.0
    elif elevated:
        interpretation = "elevated_risk_evidence_found"
        label = "caution"
        signal = -0.6
    elif items:
        interpretation = "watch_keyword_or_source_ref_found"
        label = "neutral"
        signal = -0.2
    else:
        interpretation = "no_direct_evidence_in_collected_sources"
        label = "insufficient"
        signal = 0.0
    return {
        "name": metric_key,
        "value": len(items),
        "unit": "events_or_snippets",
        "period": latest_date or "collection_window",
        "formula": "count(DART/KIND/local warning events and text snippets matched to this metric)",
        "source_refs": [e.to_dict() for e in items[:10]],
        "missing": len(items) == 0,
        "interpretation": interpretation,
        "risk_label": label,
        "risk_signal": signal,
        "matched_keywords": keywords,
        "hard_gate_count": len(hard),
        "elevated_count": len(elevated),
    }


def _summarize_domain(
    metrics: list[dict[str, Any]],
    *,
    source_refs: list[dict[str, Any]],
    fetch_dart: bool,
    collection_status: dict[str, Any] | None = None,
) -> tuple[str, float, str]:
    hard_count = sum(int(m.get("hard_gate_count") or 0) for m in metrics)
    elevated_count = sum(int(m.get("elevated_count") or 0) for m in metrics)
    event_count = sum(int(m.get("value") or 0) for m in metrics)
    dart_status = ((collection_status or {}).get("dart") or {}).get("status")

    if fetch_dart and dart_status != "success":
        return (
            "insufficient",
            -0.10,
            f"핵심 DART 수집이 완료되지 않아 hard-gate risk 판단을 보류해야 합니다. DART status={dart_status}. 이는 무위험 판단이 아니라 evidence 미수집 상태입니다.",
        )
    if hard_count > 0:
        hard_metrics = [m.get("name") for m in metrics if int(m.get("hard_gate_count") or 0) > 0]
        return "critical", -1.0, f"hard-gate 성격의 risk evidence {hard_count}건이 확인되었습니다({', '.join(hard_metrics)}). Auditor/Chair에서 부결 또는 강한 유보 사유로 재검증해야 합니다."
    if elevated_count > 0:
        elevated_metrics = [m.get("name") for m in metrics if int(m.get("elevated_count") or 0) > 0]
        return "caution", -0.65, f"elevated risk evidence {elevated_count}건이 확인되었습니다({', '.join(elevated_metrics)}). 조건부/유보 판단에서 세부 확인이 필요합니다."
    if event_count > 0:
        return "neutral", -0.25, f"직접 hard gate는 아니지만 risk 관련 source event/snippet {event_count}건이 수집되었습니다."
    if not fetch_dart or not source_refs:
        return "insufficient", 0.0, "DART/KIND 원천이 충분히 수집되지 않아 risk 판단은 보류해야 합니다."
    return "positive", 0.25, "수집된 DART/KIND 범위에서 직접적인 hard-gate risk evidence는 확인되지 않았습니다. 단, 이는 무위험 판단이 아니라 수집 범위 내 미검출입니다."


def _write_events_csv(path: Path, events: list[SourceEvent]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["metric_key", "source_type", "event_type", "title", "date", "rcept_no", "risk_level", "matched_keywords", "official_url", "snippet"])
        writer.writeheader()
        for e in events:
            writer.writerow({
                "metric_key": e.metric_key,
                "source_type": e.source_type,
                "event_type": e.event_type,
                "title": e.title,
                "date": e.date or "",
                "rcept_no": e.rcept_no or "",
                "risk_level": e.risk_level,
                "matched_keywords": ", ".join(e.matched_keywords),
                "official_url": e.official_url or "",
                "snippet": e.snippet or "",
            })


def _render_company_md(packet: dict[str, Any]) -> str:
    lines = [
        f"# Risk Intake Bundle - {packet['company']['name']}",
        "",
        f"- status: {packet['status']}",
        f"- intake_version: {packet['intake_version']}",
        f"- company_dir: {packet['company']['company_dir']}",
        f"- stock_code: {packet['company'].get('stock_code') or ''}",
        f"- collection_window: {packet['collection_window']['start_date']} ~ {packet['collection_window']['end_date']}",
        f"- domain_label_preview: {packet['domain_preview']['domain_label']}",
        f"- domain_signal_preview: {packet['domain_preview']['domain_signal']}",
        "",
        "## Source Location 판단",
    ]
    for target in packet.get("source_map", {}).get("targets", []):
        lines.append(f"### {target['korean_name']} / `{target['metric_key']}`")
        lines.append(f"- source_family: {target['source_family']}")
        for loc in target.get("exact_location", [])[:4]:
            lines.append(f"  - {loc}")
    lines.extend(["", "## Metric Snapshots"])
    for m in packet.get("metric_snapshots", []):
        lines.append(f"### {m['name']}")
        lines.append(f"- value: {m['value']} {m.get('unit','')}")
        lines.append(f"- missing: {m['missing']}")
        lines.append(f"- risk_label: {m.get('risk_label')}")
        lines.append(f"- interpretation: {m.get('interpretation')}")
        kws = ", ".join(m.get("matched_keywords") or [])
        if kws:
            lines.append(f"- matched_keywords: {kws}")
    lines.extend(["", "## Quality Checks"])
    for key, item in (packet.get("quality_checks") or {}).items():
        if isinstance(item, dict):
            lines.append(f"- {key}: {item.get('status')}")
    lines.extend(["", "## Key Findings"])
    for item in packet.get("key_findings", []):
        lines.append(f"- {item}")
    lines.extend(["", "## Data Gaps / Followups"])
    for item in packet.get("required_followups", []):
        lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def run_risk_intake(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    stock_code: str | None = None,
    start_date: str = DEFAULT_START_DATE,
    end_date: str = DEFAULT_END_DATE,
    fetch_dart: bool | None = None,
    fetch_kind_pages: bool = False,
    fetch_kind_dynamic: bool = False,
    kind_dynamic_mode: str = "auto",
    kind_dynamic_files: Sequence[str] | str | None = None,
    kind_dynamic_dir: str | None = None,
    kind_download_dir: str | None = None,
    kind_headless: bool = True,
    warning_csv: str | None = None,
    max_disclosures: int = DEFAULT_MAX_DISCLOSURES,
    max_documents: int = DEFAULT_MAX_DOCUMENTS,
    max_snippets: int = DEFAULT_MAX_SNIPPETS,
    corp_code_cache: str | None = None,
    refresh_corp_code_cache: bool = False,
    **_: Any,
) -> dict[str, Any]:
    _load_dotenv_once()
    field = normalize_field_name(field)
    meta = _resolve_company_meta(company_dir, company=company, stock_code=stock_code, field=field)
    company_dir = meta["company_dir"]
    company = meta["company"]
    stock_code = meta.get("stock_code") or ""
    router_payload, router_path = _find_router_context(field=field, company_dir=company_dir, company=company, stock_code=stock_code)
    upstream_router = _router_summary(router_payload, router_path)
    risk_router_bridge = _build_risk_router_bridge(upstream_router)
    print(f"[Risk Intake] 시작: {company} ({stock_code}) / {company_dir}")
    print(f"[Risk Intake] upstream router: {upstream_router.get('status')} / {upstream_router.get('path')}")
    print(f"[Risk Intake] output_dir={company_agent_dir(company_dir, AGENT_NAME, create=True)}")
    print(f"[Risk Intake] collection_range={start_date} ~ {end_date}")
    api_key = _env_first("DART_API_KEY", "OPENDART_API_KEY", "OPEN_DART_API_KEY")
    if fetch_dart is None:
        fetch_dart = str(os.getenv("RISK_INTAKE_FETCH_DART", "0")).lower() in {"1", "true", "yes", "y", "on"}

    # Safety guard: --fetch-dart was requested but no OpenDART API key is available.
    # Without this guard, a universe run can silently overwrite valid prior bundles with
    # KIND-only/source-ref-only outputs and make every company look insufficient.
    if fetch_dart and not api_key:
        allow_no_dart = str(os.getenv("RISK_INTAKE_ALLOW_NO_DART", "0")).lower() in {"1", "true", "yes", "y", "on"}
        if not allow_no_dart:
            raise RuntimeError(
                "RISK_INTAKE_ABORTED_MISSING_DART_API_KEY: --fetch-dart was requested, "
                "but DART_API_KEY/OPENDART_API_KEY/OPEN_DART_API_KEY is not set. "
                "Set $env:DART_API_KEY before running, or omit --fetch-dart for a deliberate KIND-only run. "
                "This abort prevents overwriting existing full Risk evidence with insufficient outputs."
            )

    events: list[SourceEvent] = []
    source_refs: list[dict[str, Any]] = []
    collection_status: dict[str, Any] = {
        "dart": {"enabled": bool(fetch_dart), "api_key_present": bool(api_key), "status": "not_run"},
        "kind": {"fetch_pages": bool(fetch_kind_pages), "status": "source_ref_only"},
        "kind_dynamic": {"enabled": bool(fetch_kind_dynamic), "status": "not_run"},
        "local_warning_csv": {"status": "not_run"},
    }

    if fetch_dart and api_key:
        try:
            client = RiskDartClient(api_key, corp_code_cache_path=corp_code_cache, refresh_corp_code_cache=refresh_corp_code_cache)
            corp_code = client.find_corp_code(company=company, stock_code=stock_code)
            if corp_code:
                dart_events, dart_refs, dart_meta = _collect_dart_events(
                    client=client,
                    company=company,
                    corp_code=corp_code,
                    stock_code=stock_code,
                    start_date=start_date,
                    end_date=end_date,
                    max_disclosures=max_disclosures,
                    max_documents=max_documents,
                    max_snippets=max_snippets,
                )
                events.extend(dart_events)
                source_refs.extend(dart_refs)
                collection_status["dart"] = {"enabled": True, "api_key_present": True, "status": "success", "corp_code_resolution": client.corp_resolution_log, **dart_meta}
            else:
                collection_status["dart"] = {"enabled": True, "api_key_present": True, "status": "corp_code_not_found", "company": company, "stock_code": stock_code, "corp_code_resolution": client.corp_resolution_log}
        except Exception as exc:
            collection_status["dart"] = {"enabled": True, "api_key_present": True, "status": "failed", "error": str(exc)[:500]}
    elif fetch_dart and not api_key:
        collection_status["dart"] = {"enabled": True, "api_key_present": False, "status": "skipped_no_api_key", "required_env": ["DART_API_KEY", "OPENDART_API_KEY"]}

    warning_events, warning_refs, warning_meta = _collect_local_warning_events(company=company, stock_code=stock_code, warning_csv=warning_csv)
    events.extend(warning_events)
    source_refs.extend(warning_refs)
    collection_status["local_warning_csv"] = warning_meta

    kind_refs, kind_meta = _fetch_kind_source_refs(fetch_pages=fetch_kind_pages)
    source_refs.extend(kind_refs)
    collection_status["kind"] = {"status": "success" if fetch_kind_pages else "source_ref_only", **kind_meta}

    kind_dynamic_events, kind_dynamic_refs, kind_dynamic_meta = _collect_kind_dynamic_events(
        company=company,
        stock_code=stock_code,
        start_date=start_date,
        end_date=end_date,
        fetch_kind_dynamic=fetch_kind_dynamic,
        kind_dynamic_mode=kind_dynamic_mode,
        kind_dynamic_files=kind_dynamic_files,
        kind_dynamic_dir=kind_dynamic_dir,
        kind_download_dir=kind_download_dir,
        kind_headless=kind_headless,
    )
    events.extend(kind_dynamic_events)
    source_refs.extend(kind_dynamic_refs)
    collection_status["kind_dynamic"] = kind_dynamic_meta

    # Metric summary와 domain label 계산 직전 최종 post-filter를 적용한다.
    # 특히 restatement_correction_events의 document_text_snippet 중 /재작성·/정정 전후 조각은
    # core restatement 문맥이 없으면 watch로 강제해 elevated 오탐을 막는다.
    events = _apply_final_event_post_filters(events)

    metric_keys = [target["metric_key"] for target in get_source_map()["targets"]]
    metrics = [_metric_summary(k, events) for k in metric_keys]
    domain_label, domain_signal, summary = _summarize_domain(metrics, source_refs=source_refs, fetch_dart=bool(fetch_dart), collection_status=collection_status)
    quality_checks = _build_quality_checks(collection_status, metrics)

    missing_metrics = [m["name"] for m in metrics if m.get("missing")]
    hard_events = [e.to_dict() for e in events if e.risk_level == "hard_gate"]
    elevated_events = [e.to_dict() for e in events if e.risk_level == "elevated"]
    key_findings = [summary]
    if fetch_dart and collection_status["dart"].get("status") != "success":
        key_findings.append("DART corp_code 매핑 또는 공시 본문 수집이 완료되지 않아 Risk evidence는 미수집 상태로 처리했습니다.")
    if collection_status["dart"].get("status") == "success":
        key_findings.append(
            f"DART 공시 {collection_status['dart'].get('used_disclosure_rows_count', 0)}건을 점검하고 document.xml 후보 {collection_status['dart'].get('document_candidates_count', 0)}건을 본문 snippet 대상으로 사용했습니다."
        )
    if collection_status["local_warning_csv"].get("status") == "matched":
        key_findings.append(f"로컬 KIND warning CSV에서 {collection_status['local_warning_csv'].get('matched_rows', 0)}건이 매칭되었습니다.")
    if collection_status["kind"].get("target_count"):
        key_findings.append(f"KIND/KRX source_ref {collection_status['kind'].get('target_count')}개를 risk source map에 연결했습니다.")
    kd = collection_status.get("kind_dynamic") or {}
    if kd.get("status") == "matched":
        key_findings.append(f"KIND/KRX 동적 테이블에서 회사/종목코드 기준 직접 evidence {kd.get('matched_rows', 0)}건을 확인했습니다.")
    elif kd.get("status") == "verified_no_match":
        key_findings.append("KIND/KRX 동적 테이블을 행 단위로 확인했으며, 불성실공시·거래정지 직접 evidence는 매칭되지 않았습니다.")
    elif fetch_kind_dynamic and kd.get("status") not in {"matched", "verified_no_match"}:
        key_findings.append(f"KIND/KRX 동적 테이블 수집은 {kd.get('status')} 상태입니다. Selenium/Excel 파일 경로를 확인해야 합니다.")
    if quality_checks.get("sanction_actual_case_filter", {}).get("status") == "정상_섹션제목은_watch_처리":
        key_findings.append("제재 항목은 실제 제재 사건과 단순 사업보고서 섹션 제목을 구분해, 섹션 제목만 확인된 경우 watch/neutral로 처리했습니다.")
    if quality_checks.get("audit_internal_control_standard_phrase_filter", {}).get("status") == "정상_표준문구는_watch_처리":
        key_findings.append("내부회계관리제도 항목은 비적정 등 여부가 미해당/미기재/-인 표준 확인 문구를 key_risks에서 제외하고 watch로 처리했습니다.")
    if not bool((next((m for m in metrics if m.get("name") == "restatement_correction_events"), {}) or {}).get("missing")):
        m = next((m for m in metrics if m.get("name") == "restatement_correction_events"), {})
        key_findings.append(f"정정공시·재무제표 재작성 관련 정보품질 이벤트 {m.get('value', 0)}건을 별도 metric으로 수집했습니다. 단순 첨부/표기 정정은 watch, 재무제표·감사·주요사항보고서 핵심 조건 정정은 elevated로 분류합니다.")

    if not bool((next((m for m in metrics if m.get("name") == "internal_control_weakness_events"), {}) or {}).get("missing")):
        m = next((m for m in metrics if m.get("name") == "internal_control_weakness_events"), {})
        key_findings.append(f"내부회계관리제도 실제 취약점 관련 이벤트 {m.get('value', 0)}건을 별도 metric으로 수집했습니다. 표준 확인 문구는 watch, 실제 비적정·중대한 취약점·유의적 미비점은 elevated로 분류합니다.")
    if quality_checks.get("hard_gate_precision_filter", {}).get("status") == "정상_공식기준_hard_gate_허용":
        key_findings.append("hard_gate는 실제 감사의견 변형, 실제 계속기업 불확실성, 실제 횡령·배임/거래정지/불성실공시 등 사건 문맥에 한정하고, 표 헤더·부정 문맥·회계정책 예시는 제외했습니다.")

    required_followups = []
    if not fetch_dart:
        required_followups.append("DART_API_KEY 설정 후 --fetch-dart로 감사보고서/사업보고서/주요사항보고서 본문 snippet을 수집해야 합니다.")
    if fetch_dart and collection_status["dart"].get("status") != "success":
        required_followups.append(f"DART 수집 상태 확인 필요: {collection_status['dart']}")
    if missing_metrics:
        required_followups.append(f"직접 evidence가 없는 risk metric 확인 필요: {', '.join(missing_metrics)}")
    if collection_status["kind"].get("status") == "source_ref_only":
        required_followups.append("KIND public page는 --fetch-kind-pages로 page snippet을 수집할 수 있습니다.")
    kd_status = (collection_status.get("kind_dynamic") or {}).get("status")
    if kd_status in {None, "not_run"}:
        required_followups.append("KIND 동적 테이블은 --fetch-kind-dynamic 또는 --kind-dynamic-file로 행 단위 Excel/CSV 검증을 수행해야 합니다.")
    elif kd_status not in {"matched", "verified_no_match"}:
        required_followups.append(f"KIND 동적 테이블 상태 확인 필요: {collection_status.get('kind_dynamic')}")

    out_dir = company_agent_dir(company_dir, AGENT_NAME, create=True) / "intake"
    out_dir.mkdir(parents=True, exist_ok=True)
    bundle_path = out_dir / "risk_intake_bundle.json"
    md_path = out_dir / "risk_intake_bundle.md"
    events_csv_path = out_dir / "risk_source_events.csv"
    source_map_path = out_dir / "risk_source_map.json"
    manifest_path = out_dir / "risk_intake_manifest.json"

    packet: dict[str, Any] = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "display_name": DISPLAY_NAME,
        "intake_version": RISK_INTAKE_VERSION,
        "status": "RISK_INTAKE_READY",
        "created_at": _now(),
        "company": {
            "name": company,
            "company_dir": company_dir,
            "stock_code": stock_code,
            "ticker": meta.get("ticker"),
            "market": meta.get("market"),
            "field": field,
        },
        "collection_window": {"start_date": start_date, "end_date": end_date},
        "upstream_jb_affiliate_router": upstream_router,
        "risk_router_bridge": risk_router_bridge,
        "decision_label_scope": "risk_intake_evidence_only__approval_labels_reserved_for_auditor_and_chair",
        "source_map": get_source_map(),
        "collection_status": collection_status,
        "quality_checks": quality_checks,
        "source_refs": source_refs,
        "events": [e.to_dict() for e in events],
        "hard_gate_events": hard_events,
        "elevated_events": elevated_events,
        "metric_snapshots": metrics,
        "domain_preview": {
            "domain_label": domain_label,
            "domain_signal": domain_signal,
            "summary": summary,
            "is_final_decision": False,
            "final_decision_owner": "risk_agent/auditor/chair",
        },
        "key_findings": key_findings,
        "key_risks": [e.get("title") for e in hard_events[:5]] + [e.get("title") for e in elevated_events[:5]],
        "required_followups": required_followups,
        "data_gaps": missing_metrics,
        "dma_inputs_preview": {
            "data_coverage": round((len(metrics) - len(missing_metrics)) / max(1, len(metrics)), 4),
            "source_authority_score": round(max([e.authority_score for e in events] + [0.0]), 4),
            "recency_score": 1.0 if events else 0.5 if source_refs else 0.0,
            "conflict_count": 0,
            "missing_critical_count": len(missing_metrics),
        },
        "responsibility_boundary": {
            "collects_company_universe_risk": True,
            "collects_jb_affiliate_own_risk": False,
            "note": "Risk Intake는 30개 반도체 기업의 감사의견·계속기업·소송·제재·불성실공시·거래정지 등 hard-gate 리스크를 수집한다. JB 5개 계열사 자체 리스크는 JB Business Intake의 법령/API·FISIS·공개문서 기준으로 관리한다.",
        },
        "output_files": {
            "bundle_json": _to_rel(bundle_path),
            "bundle_md": _to_rel(md_path),
            "events_csv": _to_rel(events_csv_path),
            "source_map_json": _to_rel(source_map_path),
            "manifest_json": _to_rel(manifest_path),
        },
    }

    manifest = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "intake_version": RISK_INTAKE_VERSION,
        "status": packet["status"],
        "created_at": packet["created_at"],
        "field": field,
        "company": packet["company"],
        "collection_window": packet["collection_window"],
        "upstream_jb_affiliate_router": upstream_router,
        "risk_router_bridge": risk_router_bridge,
        "decision_label_scope": packet["decision_label_scope"],
        "counts": {
            "events": len(packet.get("events", [])),
            "hard_gate_events": len(packet.get("hard_gate_events", [])),
            "elevated_events": len(packet.get("elevated_events", [])),
            "metric_snapshots": len(packet.get("metric_snapshots", [])),
            "source_refs": len(packet.get("source_refs", [])),
            "missing_metrics": len(packet.get("data_gaps", [])),
        },
        "domain_preview": packet.get("domain_preview"),
        "collection_status": packet.get("collection_status"),
        "quality_checks": packet.get("quality_checks"),
        "output_files": packet["output_files"],
    }

    _write_json(bundle_path, packet)
    _write_json(source_map_path, get_source_map())
    _write_events_csv(events_csv_path, events)
    _write_md(md_path, _render_company_md(packet))
    _write_json(manifest_path, manifest)
    print(f"[risk-events] 저장 완료: {events_csv_path}")
    try:
        _df = pd.read_csv(events_csv_path, dtype=str).fillna("")
        print(_df.tail(5))
        print(f"[5 rows x {len(_df.columns)} columns]")
    except Exception as exc:
        print(f"[risk-events] preview skipped: {exc}")
    print(f"[Risk Intake] manifest 저장: {manifest_path}")
    print(f"[Risk Intake] status: {packet['status']}")
    return packet


# -----------------------------------------------------------------------------
# Universe runner
# -----------------------------------------------------------------------------


def _render_universe_md(payload: dict[str, Any]) -> str:
    lines = [
        "# Risk Intake Universe Summary",
        "",
        f"- status: {payload['status']}",
        f"- universe_csv: {payload.get('universe_csv')}",
        f"- company_count: {payload['company_count']}",
        f"- created_at: {payload['created_at']}",
        "",
        "## 정상/주의 요약",
        f"- critical_count: {payload['summary_counts'].get('critical', 0)}",
        f"- caution_count: {payload['summary_counts'].get('caution', 0)}",
        f"- neutral_count: {payload['summary_counts'].get('neutral', 0)}",
        f"- positive_count: {payload['summary_counts'].get('positive', 0)}",
        f"- insufficient_count: {payload['summary_counts'].get('insufficient', 0)}",
        "",
        "## 회사별 결과",
        "| company_dir | company | stock_code | domain_label | domain_signal | events | hard_gate | elevated |",
        "|---|---|---:|---|---:|---:|---:|---:|",
    ]
    for r in payload.get("rows", []):
        lines.append(
            f"| {r.get('company_dir')} | {r.get('company')} | {r.get('stock_code')} | {r.get('domain_label')} | {r.get('domain_signal')} | {r.get('event_count')} | {r.get('hard_gate_count')} | {r.get('elevated_count')} |"
        )
    return "\n".join(lines) + "\n"


def run_risk_intake_universe(
    *,
    universe_csv: str | Path | None = None,
    field: str = "반도체",
    start_date: str = DEFAULT_START_DATE,
    end_date: str = DEFAULT_END_DATE,
    fetch_dart: bool = False,
    fetch_kind_pages: bool = False,
    fetch_kind_dynamic: bool = False,
    kind_dynamic_mode: str = "auto",
    kind_dynamic_files: Sequence[str] | str | None = None,
    kind_dynamic_dir: str | None = None,
    kind_download_dir: str | None = None,
    kind_headless: bool = True,
    warning_csv: str | None = None,
    limit: int | None = None,
    continue_on_error: bool = True,
    max_disclosures: int = DEFAULT_MAX_DISCLOSURES,
    max_documents: int = DEFAULT_MAX_DOCUMENTS,
    max_snippets: int = DEFAULT_MAX_SNIPPETS,
    corp_code_cache: str | None = None,
    refresh_corp_code_cache: bool = False,
) -> dict[str, Any]:
    field = normalize_field_name(field)
    path = Path(universe_csv) if universe_csv else _find_universe_csv(field)
    if path is None or not path.exists():
        raise FileNotFoundError("universe CSV를 찾지 못했습니다. --universe-csv를 지정하세요.")
    companies = _read_universe_csv(path)
    if limit:
        companies = companies[: int(limit)]

    # Universe preflight: fail before writing any summary if DART was requested
    # but the API key is missing. This protects previously collected evidence.
    if fetch_dart:
        api_key = _env_first("DART_API_KEY", "OPENDART_API_KEY", "OPEN_DART_API_KEY")
        allow_no_dart = str(os.getenv("RISK_INTAKE_ALLOW_NO_DART", "0")).lower() in {"1", "true", "yes", "y", "on"}
        if not api_key and not allow_no_dart:
            raise RuntimeError(
                "RISK_INTAKE_UNIVERSE_ABORTED_MISSING_DART_API_KEY: --fetch-dart was requested, "
                "but no OpenDART API key is set. No universe summary was written. "
                "Run `$env:DART_API_KEY=...` and retry."
            )

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for idx, c in enumerate(companies, 1):
        try:
            print(f"[Risk Intake Universe] {idx}/{len(companies)} {c.get('company')} ({c.get('company_dir')})")
            packet = run_risk_intake(
                company_dir=c.get("company_dir") or "",
                company=c.get("company") or "",
                field=field,
                stock_code=c.get("stock_code") or None,
                start_date=start_date,
                end_date=end_date,
                fetch_dart=fetch_dart,
                fetch_kind_pages=fetch_kind_pages,
                fetch_kind_dynamic=fetch_kind_dynamic,
                kind_dynamic_mode=kind_dynamic_mode,
                kind_dynamic_files=kind_dynamic_files,
                kind_dynamic_dir=kind_dynamic_dir,
                kind_download_dir=kind_download_dir,
                kind_headless=kind_headless,
                warning_csv=warning_csv,
                max_disclosures=max_disclosures,
                max_documents=max_documents,
                max_snippets=max_snippets,
                corp_code_cache=corp_code_cache,
                refresh_corp_code_cache=refresh_corp_code_cache,
            )
            rows.append({
                "company_dir": packet["company"]["company_dir"],
                "company": packet["company"]["name"],
                "stock_code": packet["company"].get("stock_code"),
                "domain_label": packet["domain_preview"]["domain_label"],
                "domain_signal": packet["domain_preview"]["domain_signal"],
                "event_count": len(packet.get("events", [])),
                "hard_gate_count": len(packet.get("hard_gate_events", [])),
                "elevated_count": len(packet.get("elevated_events", [])),
                "kind_dynamic_status": (packet.get("collection_status") or {}).get("kind_dynamic", {}).get("status"),
                "kind_dynamic_matched_rows": (packet.get("collection_status") or {}).get("kind_dynamic", {}).get("matched_rows"),
                "bundle_json": packet["output_files"]["bundle_json"],
            })
        except Exception as exc:
            err = {"company_dir": c.get("company_dir"), "company": c.get("company"), "stock_code": c.get("stock_code"), "error": str(exc)}
            errors.append(err)
            print(f"[Risk Intake Universe] error: {err}")
            if not continue_on_error:
                raise

    summary_counts: dict[str, int] = {}
    for r in rows:
        summary_counts[str(r.get("domain_label"))] = summary_counts.get(str(r.get("domain_label")), 0) + 1

    out_dir = field_agent_dir(AGENT_NAME, field=field, create=True)
    out_json = out_dir / "risk_intake_universe_summary.json"
    out_md = out_dir / "risk_intake_universe_summary.md"
    out_csv = out_dir / "risk_intake_universe_summary.csv"
    payload = {
        "agent": AGENT_NAME,
        "intake": INTAKE_NAME,
        "intake_version": RISK_INTAKE_VERSION,
        "status": "RISK_INTAKE_UNIVERSE_READY" if not errors else "RISK_INTAKE_UNIVERSE_PARTIAL",
        "created_at": _now(),
        "field": field,
        "universe_csv": _to_rel(path),
        "company_count": len(companies),
        "success_count": len(rows),
        "error_count": len(errors),
        "summary_counts": summary_counts,
        "rows": rows,
        "errors": errors,
        "source_map": get_source_map(),
        "output_files": {"summary_json": _to_rel(out_json), "summary_md": _to_rel(out_md), "summary_csv": _to_rel(out_csv)},
        "affiliate_scope_decision": {
            "extract_risk_for_5_jb_affiliates": False,
            "reason": "기획안의 Risk Agent 수집항목은 30개 딥테크/반도체 검토대상 기업의 감사의견·계속기업·소송·제재·불성실공시·거래정지이다. 5개 JB 계열사의 자체 건전성·법령·내부통제는 JB Business Intake가 담당하며, Risk Intake는 그 결과를 중복 수집하지 않는다.",
            "how_affiliates_use_risk": "JB금융지주/전북은행/광주은행/JB우리캐피탈/JB자산운용/JB인베스트먼트는 회사별 Risk 결과를 계열사 적합도와 최종 Auditor/Chair 판단의 hard-gate input으로 소비한다.",
        },
    }
    _write_json(out_json, payload)
    _write_md(out_md, _render_universe_md(payload))
    pd.DataFrame(rows).to_csv(out_csv, index=False, encoding="utf-8-sig")
    print(f"[Risk Intake Universe] saved: {out_json}")
    return payload



# -----------------------------------------------------------------------------
# Diagnostics
# -----------------------------------------------------------------------------


def diagnose_corp_code(
    *,
    company_dir: str,
    company: str,
    field: str = "반도체",
    stock_code: str | None = None,
    corp_code_cache: str | None = None,
    refresh_corp_code_cache: bool = False,
) -> dict[str, Any]:
    meta = _resolve_company_meta(company_dir, company=company, stock_code=stock_code, field=field)
    api_key = _env_first("DART_API_KEY", "OPENDART_API_KEY", "OPEN_DART_API_KEY")
    client = RiskDartClient(api_key, corp_code_cache_path=corp_code_cache, refresh_corp_code_cache=refresh_corp_code_cache)
    corp_code = client.find_corp_code(company=meta["company"], stock_code=meta.get("stock_code") or "")
    payload = {
        "diagnostic": "risk_intake_dart_corp_code_resolution",
        "company_dir": meta["company_dir"],
        "company": meta["company"],
        "stock_code": meta.get("stock_code") or "",
        "api_key_present": bool(api_key),
        "oc_masked": _mask_key(api_key),
        "resolved_corp_code": corp_code,
        "resolution_log": client.corp_resolution_log,
        "expected_for_nepes_033640": "00227333" if (meta.get("stock_code") == "033640" or meta.get("company") == "네패스") else None,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return payload

# -----------------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Risk Intake for JB Future Deal Screening AI.")
    parser.add_argument("--company-dir", default="", help="회사 slug. --universe-csv/--run-universe 사용 시 생략 가능")
    parser.add_argument("--company", default="", help="회사명. --universe-csv/--run-universe 사용 시 생략 가능")
    parser.add_argument("--stock-code", default=None)
    parser.add_argument("--diagnose-corp-code", action="store_true", help="DART corp_code 매핑만 진단하고 종료")
    parser.add_argument("--corp-code-cache", default=None, help="DART corp_code CSV/JSON 캐시 경로")
    parser.add_argument("--refresh-corp-code-cache", action="store_true", help="OpenDART corpCode.xml을 새로 받아 corp_code cache를 갱신")
    parser.add_argument("--field", default="반도체")
    parser.add_argument("--start-date", default=DEFAULT_START_DATE, help="YYYYMMDD")
    parser.add_argument("--end-date", default=DEFAULT_END_DATE, help="YYYYMMDD")
    parser.add_argument("--fetch-dart", action="store_true", help="OpenDART list/document.xml 수집 활성화")
    parser.add_argument("--fetch-kind-pages", action="store_true", help="KIND public page text snippet 수집 시도")
    parser.add_argument("--fetch-kind-dynamic", action="store_true", help="KIND/KRX 동적 테이블 Excel/CSV/Selenium 행 단위 수집 시도")
    parser.add_argument("--kind-dynamic-mode", default="auto", choices=["auto", "files", "selenium"], help="KIND 동적 테이블 수집 모드")
    parser.add_argument("--kind-dynamic-file", action="append", default=None, help="사용자가 KIND/KRX에서 내려받은 CSV/XLS/XLSX 파일. 여러 번 지정 가능")
    parser.add_argument("--kind-dynamic-dir", default=None, help="KIND/KRX 동적 테이블 파일을 스캔할 폴더")
    parser.add_argument("--kind-download-dir", default=None, help="Selenium Excel 다운로드 저장 폴더")
    parser.add_argument("--kind-no-headless", action="store_true", help="Selenium 브라우저를 화면에 표시")
    parser.add_argument("--kind-selenium-browser", default="auto", choices=["auto", "chrome", "edge"], help="Selenium 브라우저 선택. auto는 Chrome 실패 시 Edge까지 시도")
    parser.add_argument("--warning-csv", default=None, help="KIND 투자주의/경고/위험 수동 CSV 경로")
    parser.add_argument("--max-disclosures", type=int, default=DEFAULT_MAX_DISCLOSURES)
    parser.add_argument("--max-documents", type=int, default=DEFAULT_MAX_DOCUMENTS)
    parser.add_argument("--max-snippets", type=int, default=DEFAULT_MAX_SNIPPETS)
    parser.add_argument("--universe-csv", default=None)
    parser.add_argument("--run-universe", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--stop-on-error", action="store_true")
    args = parser.parse_args(argv)

    if args.diagnose_corp_code:
        if not args.company_dir and not args.company and not args.stock_code:
            raise SystemExit("--diagnose-corp-code에는 --company-dir/--company/--stock-code 중 하나가 필요합니다.")
        diagnose_corp_code(
            company_dir=args.company_dir or args.company or args.stock_code or "unknown_company",
            company=args.company or resolve_company_name(args.company_dir) if args.company_dir else args.company,
            field=args.field,
            stock_code=args.stock_code,
            corp_code_cache=args.corp_code_cache,
            refresh_corp_code_cache=args.refresh_corp_code_cache,
        )
        return 0

    if args.run_universe or args.universe_csv:
        run_risk_intake_universe(
            universe_csv=args.universe_csv,
            field=args.field,
            start_date=args.start_date,
            end_date=args.end_date,
            fetch_dart=args.fetch_dart,
            fetch_kind_pages=args.fetch_kind_pages,
            fetch_kind_dynamic=args.fetch_kind_dynamic,
            kind_dynamic_mode=args.kind_dynamic_mode,
            kind_dynamic_files=args.kind_dynamic_file,
            kind_dynamic_dir=args.kind_dynamic_dir,
            kind_download_dir=args.kind_download_dir,
            kind_headless=not args.kind_no_headless,
            warning_csv=args.warning_csv,
            limit=args.limit,
            continue_on_error=not args.stop_on_error,
            max_disclosures=args.max_disclosures,
            max_documents=args.max_documents,
            max_snippets=args.max_snippets,
            corp_code_cache=args.corp_code_cache,
            refresh_corp_code_cache=args.refresh_corp_code_cache,
        )
        return 0

    if not args.company_dir and not args.company:
        raise SystemExit("--company-dir 또는 --company가 필요합니다. 30개 전체 실행은 --universe-csv 또는 --run-universe를 사용하세요.")
    run_risk_intake(
        company_dir=args.company_dir or args.company,
        company=args.company or resolve_company_name(args.company_dir),
        field=args.field,
        stock_code=args.stock_code,
        start_date=args.start_date,
        end_date=args.end_date,
        fetch_dart=args.fetch_dart,
        fetch_kind_pages=args.fetch_kind_pages,
        fetch_kind_dynamic=args.fetch_kind_dynamic,
        kind_dynamic_mode=args.kind_dynamic_mode,
        kind_dynamic_files=args.kind_dynamic_file,
        kind_dynamic_dir=args.kind_dynamic_dir,
        kind_download_dir=args.kind_download_dir,
        kind_headless=not args.kind_no_headless,
        warning_csv=args.warning_csv,
        max_disclosures=args.max_disclosures,
        max_documents=args.max_documents,
        max_snippets=args.max_snippets,
        corp_code_cache=args.corp_code_cache,
        refresh_corp_code_cache=args.refresh_corp_code_cache,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
