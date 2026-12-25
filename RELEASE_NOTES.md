# OJP Model v0.3.2-rc1 — Cross-Platform Hardware Expansion Pre-Release

**Classification:** Experimental public pre-release  
**Release date:** 25 December 2026  
**Tag:** `v0.3.2-rc1`  
**Developer:** OJP Applications Ltd  
**Licence:** Apache License 2.0, with upstream Muse Glimmer 1.5 notices and usage policy

> **Experimental public pre-release. Not production-ready. Not independently audited or comprehensively validated.**

## Overview

v0.3.2-rc1 extends the experimental cross-platform command-line runner
(`ojp-model`) backed by a pinned llama.cpp/GGUF runtime. It does not retrain,
merge, requantise or replace any OJP weights. The RC3 baseline, the historical
v0.3.0-rc3 and v0.3.1 releases, the MLX adapter, fine-tuning configurations and
benchmarks are preserved unchanged. Internal v0.4.0 research remains unreleased.

New in this pre-release:

- **Linux x86_64 CPU variants:** `baseline` (SSE2), `x86-64-v2`
  (SSSE3/SSE4.1/SSE4.2/POPCNT) and `x86-64-v3` (AVX2/FMA/F16C/BMI2), selected
  automatically by CPU feature detection with a clear diagnostic when a CPU
  cannot run the selected variant. AVX and AVX-512 build profiles exist in
  `scripts/build_runtime.py` but are not published as verified binaries without
  hardware execution evidence.
- **Memory/runtime profiles:** `low-memory`, `balanced`, `performance` and `gpu`
  with batch/µbatch, KV-cache type, mmap/mlock, flash-attention and GPU-layer
  controls.
- **Streaming responses:** SSE streaming for `ojp-model ask --stream` and chat.
- **GPU discovery and fallback hooks:** GPU device enumeration via
  `llama-server --list-devices` and vendor tools, plus automatic CPU fallback
  when a GPU backend is unavailable or fails. Metal on Apple Silicon is verified;
  CUDA/Vulkan/ROCm/SYCL are build-supported but not advertised as verified
  runtimes without compatible hardware/driver testing.
- **Benchmarks and reliability:** repeatable benchmark matrix, streaming,
  multi-turn and invalid-input recovery checks, clean unload, and a quantisation
  provenance/integrity audit.
- **Security:** internal engineering assessment (`docs/SECURITY_ASSESSMENT.md`),
  local source scanner and additional regression tests. This is not an
  independent production audit.
- **Quantisation registry:** nine pinned upstream quantisations, including
  upstream `Q6_K`; `Q8_0` is not published upstream. Only `IQ2_M` has validated
  full 30B OJP-template inference evidence; `IQ1_M` load/token generation was
  tested but failed structured output parsing (degraded quality, not
  recommended); other entries are download/verification only.
- **Windows Unicode paths:** ASCII bridge for the pinned narrow-C-argv
  `llama-server` without duplicating model files, expanded smoke path with
  spaces, accents, Chinese, Japanese and Arabic characters.

## Download

Release assets on GitHub:

- `ojp-model-v0.3.2-rc1-public.zip` — sanitised public source/CLI package,
  configuration, launchers, tests, docs and benchmark evidence (no foundation
  weights)
- `ojp-runtime-macos-universal.zip` — universal Mach-O `llama-server` runtime
  (`arm64` + `x86_64`), `runtime.json`, `LICENSE`, `SHA256SUMS`
- `ojp-runtime-linux-x86_64.zip` — ELF x86_64 `llama-server` runtime with
  `baseline`, `x86-64-v2` and `x86-64-v3` variants, `runtime.json`, `LICENSE`,
  `SHA256SUMS`
- `ojp-runtime-windows-x86_64.zip` — PE x86_64 `llama-server.exe` runtime
  (x86-64-v3 inherited from the verified v0.3.1 build), `runtime.json`,
  `LICENSE`, `SHA256SUMS`
- `RELEASE_MANIFEST.json` — release metadata, platform verification, evidence
  references and limitations
- `MODEL_CARD.md` — model card (v0.3.2-rc1 note plus preserved RC3 baseline)
- `LICENSE` — Apache License 2.0
- `THIRD_PARTY_NOTICES.md` — upstream attribution
- `ojp-model-banner.png` — OJP Model banner
- `SHA256SUMS` — checksums for the uploaded assets

All assets are below GitHub's 2 GiB per-asset limit. Foundation weights are not
duplicated per operating system or bundled.

### Runtime binary checksums

