# Cross-platform CLI pre-release (v0.3.2-rc1)

The experimental **OJP Model v0.3.2-rc1** pre-release extends the cross-platform
command-line runner using a bundled llama.cpp/GGUF runtime with CPU runtime
variants, automatic CPU feature selection, memory profiles, streaming output and
benchmark/security tooling. It preserves the RC3 MLX baseline unchanged and does
not bundle foundation weights. RC3 MLX installation instructions are retained
below.

## Supported platforms and minimums

| Platform | Minimum requirements | Release runtime archive |
|---|---|---|
| macOS universal | macOS 12.0+; Apple Silicon arm64 with Metal, or Intel x86_64 CPU; Python 3.10+ (3.12 verified) | `ojp-runtime-macos-universal.zip` |
| Linux x86_64 | Ubuntu 22.04/24.04 or compatible (glibc 2.35 build baseline); x86_64 CPU; bundled baseline, x86-64-v2 and x86-64-v3/AVX2 variants selected automatically; Python 3.10+ | `ojp-runtime-linux-x86_64.zip` |
| Windows x86_64 | Windows 10/11 x86_64; x86-64-v3 CPU (AVX2/FMA/F16C/BMI2); PowerShell or CMD; Python 3.10+ | `ojp-runtime-windows-x86_64.zip` |

The `IQ2_M` GGUF foundation is approximately 9.2 GiB; 18 GiB unified memory is
verified on Apple Silicon and **16 GiB is not empirically verified** for full 30B
`IQ2_M` inference. The smaller `IQ1_M` quantisation is 7.06 GiB; it was downloaded
and loaded with the low-memory profile, but its output failed OJP structured
response parsing (degraded quality) and it is not recommended as a validated
configuration. Allow at least 10 GiB free disk for `IQ2_M` plus runtime. Full 30B
evidence on Apple Silicon macOS is recorded in
[docs/EVALUATION.md](docs/EVALUATION.md); Linux x86-64 container and
translated-environment evidence is labelled separately from native x86-64
hardware verification; native Windows 10/11 and Linux x86-64 30B hardware
verification remains pending suitable machines. Windows ARM64, Linux ARM64,
CUDA and Vulkan are not published as verified runtimes.

## 1. Download and verify v0.3.2-rc1

Download the release documentation and assets from
<https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.2-rc1>:

- `ojp-model-v0.3.2-rc1-public.zip` - public source/CLI package (no foundation weights)
- `ojp-runtime-macos-universal.zip`
- `ojp-runtime-linux-x86_64.zip` (contains `baseline`, `x86-64-v2` and `x86-64-v3` binaries)
- `ojp-runtime-windows-x86_64.zip` (x86-64-v3 runtime)
- `SHA256SUMS` and `RELEASE_MANIFEST.json`

Verify before extracting or running anything:

```sh
shasum -a 256 -c SHA256SUMS
unzip ojp-model-v0.3.2-rc1-public.zip
cd ojp-model-v0.3.2-rc1
```

On Windows use `certutil -hashfile <file> SHA256` or
`Get-FileHash -Algorithm SHA256 <file>` and compare with `SHA256SUMS`. Windows
x64 builds are unsigned; expect SmartScreen warnings and verify checksums before
running.

## 2. Install the CLI and runtime

The installer validates runtime archive checksums, executable formats,
architectures, `runtime.json`, every bundled CPU variant and
`llama-server --version` before installing into `OJP_HOME` (default
`~/.ojp-model` on POSIX, `%LOCALAPPDATA%\ojp-model` on Windows). It can also
install from an extracted `runtime/<platform-key>/` directory using
`--runtime-dir`.

macOS/Linux:

```sh
python3.12 scripts/ojp_install.py install \
  --runtime-archive /path/to/ojp-runtime-macos-universal.zip \
  --home "$HOME/.ojp-model"
export PATH="$HOME/.ojp-model/bin:$PATH"
```

Windows PowerShell (use `ojp-runtime-windows-x86_64.zip`):

```powershell
python scripts\ojp_install.py install `
  --runtime-archive C:\path\to\ojp-runtime-windows-x86_64.zip `
  --home "$env:LOCALAPPDATA\ojp-model"
$env:Path = "$env:LOCALAPPDATA\ojp-model\bin;$env:Path"
```

You can also run directly from the extracted source root with
`./launchers/ojp-model --server-binary /path/to/llama-server ...`,
`.\launchers\ojp-model.cmd` or `.\launchers\ojp-model.ps1` with
`OJP_LLAMA_SERVER`.

