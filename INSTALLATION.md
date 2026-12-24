# Cross-platform CLI pre-release (v0.3.1-RC1)

The experimental **OJP Model v0.3.1-RC1** pre-release adds a cross-platform command-line runner using a bundled llama.cpp/GGUF runtime. It preserves the RC3 MLX baseline unchanged and does not bundle foundation weights. The RC3 MLX installation instructions are retained below.

## Supported platforms and minimum requirements

| Platform | Minimum requirements | Release runtime archive |
|---|---|---|
| macOS universal | macOS 12.0+; Apple Silicon arm64 with Metal or Intel x86_64 CPU or available acceleration; Python 3.10+ (3.12 verified) | `ojp-runtime-macos-universal.zip` |
| Linux x86_64 | Ubuntu 22.04/24.04 or compatible; x86-64-v3 CPU (SSE4.2/AVX/AVX2/BMI2 plus FMA/F16C); Python 3.10+ | `ojp-runtime-linux-x86_64.zip` |
| Windows x86_64 | Windows 10/11; x86-64-v3 CPU; PowerShell or CMD; Python 3.10+ | `ojp-runtime-windows-x86_64.zip` |

`IQ2_M` GGUF weights are approximately 9.2 GiB; 18 GiB RAM/unified memory is recommended and 16 GiB is not verified for full 30B inference. Allow at least 10 GiB free disk for the model plus runtime. Native verification covers macOS arm64 locally (Apple M3 Pro, Metal, CPU fallback and full 30B `IQ2_M`), macOS x86_64 (`macos-15-intel`), Ubuntu 22.04/24.04 x86_64 and Windows x86_64 (`windows-latest`). Full 30B inference was executed and benchmarked on macOS arm64 only; CI hosts use the pinned tiny-model backend smoke because hosted runners lack memory/disk for the 30B quantisation. Windows ARM64, Linux ARM64, CUDA and Vulkan are not built or verified.

## 1. Download and verify v0.3.1-RC1

Download assets from <https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.1-rc1>:

- `ojp-model-v0.3.1-rc1-public.zip` — public source/CLI package (no foundation weights)
- `ojp-runtime-macos-universal.zip`
- `ojp-runtime-linux-x86_64.zip`
- `ojp-runtime-windows-x86_64.zip`
- `RELEASE_MANIFEST.json`, `MODEL_CARD.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `ojp-model-banner.png`
- `SHA256SUMS`

Verify checksums before extracting or running anything:

```sh
shasum -a 256 -c SHA256SUMS
unzip ojp-model-v0.3.1-rc1-public.zip
cd ojp-model-v0.3.1-rc1
```

On Windows use `Get-FileHash -Algorithm SHA256 <file>` or `certutil -hashfile <file> SHA256` and compare with `SHA256SUMS`.

## 2. Install the CLI and runtime

The installer validates the runtime archive checksums, executable format, architecture, `runtime.json` metadata and `llama-server --version` before installing into `OJP_HOME` (default `~/.local/share/ojp-model` on POSIX; `%LOCALAPPDATA%\ojp-model` on Windows). It can also install from an extracted `runtime/<platform-key>/` directory using `--runtime-dir`.

macOS/Linux:

```sh
python3.12 scripts/ojp_install.py install \
  --runtime-archive /path/to/ojp-runtime-macos-universal.zip \
  --home "$HOME/.local/share/ojp-model"
export PATH="$HOME/.local/share/ojp-model/bin:$PATH"
```

Windows PowerShell (use `ojp-runtime-windows-x86_64.zip`):

```powershell
python scripts\ojp_install.py install `
  --runtime-archive C:\path\to\ojp-runtime-windows-x86_64.zip `
  --home "$env:LOCALAPPDATA\ojp-model"
