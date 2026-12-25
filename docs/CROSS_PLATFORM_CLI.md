# Cross-platform CLI (v0.3.2-rc1)

OJP Model v0.3.2-rc1 is an experimental cross-platform pre-release that extends the
standard-library Python CLI runner (`ojp-model`) with CPU runtime variants, memory
profiles, streaming responses, GPU discovery/fallback hooks and repeatable
benchmark/security checks. It is backed by a pinned llama.cpp `llama-server`
runtime and standard GGUF model files. It does not replace or modify the RC3 MLX
baseline, adapter weights, fine-tuning configurations, benchmarks or licences. No
foundation weights are bundled.

**Status:** experimental public pre-release, not production-approved. No desktop
application is provided.

## Supported platforms and verification status

| Platform key | Minimum OS | Architectures and runtime variants | Verification status |
|---|---|---|---|
| `macos-universal` | macOS 12.0+ | Universal Mach-O binary `arm64 + x86_64`, Metal embedded (Apple Silicon), CPU fallback | Apple Silicon arm64 verified locally on Apple M3 Pro with Metal and CPU fallback, including full 30B `IQ2_M` inference; `IQ1_M` load/generation tested but failed OJP structured parsing; Intel x86_64 runtime verification is inherited from the v0.3.1 build-verified universal binary (native Intel hardware was not available in this cycle) |
| `linux-x86_64` | Ubuntu 22.04/24.04 or compatible; glibc 2.35 build baseline | ELF x86_64; bundled CPU variants: `baseline` (SSE2), `x86-64-v2` (SSSE3/SSE4.1/SSE4.2/POPCNT), `x86-64-v3` (AVX2/FMA/F16C/BMI2) | Explicit runtime variant selection verified in x86_64 containers; baseline/v2 binaries built on Ubuntu 22.04 glibc 2.35 and exercised under Rosetta-translated x86_64 Linux on Apple Silicon; **native x86_64 Linux hardware full-30B verification remains hardware-dependent** |
| `windows-x86_64` | Windows 10/11 x86_64 | PE x86_64, static MSVC runtime, x86-64-v3 (AVX2/FMA/F16C/BMI2) | v0.3.1 runtime build/smoke/launcher verification retained; **native Windows 30B inference not verified** (no Windows hardware/VM available) |
| Windows ARM64, Linux ARM64 | — | Not built | Unsupported/unverified |

**CPU feature detection:** `scripts/ojp_cpu.py` reads `/proc/cpuinfo` on Linux,
`sysctl` on macOS and Windows processor feature APIs on Windows, then selects the
highest compatible bundled variant. If the CPU lacks required instructions, the
CLI refuses to launch the binary and prints the missing features rather than
risking an illegal-instruction crash. `OJP_CPU_VARIANT` / `--cpu-variant` can
pin a variant; explicit `baseline` is available for older x86-64 CPUs.
Build profiles for `avx` and `avx512` are implemented in `scripts/build_runtime.py`
but are not published as verified artefacts without suitable hardware verification.
AVX2-class CPUs use the bundled `x86-64-v3` variant.

**GPU acceleration:** `scripts/ojp_gpu.py` uses `llama-server --list-devices`
plus vendor tools (`nvidia-smi`, `rocm-smi`, `vulkaninfo`) for detection. The
runtime metadata can carry `cpu`, `metal`, `cuda`, `vulkan`, `rocm` or `sycl`
backend variants; `auto` selects a GPU variant only when an accelerator device is
actually reported and falls back to CPU if a GPU variant fails to initialise.
Metal is verified on Apple Silicon. CUDA and Vulkan build flags exist in
`scripts/build_runtime.py`, but no CUDA/Vulkan runtime has been published as
verified because no supported GPU hardware/driver combination was available for
actual 30B inference verification. CPU-only packages do not require CUDA drivers.

**Not verified / hardware-dependent:** native Windows 10/11 and native Linux
x86_64 30B inference; Intel macOS 30B inference; CUDA/Vulkan/ROCm/SYCL inference;
Windows/Linux ARM64; AVX-512 runtime execution; GPU layer offloading beyond
Apple Silicon Metal. See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) and
[EVALUATION.md](EVALUATION.md) for measured evidence and exact dependencies.

## What is included

- `launchers/ojp-model` (POSIX sh), `launchers/ojp-model.cmd` and
  `launchers/ojp-model.ps1`.
- `scripts/ojp_cli.py` - `ask`, `chat`, `models`, `download`, `verify`, `doctor`,
  `smoke`, `benchmark` and `config` commands, including `--stream`, profiles and
  CPU/GPU override options.
- `scripts/ojp_cpu.py` - CPU feature detection and runtime variant selection.
- `scripts/ojp_gpu.py` - `llama-server --list-devices`/vendor GPU discovery and
  backend selection.
