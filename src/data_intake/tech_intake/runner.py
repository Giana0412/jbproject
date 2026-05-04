# src/data_intake/tech_intake/runner.py

import logging
import sys
from typing import Any, Dict, Optional

from .collector import TechDataCollector
from .extractor import TechDataExtractor
from .normalizer import TechDataNormalizer
from .calculator import TechMetricCalculator
from .validator import TechDataValidator
from .writer import TechDataWriter

logger = logging.getLogger(__name__)


class TechPipelineRunner:
    """
    기술 데이터 수집 → 추출 → 정규화 → 정량화 → 검증 → 저장 파이프라인
    """

    def __init__(self):
        self.collector = TechDataCollector()
        self.extractor = TechDataExtractor()
        self.normalizer = TechDataNormalizer()
        self.calculator = TechMetricCalculator()
        self.validator = TechDataValidator()
        self.writer = TechDataWriter()

    def run(
        self,
        company_name: Optional[str] = None,
        stock_code: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:

        company_label = company_name or stock_code
        logger.info("=== 파이프라인 시작 — company=%s ===", company_label)

        # 1. 수집
        try:
            raw_data_list = self.collector.collect(
                company_name=company_name,
                stock_code=stock_code,
            )
        except Exception as e:
            logger.error("수집 실패 — %s", e)
            return None

        if not raw_data_list:
            logger.warning("수집된 데이터 없음 — company=%s", company_label)
            return None

        logger.info("수집 완료 — %d건", len(raw_data_list))

        # 2. 원천 데이터 저장
        try:
            raw_path = self.writer.save_raw_data(raw_data_list)
        except Exception as e:
            logger.error("원천 데이터 저장 실패 — %s", e)
            return None

        # 3. 추출
        try:
            extracted_items = []
            extracted_variables = []

            for raw_data in raw_data_list:
                items, variables = self.extractor.extract(raw_data)
                extracted_items.extend(items)
                extracted_variables.extend(variables)

            logger.info("추출 완료 — %d건", len(extracted_items))
        except Exception as e:
            logger.error("추출 실패 — %s", e)
            return None

        # 4. 정규화
        try:
            normalized_items = self.normalizer.normalize(extracted_items)

            for item in normalized_items:
                if item.category == "재무 수치":
                    value, unit = self.normalizer.normalize_money_to_억원(
                        item.value,
                        item.unit,
                    )
                    item.value = value
                    item.unit = unit

            logger.info("정규화 완료 — %d건", len(normalized_items))
        except Exception as e:
            logger.error("정규화 실패 — %s", e)
            return None

        # 5. 정량화
        try:
            metrics = self.calculator.calculate(normalized_items)
            logger.info("정량화 완료 — %d건", len(metrics))
        except Exception as e:
            logger.error("정량화 실패 — %s", e)
            return None

        # 6. 검증
        validation_summary = self.validator.validation_summary(
            extracted_items=normalized_items,
            metrics=metrics,
        )
        logger.info(
            "검증 완료 — 추출이슈=%d건, 정량화이슈=%d건",
            validation_summary["extracted_issue_count"],
            validation_summary["metric_issue_count"],
        )

        # 7. 결과 저장
        try:
            extracted_path = self.writer.save_extracted_items(normalized_items)
            metrics_path = self.writer.save_metrics(metrics)
            validation_path = self.writer.save_validation_summary(validation_summary)
            variables_path = self.writer.save_variables(extracted_variables)
        except Exception as e:
            logger.error("결과 저장 실패 — %s", e)
            return None
        
        logger.info("=== 파이프라인 종료 — company=%s ===", company_label)

        return {
            "raw_data": raw_data_list,
            "extracted_items": normalized_items,
            "metrics": metrics,
            "validation_summary": validation_summary,
            "paths": {
                "raw": raw_path,
                "extracted": extracted_path,
                "metrics": metrics_path,
                "validation": validation_path,
                "variables": variables_path,
            },
        }


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    runner = TechPipelineRunner()
    result = runner.run(
        company_name="삼성전자",
        stock_code="005930",
    )

    if result is None:
        logger.error("파이프라인 실패")
        sys.exit(1)