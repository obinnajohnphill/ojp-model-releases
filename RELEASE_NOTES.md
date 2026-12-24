# OJP Model v0.3.1 — Cross-Platform CLI Release

**Classification:** Experimental public release  
**Release date:** 24 December 2026  
**Tag:** `v0.3.1`  
**Developer:** OJP Applications Ltd  
**Licence:** Apache License 2.0, with upstream Muse Glimmer 1.5 notices and usage policy

> **Experimental public release. Not production-ready. Not comprehensively independently validated.**

## Overview

This stable patch release promotes the verified v0.3.1-rc1 workstream; runtime archives and checksums are byte-identical, and the public source/CLI archive, manifest and documentation are refreshed for v0.3.1.

This pre-release adds a cross-platform command-line runner (`ojp-model`) backed by a pinned llama.cpp/GGUF runtime for macOS universal (Apple Silicon + Intel), Linux x86_64 and Windows x86_64. It preserves the RC3 MLX adapter, runtime, fine-tuning/quantisation configurations, benchmarks, research documentation and licences unchanged. Internal v0.4.0 work remains unreleased and untouched.

The CLI is standard-library Python and reuses the RC3 deterministic computational engine, adaptive reasoning policy, tool-availability policy, ATEM parser and tool registry. It starts a loopback-only `llama-server` child process, serves the model through the OJP chat template with `--jinja`, handles structured tool calls and supports persistent configuration, `OJP_*` environment variables, verified GGUF downloads, CPU fallback, optional Metal acceleration on Apple Silicon and Unicode model paths (including a Windows ASCII bridge).

Foundation GGUF weights are **not** bundled. `ojp-model download iq2_m` downloads the pinned ~9.2 GiB quantisation from `mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF` and verifies its size and SHA-256 before use. Only `IQ2_M` has full 30B inference evidence in this release; the other pinned quantisations are download-verifiable only.

## Download

Release assets on GitHub:

- `ojp-model-v0.3.1-public.zip` — sanitised public source/CLI package, configuration, launchers, tests, docs and baseline metadata (no foundation weights)
- `ojp-runtime-macos-universal.zip` — universal Mach-O `llama-server` runtime (`arm64` + `x86_64`), `runtime.json`, `LICENSE`, `SHA256SUMS`
- `ojp-runtime-linux-x86_64.zip` — ELF x86_64 `llama-server` runtime, `runtime.json`, `LICENSE`, `SHA256SUMS`
- `ojp-runtime-windows-x86_64.zip` — PE x86_64 `llama-server.exe` runtime, `runtime.json`, `LICENSE`, `SHA256SUMS`
- `RELEASE_MANIFEST.json` — release metadata, platform verification and evidence references
- `MODEL_CARD.md` — model card (v0.3.1 note plus preserved RC3 baseline)
- `LICENSE` — Apache License 2.0
- `THIRD_PARTY_NOTICES.md` — upstream attribution
- `ojp-model-banner.png` — OJP Model banner
- `SHA256SUMS` — checksums for the release assets

All assets are below GitHub's 2 GiB per-asset limit. Foundation weights are not duplicated per operating system.

### Runtime binary checksums

| Platform runtime | Binary | Size (bytes) | Binary SHA-256 |
|---|---|---:|---|
| `ojp-runtime-macos-universal.zip` | `llama-server` (Mach-O universal `arm64` + `x86_64`, Metal embedded) | 54,011,168 | `fb8fc482f551fe7b4ccb6c77a62fff973f31bd4b1aa752e0b0d0fdeffcee0b6f` |
| `ojp-runtime-linux-x86_64.zip` | `llama-server` (ELF x86_64, x86-64-v3) | 23,331,584 | `6b4037f5f1afcaa2d2bc84d6991393f2495dbd3438f29f44ce5837070e9a1c38` |
| `ojp-runtime-windows-x86_64.zip` | `llama-server.exe` (PE x86_64, static MSVC runtime, x86-64-v3) | 15,984,640 | `3ad708c56c667286f056eff36877b60feb5bd6b44e49ff0d37729bc99e5d4f78` |

Each runtime archive also contains `LICENSE` (llama.cpp MIT), `runtime.json` and `SHA256SUMS`; the release-level `SHA256SUMS` lists checksums for the uploaded assets.

## Supported platforms and verification

