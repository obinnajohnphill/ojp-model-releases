# Compatibility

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
