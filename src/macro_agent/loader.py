from __future__ import annotations

import pandas as pd
from pathlib import Path
from typing import Dict


def load_macro_data(input_dir: Path, date: str = "latest") -> Dict[str, pd.DataFrame]:
    """
    macro_data 폴더에서 CSV들을 읽어서 dict로 반환

    반환 형태:
    {
        "ecos_daily": df,
        "ecos_monthly": df,
        "ext_daily": df,
        "news": df,
        ...
    }
    """

    if not input_dir.exists():
        raise FileNotFoundError(f"입력 경로가 존재하지 않습니다: {input_dir}")

    print(f"📂 macro_data 경로: {input_dir}")

    # 모든 CSV 파일 찾기
    csv_files = list(input_dir.glob("*.csv"))

    if not csv_files:
        raise ValueError("CSV 파일이 없습니다.")

    data_dict = {}

    for file in csv_files:
        try:
            df = pd.read_csv(file)

            # 파일 이름 처리
            name = file.stem  # ex) ecos_일별_20260506

            # 날짜 제거해서 key 만들기
            key = "_".join(name.split("_")[:-1])

            # 기본 정리
            df.columns = df.columns.str.strip()
            df.columns = df.columns.str.lower()

            # date 컬럼 처리
            if "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"], errors="coerce")
                df = df.sort_values("date")

            data_dict[key] = df

            print(f"  ✅ {key} 로드 완료 ({len(df)}행)")

        except Exception as e:
            print(f"  ❌ {file.name} 로드 실패: {e}")

    print(f"\n📊 총 {len(data_dict)}개 데이터 로드 완료")

    return data_dict