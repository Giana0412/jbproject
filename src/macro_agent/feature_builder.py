from __future__ import annotations

from typing import Dict
import pandas as pd


def build_macro_features(data_dict: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """
    전처리된 macro_data dict를 받아서
    분석에 필요한 feature 컬럼을 생성한다.
    """

    featured = {}

    for name, df in data_dict.items():
        print(f"🧪 Feature 생성 중: {name}")

        df = df.copy()

        if "date" not in df.columns:
            print(f"  ⚠️ date 컬럼 없음 → feature 생성 생략: {name}")
            featured[name] = df
            continue

        df = df.sort_values("date")

        # 숫자 컬럼만 feature 생성
        numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()

        for col in numeric_cols:
            # 전일 대비 변화량
            df[f"{col}_diff"] = df[col].diff()

            # 전일 대비 변화율
            df[f"{col}_pct_change"] = df[col].pct_change()

            # 5일 이동평균
            df[f"{col}_ma5"] = df[col].rolling(window=5).mean()

            # 20일 이동평균
            df[f"{col}_ma20"] = df[col].rolling(window=20).mean()

            # 단기 추세
            df[f"{col}_trend"] = df[f"{col}_ma5"] - df[f"{col}_ma20"]

        # 결측치 보정
        df = df.ffill()
        df = df.bfill()

        featured[name] = df

        print(f"  ✅ 완료: {len(df)}행, {len(df.columns)}컬럼")

    print("\n✅ 전체 Feature 생성 완료")

    return featured