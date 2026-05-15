param(
    [ValidateSet("bootstrap", "dry-run", "chair-no-intake", "valuation", "tech-local", "full-chair")]
    [string]$Mode = "bootstrap",

    [string]$Csv = "data\반도체\_sector_common\universe\universe_30_semiconductor_20260514.csv",

    [switch]$ContinueOnError
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

chcp 65001 | Out-Null
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

function Invoke-AlphaPython {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$PyArgs
    )

    Write-Host ("[PY] python " + ($PyArgs -join " ")) -ForegroundColor DarkGray
    & python @PyArgs

    if ($LASTEXITCODE -ne 0) {
        throw "python failed. exit_code=$LASTEXITCODE"
    }
}

Write-Host "[AlphaProve] Universe 30 mode: $Mode" -ForegroundColor Cyan
Write-Host "[AlphaProve] CSV: $Csv" -ForegroundColor DarkGray

if ($Mode -eq "dry-run") {
    Invoke-AlphaPython -PyArgs @(
        ".\scripts\bootstrap_semiconductor_universe_30.py",
        "--csv", $Csv,
        "--field", "반도체",
        "--dry-run"
    )
    Write-Host "[DONE] dry-run" -ForegroundColor Green
    exit 0
}

Invoke-AlphaPython -PyArgs @(
    ".\scripts\bootstrap_semiconductor_universe_30.py",
    "--csv", $Csv,
    "--field", "반도체"
)

if ($Mode -eq "bootstrap") {
    Write-Host "[DONE] bootstrap only" -ForegroundColor Green
    exit 0
}

if (-not (Test-Path -LiteralPath $Csv)) {
    throw "Universe CSV not found: $Csv"
}

$companies = Import-Csv -LiteralPath $Csv | Where-Object {
    [string]$_.include_in_evaluation -eq "1"
}

Write-Host "[AlphaProve] target company count: $($companies.Count)" -ForegroundColor Cyan

foreach ($c in $companies) {
    $slug = [string]$c.company_dir
    $name = [string]$c.company_name
    $code = [string]$c.stock_code

    Write-Host "============================================================" -ForegroundColor DarkGray
    Write-Host "[RUN] $name / $slug / $code" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor DarkGray

    try {
        if ($Mode -eq "chair-no-intake") {
            Invoke-AlphaPython -PyArgs @(".\main.py", "chair", "--company-dir", $slug, "--company", $name, "--no-intake")
        }
        elseif ($Mode -eq "valuation") {
            Invoke-AlphaPython -PyArgs @(".\main.py", "valuation-intake", "--company-dir", $slug, "--company", $name)
            Invoke-AlphaPython -PyArgs @(".\main.py", "valuation", "--company-dir", $slug, "--company", $name)
        }
        elseif ($Mode -eq "tech-local") {
            Invoke-AlphaPython -PyArgs @(".\main.py", "intake", "--company-dir", $slug, "--company", $name, "--agents", "tech", "--tech-max-patents", "0", "--tech-skip-network", "--tech-skip-agent")
            Invoke-AlphaPython -PyArgs @(".\main.py", "tech", "--company-dir", $slug, "--company", $name)
        }
        elseif ($Mode -eq "full-chair") {
            Invoke-AlphaPython -PyArgs @(".\main.py", "chair", "--company-dir", $slug, "--company", $name)
        }
        else {
            throw "Unknown mode: $Mode"
        }
    }
    catch {
        Write-Host "[ERROR] $name / $slug : $_" -ForegroundColor Red
        if (-not $ContinueOnError) {
            exit 1
        }
    }
}

Write-Host "[ALL DONE] $Mode" -ForegroundColor Green
