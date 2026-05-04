# src/data_intake/tech_intake/collector.py

import logging
from datetime import datetime
from typing import List, Optional

from .dart_client import DartClient
from .schemas import RawTechData, SourceInfo

logger = logging.getLogger(__name__)


class TechDataCollector:
    """DART 기반 사업보고서 수집기"""

    def __init__(self):
        self.dart = DartClient()

    def collect(
        self,
        company_name: Optional[str] = None,
        stock_code: Optional[str] = None,
        bgn_de: str = "20200101",
        end_de: Optional[str] = None,
        latest_only: bool = True,
    ) -> List[RawTechData]:
        """
        기업 사업보고서 XML 수집

        Parameters
        ----------
        company_name : str
            기업명 (company_name / stock_code 중 하나 필수)
        stock_code : str
            종목코드
        bgn_de : str
            조회 시작일 (YYYYMMDD)
        end_de : str, optional
            조회 종료일 (YYYYMMDD), None이면 오늘까지
        latest_only : bool
            True면 최신 1개만, False면 전체

        Returns
        -------
        List[RawTechData]
        """

        if not company_name and not stock_code:
            raise ValueError("company_name 또는 stock_code 중 하나 필요")

        company_label = company_name or stock_code  # 로그/스키마용 식별자

        # 1. corp_code 찾기
        corp_code = self.dart.find_corp_code(
            company_name=company_name,
            stock_code=stock_code,
        )

        if not corp_code:
            raise ValueError(f"corp_code 조회 실패 — company={company_label}")

        logger.info("corp_code 확인: %s → %s", company_label, corp_code)

        # 2. 사업보고서 목록 조회
        reports = self.dart.get_business_reports(
            corp_code=corp_code,
            bgn_de=bgn_de,
            end_de=end_de,
        )

        if not reports:
            logger.warning("사업보고서 없음 — company=%s, bgn_de=%s", company_label, bgn_de)
            return []

        # 최신순 정렬
        reports.sort(key=lambda x: x.get("rcept_dt", ""), reverse=True)

        if latest_only:
            reports = reports[:1]

        logger.info("수집 대상 보고서: %d건 — company=%s", len(reports), company_label)

        # 3. XML 원문 수집
        results: List[RawTechData] = []

        for report in reports:
            rcept_no = report.get("rcept_no")
            report_name = report.get("report_nm", "")

            if not rcept_no:
                logger.warning("rcept_no 없음, 스킵 — report=%s", report_name)
                continue

            try:
                xml_text = self.dart.get_document_xml(rcept_no)
            except Exception as e:
                logger.error("XML 수집 실패, 스킵 — rcept_no=%s | %s", rcept_no, e)
                continue

            results.append(
                RawTechData(
                    company=company_label,
                    source=SourceInfo(
                        major_source="DART",
                        middle_source=report_name,
                        source_url=None,
                    ),
                    raw_text=xml_text,
                    collected_at=datetime.now(),       # str → datetime
                    metadata={
                        "corp_code": corp_code,
                        "rcept_no": rcept_no,
                        "report_name": report_name,
                        "report_date": report.get("rcept_dt"),
                    },
                )
            )

        logger.info("수집 완료: %d건 — company=%s", len(results), company_label)
        return results