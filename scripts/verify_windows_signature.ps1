# Fail-closed Authenticode verification for OJP Windows release artefacts.
#
# Verifies every supplied PE file with PowerShell Get-AuthenticodeSignature
# (trust-chain and signature status) and SignTool /pa /all /v, and requires:
#   - Status = Valid (including trust chain)
#   - signer CN = OJP Applications Ltd
#   - an RFC 3161 timestamp countersignature
#
# Usage:
#   pwsh ./scripts/verify_windows_signature.ps1 -Path dist/runtime/windows-x86_64/llama-server.exe

[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)]
  [string[]]$Path,
  [string]$ExpectedPublisher = "OJP Applications Ltd"
)

$ErrorActionPreference = "Stop"

if (-not $IsWindows -and $env:OS -ne "Windows_NT") {
  throw "verify_windows_signature.ps1 must run on Windows"
}

function Get-SignTool {
  $cmd = Get-Command signtool.exe -ErrorAction SilentlyContinue
  if ($cmd) { return $cmd.Source }
  $kits = Get-ChildItem "C:\Program Files (x86)\Windows Kits\10\bin" -Recurse -Filter "signtool.exe" -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -match "\\x64\\signtool\.exe$" } |
    Sort-Object FullName -Descending |
    Select-Object -First 1
  if ($kits) { return $kits.FullName }
  return $null
}

$SignTool = Get-SignTool
if (-not $SignTool) {
  throw "signtool.exe was not found; Windows SDK SignTool verification is mandatory"
}

$files = @()
foreach ($entry in $Path) {
  if ([string]::IsNullOrWhiteSpace($entry)) { continue }
  $files += $entry
}
if ($files.Count -eq 0) { throw "no files were supplied for signature verification" }

foreach ($file in $files) {
  if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
    throw "File not found for signature verification: $file"
  }
  $resolved = (Resolve-Path -LiteralPath $file).Path

  $signature = Get-AuthenticodeSignature -LiteralPath $resolved
  if ($signature.Status -ne "Valid") {
    throw "Get-AuthenticodeSignature failed for $resolved (status: $($signature.Status); message: $($signature.StatusMessage))"
  }
  $certificate = $signature.SignerCertificate
  if ($null -eq $certificate) {
    throw "No signer certificate present on $resolved"
  }
  $subject = [string]$certificate.Subject
  if ($subject -notmatch "(?:^|,\s*)CN=$([regex]::Escape($ExpectedPublisher))(?:,|$)") {
    throw "Unexpected publisher on ${resolved}: $subject (expected CN=$ExpectedPublisher)"
  }
  if ($null -eq $signature.TimeStamperCertificate) {
    throw "RFC 3161 timestamp countersignature is missing on $resolved"
  }

  $verifyOutput = & $SignTool verify /pa /all /v $resolved 2>&1
  $verifyExit = $LASTEXITCODE
  $verifyText = ($verifyOutput | Out-String)
  if ($verifyExit -ne 0) {
    throw "SignTool verify /pa /all /v failed for $resolved (exit $verifyExit): $verifyText"
  }
  if ($verifyText -notmatch [regex]::Escape($ExpectedPublisher)) {
    throw "SignTool output did not report expected publisher $ExpectedPublisher for $resolved"
  }
  if ($verifyText -notmatch "timestamp") {
    throw "SignTool output did not report a verified timestamp for $resolved"
  }

  Write-Host "==> Signature verified: $resolved"
  Write-Host "    status: $($signature.Status)"
  Write-Host "    signer: $subject"
  Write-Host "    serial: $($certificate.SerialNumber)"
  Write-Host "    thumbprint: $($certificate.Thumbprint)"
  Write-Host "    timestamp signer: $($signature.TimeStamperCertificate.Subject)"
  Write-Host "    signtool: verify /pa /all /v passed (exit 0)"
}
