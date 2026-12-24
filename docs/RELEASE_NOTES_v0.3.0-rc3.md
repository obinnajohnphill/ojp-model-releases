# OJP Model v0.3.0-RC3 — Initial Public Release

**Classification:** Experimental public pre-release
**Release date:** 22 December 2026
**Tag:** `v0.3.0-rc3`
**Developer:** OJP Applications Ltd
**Licence:** Apache License 2.0, with upstream Muse Glimmer 1.5 notices and usage policy

> **Experimental public pre-release. Not production-ready. Not comprehensively independently validated.**

## Overview

This is the first public release of OJP Model, a locally deployable AI model customised and fine-tuned by OJP Applications Ltd on the Muse Glimmer 1.5 foundation. It packages a verified rank-4 LoRA adapter, an Apple MLX inference runtime, a British English chat template and system prompt, a bounded deterministic computational engine, an adaptive reasoning policy and a native tool-calling protocol (ATEM).

Foundation weights are **not** bundled. The installer downloads the authorised quantised checkpoint from Hugging Face and verifies it against `BASE.sha256`. Training datasets are not distributed.

## Download

Release assets on GitHub:

- `ojp-model-v0.3.0-rc3-public.zip` — complete source, adapter, configuration, documentation and scripts (no foundation weights)
- `RELEASE_MANIFEST.json` — release metadata and verification references
- `MODEL_CARD.md` — model card
- `LICENSE` — Apache License 2.0
- `THIRD_PARTY_NOTICES.md` — upstream attribution
- `ojp-model-v0.3.0-rc3-adapter.safetensors` — standalone adapter file
- `adapter_config.json` — adapter training configuration
- `ojp-model-banner.png` — OJP Model banner
- `SHA256SUMS` — checksums for the release assets

## Quick installation

Requires macOS on Apple Silicon (arm64), Python 3.12, and approximately 10 GiB free disk.

```bash
mkdir -p ~/ojp-model && cd ~/ojp-model
curl -L -O https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/ojp-model-v0.3.0-rc3-public.zip
curl -L -O https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/SHA256SUMS
shasum -a 256 -c SHA256SUMS
unzip ojp-model-v0.3.0-rc3-public.zip
cd ojp-model-v0.3.0-rc3
chmod +x scripts/install.sh scripts/verify.sh scripts/download_foundation.sh
./scripts/install.sh
```

First generation:

```bash
.venv/bin/python scripts/ojp_runtime_rc3_optimised.py "Calculate 4 * 7" --max-tokens 96 --diagnostics
```

