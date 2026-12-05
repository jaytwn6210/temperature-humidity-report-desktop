param([switch]$Package)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

node tests/report.cjs
if ($LASTEXITCODE -ne 0) { throw 'HTML regression tests failed.' }
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Python tests failed.' }

python -m PyInstaller --noconfirm --clean --onedir --windowed --name TempHumidityReport --icon 'assets\Temperature_Humidity.ico' --add-data 'report.html;.' main.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }

if ($Package) {
    $appVersion = python -c 'from version import APP_VERSION; print(APP_VERSION)'
    $appId = python -c 'from version import APP_ID; print(APP_ID)'
    vpk pack --packId $appId --packVersion $appVersion --packDir 'dist\TempHumidityReport' --mainExe 'TempHumidityReport.exe' --packTitle '溫濕度分析報表' --packAuthors 'jaytwn6210' --icon 'assets\Temperature_Humidity.ico' --runtime win-x64 --framework webview2 --delta none --outputDir Releases
    if ($LASTEXITCODE -ne 0) { throw 'Velopack packaging failed.' }
    $setupPath = Join-Path 'Releases' "$appId-win-Setup.exe"
    $namedSetupPath = Join-Path 'Releases' "Temperauter & Humidity-Setup-v$appVersion.exe"
    if (-not (Test-Path -LiteralPath $setupPath)) { throw "Setup not found: $setupPath" }
    Copy-Item -LiteralPath $setupPath -Destination $namedSetupPath -Force
    $setupArchivePath = Join-Path 'Releases' "Temperauter-Humidity-Setup-v$appVersion.zip"
    Compress-Archive -LiteralPath $namedSetupPath -DestinationPath $setupArchivePath -Force
}
