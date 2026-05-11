from __future__ import annotations

import re
from pathlib import Path
from typing import Dict

import pandas as pd


def _decode_escaped_unicode(text: str) -> str:
    return re.sub(r"#U([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), str(text))


def _split_name_and_date(stem: str) -> tuple[str, str]:
    """ecos_일별_20260510 -> (ecos_일별, 20260510)."""
    decoded = _decode_escaped_unicode(stem)
    m = re.match(r"^(?P<base>.+?)_(?P<date>20\d{6})$", decoded)
    if not m:
        return decoded, "00000000"
    return m.group("base"), m.group("date")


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
    """Load macro CSV files from the canonical global macro directory.

    date="latest"일 때는 같은 지표 묶음별로 가장 최근 YYYYMMDD 파일만 사용한다.
    예: ecos_일별_20260506.csv와 ecos_일별_20260510.csv가 같이 있으면 20260510만 로드.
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
            key, file_date = _split_name_and_date(file.stem)
            key = key.strip()

            df.columns = df.columns.str.strip()
            df.columns = df.columns.str.lower()
            df["source_file"] = file.name
            df["source_file_date"] = file_date

            if "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"], errors="coerce")
                df = df.sort_values("date")

            data_dict[key] = df
            print(f"  ✅ {key} 로드 완료 ({len(df)}행 / file={file.name})")

        except Exception as e:
            print(f"  ❌ {file.name} 로드 실패: {e}")

    print(f"\n📊 총 {len(data_dict)}개 데이터 로드 완료")
    return data_dict
