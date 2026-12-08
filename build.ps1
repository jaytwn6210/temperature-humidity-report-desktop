param([switch]$Package)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

node tests/report.cjs
if ($LASTEXITCODE -ne 0) { throw 'HTML regression tests failed.' }
node tests/update_screen.cjs
if ($LASTEXITCODE -ne 0) { throw 'Update screen tests failed.' }
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Python tests failed.' }

python -m PyInstaller --noconfirm --clean --onedir --windowed --name TempHumidityReport --icon 'assets\Temperature_Humidity.ico' --add-data 'report.html;.' --add-data 'update_screen.html;.' main.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }

if ($Package) {
    $appVersion = python -c 'from version import APP_VERSION; print(APP_VERSION)'
    $appId = python -c 'from version import APP_ID; print(APP_ID)'
    vpk pack --packId $appId --packVersion $appVersion --packDir 'dist\TempHumidityReport' --mainExe 'TempHumidityReport.exe' --packTitle '溫濕度分析報表' --packAuthors 'jaytwn6210' --icon 'assets\Temperature_Humidity.ico' --runtime win-x64 --framework webview2 --delta none --noPortable --outputDir Releases
    if ($LASTEXITCODE -ne 0) { throw 'Velopack packaging failed.' }
    $setupPath = Join-Path 'Releases' "$appId-win-Setup.exe"
    $namedSetupPath = Join-Path 'Releases' "Temperauter & Humidity-Setup-v$appVersion.exe"
    if (-not (Test-Path -LiteralPath $setupPath)) { throw "Setup not found: $setupPath" }
    $payloadPath = Join-Path 'installer-launcher' 'payload\VelopackSetup.exe'
    New-Item -ItemType Directory -Path (Split-Path $payloadPath) -Force | Out-Null
    try {
        Copy-Item -LiteralPath $setupPath -Destination $payloadPath -Force
        dotnet publish 'installer-launcher\TempHumiditySetup.csproj' -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:EnableCompressionInSingleFile=true -o 'installer-launcher\publish'
        if ($LASTEXITCODE -ne 0) { throw 'Installer launcher build failed.' }
        $launcherPath = Join-Path 'installer-launcher' 'publish\TempHumiditySetup.exe'
        & $launcherPath --verify-payload
        if ($LASTEXITCODE -ne 0) { throw 'Installer launcher payload verification failed.' }
        Copy-Item -LiteralPath $launcherPath -Destination $namedSetupPath -Force
    }
    finally {
        Remove-Item -LiteralPath $payloadPath -Force -ErrorAction SilentlyContinue
    }
}