- `scripts/ojp_backend.py` - loopback llama-server lifecycle, HTTP chat and SSE
  streaming client, `--jinja` OJP templates, ATEM tool-call handling, response
  and timing parsing, CPU fallback and the Windows Unicode-path bridge.
- `scripts/ojp_models.py` - pinned GGUF registry (nine quantisations including
  upstream `Q6_K`), config/env validation, memory profiles, GGUF
  metadata/architecture checks, SHA-256 verification sidecars and downloads.
- `scripts/ojp_platform.py` - platform mapping, runtime discovery, variant/backend
  selection and llama.cpp version metadata.
- `scripts/ojp_install.py` - install, upgrade, status, uninstall and purge with
  preserved user models/config/logs; validates every bundled runtime variant.
- `scripts/build_runtime.py` - pinned llama.cpp source download/verification and
  native runtime build/staging for CPU variants and CUDA/Vulkan/Metal profiles.
- `scripts/assemble_runtime_variants.py` - registers additional variant binaries
  in a runtime directory and regenerates metadata/checksums.
- `scripts/benchmark_matrix.py` - repeated real-30B benchmark/reliability suite
  (load, time-to-first-token, prompt/generation speed, peak RSS, multi-turn,
  streaming, invalid-input recovery, unload).
- `scripts/audit_quantisations.py` - provenance and local model integrity audit.
- `scripts/security_scan.py` - local secret/private-path/release-hygiene scanner.
- `scripts/smoke_backend.py` - tiny-model server smoke (spaces and multilingual
  Unicode path + CPU fallback).
- `scripts/inspect_binary.py`, `scripts/package_release.py` - binary inspection and
  deterministic release packaging.

The runner reuses `ojp_compute.py`, `ojp_reasoning.py`, `ojp_tool_policy.py`,
`ojp_atem.py` and `ojp_tool_registry.py` without modifying those RC3 baseline
files.

## Installation

Download the release assets for your platform from
<https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.2-rc1>
and verify them against the published `SHA256SUMS` before extracting. The public
source archive (`ojp-model-v0.3.2-rc1-public.zip`) contains scripts, launchers,
configuration, documentation and baseline metadata, but no foundation weights.

```sh
# Example on macOS/Linux after verifying and extracting
cd ojp-model-v0.3.2-rc1
python3.12 scripts/ojp_install.py install \
  --runtime-archive /path/to/ojp-runtime-macos-universal.zip \
  --home "$HOME/.local/share/ojp-model"
export PATH="$HOME/.local/share/ojp-model/bin:$PATH"
```

On Windows PowerShell:

```powershell
python scripts\ojp_install.py install `
  --runtime-archive C:\path\to\ojp-runtime-windows-x86_64.zip `
  --home "$env:LOCALAPPDATA\ojp-model"
$env:Path = "$env:LOCALAPPDATA\ojp-model\bin;$env:Path"
```

The installer validates the runtime archive checksums, executable format,
architectures, `runtime.json` metadata and every bundled variant before
installing. Clean uninstall removes app files and launchers while preserving
models, configuration and logs; add `--purge` to remove everything.

## Quick start

```sh
ojp-model --version
ojp-model models
ojp-model download iq2_m          # ~9.2 GiB GGUF with pinned SHA-256 verification
ojp-model doctor
ojp-model ask --reasoning low "In one sentence, what is OJP Model?"
ojp-model ask --stream --reasoning low "Explain why verified builds matter."
ojp-model ask --profile low-memory --reasoning low "Reply with READY."
ojp-model ask --reasoning high --tools always "Calculate 17 * 23"
ojp-model chat
ojp-model verify iq2_m
ojp-model benchmark --runs 1 --max-tokens 64
ojp-model smoke
```

Use `python scripts/benchmark_matrix.py --model-path <gguf> --model iq2_m \
--server-binary <llama-server> --profiles low-memory balanced \
--output benchmarks/platform-benchmark.json` for the repeatable 30B benchmark
suite. The CLI only accepts local GGUF files with the `muse-glimmer` architecture.

Foundation weights are downloaded on demand from
`mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF` with pinned size and SHA-256 for every
registry entry. `Q6_K` is included from the upstream repository; `Q8_0` is not
published there. Only `IQ2_M` has full validated 30B OJP-template inference
evidence; `IQ1_M` load/token generation was tested but failed structured OJP
response parsing (degraded quality) and is not recommended; other pinned
quantisations are download/verification-verified only. See
[EVALUATION.md](EVALUATION.md).

## Profiles, memory and acceleration

Profiles supply defaults; explicit CLI/config/environment values override them.

| Profile | Context | Batch / µbatch | KV cache | Intended use |
|---|---:|---|---|---|
| `low-memory` | 2048 | 256 / 128 | q4_0 K/V | Memory-constrained hosts; slower/less context |
| `balanced` (default) | 8192 | server default | f16 K/V | General local use |
| `performance` | 16384 | 2048 / 512 | f16 K/V | Larger context when memory allows |
| `gpu` | 8192 | 2048 / 512 | f16 K/V | GPU-offload defaults when a GPU backend is available |

