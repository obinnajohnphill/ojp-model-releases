# OJP Model v0.3.2-rc2 — Windows Authenticode-Signed Experimental Pre-Release

**Classification:** Experimental public pre-release  
**Release date:** 31 December 2026  
**Tag:** `v0.3.2-rc2`  
**Developer:** OJP Applications Ltd  
**Licence:** Apache License 2.0, with upstream Muse Glimmer 1.5 notices and usage policy

> **Experimental public pre-release. Not production-ready. Not independently audited or comprehensively validated.** Digital signing verifies publisher identity and file integrity; it is not a security certification, penetration test or government accreditation, and it does not promote the experimental 30B model to stable.

## Overview

v0.3.2-rc2 is a Windows-focused maintenance pre-release of the experimental
OJP Model cross-platform CLI. It signs the Windows x86_64 `llama-server.exe`
runtime with Azure Artifact Signing (Public Trust certificate profile
`ojp-public-trust`) and leaves the model, foundation weights, fine-tuning
configurations and benchmarks unchanged. The RC3 baseline and all historical
v0.3.0-rc3, v0.3.1 and v0.3.2-rc1 release artefacts remain published unchanged.
Internal v0.4.0 research remains unreleased.

## New in v0.3.2-rc2

- **Windows Authenticode signing:** `llama-server.exe` is signed by OJP
  Applications Ltd using Azure Artifact Signing (Public Trust), SHA-256 file
  and timestamp digests and the RFC 3161 timestamp service
  `http://timestamp.acs.microsoft.com`. No PFX or private signing key is
  exported or stored in the repository; CI uses GitHub OIDC federated
  credentials in a protected `windows-release-signing` environment.
- **Fail-closed verification:** `scripts/verify_windows_signature.ps1` checks
  PowerShell `Get-AuthenticodeSignature` (`Status Valid`, issuer/publisher
  `CN=OJP Applications Ltd`, timestamp present) and SignTool
  `/pa /all /v`. The signed executable is re-verified after archive packaging.
- **Post-signing metadata and archives:** `runtime.json`, the runtime
  `SHA256SUMS`, and the release archives are regenerated after signing so every
  recorded digest and byte size matches the signed executable.
- **Windows validation:** built natively on Windows Server 2022 x86_64 (MSVC
  19.44, CMake Visual Studio 17 2022 generator) from the pinned llama.cpp
  commit `7b923e60af99239b876f33c192b736623ab573cf`; real tiny-model
  Unicode-path smoke, CPU fallback, install, `doctor`, PowerShell and CMD
  launchers, and clean uninstall/purge passed. Microsoft Defender scan of the
  signed runtime and archive completed cleanly.
- **Preserved platforms:** the macOS universal and Linux x86_64 runtime
  archives in this release are byte-identical preserved assets from
  v0.3.2-rc1. Only the Windows runtime archive and public source package are
  updated.

## Release assets

| Asset | Platform | Notes |
|---|---|---|
| `ojp-runtime-windows-x86_64.zip` | Windows x86_64 | New: signed `llama-server.exe`, regenerated metadata and checksums |
| `ojp-runtime-macos-universal.zip` | macOS universal | Preserved byte-identical from v0.3.2-rc1 |
| `ojp-runtime-linux-x86_64.zip` | Linux x86_64 | Preserved byte-identical from v0.3.2-rc1 |
| `ojp-model-v0.3.2-rc2-public.zip` | Source/CLI | Sanitised public package without foundation weights |
| `RELEASE_MANIFEST.json`, `MODEL_CARD.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `ojp-model-banner.png`, `SHA256SUMS` | Documentation | Manifest and checksums |

## Verification

- Windows runtime: `[Windows build/sign/verify workflow run 52923552738](https://github.com/obinnajohnphill/ojp-model/actions/runs/52923552738)` completed successfully. `llama-server.exe` Authenticode signature verified with SignTool `/pa /all /v` and PowerShell `Get-AuthenticodeSignature`; publisher `OJP Applications Ltd`; RFC 3161 timestamp present.
- Source: public repository validation passed; unit/integration test suites and repository checksums passed. See `scripts/verify.sh` and `scripts/build_release.py --verify`.
- See [docs/WINDOWS_CODE_SIGNING.md](docs/WINDOWS_CODE_SIGNING.md) for manual verification commands.
- Microsoft SmartScreen reputation is independent of signing and may still warn for a new release; never disable Windows security protections.

## Status and limitations

- **Experimental pre-release, not production-approved.** `prerelease: true`, `production_approved: false`. The 30B model remains experimental and is not promoted to stable by signing.
- Only IQ2_M has full validated OJP-template 30B inference evidence (macOS arm64 Apple M3 Pro 18 GiB, preserved from v0.3.2-rc1); Windows 10/11 30B inference is not verified. Windows runtime validation covers build, signing, tiny-model smoke, installation, doctor, launchers and uninstall on Windows Server 2022 x86_64.
- Windows runtime is x86-64-v3 only; Windows ARM64 and Linux ARM64 are not built or verified. CUDA/Vulkan/ROCm/SYCL and AVX/AVX-512 profiles are not published as verified runtimes.
- Foundation weights are not bundled and must be obtained separately under their upstream licence and usage policy.
- No GGUF LoRA adapter or MLX-to-GGUF conversion is published; the RC3 MLX adapter remains on v0.3.0-rc3.

## Downloads

All files are published on the public release page:
<https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.2-rc2>