$env:Path = "$env:LOCALAPPDATA\ojp-model\bin;$env:Path"
```

You can also run directly from the extracted source root with `./launchers/ojp-model --server-binary /path/to/llama-server ...`, `.\launchers\ojp-model.cmd` or `.\launchers\ojp-model.ps1` with `OJP_LLAMA_SERVER`.

## 3. Download, verify and run the model

```sh
ojp-model --version
ojp-model doctor
ojp-model models
ojp-model download iq2_m
ojp-model verify iq2_m
ojp-model ask --max-tokens 128 "In one sentence, what is OJP Model?"
ojp-model ask --reasoning high --tools always "Calculate 17 * 23"
ojp-model chat
ojp-model benchmark --runs 1 --max-tokens 64 --output benchmark.json
ojp-model smoke
```

`download iq2_m` fetches the pinned ~9.2 GiB GGUF from `mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF` and verifies size and SHA-256. Only `IQ2_M` has full 30B inference evidence; other registry quantisations are pinned for download/verification but not inference-tested. To use an existing local model file, pass `--model-path /path/to/model.gguf` or set `OJP_MODEL_PATH`. Paths may contain Unicode; on Windows a transparent ASCII bridge is used for `llama-server` arguments.

Configuration and environment variables (`OJP_HOME`, `OJP_MODEL`, `OJP_MODEL_PATH`, `OJP_CTX_SIZE`, `OJP_MAX_TOKENS`, `OJP_GPU_LAYERS`, `OJP_THREADS`, `OJP_REASONING`, `OJP_TOOL_POLICY`, `OJP_LLAMA_SERVER` and others) are documented in [docs/CROSS_PLATFORM_CLI.md](docs/CROSS_PLATFORM_CLI.md). `--gpu-layers 0` forces CPU fallback; `auto` uses Metal on Apple Silicon where available. CUDA and Vulkan are disabled in the shipped Linux/Windows runtimes.

## 4. Upgrade and clean uninstall

Re-running `ojp_install.py install` with a newer package/runtime upgrades the app while preserving models, configuration and logs. Uninstall the app and launchers while preserving user data:

```sh
python3.12 scripts/ojp_install.py uninstall --home "$HOME/.local/share/ojp-model"
python3.12 scripts/ojp_install.py status --home "$HOME/.local/share/ojp-model"
```

Remove everything including downloaded models and configuration:

```sh
python3.12 scripts/ojp_install.py uninstall --home "$HOME/.local/share/ojp-model" --purge
```

## Limitations

Experimental pre-release only; not production-approved. No desktop application is supplied. Full 30B inference was not run on Linux or Windows CI hosts; macOS x86_64, Ubuntu and Windows CI hosts are native-verified for build, tiny-model transport smoke, Unicode paths, CPU fallback, `doctor`, install/launchers/uninstall and clean uninstall/purge, with `doctor` also verified locally on macOS arm64. Only `IQ2_M` has inference evidence, and quality/latency have not been independently evaluated. No GGUF LoRA adapter or MLX-to-GGUF conversion is published or verified.

---

# RC3 MLX installation (preserved baseline)

# Installation

OJP Model v0.3.0-RC3 is a local, experimental pre-release for macOS on Apple Silicon. This guide covers the verified MLX adapter distribution. It does not cover Ollama, GGUF or model merging; those formats are not part of this release.

## 1. Requirements

| Requirement | Detail |
|---|---|
| Operating system | macOS on Apple Silicon (arm64) |
| Python | 3.12 |
| Inference framework | Apple MLX 0.33.0 and MLX-LM 0.32.2 |
| Disk | Approximately 10 GiB free for the foundation checkpoint, package and environment |
| Memory | 18 GiB unified memory recommended; 16 GiB systems may work with memory pressure |
| Network | Needed to download the authorised foundation checkpoint from Hugging Face |
| Paid services | None |

The foundation checkpoint is not bundled with OJP Model. It is downloaded from the authorised upstream repository:

- `PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX` (quantised checkpoint, approximately 9.23 GiB)
- Upstream foundation: `meta-models/Muse-Glimmer-1.5-30B` (Muse Glimmer 1.5 by Meta)

Use of the foundation checkpoint is subject to the Apache License 2.0 and the Muse Glimmer Usage Policy. Review [`licenses/Muse-Glimmer-Usage-Policy.md`](licenses/Muse-Glimmer-Usage-Policy.md) before use.

## 2. Install from the release archive

Download the archive and checksums from the [v0.3.0-rc3 release](https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.0-rc3):

```bash
mkdir -p ~/ojp-model && cd ~/ojp-model
curl -L -O https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/ojp-model-v0.3.0-rc3-public.zip
curl -L -O https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/SHA256SUMS
shasum -a 256 -c SHA256SUMS
unzip ojp-model-v0.3.0-rc3-public.zip
cd ojp-model-v0.3.0-rc3
```

The archive contains the adapter weights, runtime, configuration, documentation, benchmarks, licence notices and installation scripts. It does not contain the foundation weights.

Install:

```bash
chmod +x scripts/install.sh scripts/verify.sh scripts/download_foundation.sh scripts/download_adapter.sh
./scripts/install.sh
```

## 3. Install from Git

```bash
git clone https://github.com/obinnajohnphill/ojp-model-releases.git
cd ojp-model-releases
chmod +x scripts/install.sh scripts/verify.sh scripts/download_foundation.sh scripts/download_adapter.sh
./scripts/install.sh
```

The Git repository contains the source, documentation, configuration and scripts. The adapter weights and configuration are distributed as release assets; `install.sh` downloads and verifies them from the official release automatically. The archive is provided for convenience and for offline checksum verification.

## 4. Manual installation

If you prefer to install step by step:

```bash
# 1. Create a Python 3.12 virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# 2. Install the pinned direct dependencies and download tooling
python -m pip install --upgrade pip
python -m pip install -r requirements.txt "huggingface_hub==2.8.0"