| Platform runtime | Binary | Size (bytes) | Binary SHA-256 |
|---|---|---:|---|
| `ojp-runtime-macos-universal.zip` | `llama-server` (Mach-O universal `arm64` + `x86_64`, Metal embedded) | 54,011,168 | `fb8fc482f551fe7b4ccb6c77a62fff973f31bd4b1aa752e0b0d0fdeffcee0b6f` |
| `ojp-runtime-linux-x86_64.zip` | `variants/baseline/llama-server` (ELF x86_64, SSE2) | 22,784,384 | `916f2fca0c566894d1ea022eb89e614914e0ac532697ab4d639527034b31e0b4` |
| `ojp-runtime-linux-x86_64.zip` | `variants/x86-64-v2/llama-server` (ELF x86_64, x86-64-v2) | 22,788,360 | `1261950d2f135a31f8cd306ae0ef06cbde70566a987d37ee04b09315465891a0` |
| `ojp-runtime-linux-x86_64.zip` | `llama-server` (ELF x86_64, x86-64-v3) | 23,331,584 | `6b4037f5f1afcaa2d2bc84d6991393f2495dbd3438f29f44ce5837070e9a1c38` |
| `ojp-runtime-windows-x86_64.zip` | `llama-server.exe` (PE x86_64, static MSVC runtime, x86-64-v3) | 15,984,640 | `3ad708c56c667286f056eff36877b60feb5bd6b44e49ff0d37729bc99e5d4f78` |

Each runtime archive also contains `LICENSE` (llama.cpp MIT), `runtime.json` and
`SHA256SUMS`; the release-level `SHA256SUMS` lists checksums for the uploaded
assets. The Linux baseline and x86-64-v2 variants were built in Ubuntu 22.04
(GCC 11.4, glibc 2.35).

## Supported platforms and verification status

Verification levels are explicit: **native hardware**, **container/emulated
userspace**, **build-verified only** or **download-verified only**. A tiny-model
smoke test is never presented as 30B inference evidence.

| Platform | Minimum requirements | Verification status in this cycle |
|---|---|---|
| macOS universal (Apple Silicon arm64) | macOS 12.0+; Metal on Apple Silicon; Python 3.10+ (3.12 verified) | **Native hardware verified** locally on Apple M3 Pro (18 GiB, macOS 27.2.1, Metal): full 30B `IQ2_M` profiles, CPU fallback, streaming, multi-turn, invalid-input recovery, unload and benchmarks; `IQ1_M` load/generation tested but failed OJP structured parsing |
| macOS universal (Intel x86_64) | macOS 12.0+; Intel x86_64 CPU or available acceleration | **Build-verified/inherited** universal x86_64 slice from v0.3.1 (native Intel runner smoke/install verification previously recorded); native Intel 30B inference not verified in this cycle |
| Linux x86_64 | Ubuntu 22.04/24.04 or compatible (glibc 2.35 build baseline); x86_64 CPU (baseline, x86-64-v2 and x86-64-v3 variants bundled); Python 3.10+ | **Build-verified and container/emulated userspace tested:** built in Ubuntu 22.04; variant selection, `doctor`, Unicode filesystem probe, tiny-model smoke and `--version` exercised in x86_64 Ubuntu containers under Rosetta translation. `IQ1_M` load/token generation exercised in translated userspace (~0.4 tok/s, structured parse failure); **native x86_64 hardware 30B verification pending** |
| Windows x86_64 | Windows 10/11 x86_64; x86-64-v3 CPU (AVX2/FMA/F16C/BMI2); PowerShell or CMD; Python 3.10+ | **Build-verified/inherited** v0.3.1 x86-64-v3 runtime (native Windows build, tiny-model smoke, install/doctor/launcher checks previously recorded); **native Windows 10/11 30B inference not verified** in this cycle |

Non-goals / not verified: Windows ARM64 and Linux ARM64 (not built), native
Linux x86_64 30B hardware inference, native Windows 10/11 30B inference, Intel
macOS 30B inference, CUDA/Vulkan/ROCm GPU inference, 16 GiB host for 30B
`IQ2_M`, AVX-only/AVX-512 runtime binaries, Windows baseline/v2 CPU variants,
separate Windows 10 vs 11 validation, generic Linux distributions beyond the
Ubuntu 22.04 build baseline and Ubuntu 22.04/24.04 container checks, GGUF LoRA
adapters and MLX-to-GGUF conversion. Hosted GitHub Actions CI is waived for
this cycle; verification is local and container-based with reproducible scripts
included.

### 30B IQ2_M benchmark evidence (native Apple Silicon macOS)

Host: Apple M3 Pro, arm64, 18 GiB unified memory, Metal. Model: `IQ2_M`, full
SHA-256 verified. Single-host internal engineering sample, not an independent
benchmark or performance guarantee.

| Profile | Load s | Unload s | Coding prompt | Instruction prompt | Summarisation | Reasoning prompt |
|---|---:|---:|---|---|---|---|
| `balanced` | 20.685 | 0.147 | pass, 4.904 s, 9.47 gen tok/s | pass (`READY`), 2.626 s, 9.41 gen tok/s | pass, 11.150 s, 9.41 gen tok/s | **check false** (answered £0.10), 20.909 s, 9.36 gen tok/s |
| `low-memory` | 2.642 | 0.262 | pass, 4.835 s, 9.36 gen tok/s | pass (`READY`), 2.633 s, 9.26 gen tok/s | pass, 11.388 s, 9.31 gen tok/s | **check false** (answered 10p), 20.130 s, 9.32 gen tok/s |