| Platform | Minimum requirements | Native verification |
|---|---|---|
| macOS universal | macOS 12.0+; Apple Silicon arm64 with Metal or Intel x86_64 CPU; Python 3.10+ (3.12 verified) | arm64 verified locally on an Apple M3 Pro (Metal, CPU fallback and full 30B `IQ2_M`); x86_64 verified natively on GitHub `macos-15-intel` (tiny-model smoke, install, `doctor`, launcher, uninstall) |
| Linux x86_64 | Ubuntu 22.04/24.04 or compatible; x86-64-v3 CPU (SSE4.2/AVX/AVX2/BMI2 + FMA/F16C); Python 3.10+ | Built natively on Ubuntu 22.04 (tiny-model runtime smoke, `doctor`); runtime smoke, CLI, `doctor` and install/uninstall verified natively on Ubuntu 24.04 |
| Windows x86_64 | Windows 10/11 x86_64; x86-64-v3 CPU; PowerShell or CMD; Python 3.10+ | Built natively on `windows-latest` (tiny-model runtime smoke, install/uninstall, `doctor`, CMD and PowerShell launcher tests) |

Unit/integration tests and deterministic CLI smoke run on free GitHub Actions runners for Ubuntu 22.04, Ubuntu 24.04, macOS x86_64 (`macos-15-intel`) and Windows x86_64 (`windows-latest`); Apple Silicon arm64 was verified locally on an M3 Pro. No paid runners or GPU services are used. Runtimes use pinned llama.cpp `v1.2.0` build `13368` at commit `7b923e60af99239b876f33c192b736623ab573cf`, built from a source tarball verified by SHA-256. Binaries are checked as Mach-O universal `[x86_64, arm64]`, ELF x86_64 and PE x86_64.

Native verification covers installation, launchers, clean uninstall/purge, Unicode model paths, a real chat completion through the bundled `llama-server` using the pinned ~19 MB `stories15M-q4_0.gguf` smoke model and `--gpu-layers 0` CPU fallback; `doctor` was verified natively on macOS x86_64, Ubuntu 22.04/24.04, Windows x86_64 and locally on macOS arm64. Linux and Windows CI hosts are not used for full 30B inference because the hosted runners lack memory and disk.

## Quick installation

Verify assets against `SHA256SUMS` before extracting or running anything, then:

```sh
unzip ojp-model-v0.3.1-public.zip
cd ojp-model-v0.3.1
python3.12 scripts/ojp_install.py install \
  --runtime-archive /path/to/ojp-runtime-macos-universal.zip \
  --home "$HOME/.local/share/ojp-model"
export PATH="$HOME/.local/share/ojp-model/bin:$PATH"
ojp-model --version
ojp-model doctor
ojp-model download iq2_m
ojp-model verify iq2_m
ojp-model ask "In one sentence, what is OJP Model?"
```

On Windows use `ojp-runtime-windows-x86_64.zip` and
`python scripts\ojp_install.py install --home "$env:LOCALAPPDATA\ojp-model"`.

## Inference and benchmark evidence

Local Apple M3 Pro (arm64, macOS 27.2.1, 18 GiB unified memory, Metal) with the full 30B `IQ2_M` GGUF (`Muse-Glimmer-1.5-30B.i1-IQ2_M.gguf`, 9,845,178,944 bytes, SHA-256 `3fe4635089eecfee05275f76d68f40507c670dfbc8fe1979a29c257e18b505bc`):

- `ojp-model ask --reasoning low --max-tokens 128 "Reply with the single word: ready."` using the CI-built universal release binary on local Apple M3 Pro produced `ready` with 18 completion tokens and 614 prompt tokens in 27.513 s wall time; llama-server reported 67.68 prompt tokens/s and 9.21 generation tokens/s; model load 16.304 s.
- `ojp-model benchmark --runs 1 --max-tokens 24 --reasoning low --prompt "In one sentence, what is OJP Model?"` using the same release binary completed 24 tokens (finish `length`) in 11.174 s; llama-server reported 71.15 prompt tokens/s (616 prompt tokens) and 9.29 generation tokens/s; model load 7.45 s.
- Local Apple M3 Pro full 30B `IQ2_M` CPU fallback (`--gpu-layers 0 --reasoning low --max-tokens 32`) using the same release binary also answered `ready` with 18 completion tokens and 614 prompt tokens in 98.943 s wall time (llama-server 10.25 prompt tokens/s, 0.70 generation tokens/s; load 14.403 s), confirming CPU fallback works at much lower speed. An earlier run under heavier system load took 320.422 s; timings vary substantially with host load and state.
- The universal runtime passed the local macOS arm64 real tiny-model smoke including Unicode path handling and CPU fallback. The same smoke and CPU fallback passed natively in CI on macOS x86_64 (`macos-15-intel`), Ubuntu 22.04/24.04 x86_64 and Windows x86_64 (`windows-latest`).
- Deterministic CLI smoke passed 8/8 checks and 62 cross-platform unit/integration tests passed locally on macOS arm64 and natively on the four-host CI matrix (Ubuntu 22.04, Ubuntu 24.04, macOS x86_64 and Windows x86_64).

