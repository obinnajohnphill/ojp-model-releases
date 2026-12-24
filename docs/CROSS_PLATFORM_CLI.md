# Cross-platform CLI (v0.3.1-RC1)

OJP Model v0.3.1-RC1 is an experimental cross-platform pre-release that adds a
standard-library Python CLI runner (`ojp-model`) backed by a pinned llama.cpp
`llama-server` runtime and GGUF model files. It does not replace or modify the
RC3 MLX baseline, adapter weights, fine-tuning configurations, benchmarks or
licences. No foundation weights are bundled.

**Status:** experimental pre-release, not production-approved. No desktop
application is provided.

## Supported platforms

| Platform key | Minimum OS | Architecture | Native verification |
|---|---|---|---|
| `macos-universal` | macOS 12.0+ | Universal binary: arm64 (Metal enabled) + x86_64 (CPU) | arm64 verified locally on an Apple M3 Pro (tiny-model smoke, install/`doctor`, full 30B `IQ2_M`); x86_64 verified natively on GitHub `macos-15-intel` (tiny-model smoke, install, `doctor`, launcher, uninstall) |
| `linux-x86_64` | Ubuntu 22.04+ | x86_64, x86-64-v3 CPU required | Built on Ubuntu 22.04 with tiny-model runtime smoke and `doctor`; runtime smoke and CLI install/`doctor`/uninstall verified natively on Ubuntu 24.04 |
| `windows-x86_64` | Windows 10/11 | x86_64, x86-64-v3 CPU required | Built on `windows-latest` with tiny-model smoke, install/uninstall, `doctor` and CMD/PowerShell launcher tests |

The x86_64 Linux and Windows runtimes are compiled with SSE4.2, AVX, AVX2, BMI2
and (on non-MSVC toolchains) FMA/F16C, with AVX-512 and AVX-VNNI disabled. They
require an x86-64-v3 capable CPU. CUDA and Vulkan are disabled in the shipped
runtime; CPU inference is always available and Metal acceleration is enabled on
Apple Silicon. Windows ARM64 and Linux ARM64 are not built or verified.

**Not natively verified:** Windows ARM64, Linux ARM64, CUDA/Vulkan GPU use,
Windows 10 itself (CI ran on Windows Server/Windows 11-class runner), full 30B
inference on Linux or Windows CI hosts (runner resources only allow the pinned
tiny-model backend smoke plus CPU fallback), and higher-quantisation inference
performance. Only `IQ2_M` has full 30B inference evidence, recorded on Apple
Silicon macOS arm64 with Metal.

## What is included

- `launchers/ojp-model` (POSIX sh), `launchers/ojp-model.cmd` and
  `launchers/ojp-model.ps1` launchers.
- `scripts/ojp_cli.py` - `ask`, `chat`, `models`, `download`, `verify`, `doctor`,
  `smoke`, `benchmark` and `config` commands.
- `scripts/ojp_backend.py` - loopback llama-server lifecycle, HTTP chat client,
  `--jinja` OJP templates, ATEM tool-call handling, response and timing parsing,
  CPU fallback and the Windows Unicode-path ASCII bridge.
- `scripts/ojp_models.py` - pinned GGUF registry, config/env validation, GGUF
  metadata/architecture checks, SHA-256 verification sidecars and downloads.
- `scripts/ojp_platform.py` - platform mapping, runtime discovery and llama.cpp
  version metadata.
- `scripts/ojp_install.py` - install, upgrade, status, uninstall and purge with
  preserved user models/config/logs.
- `scripts/build_runtime.py` - pinned llama.cpp source download/verification and
  native runtime build/staging.
- `scripts/smoke_backend.py` - real tiny-model server smoke (Unicode path + CPU
  fallback).
- `scripts/inspect_binary.py` - Mach-O, ELF and PE architecture inspection.
- `scripts/package_release.py` - deterministic runtime/source packaging,
  `SHA256SUMS` and packaged-asset manifest.

The runner reuses `ojp_compute.py`, `ojp_reasoning.py`, `ojp_tool_policy.py`,
`ojp_atem.py` and `ojp_tool_registry.py` without modifying those RC3 baseline
files.

## Installation

Download the release assets for your platform from
<https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.1-rc1>
and verify them against the published `SHA256SUMS` before extracting. The public
source archive (`ojp-model-v0.3.1-rc1-public.zip`) contains scripts, launchers,
configuration, documentation and baseline metadata, but no foundation weights.

