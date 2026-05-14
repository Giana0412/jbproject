from __future__ import annotations

import re
from pathlib import Path
from typing import Dict

import pandas as pd


# ============================================================
# 파일명 key → scorer가 인식하는 표준 key 매핑
# data_intake가 저장하는 파일명 prefix와 scorer의 feature_data key를 연결한다.
# 예: "ecos_일별" → "ecos_일별" (동일)
#     "ext_월별"  → "ext_월별"  (동일)
# 파일명이 바뀌어도 여기서만 수정하면 된다.
# ============================================================

_KEY_ALIAS: dict[str, str] = {
    # ECOS
    "ecos_일별":   "ecos_일별",
    "ecos_월별":   "ecos_월별",
    "ecos_분기별": "ecos_분기별",
    # 외부 거시지표 (FRED + yfinance + OECD)
    "ext_일별":    "ext_일별",
    "ext_월별":    "ext_월별",
    # 뉴스 / 규제 / 소재
    "뉴스":        "뉴스",
    "규제":        "규제",
    "희토류":      "희토류",
    "헬륨":        "헬륨",
}


def _decode_escaped_unicode(text: str) -> str:
    return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), str(text))


def _split_name_and_date(stem: str) -> tuple[str, str]:
    """ecos_일별_20260510 -> (ecos_일별, 20260510)."""
    decoded = _decode_escaped_unicode(stem)
    m = re.match(r"^(?P<base>.+?)_(?P<date>20\d{6})$", decoded)
    if not m:
        return decoded, "00000000"
    return m.group("base"), m.group("date")


def _normalize_key(raw_key: str) -> str:
    """파일명에서 추출한 raw key를 scorer가 인식하는 표준 key로 변환한다.

    _KEY_ALIAS에 등록된 key는 매핑값을 사용하고,
    등록되지 않은 key는 raw_key를 그대로 사용한다.
    """
    return _KEY_ALIAS.get(raw_key, raw_key)


def _select_files(csv_files: list[Path], date: str = "latest") -> list[Path]:
    if date and date != "latest":
        return [p for p in csv_files if date in _decode_escaped_unicode(p.stem)]

    latest_by_key: dict[str, tuple[str, Path]] = {}
    for path in csv_files:
        key, d = _split_name_and_date(path.stem)
        old = latest_by_key.get(key)
        if old is None or d > old[0]:
            latest_by_key[key] = (d, path)
    return [item[1] for item in sorted(latest_by_key.values(), key=lambda x: x[1].name)]


def load_macro_data(input_dir: Path, date: str = "latest") -> Dict[str, pd.DataFrame]:
    """macro_data 디렉토리에서 CSV를 로드한다.

    date="latest"일 때는 같은 지표 묶음별로 가장 최근 YYYYMMDD 파일만 사용한다.
    예: ecos_일별_20260506.csv와 ecos_일별_20260510.csv가 있으면 20260510만 로드.

    반환하는 dict의 key는 _normalize_key()를 거쳐 scorer가 인식하는 표준 이름으로 변환된다.
    예: "ecos_월별_20260510" 파일 → key="ecos_월별"
    """
    if not input_dir.exists():
        raise FileNotFoundError(f"입력 경로가 존재하지 않습니다: {input_dir}")

    print(f"📂 macro_data 경로: {input_dir}")

    csv_files = sorted(input_dir.glob("*.csv"))
    selected_files = _select_files(csv_files, date=date)

    if not selected_files:
        raise ValueError(f"CSV 파일이 없습니다. input_dir={input_dir}, date={date}")

    data_dict: Dict[str, pd.DataFrame] = {}

    for file in selected_files:
        try:
            df = pd.read_csv(file)
            raw_key, file_date = _split_name_and_date(file.stem)
            raw_key = raw_key.strip()
            key = _normalize_key(raw_key)

            df.columns = df.columns.str.strip()
            df.columns = df.columns.str.lower()
            df["source_file"] = file.name
            df["source_file_date"] = file_date

            if "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"], errors="coerce")
                df = df.sort_values("date")

            data_dict[key] = df

            # raw_key와 key가 다르면 별칭 적용 사실을 출력
            alias_note = f" (alias: {raw_key} → {key})" if raw_key != key else ""
            print(f"  ✅ {key} 로드 완료 ({len(df)}행 / file={file.name}){alias_note}")

        except Exception as e:
            print(f"  ❌ {file.name} 로드 실패: {e}")

    # 로드된 key 목록 요약 출력 (scorer가 인식 가능한 key만 표시)
    recognized = [k for k in data_dict if k in _KEY_ALIAS.values()]
    unrecognized = [k for k in data_dict if k not in _KEY_ALIAS.values()]

    print(f"\n📊 총 {len(data_dict)}개 데이터 로드 완료")
    print(f"  인식된 key: {recognized}")
    if unrecognized:
        print(f"  미등록 key (scorer 미사용): {unrecognized}")

    return data_dict