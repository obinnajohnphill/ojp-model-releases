# Changelog

All notable public changes to OJP Model are recorded here. Dates are UTC.

## [0.3.2-rc2] — 2026-12-30 — Windows Authenticode-signed pre-release

Experimental pre-release that adds authenticated Windows code signing to the
v0.3.2 cross-platform CLI. The release remains experimental and is **not**
production-approved (`prerelease: true`, `production_approved: false`); the
experimental 30B model and other unverified artefacts are not promoted.

### Changed

- Windows x86_64 `llama-server.exe` is signed with Azure Artifact Signing
  (Public Trust certificate profile `ojp-public-trust`), SHA-256 file and
  timestamp digests and the RFC 3161 timestamp service
  `http://timestamp.acs.microsoft.com`.
- Signatures are verified with SignTool `/pa /all /v` and PowerShell
  `Get-AuthenticodeSignature` (Status Valid, publisher `OJP Applications Ltd`,
  timestamp present) before smoke testing and packaging.
- `runtime.json`, `SHA256SUMS` and packaged runtime archives are regenerated
  after signing so the recorded binary digest and archive digest match the
  signed executable.
- Public source package version updated to 0.3.2-rc2. macOS and Linux runtime
  archives are preserved unchanged from v0.3.2-rc1.

## [0.3.2-rc1] — 2026-12-25 — Cross-platform hardware expansion pre-release

Experimental pre-release extending the v0.3.1 cross-platform CLI. RC3 baseline
files, v0.3.0-rc3 history and v0.3.1 release assets remain unchanged; v0.4.0
research remains unreleased.

### Added

- CPU runtime variants (`baseline`, `x86-64-v2`, `x86-64-v3`) for Linux x86-64
  with automatic CPU feature detection (`scripts/ojp_cpu.py`) and clear
  incompatibility diagnostics; AVX/AVX-512 build profiles in
  `scripts/build_runtime.py`; runtime variant validation in the installer.
- Memory profiles (`low-memory`, `balanced`, `performance`, `gpu`) with
  batch/ubatch, KV cache type, mmap/mlock and flash-attention controls.
- Streaming SSE chat completions (`--stream`) and multi-turn/recovery checks.
- GPU discovery and fallback hooks (`scripts/ojp_gpu.py`) using
  `llama-server --list-devices` and vendor tools; CUDA/Vulkan build profiles
  (not published as verified until hardware-tested).
- Repeatable benchmark/reliability suite (`scripts/benchmark_matrix.py`),
  quantisation audit (`scripts/audit_quantisations.py`) and local security
  scanner (`scripts/security_scan.py`) plus internal assessment
  (`docs/SECURITY_ASSESSMENT.md`).
- Upstream `Q6_K` quantisation entry (pinned size/SHA-256); `Q8_0` documented
  as not published upstream.
- Expanded Unicode path smoke including spaces, accents, Chinese, Japanese and
  Arabic characters and a doctor filesystem Unicode probe.

### Verification evidence

- Apple Silicon macOS arm64 (Apple M3 Pro, 18 GiB, Metal): full 30B `IQ2_M`
  profiles, streaming, multi-turn, invalid-input recovery, unload and benchmark
  evidence; `IQ1_M` model loading/token generation tested, but its structured
  OJP-template output failed parsing (degraded quality, not recommended).
- Linux x86-64 variants: built on Ubuntu 22.04 glibc 2.35; runtime selection,
  doctor, Unicode filesystem and tiny-model smoke verified in x86-64 Ubuntu
  containers under Rosetta translation. Full 30B `IQ1_M` model loading and
  token generation were exercised under translated x86-64 Linux; structured OJP
  output failed parsing there too, and this is not native x86-64 hardware
  verification.
- Windows x86-64 runtime inherited from v0.3.1 build verification; native
  Windows 10/11 30B inference remains unverified due to unavailable hardware.
- Native Linux/Windows 30B hardware verification, CUDA/Vulkan hardware testing,
  16 GiB empirical validation and ARM64 builds remain explicitly pending.

## [0.3.1] — 2026-12-24

