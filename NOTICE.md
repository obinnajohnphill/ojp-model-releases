OJP Model
Copyright 2026 OJP Applications Ltd

OJP Model source code, runtime scripts, configuration templates, documentation,
branding assets and the OJP-authored LoRA adapter weights are licensed under the
Apache License, Version 2.0 (see LICENSE), except where a file states otherwise.

Upstream foundation attribution
-------------------------------

OJP Model is designed to run with a separately obtained MLX checkpoint derived from
Meta's Muse Glimmer 1.5 30B model:

- Base model: Muse Glimmer 1.5 30B (Meta)
  https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B
  Distributed upstream under the Apache License, Version 2.0, together with a
  separate Muse Glimmer Usage Policy.
- Community mixed-precision MLX quantisation: Muse-Glimmer-1.5-30B-oQe-9.2G-MLX
  (PokeBench)
  https://huggingface.co/PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX

No foundation model weights, tokenizer files or upstream training data are
included in this repository or in the OJP Model release archives. Users must
obtain the foundation separately from its publisher and comply with the upstream
Apache 2.0 licence and Muse Glimmer Usage Policy. Copies of those upstream notices
are provided in third_party/Muse-Glimmer-1.5-30B/.

Use of OJP Model and any adapter derived from the foundation remains subject to
the upstream Muse Glimmer Usage Policy. OJP Applications Ltd does not claim
authorship of, or endorsement by Meta for, the upstream foundation model.

Cross-platform runtime attribution
---------------------------------

The v0.3.1 cross-platform CLI bundles a llama-server runtime compiled from
pinned llama.cpp source (ggml-org/llama.cpp, MIT License, v1.2.0 build 13368,
commit 7b923e60af99239b876f33c192b736623ab573cf). The upstream licence text is
included in each runtime archive as LICENSE. GGUF quantisations from
mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF are derived from Muse Glimmer 1.5 30B
and remain subject to the upstream licence and usage policy; they are downloaded
on demand and are not bundled in release assets.
