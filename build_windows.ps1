$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "==> 1. Building React UI into src/stratadb/ui_dist..." -ForegroundColor Cyan
Set-Location "$Root\frontend"
npm install
npm run build

Write-Host "==> 2. Setting up Python virtual environment..." -ForegroundColor Cyan
Set-Location $Root
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& ".\.venv\Scripts\pip.exe" install --upgrade pip setuptools wheel
& ".\.venv\Scripts\pip.exe" install -e ".[desktop,build]"

Write-Host "==> 3. Building Python package (wheel + sdist)..." -ForegroundColor Cyan
if (Test-Path "$Root\dist_pkg") {
    Remove-Item -Recurse -Force "$Root\dist_pkg"
}
& ".\.venv\Scripts\python.exe" -m build --outdir "$Root\dist_pkg"

Write-Host "==> 4. Bundling Windows app with PyInstaller..." -ForegroundColor Cyan
& ".\.venv\Scripts\pyinstaller.exe" --noconfirm --clean ".\build\strata.spec"

Write-Host "==> 5. Compiling Windows installer with Inno Setup..." -ForegroundColor Cyan
$IsccPaths = @(
    "${env:ProgramFiles}\Inno Setup 7\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
    "${env:ProgramFiles}\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "${env:LOCALAPPDATA}\Programs\Inno Setup 7\ISCC.exe",
    "${env:LOCALAPPDATA}\Programs\Inno Setup 6\ISCC.exe"
)
$Iscc = $IsccPaths | Where-Object { Test-Path $_ } | Select-Object -First 1

if ($Iscc) {
    & $Iscc ".\installer\strata.iss"
    Write-Host "`nBuild finished successfully:" -ForegroundColor Green
    Write-Host "  Python package : $Root\dist_pkg\" -ForegroundColor Green
    Write-Host "  Windows Setup  : $Root\installer\output\Strata-Setup-0.1.0.exe" -ForegroundColor Green
} else {
    Write-Host "`nPython package built at : $Root\dist_pkg\" -ForegroundColor Green
    Write-Host "Portable app built at   : $Root\dist\Strata\Strata.exe" -ForegroundColor Yellow
    Write-Host "Install Inno Setup to generate the Setup .exe:" -ForegroundColor Yellow
    Write-Host "  winget install --id JRSoftware.InnoSetup -e" -ForegroundColor White
}