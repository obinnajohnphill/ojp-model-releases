# Compatibility

## v0.3.1-RC1 cross-platform CLI

| Component | Native-verified / supported | Notes |
|---|---|---|
| macOS universal | arm64 verified locally on Apple M3 Pro (macOS 27.2.1, Metal, CPU fallback, full 30B `IQ2_M`); x86_64 verified natively on GitHub `macos-15-intel` (build, tiny-model smoke, install, `doctor`, launcher, uninstall) | Universal Mach-O binary `[x86_64, arm64]`, minimum macOS 12.0; Metal embedded and enabled on Apple Silicon; CPU fallback verified |
| Linux x86_64 | Built natively on Ubuntu 22.04 with tiny-model runtime smoke and `doctor`; runtime smoke, CLI install/`doctor`/uninstall verified natively on Ubuntu 24.04 | ELF x86_64, x86-64-v3 CPU required (AVX2/FMA/F16C/BMI2); no CUDA/Vulkan |
| Windows x86_64 | Built natively on `windows-latest` with tiny-model runtime smoke, install/uninstall, `doctor` and CMD/PowerShell launcher tests | PE x86_64, static MSVC runtime, x86-64-v3 CPU required; Unicode path bridge verified in native smoke; no CUDA/Vulkan |
| Python | 3.10+ standard library only; 3.12 verified in CI and locally | No third-party Python packages required for the CLI |
| Runtime | Pinned llama.cpp `v1.2.0`, build `13368`, commit `7b923e60af99239b876f33c192b736623ab573cf` | Source tarball SHA-256 verified before native build |
| Foundation model | Muse Glimmer 1.5 30B GGUF from `mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF` | Download-on-demand, pinned size/SHA-256; not bundled |
| Quantisation with full inference evidence | `IQ2_M` (`Muse-Glimmer-1.5-30B.i1-IQ2_M.gguf`, 9,845,178,944 bytes, SHA-256 `3fe4635089eecfee05275f76d68f40507c670dfbc8fe1979a29c257e18b505bc`) | Verified locally on macOS arm64 with Metal and CPU fallback; other pinned quantisations are download-verifiable only |
| LoRA adapter | Existing RC3 MLX-LM adapter preserved | GGUF LoRA adapter and MLX-to-GGUF conversion are not published or verified |

### Not verified or not built in v0.3.1-RC1

| Configuration | Status |
|---|---|
| Windows ARM64, Linux ARM64 | Not built; unsupported by the bundled runtimes |
| CUDA / Vulkan GPU acceleration | Disabled at build time; not tested |
| Full 30B inference on Linux/Windows CI | Not run; hosted runners have insufficient memory/disk. Native CI verifies the runtime with the pinned tiny GGUF smoke model plus CPU fallback |
| Windows 10 itself | Not separately tested; CI used `windows-latest`; minimum is documented as Windows 10/11 x86_64 |
| Higher GGUF quantisations (`IQ1_M`, `IQ2_XS`, `IQ2_S`, `IQ3_M`, `Q3_K_M`, `Q4_K_M`, `Q5_K_M`) | Pinned for download/verification; not inference-tested for quality or speed |
| GGUF LoRA adapter / converted MLX adapter | Not verified; not published |
| ROS/ARM/PowerPC/32-bit platforms | Unsupported |
| Hosts below 18 GiB RAM/unified memory for 30B IQ2_M | Not verified; ~9.2 GiB model plus buffers may cause memory pressure |

## RC3 MLX baseline (preserved)

This document records what was verified for OJP Model v0.3.0-RC3 and what is not supported. If a configuration is not listed as verified, treat it as unsupported until it has been tested and documented.

## 1. Verified environment

| Component | Verified value |
|---|---|
| Operating system | macOS on Apple Silicon (arm64) |
| Development machine | Apple M3 Pro, 18 GiB unified memory |
| Python | 3.12.7 |
| MLX | 0.33.0 |
| MLX Metal | 0.33.0 |
| MLX-LM | 0.32.2 |
| Transformers | 5.27.1 |
| Safetensors | 0.8.0 |
| NumPy | 2.5.5 |
| Hugging Face Hub | 2.8.0 |

The full verified environment is recorded in [`verified-environment.txt`](verified-environment.txt). Direct dependencies are pinned in [`requirements.txt`](requirements.txt).

## 2. Platform compatibility

| Platform | Status | Notes |
|---|---|---|
| macOS 14+ on Apple Silicon (M-series) | Supported | Verified on M3 Pro, 18 GiB |
| macOS on Intel | Not supported | MLX Metal requires Apple Silicon |
| Linux | Not supported | The RC3 runtime imports MLX and uses Metal |
| Windows | Not supported | Not tested; MLX Metal is not available |
| CUDA / NVIDIA | Not supported | The runtime is MLX-only |
| CPU-only inference | Not supported | The runtime sets the MLX GPU device |

Other Apple Silicon chips (M1, M2, M3, M4 families) are expected to work if they have enough unified memory and a compatible macOS/MLX installation, but they were not independently verified for this release. The community quantisation was benchmarked by its author on a 16 GB M2 Pro; OJP's RC3 adapter verification used the M3 Pro 18 GiB machine.

## 3. Foundation checkpoint compatibility

The adapter and `BASE.sha256` are verified against the exact PokeBench checkpoint:

- **Repository:** `PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX`
- **Files:** two safetensors shards, index, config, generation config, tokenizer, chat template, licence and usage policy.
- **Checksums:** [`BASE.sha256`](BASE.sha256).

Other Muse Glimmer checkpoints, other quantisations, the full-precision model, the vision-inclusive model, or a different MLX conversion are **not verified** with this adapter. The adapter tensor shapes are tied to the `muse-glimmer-oqe` architecture and layer numbering. Loading it against a different checkpoint may fail or produce meaningless output. Do not report a different checkpoint as RC3.

The upstream foundation is [Meta Muse Glimmer 1.5 30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B). The vision encoder is stripped in the text checkpoint; this release does not support image input.

## 4. Adapter compatibility

- The adapter is an **MLX-LM adapter**, not a PEFT adapter.
- It is loaded with `mlx_lm.load(model_path, adapter_path=...)`.
- The adapter config is an MLX-LM training configuration, not a PEFT `adapter_config.json`.
- It contains 16 tensors on `model.layers.51` and expects the `muse-glimmer-oqe` module names.
- It must be used with the OJP runtime or equivalent MLX-LM code that applies the adapter strength of 0.25.

Loading the adapter with PEFT, Transformers' `PeftModel`, llama.cpp, Ollama or a generic LoRA loader is not supported.

## 5. Runtime compatibility

| Interface | Status | Notes |
|---|---|---|
| `scripts/ojp_runtime_rc3_optimised.py` CLI | Supported | Verified RC3 entry point |
| Python `load_ojp` / `ask_rc3` | Supported | Used by the CLI and examples |
| Deterministic computational engine | Supported | Independent of the language model |
| Tool registry and ATEM parser | Supported | Unit-tested |
| Experimental loopback API (`ojp_api.py`) | Not in this release | Exists in the private v0.4.0 tree; not a production API |
| OpenAI-compatible API | Not supported | No production API is shipped in RC3 |
| Ollama API | Not supported for RC3 | Earlier Ollama builds do not contain the RC3 adapter |

The RC3 runtime does not open a network listener. It reads the chat template from `configs/ojp-chat-template.jinja`, the system prompt from `configs/system-prompt.txt`, the adapter from `adapters/ojp-model-v0.3.0-rc1` and the foundation from `training/checkpoints/muse-glimmer-oqe`, all relative to the repository root. Running from another directory requires the expected paths or a wrapper that changes to the repository root.

## 6. Ollama compatibility

The local Ollama tags observed in the development environment include:

- `ojp-model:0.2.0`
- `ojp-model:30b`
- `ojp-model:30b-glimmer`
- `ojp-model:30b-optimised`
- `ojp-model:30b-parser`
- `ojp-model:30b-baseline`
- `ojp-model:30b-iq2`

These are earlier customised quantised foundation builds with a system prompt. They do **not** contain the RC3 LoRA adapter. They are not published as RC3 and must not be described as containing the RC3 fine-tuning improvements.

No verified Ollama-compatible RC3 artefact, Modelfile or GGUF conversion is available. If one is produced later, it must be built and verified against the same 21 baseline checks and the RC3 behaviour before it is labelled RC3.

## 7. GGUF and merged model compatibility

GGUF conversion and model merging have not been completed or verified. Do not distribute an unverified conversion or merged model under the RC3 version number. The supported RC3 distribution is the MLX adapter plus runtime described in this repository.

## 8. Hardware memory compatibility

| Unified memory | Status | Notes |
|---|---|---|
| 18 GiB | Verified | Development machine; avoid other heavy applications |
| 16 GiB | May work | Foundation is ~9.23 GiB; memory pressure risk; not independently verified with the RC3 adapter |
| 24 GiB+ | Expected to work | Not independently verified for RC3 |
| 8 GiB | Not supported | Foundation does not fit comfortably |

The RC3 CLI does not enforce an external memory guard. Monitor memory pressure. The v0.4.0 layer-streaming experiments are not part of this release and are unsuitable for interactive use.

## 9. Version compatibility matrix

| OJP Model | Foundation checkpoint | Adapter | Runtime | Status |
|---|---|---|---|---|
| v0.3.0-RC3 | `PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX` | RC1 rank-4 adapter at strength 0.25 | `ojp_runtime_rc3_optimised.py` | Experimental public pre-release |
| v0.3.0-RC2 | Same oQe checkpoint | Earlier RC2 runtime | Internal | Not public |
| v0.3.0-RC1 | Same oQe checkpoint | RC1 rank-4 adapter | Internal | Not public |
| v0.2.0 and earlier Ollama builds | Earlier customised quantised foundation | None | Ollama | Not RC3 |
| v0.4.0 | Same oQe checkpoint | Experimental rank-8 and specialist adapters | Layer streaming / loopback API | Internal research; not released |

## 10. Compatibility checks

Before reporting a compatibility result:

1. Verify the release checksums with `./scripts/verify.sh`.
2. Record the macOS version, chip, unified memory, Python version, MLX version and MLX-LM version.
3. Record the foundation checkpoint checksums against `BASE.sha256`.
4. Record the exact command, reasoning level, adapter strength, token limits and tool setting.
5. Keep the raw output and distinguish completed final answers from incomplete or malformed generations.
6. Do not compare runs made with different settings.

Compatibility reports can be opened as issues in the [release repository](https://github.com/obinnajohnphill/ojp-model-releases/issues). Please do not include confidential information, credentials or personal data.