# 3. Download the verified adapter assets and the authorised foundation checkpoint
./scripts/download_adapter.sh
./scripts/download_foundation.sh

# 4. Verify release and foundation checksums, then run deterministic tests
./scripts/verify.sh
```

The foundation checkpoint is placed at `training/checkpoints/muse-glimmer-oqe`. The runtime resolves that path relative to the repository root.

### Using an existing foundation checkpoint

If you already have the checkpoint at another path, pass it to the installer or downloader:

```bash
./scripts/install.sh --foundation-path /path/to/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX
```

or:

```bash
OJP_FOUNDATION_PATH=/path/to/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX ./scripts/download_foundation.sh
```

The installer creates a symbolic link at `training/checkpoints/muse-glimmer-oqe` so the runtime and `BASE.sha256` can resolve it. If a real directory already exists at that path, the installer leaves it in place.

## 5. Verify the installation

```bash
./scripts/verify.sh
```

This checks:

- `SHA256SUMS` for every release file, including the adapter.
- `BASE.sha256` for the foundation checkpoint, when present.
- Python compilation of the runtime scripts.
- The deterministic computational engine (217 checks), tool registry (24 checks) and ATEM parser (14 checks).

To verify the release files without the foundation checkpoint:

```bash
./scripts/verify.sh --skip-foundation
```

The verification does not load the language model and does not run a generation. It is safe to run in a clean packaging environment.

## 6. First generation

Activate the environment and run a deterministic fast-path request:

```bash
source .venv/bin/activate
python scripts/ojp_runtime_rc3_optimised.py \
  "Calculate 17 multiplied by 23. Return only the number."
```

Then try a native tool-calling request:

```bash
python scripts/ojp_runtime_rc3_optimised.py \
  "Use the calculate tool to compute 17 * 23. Return only the resulting number." \
  --reasoning low --max-tokens 256 --diagnostics