Both profiles passed multi-turn context (`OK` / `HORIZON`), streaming SSE
responses (26 chunks, TTFT 2.440–2.525 s), malformed-request HTTP 400 recovery
and clean server unload. Earlier CPU-fallback evidence: `--gpu-layers 0`
answered `ready` in 98.943 s wall time (10.25 prompt tok/s, 0.70 gen tok/s).
Full evidence and caveats are in `docs/EVALUATION.md` and
`benchmarks/platform-benchmark-macos-arm64-iq2m.json`.

## Quick installation

```sh
mkdir -p ~/ojp-model-download && cd ~/ojp-model-download
VERSION=v0.3.2-rc1
curl -LO "https://github.com/obinnajohnphill/ojp-model-releases/releases/download/$VERSION/ojp-model-v0.3.2-rc1-public.zip"
curl -LO "https://github.com/obinnajohnphill/ojp-model-releases/releases/download/$VERSION/ojp-runtime-linux-x86_64.zip"
curl -LO "https://github.com/obinnajohnphill/ojp-model-releases/releases/download/$VERSION/SHA256SUMS"
shasum -a 256 -c SHA256SUMS --ignore-missing
unzip ojp-model-v0.3.2-rc1-public.zip
cd ojp-model-v0.3.2-rc1
python3.12 scripts/ojp_install.py install \
  --runtime-archive ../ojp-runtime-linux-x86_64.zip \
  --home "$HOME/.ojp-model"
export PATH="$HOME/.ojp-model/bin:$PATH"
ojp-model --version
ojp-model doctor
ojp-model download iq2_m
ojp-model ask --stream "In one sentence, what is OJP Model?"
```

On macOS use `ojp-runtime-macos-universal.zip`; on Windows use
`ojp-runtime-windows-x86_64.zip` and the PowerShell/CMD launchers. Windows x64
builds are unsigned; verify checksums and expect SmartScreen warnings. See
`INSTALLATION.md`, `COMPATIBILITY.md`, `docs/CROSS_PLATFORM_CLI.md` and
`docs/EVALUATION.md` for the full CLI reference, profiles, environment variables,
Unicode paths, install/upgrade/uninstall and hardware dependencies.

## Memory and model requirements

- `IQ2_M` is approximately 9.2 GiB (9,845,178,944 bytes) on disk; allow at least
  10 GiB free disk plus runtime. Sequential downloads can reuse storage for
  quantisation checks.
- 18 GiB unified memory is verified on Apple Silicon for full 30B `IQ2_M`.
  **16 GiB is not empirically verified** for 30B `IQ2_M`; no 8 GiB support is
  claimed. Use `--profile low-memory` and/or server flags where appropriate, and
  test on actual hardware. Linux translated tests used a 7.06 GiB `IQ1_M` in
  an 8.8 GiB guest; they are not evidence for 16 GiB `IQ2_M`.
- `low-memory` reduces context (2048), batch/µbatch (256/128) and KV cache
  (`q4_0`) for constrained machines; it does not alter model weights and has not
  been benchmarked identically across all backends.

## Limitations and security

This is an internal engineering pre-release assessment, not an independent
production audit or safety certification. The CLI is a local loopback runner
only; there is no desktop application, authentication boundary or production
server. Prompt injection remains possible and heuristic reasoning/tool policies
are unchanged from RC3. Malformed inputs, archive traversal, GGUF headers and
local secret/private-path hygiene are covered by regression tests and local
scans; dependency audit of optional RC3 requirements reported 39 dependencies
and 0 known vulnerabilities at release time. See `SECURITY.md` and
`docs/SECURITY_ASSESSMENT.md`.

## Hardware dependencies for follow-up verification

Exact reproducible commands are in `docs/EVALUATION.md`. Remaining native
hardware needs:

- Native x86_64 Linux machine (Ubuntu 22.04/24.04 or compatible) with at least
  18 GiB RAM for native 30B `IQ2_M` benchmark/reliability verification (16 GiB
  remains unverified).
- Native Windows 10 and Windows 11 x86_64 machines for separate install,
  `doctor`, launcher, Unicode path and 30B inference verification.
- NVIDIA CUDA, AMD Vulkan/ROCm and Intel Vulkan hardware/drivers for actual GPU
  inference tests before publishing GPU runtime archives.
- Physical 16 GiB host for empirical 30B `IQ2_M` memory validation.
- Physical ARM64 Windows/Linux hardware for native ARM64 builds.

**OJP Model v0.3.2-rc1 — Cross-Platform Hardware Expansion Pre-Release.**
Experimental. Not production-ready. Not independently audited. Preserve
checksum verification and report security issues privately via GitHub Security
Advisories.
