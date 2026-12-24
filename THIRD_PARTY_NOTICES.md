# Third-party notices and upstream attribution

OJP Model v0.3.0-RC3 and v0.3.1-RC1 are customisations/runtimes based on the Muse Glimmer 1.5 foundation. OJP Applications Ltd's contributions are licensed under the Apache License 2.0. The following upstream works and notices are preserved.

## Muse Glimmer 1.5 30B

- **Owner:** Meta Platforms, Inc. and affiliates.
- **Repository:** [https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B).
- **Licence:** Apache License 2.0. The full licence text is in [`licenses/Apache-2.0.txt`](licenses/Apache-2.0.txt) and [`LICENSE`](LICENSE).
- **Usage policy:** The Muse Glimmer Usage Policy applies to access and use of Muse Glimmer and derivative models. A copy is preserved in [`licenses/Muse-Glimmer-Usage-Policy.md`](licenses/Muse-Glimmer-Usage-Policy.md). The current upstream copy is at [https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/main/USAGE_POLICY.md](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/main/USAGE_POLICY.md).
- **Relationship:** OJP Model is a derivative customisation of Muse Glimmer 1.5. OJP Applications Ltd is not affiliated with Meta. OJP Model is not an official Meta product.
- **Bundling:** Foundation weights are not distributed in this repository or its release assets. The installer retrieves the authorised quantised checkpoint from Hugging Face.


## llama.cpp / ggml runtime (v0.3.1-RC1)

- **Owner:** ggml-org and the llama.cpp contributors.
- **Repository:** [https://github.com/ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp).
- **Licence:** MIT License. The upstream licence text is included in each bundled runtime archive as `LICENSE` (under `runtime/<platform-key>/`).
- **Use:** A pinned llama.cpp `v1.2.0` build (`13368`, commit `7b923e60af99239b876f33c192b736623ab573cf`) is compiled into the `llama-server` executable used by the v0.3.1-RC1 cross-platform CLI. The preserved RC3 MLX runtime does not use llama.cpp.

## Muse Glimmer 1.5 30B GGUF conversion (v0.3.1-RC1)

- **Owner:** mradermacher (community GGUF quantisation).
- **Repository:** [https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF](https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF).
- **Licence and usage:** Derived from Muse Glimmer 1.5 30B under the Apache License 2.0 and subject to the Muse Glimmer Usage Policy. OJP Applications Ltd did not create this GGUF conversion.
- **Bundling:** GGUF foundation weights are not distributed in this repository or its release assets. The CLI downloads the pinned quantisation on demand and verifies its size and SHA-256 before use.

## oQe mixed-precision MLX quantisation

- **Owner:** PokeBench.
- **Repository:** [https://huggingface.co/PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX](https://huggingface.co/PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX).
- **Licence:** Apache License 2.0, as stated in the upstream repository.
- **Description:** Community imatrix-weighted least-squares mixed-precision MLX quantisation of Muse Glimmer 1.5 30B, approximately 9.23 GiB, with the vision encoder stripped.
- **Attribution:** OJP Applications Ltd did not create this quantisation. It is used as the local foundation checkpoint for the OJP adapter.

## MLX and MLX-LM

- **Owner:** Apple Inc. and contributors.
- **Repositories:** [https://github.com/ml-explore/mlx](https://github.com/ml-explore/mlx) and [https://github.com/ml-explore/mlx-lm](https://github.com/ml-explore/mlx-lm).
- **Licence:** MIT License.
- **Use:** Local inference runtime and LoRA adapter loading on Apple Silicon.

## Hugging Face tooling

- **Owner:** Hugging Face, Inc. and contributors.
- **Repository:** [https://github.com/huggingface/huggingface_hub](https://github.com/huggingface/huggingface_hub).
- **Licence:** Apache License 2.0.
- **Use:** Downloading the authorised foundation checkpoint in the installation script.

## Python dependencies

The direct dependencies are pinned in [`requirements.txt`](requirements.txt) and the verified environment is recorded in [`verified-environment.txt`](verified-environment.txt). Each dependency retains its own licence. They are installed into a local virtual environment and are not vendored into this repository.

## OJP Applications Ltd contributions

- **Adapter weights:** `adapters/ojp-model-v0.3.0-rc1/adapters.safetensors`.
- **Runtime and tooling:** `scripts/ojp_*.py`, `scripts/test_ojp_*.py`.
- **Configuration:** `configs/ojp-chat-template.jinja`, `configs/system-prompt.txt`.
- **Documentation and evaluation:** this repository and the files in `benchmarks/`.
- **Licence:** Apache License 2.0. See [`LICENSE`](LICENSE).
- **Copyright:** Copyright 2026 OJP Applications Ltd.

## No endorsement

The presence of upstream notices does not imply endorsement of OJP Model by Meta, PokeBench, Apple or Hugging Face. OJP Model is an independent experimental project by OJP Applications Ltd.