Cross-platform CLI release. Promotes the verified v0.3.1-rc1 engineering
workstream to the stable patch version without changing model weights,
fine-tuning/quantisation configurations, benchmarks or the RC3 baseline.

### Added / verified

- Cross-platform standard-library Python CLI `ojp-model` backed by pinned
  llama.cpp v1.2.0 build 13368 (commit `7b923e60af99239b876f33c192b736623ab573cf`)
  with deterministic runtime archives for macOS universal (arm64 + x86_64),
  Linux x86_64 and Windows x86_64.
- Native platform verification recorded for all bundled runtimes: macOS arm64
  local (Metal + CPU fallback, full 30B IQ2_M inference evidence), macOS x86_64
  (`macos-15-intel`: runtime build, tiny-model smoke, install, doctor, launcher,
  uninstall), Ubuntu 22.04 build and Ubuntu 24.04 runtime smoke/CLI/install/
  doctor/uninstall, and Windows x64 (`windows-latest`: build, tiny-model smoke
  with Unicode paths and CPU fallback, install/doctor/CMD/PowerShell launcher/
  uninstall).
- Runtime archives and release checksums are unchanged from v0.3.1-rc1; the
  source/CLI package, manifest, compatibility/installation documentation and
  release notes are refreshed for v0.3.1.
- Limitations remain explicitly documented: full 30B inference evidence is
  macOS arm64 only; Linux/Windows native verification uses the pinned tiny-model
  backend smoke and CPU fallback; CUDA/Vulkan, Windows ARM64, Linux ARM64,
  higher quantisations and GGUF LoRA adapters are not built or verified; v0.4.0
  remains unreleased.

## [0.3.1-rc1] — 2026-12-24

Experimental cross-platform GGUF/llama.cpp CLI pre-release; RC3 baseline files
remain byte-identical and v0.4.0 remains unreleased.

### Added

- Standard-library Python CLI `ojp-model` (`ask`, `chat`, `models`, `download`,
  `verify`, `doctor`, `smoke`, `benchmark`, `config`) reusing the RC3
  deterministic compute, reasoning, tool-policy, ATEM and tool-registry modules.
- Pinned llama.cpp runtime build pipeline (`v1.2.0`, build `13368`, commit
  `7b923e60af99239b876f33c192b736623ab573cf`) with source tarball SHA-256
  verification and native builds for macOS universal, Linux x86_64 and Windows
  x86_64.
- Deterministic runtime archives `ojp-runtime-macos-universal.zip`,
  `ojp-runtime-linux-x86_64.zip` and `ojp-runtime-windows-x86_64.zip`, each
  containing `llama-server`, `LICENSE`, `runtime.json` and `SHA256SUMS`.
- Installer (`scripts/ojp_install.py`) with install/upgrade/status/uninstall/
  purge, runtime format/architecture/metadata validation, and POSIX, CMD and
  PowerShell launchers.
- Model registry with pinned GGUF sizes/SHA-256 checksums, verified download,
  GGUF metadata/architecture validation, persistent configuration and `OJP_*`
  environment variables, CPU fallback (`--gpu-layers 0`), optional Metal on
  Apple Silicon and a Windows Unicode-path ASCII bridge.
- Free GitHub Actions cross-platform workflow running unit tests and
  deterministic CLI smoke on Ubuntu 22.04/24.04, macOS x86_64 (`macos-15-intel`)
  and Windows x86_64 (`windows-latest`), native runtime builds, native tiny-model
  smoke including CPU fallback and Unicode paths, install/launcher/uninstall
  checks and deterministic release packaging. Local Apple Silicon arm64
  verification was performed on an Apple M3 Pro.
- Native CI evidence: macOS x86_64 universal runtime build, smoke, install,
  `doctor`, launcher and uninstall on `macos-15-intel`; Linux x86_64 runtime
  build and smoke on Ubuntu 22.04 and runtime verify/doctor/install/uninstall on
  Ubuntu 24.04; Windows x86_64 runtime build, smoke, install, `doctor`, CMD and
  PowerShell launcher and uninstall on `windows-latest`.

### Evidence and scope

