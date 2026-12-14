param(
    [Parameter(Mandatory)][string]$Executable,
    [Parameter(Mandatory)][string]$Commit,
    [string]$Destination = "dist"
)
$ErrorActionPreference = "Stop"
if ($Commit -notmatch '^[0-9a-f]{40}$') { throw "Expected a full Git SHA" }
if ((Get-Item -LiteralPath $Executable).Length -eq 0) { throw "Empty executable" }
$version = (Get-Content "$PSScriptRoot/../src-tauri/tauri.conf.json" -Raw | ConvertFrom-Json).version
$archive = "VoiceJournal-$version-windows-x64-$($Commit.Substring(0, 12)).zip"
New-Item -ItemType Directory -Force -Path $Destination | Out-Null
$zip = Join-Path $Destination $archive
# Explicit allowlist. Never package the whole target folder or adjacent models.
Compress-Archive -LiteralPath $Executable, "$PSScriptRoot/../INSTALL.txt" -DestinationPath $zip -Force
$hash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $archive" | Set-Content -LiteralPath "$zip.sha256" -Encoding ascii
Write-Output "$archive  SHA256 $hash"