## 3. Download, verify and run the model

```sh
ojp-model --version
ojp-model doctor
ojp-model models
ojp-model download iq2_m
ojp-model verify iq2_m
ojp-model ask --reasoning low "In one sentence, what is OJP Model?"
ojp-model ask --stream --reasoning low "Explain why verified builds matter."
ojp-model ask --profile low-memory --reasoning low "Reply with READY."
ojp-model ask --reasoning high --tools always "Calculate 17 * 23"
ojp-model chat
ojp-model benchmark --runs 1 --max-tokens 64 --output benchmark.json
ojp-model smoke
```

`download iq2_m` fetches the pinned ~9.2 GiB GGUF from
`mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF` and verifies size and SHA-256. The
registry includes nine pinned quantisations, including upstream `Q6_K`; `Q8_0`
is not published upstream. Only quantisations marked inference-verified in
[docs/EVALUATION.md](docs/EVALUATION.md) have full 30B evidence; others are
pinned for download/verification. To use an existing local model file, pass
`--model-path /path/to/model.gguf` or set `OJP_MODEL_PATH`. Paths may contain
Unicode; on Windows a transparent ASCII bridge avoids duplicating model data.

Profiles and runtime options (`--profile low-memory|balanced|performance|gpu`,
`--batch-size`, `--ubatch-size`, `--cache-type-k`, `--cache-type-v`,
`--mmap/--no-mmap`, `--mlock`, `--flash-attn`, `--backend`, `--cpu-variant`,
`--stream`) plus environment variables (`OJP_HOME`, `OJP_MODEL`,
`OJP_MODEL_PATH`, `OJP_PROFILE`, `OJP_CTX_SIZE`, `OJP_MAX_TOKENS`,
`OJP_GPU_LAYERS`, `OJP_BACKEND`, `OJP_CPU_VARIANT`, `OJP_THREADS`,
`OJP_REASONING`, `OJP_TOOL_POLICY`, `OJP_LLAMA_SERVER` and others) are documented
in [docs/CROSS_PLATFORM_CLI.md](docs/CROSS_PLATFORM_CLI.md). `--gpu-layers 0`
forces CPU fallback; `auto` uses Metal on Apple Silicon where available. CUDA
and Vulkan are build-supported but not published as verified runtimes.

## 4. Upgrade and clean uninstall

Re-running `ojp_install.py install` with a newer package/runtime upgrades the app
while preserving models, configuration and logs. Uninstall the app and launchers
while preserving user data:

```sh
python3.12 scripts/ojp_install.py uninstall --home "$HOME/.ojp-model"
python3.12 scripts/ojp_install.py status --home "$HOME/.ojp-model"
```

Remove everything including downloaded models and configuration:

```sh
python3.12 scripts/ojp_install.py uninstall --home "$HOME/.ojp-model" --purge
```

## Limitations

Experimental public pre-release only; not production-approved. No desktop
application is supplied. Full 30B inference evidence is platform-labelled and
hardware-dependent; native Windows and Linux x86-64 30B hardware verification is
still pending. CUDA/Vulkan GPU acceleration and ARM64 builds are not verified as
supported. Only explicitly verified quantisations have inference evidence, and
quality/latency have not been independently evaluated. No GGUF LoRA adapter or
MLX-to-GGUF conversion is published or verified.

---

# RC3 MLX installation (preserved baseline)

# Installation

This guide installs the experimental **OJP Model v0.3.0-RC3** release package on
Apple Silicon macOS. The foundation weights are not bundled and must be obtained
separately from the upstream publisher.

## Prerequisites

- Apple Silicon Mac running macOS with Metal support.
- At least 18 GiB unified memory recommended. The base checkpoint is roughly
  9.2 GiB before inference buffers.
- Python 3.12 and `pip`.
- `shasum` and `unzip` (included with macOS).
- A separately obtained MLX checkpoint of Meta Muse Glimmer 1.5 30B in the
  community `oQe` mixed-precision text quantisation. See [NOTICE](NOTICE) for the
  upstream links. Review the upstream licence and Muse Glimmer Usage Policy before
  use.

Do not run training, evaluation or inference concurrently on the same machine. Stop
other memory-intensive applications before loading the base.

## 1. Download and verify the release

Download from the release page:
<https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.0-rc3>

You need `ojp-model-v0.3.0-rc3-public.zip` and the `SHA256SUMS` asset (or clone
the releases repository). Obtain the checksum manifest through a trusted path or
from the release page. Verify in the directory containing both files:

