# Windows code signing and verification (OJP Model v0.3.2-rc2)

The Windows x86_64 runtime archive (`ojp-runtime-windows-x86_64.zip`) contains
`runtime/windows-x86_64/llama-server.exe`, Authenticode signed by **OJP
Applications Ltd** with Azure Artifact Signing (Public Trust certificate
profile `ojp-public-trust`), SHA-256 file and timestamp digests and the RFC
3161 timestamp service `http://timestamp.acs.microsoft.com`.

Signing is applied to the compiled `llama-server.exe` from the pinned
`llama.cpp` source before runtime metadata (`runtime.json`), `SHA256SUMS` and
the release archive are regenerated. The embedded executable is re-verified
after packaging.

## Verify a downloaded runtime on Windows

```powershell
# 1. Verify the archive checksum against the published SHA256SUMS from the release page
Get-FileHash -Algorithm SHA256 .\ojp-runtime-windows-x86_64.zip

# 2. Verify the Authenticode signature of the extracted executable
Expand-Archive .\ojp-runtime-windows-x86_64.zip -DestinationPath .\ojp-runtime
$sig = Get-AuthenticodeSignature .\ojp-runtime\runtime\windows-x86_64\llama-server.exe
$sig.Status            # Expected: Valid (signature and trust chain)
$sig.SignerCertificate.Subject
# Expected signer CN: OJP Applications Ltd
$sig.TimeStamperCertificate.Subject   # Expected: Microsoft timestamp authority

# 3. SignatureTimestamps and full chain with SignTool (Windows SDK)
signtool verify /pa /all /v .\ojp-runtime\runtime\windows-x86_64\llama-server.exe
```

`scripts/verify_windows_signature.ps1` in this repository performs these checks
fail-closed (Status Valid, signer `CN=OJP Applications Ltd`, timestamp present,
SignTool `/pa /all /v` exit 0).

## What signing does and does not mean

- **Does:** proves the executable was signed by OJP Applications Ltd and has not
  been altered after signing; the timestamp records when it was signed.
- **Does not:** constitute an independent security audit, penetration test,
  security certification, government accreditation, production approval or
  validation of model quality. OJP Model v0.3.2-rc2 remains an **experimental
  public pre-release** (`production_approved: false`); the 30B model's
  production readiness, Windows 30B inference and hardware coverage are not
  certified by signing. Microsoft SmartScreen reputation may still warn for a
  new release; never disable Windows security protections.
