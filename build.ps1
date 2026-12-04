param([switch]$Package)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

node tests/report.cjs
if ($LASTEXITCODE -ne 0) { throw 'HTML regression tests failed.' }
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Python tests failed.' }

python -m PyInstaller --noconfirm --clean --onedir --windowed --name TempHumidityReport --add-data 'report.html;.' main.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }

if ($Package) {
    $appVersion = python -c 'from version import APP_VERSION; print(APP_VERSION)'
    $appId = python -c 'from version import APP_ID; print(APP_ID)'
    vpk pack --packId $appId --packVersion $appVersion --packDir 'dist\TempHumidityReport' --mainExe 'TempHumidityReport.exe' --packTitle '溫濕度分析報表' --packAuthors 'jaytwn6210' --runtime win-x64 --framework webview2 --outputDir Releases
    if ($LASTEXITCODE -ne 0) { throw 'Velopack packaging failed.' }
}
