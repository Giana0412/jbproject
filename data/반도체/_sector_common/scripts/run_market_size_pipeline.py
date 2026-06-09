"""
run_market_size_pipeline.py
TAM/SAM/SOM 수집 + 전처리 통합 실행기

실행 예시:
    # 전체 실행
    python run_market_size_pipeline.py --dart-key YOUR_KEY

    # TAM/SAM만 (DART 키 없이)
    python run_market_size_pipeline.py --skip-som

    # SOM만 특정 기업
    python run_market_size_pipeline.py --dart-key YOUR_KEY --only-som --only dbhitek hanmi

    # 경로/파일 확인만
    python run_market_size_pipeline.py --dry-run
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

HERE = Path(__file__).resolve().parent


def run(script: str, extra_args: list[str] = []) -> bool:
    path = HERE / script
    cmd  = [sys.executable, str(path)] + extra_args
    print(f"\n{'='*55}")
    print(f"실행: {script}  {' '.join(extra_args)}")
    print("=" * 55)
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"[경고] {script} 오류 (returncode={result.returncode})")
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="TAM/SAM/SOM 파이프라인")
    parser.add_argument("--dart-key",  default="", help="DART API 키 (미입력시 .env의 DART_API_KEY 사용)")
    parser.add_argument("--skip-som",  action="store_true", help="SOM 수집 건너뜀")
    parser.add_argument("--only-som",  action="store_true", help="SOM만 실행")
    parser.add_argument("--only",      nargs="*", help="SOM: 특정 slug만")
    parser.add_argument("--dry-run",   action="store_true", help="경로 확인만")
    args = parser.parse_args()

    # .env 또는 인자에서 키 로드
    dart_key = args.dart_key or os.environ.get("DART_API_KEY", "")

    dry = ["--dry-run"] if args.dry_run else []

    if not args.only_som:
        # Step 1: TAM/SAM
        ok = run("crawl_tam_sam.py", dry)
        if not ok and not args.dry_run:
            print("[경고] TAM/SAM 수집 실패. 계속 진행...")

    if not args.skip_som:
        # Step 2: SOM
        if not dart_key and not args.dry_run:
            print("\n[스킵] SOM: DART API 키 없음")
            print("  → .env 파일에 DART_API_KEY=your_key 추가")
            print("  → 또는 --dart-key YOUR_KEY 인자로 전달")
        else:
            som_args = dry[:]
            if dart_key:
                som_args += ["--dart-key", dart_key]
            if args.only:
                som_args += ["--only"] + args.only
            run("crawl_som_dart.py", som_args)

    if not args.only_som:
        # Step 3: 전처리
        run("preprocess_market_size.py", dry)

    print("\n" + "=" * 55)
    print("파이프라인 완료")
    print(f"출력: data/반도체/_sector_common/macro/")
    print("=" * 55)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())