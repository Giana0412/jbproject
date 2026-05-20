# AlphaProve History / Google Sheets / DMA 환경변수 설정 스크립트

## 1. 파일 위치

아래 파일을 프로젝트에 복사하세요.

```text
C:\Agent_6.8\scripts\setup_alphaprove_history_env.ps1
```

## 2. 현재 PowerShell 창에서만 실행정책 우회

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
Unblock-File .\scripts\setup_alphaprove_history_env.ps1
```

## 3. Google Sheets 환경변수만 세팅

```powershell
.\scripts\setup_alphaprove_history_env.ps1 -SpreadsheetId "구글시트_ID"
```

## 4. DMA history CSV까지 같이 세팅

```powershell
.\scripts\setup_alphaprove_history_env.ps1 `
  -SpreadsheetId "구글시트_ID" `
  -DmaHistoryCsv "C:\Agent_6.8\data\반도체\_sector_common\history_sheets_exports\daily\signal_df_daily_2025-01.csv" `
  -DmaAlpha "0.99"
```

## 5. Google Sheets 연결 확인

```powershell
python .\scripts\check_google_sheets_history_setup.py
```

## 6. 일별 실행

```powershell
python .\scripts\run_history_sheets_only_pipeline.py --field "반도체" --as-of-date "2025-05-01" --frequency daily --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" --continue-on-error
```

## 7. 월별 실행

```powershell
python .\scripts\run_history_sheets_only_pipeline.py --field "반도체" --as-of-date "2025-01-31" --frequency monthly --universe-csv "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv" --continue-on-error
```

## 주의

이 스크립트는 현재 PowerShell 세션에만 환경변수를 설정합니다.  
새 PowerShell 창을 열면 다시 실행해야 합니다.

history 모드에서는 아래 환경변수를 자동으로 설정합니다.

```text
ALPHAPROVE_SHEETS_DB_ONLY=1
ALPHAPROVE_HISTORY_LOCAL_WRITE_DISABLED=1
ALPHAPROVE_USE_AGENT_HISTORY=1
ALPHAPROVE_HISTORY_STRICT=1
```

따라서 history 실행 시 일반 로컬 경로인 `data/반도체/기업명/각 agent`에 덮어쓰지 않는 구조를 유지합니다.