```sh
# Example on macOS/Linux after verifying and extracting
cd ojp-model-v0.3.1-rc1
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

You can also run directly from an extracted source package using
`./launchers/ojp-model` or `.\launchers\ojp-model.ps1`/`.cmd` with a runtime
executable passed via `--server-binary` or `OJP_LLAMA_SERVER`. Clean uninstall:
`ojp-model` install records are removed with
`python scripts/ojp_install.py uninstall --home <OJP_HOME>`; user models,
configuration and logs are preserved. Add `--purge` to remove everything.

## Quick start

```sh
ojp-model --version
ojp-model models
ojp-model download iq2_m          # downloads ~9.2 GiB GGUF and verifies SHA-256
ojp-model doctor
ojp-model ask "In one sentence, what is OJP Model?"
ojp-model ask --reasoning high --tools always "Calculate 17 * 23"
ojp-model chat
ojp-model verify iq2_m
ojp-model benchmark --runs 1 --max-tokens 64
ojp-model smoke
```

Foundation weights are downloaded on demand from
`mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF` with a pinned size and SHA-256 for
every registry entry. Only `IQ2_M` has full inference evidence in this release;
the other pinned quantisations can be downloaded and verified but have not been
inference-tested for performance or quality. The CLI requires local GGUF files
with the `muse-glimmer` architecture.

## Configuration and environment variables

Persistent configuration lives at `<OJP_HOME>/config.json` (default `OJP_HOME`:
`~/.local/share/ojp-model` on POSIX or `%LOCALAPPDATA%\ojp-model` on Windows) and
is managed with `ojp-model config show|get|set|unset|list|path`.

| Environment variable | Config key | Meaning |
|---|---|---|
| `OJP_HOME` | - | Data/install home for config, models, logs and runtime |
| `OJP_MODEL` | `model` | Quantisation registry key (default `iq2_m`) |
| `OJP_MODEL_PATH` | `model_path` | Explicit local GGUF path |
| `OJP_CTX_SIZE` | `ctx_size` | Context window (default `8192`) |
| `OJP_MAX_TOKENS` | `max_tokens` | Generation token limit (default `2048`) |
| `OJP_GPU_LAYERS` | `gpu_layers` | `auto`, `cpu`/`0` or integer layer count |
| `OJP_THREADS` | `threads` | CPU generation threads |
| `OJP_TEMPERATURE` | `temperature` | Sampling temperature (default `0.0`) |
| `OJP_SEED` | `seed` | Sampling seed (default `42`) |
| `OJP_REASONING` | `reasoning` | `auto`, `low`, `medium`, `high`, `xhigh` |
| `OJP_TOOL_POLICY` | `tool_policy` | `auto`, `always`, `never` |
| `OJP_FAST_PATH` | `fast_path` | Enable exact deterministic fast path |
| `OJP_REQUEST_TIMEOUT` | `request_timeout` | Per-request timeout in seconds |
| `OJP_STARTUP_TIMEOUT` | `startup_timeout` | llama-server startup timeout |
| `OJP_LLAMA_SERVER` | `server_binary` | Explicit llama-server executable path |

Runtime discovery checks the explicit server binary, `OJP_LLAMA_SERVER`,
`<OJP_HOME>/app/runtime/<platform-key>/llama-server`, `<OJP_HOME>/runtime/...`,
the package's `runtime/<platform-key>/` layout and system `llama-server`.
`--gpu-layers 0` forces CPU fallback even where GPU acceleration is available.

## Unicode paths

Python and configuration paths are Unicode-native on all platforms. On Windows,
where `llama-server` uses narrow C `argv`, non-ASCII model/template paths are
transparently bridged through an ASCII 8.3 short path, then a hardlink or
junction in an ASCII bridge directory, then a copy for small template files.
`server_safe_path(..., windows=True)` is covered by unit tests and the native
Windows smoke exercises a Unicode model directory.

## Verification and evidence

Runtime builds pin llama.cpp `v1.2.0` build `13368` at commit
`7b923e60af99239b876f33c192b736623ab573cf` from the verified source tarball.
Every runtime package includes `runtime.json`, `LICENSE` and `SHA256SUMS`; the
business release assets and per-file checksums are recorded in the release
manifest and `SHA256SUMS`.

Native free-tier GitHub Actions CI exercises unit/integration tests and
deterministic CLI smoke on Ubuntu 22.04, Ubuntu 24.04, macOS x86_64
(`macos-15-intel`) and Windows x86_64 (`windows-latest`); builds each runtime in
its native environment; runs `smoke_backend.py --include-cpu-fallback` with a
pinned tiny model, Unicode paths, a real chat completion and CPU fallback;
installs, launches and uninstalls cleanly; and verifies universal Mach-O, ELF and
PE formats and architectures. Native `doctor` and clean install/uninstall checks
run on macOS x86_64, Ubuntu 22.04/24.04 and Windows x86_64, plus locally on
Apple Silicon macOS arm64. Local Apple Silicon macOS arm64 verification on an M3 Pro
additionally covers the CLI tests, tiny-model smoke, installer/`doctor`, the full
30B `IQ2_M` model with Metal and full 30B CPU fallback. See
[EVALUATION.md](EVALUATION.md) and [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).