These are internal engineering observations on single hosts, not independent benchmarks or performance guarantees. Quantisation performance for the higher GGUF variants (`IQ1_M`, `IQ2_XS`, `IQ2_S`, `IQ3_M`, `Q3_K_M`, `Q4_K_M`, `Q5_K_M`) has not been measured; no re-quantisation or up-quantisation was performed.

## What is included

- Cross-platform CLI and runtime lifecycle scripts, POSIX/CMD/PowerShell launchers, configuration and `configs/backend-smoke-chat-template.jinja`.
- Pinned llama.cpp build, binary inspection, backend smoke, installer and deterministic packaging scripts, plus cross-platform stdlib tests.
- Preserved RC3 deterministic computational engine, ATEM parser, tool registry, adaptive reasoning, tool policy, chat template, system prompt, adapter configuration/manifest and benchmark evidence.
- Cross-platform CLI documentation, compatibility matrix, limitations and release manifest.

## What is not included

- Foundation weights (downloaded on demand with pinned SHA-256 verification).
- Windows ARM64 and Linux ARM64 runtimes.
- CUDA or Vulkan builds.
- GGUF LoRA adapters or converted MLX-to-GGUF adapter weights (unverified; not published).
- A desktop application or production HTTP service.
- Internal v0.4.0 datasets, checkpoints, adapters, API server or evaluation traces.

## Known limitations

- Experimental public release only; not production-approved and not independently evaluated.
- Only `IQ2_M` has full 30B inference evidence; higher quantisations are untested for performance and quality.
- Full 30B inference was run only on macOS arm64 locally. macOS x86_64, Ubuntu and Windows CI hosts are native-verified with the tiny backend smoke model, installer, launchers and `doctor` only.
- Linux/Windows x86_64 runtimes require an x86-64-v3 CPU; CUDA/Vulkan are disabled.
- Windows 10 itself is not separately tested (`windows-latest` was used); Windows ARM64 and Linux ARM64 are unsupported.
- The Windows Unicode path bridge relies on 8.3 short paths, hardlinks/junctions or copies in an ASCII bridge directory; unusual filesystems may fall back to the original path.
- 30B `IQ2_M` is ~9.2 GiB; 18 GiB RAM/unified memory is recommended and 16 GiB is not verified. Host load and memory pressure materially affect latency.
- Heuristic reasoning/tool policies and prompt-injection risks remain as in RC3. Do not give the model authority over consequential actions.
- RC3 LoRA adapter remains MLX-only; no verified GGUF/llama.cpp adapter parity is claimed.

## Preserved RC3 baseline

The v0.3.0-RC3 release and its assets remain available at
<https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.0-rc3>.
The 21 RC3 baseline checksums, fine-tuning and quantisation configurations, MLX runtime, adapter configuration, research documentation and licences are preserved; internal v0.4.0 work is not released.

## Licensing and attribution

OJP Applications Ltd's contributions are licensed under the Apache License 2.0. The Muse Glimmer 1.5 foundation and upstream GGUF conversion are subject to the Apache License 2.0 and the Muse Glimmer Usage Policy. OJP Applications Ltd did not create the foundation model, the community MLX quantisation or the community GGUF conversion. See `LICENSE`, `THIRD_PARTY_NOTICES.md` and the notices inside the public source package.

## Links

- Release repository: [github.com/obinnajohnphill/ojp-model-releases](https://github.com/obinnajohnphill/ojp-model-releases)
- Source and development (private): [github.com/obinnajohnphill/ojp-model](https://github.com/obinnajohnphill/ojp-model)
- Company website: [ojpapps.com](https://ojpapps.com/)
- Cross-platform CLI guide: [docs/CROSS_PLATFORM_CLI.md](https://github.com/obinnajohnphill/ojp-model-releases/blob/main/docs/CROSS_PLATFORM_CLI.md)
- Security policy: [SECURITY.md](https://github.com/obinnajohnphill/ojp-model-releases/blob/main/SECURITY.md)

**OJP Model v0.3.1 — Cross-Platform CLI Release.** Experimental. Not production-ready. Not comprehensively independently validated.