```

The first load takes time and memory. The diagnostic output includes the reasoning policy, tool policy, tool calls, generation tokens and elapsed seconds.

## 7. Clean environment verification

The release was verified in a fresh Python 3.12 virtual environment created from the archive:

1. The archive was extracted into an empty directory.
2. `shasum -a 256 -c SHA256SUMS` passed for every release file.
3. The pinned dependencies installed from `requirements.txt` plus `huggingface_hub==2.8.0`.
4. The foundation checkpoint was verified against `BASE.sha256`.
5. The deterministic computational engine, tool registry and ATEM parser tests passed.
6. The adapter loaded and a native tool-calling generation completed.

See [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) for the recorded results and [`verified-environment.txt`](verified-environment.txt) for the full environment.

## 8. Troubleshooting

### `Python 3.12 is required`

Install Python 3.12 and make it available as `python3.12` or `python3`. The installer checks for 3.12 explicitly.

### `OJP Model v0.3.0-RC3 requires macOS on Apple Silicon`

The release uses Apple MLX and runs only on macOS arm64. Linux, Windows, CUDA and CPU-only inference are not supported. Use `--skip-platform-check` only for packaging or deterministic tests.

### `shasum: ... FAILED`

Do not run a release with failed checksums. Re-download the release archive and `SHA256SUMS` from the GitHub release. Check that no file was modified locally. If a foundation file fails, re-download the foundation checkpoint.

### Hugging Face download fails

Check network access to `huggingface.co`. The checkpoint is public and does not require a token. If your network blocks Hugging Face, download the files from another authorised source and pass the directory with `--foundation-path`. Do not substitute a different checkpoint; the adapter and `BASE.sha256` are verified against the oQe 9.2G checkpoint.

### `ModuleNotFoundError: mlx`

Activate the virtual environment (`source .venv/bin/activate`) or run the script with `.venv/bin/python`. MLX is installed only in the virtual environment.

### Memory pressure or swap

The foundation is approximately 9.23 GiB. Close other model servers, browsers and memory-heavy applications. Use a machine with 18 GiB or more unified memory where possible. The RC3 CLI does not enforce an external memory guard. If the system reports memory pressure, stop and free memory before retrying.

### Generation stops at the token limit

Increase `--max-tokens` for that run, or use a reasoning level appropriate to the task. Native tool calling can require multiple rounds; the runtime caps rounds at 5 and tool calls at 8. Do not compare runs with different token limits.

### `Generation did not produce a verified completed final response`

The CLI exits non-zero when generation does not complete. Re-run with `--diagnostics` to see the finish reason, attempts and tool trace. Check memory and token limits. For a deterministic calculation, use the exact fast-path phrasing or run the computational engine directly.

### `No such file or directory: training/checkpoints/muse-glimmer-oqe`

Run the commands from the repository root, or create the expected link:

```bash
mkdir -p training/checkpoints
ln -sfn /path/to/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX training/checkpoints/muse-glimmer-oqe
```

## 9. Uninstall

Remove the virtual environment and the downloaded foundation:

```bash
rm -rf .venv
rm -rf training/checkpoints/muse-glimmer-oqe
```

If you used a custom foundation path outside the repository, remove that directory only if you no longer need it and understand its contents.

## 10. Cost

Installation and local inference require no paid services, cloud computing, storage or API credits. The only resources used are your local hardware, disk space and network connection. The release was developed and verified at zero additional financial expenditure.

## 11. Other distribution formats

### MLX adapter distribution (supported)

This repository and the `v0.3.0-rc3` release archive are the supported RC3 distribution.

### Ollama (not supported for RC3)

The local Ollama tags `ojp-model:0.2.0`, `ojp-model:30b` and related tags contain the earlier customised quantised foundation with a system prompt. They do **not** contain the RC3 LoRA adapter. Do not present them as RC3. No verified Ollama-compatible RC3 artefact has been published.

### GGUF and merged models (not available)

GGUF conversion and model merging have not been completed or verified for RC3. Do not use an unverified conversion and label it as RC3.
