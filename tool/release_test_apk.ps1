param([string]$GithubRepo = '')
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

if (-not (Test-Path 'assets/bdpm/bdpm.sqlite')) {
    python tool/bdpm/build_bdpm.py --out tool/bdpm/out
    if ($LASTEXITCODE -ne 0) { throw 'BDPM build failed' }
    New-Item -ItemType Directory -Force assets/bdpm | Out-Null
    Copy-Item tool/bdpm/out/bdpm.sqlite, tool/bdpm/out/bdpm.json assets/bdpm/ -Force
}

$flutter = if (Get-Command flutter -ErrorAction SilentlyContinue) { 'flutter' } else { 'C:\Users\entre\dev-tools\flutter\bin\flutter.bat' }
& $flutter build apk --release --target-platform android-arm64 "--dart-define=GITHUB_REPO=$GithubRepo"
if ($LASTEXITCODE -ne 0) { throw 'flutter build failed' }

$apk = 'build/app/outputs/flutter-apk/app-release.apk'
$curlArgs = @('-sS', '-F', "file=@$apk")
if ($env:GOFILE_TOKEN) { $curlArgs += @('-H', "Authorization: Bearer $env:GOFILE_TOKEN") }
$raw = & curl.exe @curlArgs 'https://upload.gofile.io/uploadfile'
if ($LASTEXITCODE -ne 0) { throw 'Gofile upload failed (curl error)' }
$res = $raw | ConvertFrom-Json
if ($res.status -ne 'ok') { throw "Gofile upload failed: $raw" }
Write-Output $res.data.downloadPage