```sh
shasum -a 256 -c SHA256SUMS
```

The manifest lists the release assets. If you only downloaded the archive, compare
its line manually:

```sh
shasum -a 256 ojp-model-v0.3.0-rc3-public.zip
```

Do not extract or run an archive whose checksum does not match.

## 2. Extract the archive

Extract into an empty directory and enter the extracted root:

```sh
unzip ojp-model-v0.3.0-rc3-public.zip
cd ojp-model-v0.3.0-rc3
```

Verify the archive's internal payload manifest:

```sh
shasum -a 256 -c SHA256SUMS
```

The archive contains the RC3 adapter weights and configuration, runtime scripts,
chat template, system prompt, benchmark results, requirements, install and verify
scripts, model card, licences and checksums. It does **not** contain foundation
weights.

## 3. Link the separately obtained foundation

The runtime expects the base checkpoint at
`training/checkpoints/muse-glimmer-oqe` relative to the archive root. Replace the
placeholder with the directory where you obtained the verified checkpoint:

```sh
mkdir -p training/checkpoints
ln -s /path/to/muse-glimmer-oqe training/checkpoints/muse-glimmer-oqe
```

`BASE.sha256` records the expected file hashes of the verified local checkpoint,
including both weight shards, metadata, tokenizer and upstream notices. From the
archive root, check the linked base:

```sh
shasum -a 256 -c BASE.sha256
```

If your separately obtained upstream checkpoint differs, stop and resolve the
provenance and compatibility difference instead of bypassing the check.

## 4. Create the Python environment

Use Python 3.12 and a fresh virtual environment:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

Direct dependencies are pinned in `requirements.txt`:

```text
mlx==0.33.0
mlx-metal==0.33.0
mlx-lm==0.32.2
transformers==5.27.1
safetensors==0.8.0
numpy==2.5.5
```

The separately verified environment is recorded in `verified-environment.txt`.
The installation was tested on macOS Apple Silicon with Python 3.12 and the direct
dependencies above. Transitive versions are not fully locked by `requirements.txt`;
use a trusted wheel cache or internal mirror if required.

## 5. Verify and run

Run the deterministic checks and a short prompt:

```sh
python scripts/test_ojp_compute.py
python scripts/test_ojp_tool_registry.py
python scripts/test_ojp_atem.py
python scripts/ojp_runtime_rc3_optimised.py "Calculate 4 * 7" --max-tokens 96
```

Synthetic tests overwrite their result files in `benchmarks/` with fresh timings;
that is expected. The original evidence hashes are in the release manifest and
baseline `SHA256SUMS` shipped with the release.

If you prefer the guided script, run from the extracted archive root (or from a
clone of the releases repository):

```sh
./scripts/install.sh --skip-foundation --foundation-path /path/to/muse-glimmer-oqe
```

The script checks for macOS on Apple Silicon and Python 3.12, creates a local
`.venv`, installs the pinned dependencies, ensures the verified adapter assets are
present, verifies the payload against `SHA256SUMS` and runs the deterministic
checks. Without `--skip-foundation` it also downloads the authorised quantised
checkpoint (`PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX`, approximately 9.23 GiB)
from Hugging Face into `training/checkpoints/muse-glimmer-oqe` and verifies it
against `BASE.sha256`. To reuse an existing verified copy, pass `--skip-foundation`
together with `--foundation-path` (or set `OJP_FOUNDATION_PATH`). It never bundles
foundation weights.

## 6. Optional experimental loopback API

The standalone API is experimental and must remain bound to loopback:

```sh
export OJP_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python scripts/ojp_api.py &
```

See [docs/LOCAL_API.md](docs/LOCAL_API.md) for endpoints, limits and safety notes.
Do not expose the gateway publicly.

## Troubleshooting

- **Memory pressure or swap growth:** stop other workloads, use `--max-tokens 96`
  for a minimal check and do not run concurrent MLX jobs.
- **Checksum mismatch:** re-download through a trusted source, confirm the manifest
  matches the release tag, and do not load mismatched weights.
- **Python version error:** use Python 3.12; other versions are not part of the
  verified environment.
- **Unsupported platform:** RC3 is verified only for Apple Silicon MLX. There is
  no verified Linux, CUDA, Windows, GGUF or Ollama build.
- **Model card and limitations:** read [MODEL_CARD.md](MODEL_CARD.md) and
  [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) before using outputs.
