$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Version = if ($env:RELEASE_VERSION) { $env:RELEASE_VERSION } else { "dev" }
$Name = "launchlens-$Version-windows-x64"
$Output = "artifacts\$Name"

Remove-Item -Recurse -Force -ErrorAction SilentlyContinue build, dist, artifacts
Remove-Item -Force -ErrorAction SilentlyContinue launchlens.spec
New-Item -ItemType Directory -Force $Output | Out-Null

python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }

python -m pip install -e ".[dev]"
if ($LASTEXITCODE -ne 0) { throw "dependency installation failed" }

python -m pytest
if ($LASTEXITCODE -ne 0) { throw "tests failed" }

python -m PyInstaller --noconfirm --clean --onefile --console `
  --name launchlens --paths src src\launchlens\__main__.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

Copy-Item dist\launchlens.exe "$Output\launchlens.exe"

@{
  product = "LaunchLens"
  version = $Version
  platform = "windows-x64"
  built_utc = (Get-Date).ToUniversalTime().ToString("o")
} | ConvertTo-Json | Set-Content "$Output\release-manifest.json"

Get-FileHash "$Output\launchlens.exe" -Algorithm SHA256 |
  ForEach-Object { "$($_.Hash)  launchlens.exe" } |
  Set-Content "$Output\SHA256SUMS.txt"

Compress-Archive -Path "$Output\*" -DestinationPath "artifacts\$Name.zip"
Write-Host "Created artifacts\$Name.zip"