- Local Apple M3 Pro (arm64, Metal) full 30B `IQ2_M` inference with the
  CI-built universal release binary: answer `ready` to a one-word prompt, 18
  completion tokens, 614 prompt tokens, 27.513 s wall time, llama-server
  67.68 prompt tok/s and 9.21 generation tok/s, load 16.304 s; benchmark sample
  24 tokens in 11.174 s with 71.15 prompt tok/s and 9.29 generation tok/s.
- Local Apple M3 Pro full 30B `IQ2_M` CPU fallback (`--gpu-layers 0`) with the
  same release binary: answer `ready`, 18 completion tokens, 614 prompt tokens,
  98.943 s wall time, 10.25 prompt tok/s and 0.70 generation tok/s, load
  14.403 s; an earlier run under heavier system load took 320.422 s.
- Release runtime binary SHA-256 values: macOS universal
  `fb8fc482f551fe7b4ccb6c77a62fff973f31bd4b1aa752e0b0d0fdeffcee0b6f`,
  Linux x86_64
  `6b4037f5f1afcaa2d2bc84d6991393f2495dbd3438f29f44ce5837070e9a1c38`,
  Windows x86_64
  `3ad708c56c667286f056eff36877b60feb5bd6b44e49ff0d37729bc99e5d4f78`.
- Local macOS arm64 verification with the CI-built universal release binary:
  tiny-model backend smoke including Unicode paths and CPU fallback passed;
  install from the runtime archive, `doctor`, launcher and clean uninstall
  passed.
- Only `IQ2_M` has full 30B inference evidence; other pinned GGUF quantisations
  are download-verifiable but not inference-tested. CUDA/Vulkan, Windows ARM64,
  Linux ARM64, llama.cpp LoRA adapters and MLX adapter conversion to GGUF are not
  built, verified or published. Linux/Windows CI uses the pinned tiny-model
  backend smoke rather than the 30B weights.
- Release assets are all below GitHub's 2 GiB per-asset limit and avoid
  duplicating weights per OS. Foundation weights are downloaded on demand.

## [0.3.0-rc3] — 2026-12-22

Initial public release of the experimental OJP Model RC3 baseline.

### Added

- Public source repository at <https://github.com/obinnajohnphill/ojp-model>.
- Dedicated public releases repository at
  <https://github.com/obinnajohnphill/ojp-model-releases>.
- Experimental pre-release `v0.3.0-rc3` containing:
  - OJP Model v0.3.0-rc1 rank-4 LoRA adapter at RC3 strength `0.25` with adapter
    configuration and manifest.
  - Optimised RC3 MLX runtime, chat template, system prompt and deterministic
    compute engine.
  - Native ATEM tool protocol, tool registry, tool policy and adaptive reasoning
    modules.
  - Experimental loopback API and request-validation tests.
  - Verified RC3 benchmark results and SHA-256 checksum manifests.
  - Model card, installation, compatibility, security, release notes and branding.
- Apache 2.0 licence for OJP work, NOTICE attribution and recorded upstream Muse
  Glimmer 1.5 30B licence and usage policy. Foundation weights remain unbundled.
- Free GitHub Actions CI quality gates for public source validation.
- Reproducible release automation in the releases repository for validation,
  tests, packaging, checksums, manifest, notes, scanning and publication.

### Verified baseline evidence

- Integrated recovery: 20/20, average 15.02 s.
- Adaptive reasoning: 7/7, 35.59% latency reduction.
- Deterministic compute engine: 217/217.
- Tool registry: 24/24.
- ATEM parser: 14/14.
- Native tool smoke: 4/4 (five tool invocations, including sequential execution).

### Excluded or not released

- Foundation model weights and tokenizer files (not redistributed).
- Internal training datasets, including unresolved v0.4.0 research data.
- v0.4.0 artefacts and evaluation results (evaluation incomplete; not released).
- Ollama and GGUF conversion artefacts (not verified for RC3).
- Local environments, checkpoints, backups and logs.

### Known limitations

Experimental pre-release only; not production-approved. See
[MODEL_CARD.md](MODEL_CARD.md) and [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).

## Earlier internal history

Earlier v0.2.0, v0.3.0-alpha, beta and rc1/rc2 experiments remain internal
development history and are not separately published releases. No v0.4.0 release
has been published.
