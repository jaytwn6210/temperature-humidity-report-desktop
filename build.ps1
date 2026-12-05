param(
    [switch]$Package,
    [switch]$RequireSigning,
    [string]$SignThumbprint = $env:WINDOWS_SIGNING_THUMBPRINT
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if ($RequireSigning -and -not $SignThumbprint) { throw 'A code-signing certificate is required for a public release.' }

node tests/report.cjs
if ($LASTEXITCODE -ne 0) { throw 'HTML regression tests failed.' }
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Python tests failed.' }

python -m PyInstaller --noconfirm --clean --onedir --windowed --name TempHumidityReport --add-data 'report.html;.' main.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }

if ($Package) {
    $appVersion = python -c 'from version import APP_VERSION; print(APP_VERSION)'
    $appId = python -c 'from version import APP_ID; print(APP_ID)'
    $packArgs = @('pack', '--packId', $appId, '--packVersion', $appVersion,
        '--packDir', 'dist\TempHumidityReport', '--mainExe', 'TempHumidityReport.exe',
        '--packTitle', '溫濕度分析報表', '--packAuthors', 'jaytwn6210',
        '--runtime', 'win-x64', '--framework', 'webview2', '--outputDir', 'Releases')
    if ($SignThumbprint) {
        if ($SignThumbprint -notmatch '^[0-9A-Fa-f]{40}$') { throw 'Invalid signing certificate thumbprint.' }
        $certificate = Get-Item -LiteralPath "Cert:\CurrentUser\My\$SignThumbprint" -ErrorAction Stop
        if (-not $certificate.HasPrivateKey -or $certificate.NotAfter -le (Get-Date) -or
            $certificate.EnhancedKeyUsageList.ObjectId -notcontains '1.3.6.1.5.5.7.3.3') {
            throw 'The selected certificate is not a usable code-signing certificate.'
        }
        $sdkBin = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
        $signTool = Get-ChildItem -LiteralPath $sdkBin -Filter signtool.exe -Recurse -File -ErrorAction SilentlyContinue |
            Where-Object { $_.DirectoryName -match '[\\/]x64$' } |
            Sort-Object FullName -Descending | Select-Object -First 1
        if (-not $signTool) { throw 'Windows SDK SignTool x64 is required for signing.' }
        $env:PATH = $signTool.DirectoryName + [IO.Path]::PathSeparator + $env:PATH
        $packArgs += @('--signParams', "/sha1 $SignThumbprint /fd SHA256 /tr http://timestamp.digicert.com /td SHA256")
    }
    & vpk @packArgs
    if ($LASTEXITCODE -ne 0) { throw 'Velopack packaging failed.' }
    if ($SignThumbprint) {
        $setup = Get-ChildItem -LiteralPath Releases -Filter '*-Setup.exe' -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if (-not $setup) { throw 'Signed installer is missing.' }
        function Assert-SignedFile([string]$path) {
            & $signTool.FullName verify /pa /tw $path
            if ($LASTEXITCODE -ne 0) { throw "Signature or timestamp verification failed: $path" }
            $signature = Get-AuthenticodeSignature -LiteralPath $path
            if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Thumbprint -ne $SignThumbprint) {
                throw "File was not signed by the selected certificate: $path"
            }
        }
        Assert-SignedFile $setup.FullName
        $portable = Get-ChildItem -LiteralPath Releases -Filter '*-Portable.zip' -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if (-not $portable) { throw 'Signed portable bundle is missing.' }
        Add-Type -AssemblyName System.IO.Compression
        $archive = [IO.Compression.ZipFile]::OpenRead($portable.FullName)
        try {
            foreach ($entryName in @('Update.exe', 'current/TempHumidityReport.exe')) {
                $entry = $archive.GetEntry($entryName)
                if (-not $entry) { throw "Missing executable in portable bundle: $entryName" }
                $temporary = Join-Path $env:TEMP ([IO.Path]::GetRandomFileName() + '.exe')
                try {
                    $source = $entry.Open()
                    $destination = [IO.File]::Create($temporary)
                    try { $source.CopyTo($destination) }
                    finally { $destination.Dispose(); $source.Dispose() }
                    Assert-SignedFile $temporary
                } finally {
                    Remove-Item -LiteralPath $temporary -Force -ErrorAction SilentlyContinue
                }
            }
        } finally { $archive.Dispose() }
    }
}
