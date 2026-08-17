$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    py -m venv .venv
}

& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\pip.exe" install -r requirements.txt
& ".\.venv\Scripts\python.exe" -m playwright install chromium

if (-not (Test-Path "config.json")) {
    Copy-Item "config.example.json" "config.json"
    Write-Host ""
    Write-Host "已建立 config.json。請先修改 GitHub Pages origin / VPN 設定。"
}
Write-Host ""
Write-Host "安裝完成。"
