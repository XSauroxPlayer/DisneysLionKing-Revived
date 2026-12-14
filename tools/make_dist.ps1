# Builds the playable release: the game from the GOG installer, DOSBox Staging, the launcher, settings and readme.
# Usage: powershell -ExecutionPolicy Bypass -File tools/make_dist.ps1 [-Installer path\to\setup_the_lion_king_*.exe]
# Writes dist\LionKing\ and dist\DisneysLionKing-Revived.zip. Needs Python 3, 7-Zip and Visual Studio 2022 (C++).
param([string]$Installer = "")
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$dist = Join-Path $root "dist"
$game = Join-Path $dist "LionKing"
$zip = Join-Path $dist "DisneysLionKing-Revived.zip"
$sevenZip = "$env:ProgramFiles\7-Zip\7z.exe"
if (-not (Test-Path $sevenZip)) { throw "7-Zip not found: $sevenZip" }

python (Join-Path $root "tools\get_deps.py")
if ($LASTEXITCODE) { throw "tools\get_deps.py failed" }
# build.bat takes the launcher icon from the unpacked installer: build the game folder first
$buildArgs = @("--out", $game)
if ($Installer) { $buildArgs += "--installer", $Installer }
Remove-Item $dist -Recurse -Force -ErrorAction SilentlyContinue
python (Join-Path $root "tools\build.py") @buildArgs
if ($LASTEXITCODE) { throw "tools\build.py failed" }
& (Join-Path $root "build.bat")
if ($LASTEXITCODE) { throw "build failed" }
Copy-Item (Join-Path $root "launcher\build\Release\LionKing.exe") $game
Copy-Item (Join-Path $root "docs\README-Revived.txt") $game

# the release must be complete
foreach ($f in "LionKing.exe", "lionking.ini", "README-Revived.txt", "dosbox\dosbox.exe", "dosbox\dosbox-staging.conf",
               "dosbox\LICENSE.txt", "lionking\LIONKING.EXE", "lionking\LIONKING.EPF", "lionking\LIONKING.CFG", "lionking\INSTALL.EXE",
               "lang\en\LIONKING.EXE", "lang\en\LIONKING.EPF", "lang\it\LIONKING.EXE", "lang\it\LIONKING.EPF") {
    if (-not (Test-Path (Join-Path $game $f))) { throw "missing in the release: $f" }
}

& $sevenZip a -tzip -mx=7 $zip $game | Out-Null
if ($LASTEXITCODE) { throw "zip failed" }
Write-Output "$zip ($([math]::Round((Get-Item $zip).Length / 1MB)) MB)"