`--batch-size`, `--ubatch-size`, `--cache-type-k`, `--cache-type-v`,
`--mmap/--no-mmap`, `--mlock`, `--flash-attn`, `--backend`, `--gpu-layers` and
`--cpu-variant` are available on CLI commands and as `OJP_*` environment/config
keys. `--gpu-layers 0` forces CPU inference. CUDA/Vulkan runtime packages are
build-supported but not advertised as verified until tested on matching hardware.

## Configuration and environment variables

Persistent configuration lives at `<OJP_HOME>/config.json` (default `OJP_HOME`:
`~/.ojp-model` or `%LOCALAPPDATA%`-independent `OJP_HOME` override) and is managed
with `ojp-model config show|get|set|unset|list|path`.

| Environment variable | Config key | Meaning |
|---|---|---|
| `OJP_HOME` | - | Data/install home for config, models, logs and runtime |
| `OJP_MODEL` | `model` | Quantisation registry key (default `iq2_m`) |
| `OJP_MODEL_PATH` | `model_path` | Explicit local GGUF path |
| `OJP_PROFILE` | `profile` | `low-memory`, `balanced`, `performance`, `gpu` |
| `OJP_CTX_SIZE` | `ctx_size` | Context window (profile default: 8192) |
| `OJP_MAX_TOKENS` | `max_tokens` | Generation token limit (default 2048) |
| `OJP_BATCH_SIZE` | `batch_size` | Logical batch size or `auto` |
| `OJP_UBATCH_SIZE` | `ubatch_size` | Physical micro-batch size or `auto` |
| `OJP_CACHE_TYPE_K` | `cache_type_k` | KV cache type K (`f16`, `q8_0`, `q4_0`, ...) |
| `OJP_CACHE_TYPE_V` | `cache_type_v` | KV cache type V |
| `OJP_GPU_LAYERS` | `gpu_layers` | `auto`, `cpu`/`0` or integer layer count |
| `OJP_BACKEND` | `backend` | `auto`, `cpu`, `cuda`, `vulkan`, `metal`, `rocm` |
| `OJP_CPU_VARIANT` | `cpu_variant` | Force a bundled CPU variant |
| `OJP_THREADS` | `threads` | CPU generation threads |
| `OJP_MMAP` | `mmap` | Memory-mapped model loading (default true) |
| `OJP_MLOCK` | `mlock` | Lock model in RAM (default false) |
| `OJP_FLASH_ATTN` | `flash_attn` | `auto`, `on`, `off` |
| `OJP_TEMPERATURE` | `temperature` | Sampling temperature (default 0.0) |
| `OJP_SEED` | `seed` | Sampling seed (default 42) |
| `OJP_REASONING` | `reasoning` | `auto`, `low`, `medium`, `high`, `xhigh` |
| `OJP_TOOL_POLICY` | `tool_policy` | `auto`, `always`, `never` |
| `OJP_FAST_PATH` | `fast_path` | Enable exact deterministic fast path |
| `OJP_REQUEST_TIMEOUT` | `request_timeout` | Per-request timeout in seconds |
| `OJP_STARTUP_TIMEOUT` | `startup_timeout` | llama-server startup timeout |
| `OJP_LLAMA_SERVER` | `server_binary` | Explicit llama-server executable path |

Runtime discovery checks explicit `OJP_LLAMA_SERVER`/`--server-binary`, installed
`<OJP_HOME>/app/runtime/<platform-key>/`, bundled `runtime/<platform-key>/` and
system `llama-server`. If a bundled runtime has variants, the best compatible
variant is selected automatically.

## Unicode paths

Python and configuration paths are Unicode-native on all platforms. On Windows,
where the pinned `llama-server` uses narrow C `argv`, non-ASCII model/template
paths are bridged through an ASCII 8.3 short path, then a hardlink or directory
junction (no model data duplication), then a small template copy/symlink in an
ASCII bridge directory. Paths with spaces, accents, Chinese, Japanese and Arabic
characters are exercised by `smoke_backend.py`; `doctor` also runs a filesystem
Unicode write/read probe. If no bridge can be created the CLI reports the path
handling failure rather than silently corrupting the path. Native wide-character
support inside upstream `llama-server` is not assumed.

## Verification and evidence

Runtime builds pin llama.cpp `v1.2.0` build `13368` at commit
`7b923e60af99239b876f33c192b736623ab573cf` from the verified source tarball.
Every runtime package includes `runtime.json`, `LICENSE`, `SHA256SUMS` and every
variant binary; release manifests record per-variant SHA-256s.

Evidence is labelled by verification level: native hardware, container/emulated
userspace, build-verified or download-verified. In particular, Linux x86_64
container/Rosetta checks are distinguished from native x86_64 hardware, and tiny
model transport smoke is not presented as 30B inference evidence. See
[EVALUATION.md](EVALUATION.md) and [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).