See [INSTALLATION.md](https://github.com/obinnajohnphill/ojp-model-releases/blob/main/INSTALLATION.md) for manual installation, verification and troubleshooting.

## What is included

- Verified RC1 rank-4 LoRA adapter (503,808 parameters, layer 51, strength 0.25)
- Adapter configuration and training provenance
- Verified RC3 MLX runtime (`scripts/ojp_runtime_rc3_optimised.py`)
- Deterministic computational engine (`scripts/ojp_compute.py`)
- Tool registry and ATEM protocol parser (`scripts/ojp_tool_registry.py`, `scripts/ojp_atem.py`)
- Adaptive reasoning and tool-availability policies (`scripts/ojp_reasoning.py`, `scripts/ojp_tool_policy.py`)
- British English chat template and system prompt
- Installation, foundation-download and verification scripts
- Pinned dependency manifest and verified environment record
- Internal benchmark evidence
- Model card, compatibility matrix, security policy, contribution guidelines and upstream notices
- SHA-256 checksum manifests
- OJP Model branding assets

## What is not included

- Foundation weights (downloaded separately from `PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX`)
- Training datasets and legacy specialist drafts
- v0.4.0 datasets, checkpoints, adapters, API server or evaluation traces
- A production HTTP API server
- GGUF conversions or merged model weights
- Earlier Ollama builds presented as RC3

## Verified evidence

All results are internal engineering evaluations with small sample sizes on one Apple M3 Pro, 18 GiB machine. They are not general intelligence benchmarks or independent validation.

| Check | Result |
|---|---:|
| Integrated capability evaluation | 20/20, average 15.02 s |
| Deterministic computational engine | 217/217 |
| Tool registry validation | 24/24 |
| ATEM parser validation | 14/14 |
| Adaptive reasoning evaluation | 7/7 |
| Adaptive latency reduction | 35.59% (18.88 s → 12.16 s) |
| Native tool smoke tests (fresh re-run) | 4/4 prompts, 5/5 tool invocations, average 56.95 s |
| Baseline release integrity | 21/21 |

The earlier 4/4 native smoke result in `benchmarks/tool-benchmark.json` was produced against the older `ojp-model:0.2.0` Ollama build, not RC3. It is not used as RC3 evidence.

## Upgrade and compatibility notes

- **MLX adapter only.** The adapter is an MLX-LM adapter, not PEFT format. It is loaded with `mlx_lm.load(..., adapter_path=...)` and scaled to strength 0.25 by the OJP runtime.
- **Apple Silicon only.** macOS arm64 with MLX 0.33.0 and MLX-LM 0.32.2. Linux, Windows, CUDA and CPU-only inference are not supported.
- **No production API.** RC3 is a local CLI and Python runtime. The experimental loopback API is private v0.4.0 research.
- **Earlier Ollama tags are different.** `ojp-model:0.2.0` and related tags contain the earlier customised quantised foundation with a system prompt. They do not contain the RC3 adapter.
- **Foundation must match.** The adapter is verified only against `PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX`. Do not substitute another checkpoint.

## Known limitations

- Not independently validated; evaluation is internal and small-sample.
- Not production-ready; no production security audit or threat model.
- Rank-4, single-layer adapter with limited capacity.
- Synthetic, template-based training data; data not distributed and redistribution review remains open.
- Heuristic reasoning and tool-availability policies.
- Native tool calling is slow (average 56.95 s in the smoke suite) and evaluated on four prompts that name the intended tool.
- MLX-only, Apple Silicon-only; approximately 9.23 GiB foundation; memory pressure risk on 16 GiB machines.
- Prompt injection remains possible; do not give the model authority over consequential actions.
- British English is a default behaviour, not a guarantee.
- No model merging, GGUF conversion or verified Ollama package for RC3.
- Long-context, multi-turn, adversarial, fairness and safety evaluation remain incomplete.
- v0.4.0 research is incomplete and not released.

## Licensing and attribution

OJP Applications Ltd's contributions — adapter, runtime, configuration, documentation and evaluation scripts — are licensed under the Apache License 2.0. The upstream Muse Glimmer 1.5 foundation and PokeBench oQe quantisation are Apache 2.0; the Muse Glimmer Usage Policy applies. The licence, notice and usage policy are preserved in the repository and release assets.

OJP Applications Ltd is not affiliated with Meta, PokeBench, Apple or Hugging Face. OJP Model is an independent experimental project. OJP Model is a customisation of Muse Glimmer 1.5 and is not a foundation model trained from scratch.

## Links

- Release repository: [github.com/obinnajohnphill/ojp-model-releases](https://github.com/obinnajohnphill/ojp-model-releases)
- Source and development (private): [github.com/obinnajohnphill/ojp-model](https://github.com/obinnajohnphill/ojp-model)
- Company website: [ojpapps.com](https://ojpapps.com/)
- Model card: [MODEL_CARD.md](https://github.com/obinnajohnphill/ojp-model-releases/blob/main/MODEL_CARD.md)
- Security policy: [SECURITY.md](https://github.com/obinnajohnphill/ojp-model-releases/blob/main/SECURITY.md)

**OJP Model v0.3.0-RC3 — Initial Public Release.** Experimental. Not production-ready. Not comprehensively independently validated.
