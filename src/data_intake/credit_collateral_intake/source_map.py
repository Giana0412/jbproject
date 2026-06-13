# -*- coding: utf-8 -*-
from __future__ import annotations

CREDIT_COLLATERAL_SOURCE_POLICY = {
    "source_policy_version": "credit_collateral_intake_official_sources_v1.0",
    "official_sources": [
        {"name": "OpenDART", "api": ["list.json", "document.xml"], "usage": "정기보고서 목록 및 본문 XML 수집"},
        {"name": "DART corp code reference", "path": "data/_global_common/corp_codes.csv", "usage": "종목코드-고유번호 매핑"},
    ],
    "evidence_scope": ["담보제공자산", "질권/저당", "우발채무", "약정사항", "미사용 여신", "지급보증", "특수관계자 보증"],
    "decision_scope": "credit_collateral_intake_evidence_only__approval_labels_reserved_for_auditor_and_chair",
}
