# OJP Model v0.3.0-RC3 — Initial Public Release

**22 December 2026 — OJP Applications Ltd**

OJP Applications Ltd today publishes **OJP Model v0.3.0-RC3 — Initial Public Release** as an **experimental public pre-release**. This is the first public release of OJP Model, a locally deployable AI model customised and fine-tuned on the Muse Glimmer 1.5 foundation for Apple Silicon.

OJP Model is not a foundation model trained from scratch. OJP Applications Ltd's contribution is the task-specific rank-4 LoRA fine-tuning, a British English chat template and system prompt, an adaptive reasoning policy, a bounded deterministic computational engine, the ATEM native tool-calling protocol and the local MLX inference runtime. The release is intentionally narrow: it is a research and engineering artefact for local evaluation and developer feedback, not a production system or a general-purpose benchmark leader.

## What is being released

- **OJP Model v0.3.0-RC3**, an experimental public pre-release under the Apache License 2.0.
- A verified rank-4 LoRA adapter (503,808 parameters, layer 51, inference strength 0.25) in MLX format.
- The RC3 MLX runtime, deterministic computational engine, six-tool registry and ATEM protocol parser.
- British English chat template and system prompt.
- Reproducible installation, foundation-download and checksum verification scripts.
- Model card, compatibility matrix, security policy, contribution guidelines and upstream notices.
- Internal evaluation evidence: 20/20 integrated capability prompts (average 15.02 s), 217/217 computational engine checks, 24/24 tool registry checks, 14/14 ATEM parser checks, 7/7 adaptive reasoning prompts with a 35.59% latency reduction against fixed high reasoning, and a fresh native tool smoke re-run of 4/4 prompts and 5/5 tool invocations (average 56.95 s). All are small internal engineering evaluations, not independent validation.

The foundation weights are **not** bundled. The installer retrieves the authorised quantised checkpoint `PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX` from Hugging Face and verifies it against `BASE.sha256`. Training datasets and unresolved-rights material are not distributed. The earlier Ollama builds (`ojp-model:0.2.0` and related tags) contain the earlier customised quantised foundation and do **not** contain the RC3 adapter; they are not published as RC3.

## Availability

- **Release repository:** https://github.com/obinnajohnphill/ojp-model-releases
- **Release page:** https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.0-rc3
- **Development repository (private, by request):** https://github.com/obinnajohnphill/ojp-model
- **Company website:** https://ojpapps.com/
- **Hugging Face adapter repository:** https://huggingface.co/obinnajohnphill/OJP-Model-30B

Install from the release archive on macOS on Apple Silicon:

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

Everything can be reproduced locally at zero additional financial cost using existing hardware and public hosting. No paid services, cloud compute or storage are required.

## Limitations

OJP Model v0.3.0-RC3 is **experimental**, **not production-ready** and **not comprehensively independently validated**. It is MLX-only on Apple Silicon, requires approximately 10 GiB disk for the foundation checkpoint and 18 GiB unified memory is recommended. The adapter is small (rank 4 on one layer), training data is synthetic and template-based, reasoning and tool policies are heuristic, and native tool calling is slow and evaluated on only four hand-written prompts that name the intended tool. No model merging, GGUF conversion or verified Ollama RC3 package exists. Prompt injection remains possible; do not expose the runtime to untrusted networks or give it authority over consequential actions. Long-context, multi-turn, adversarial, fairness and safety evaluations remain incomplete. The v0.4.0 research is not released.

Read the [model card](https://github.com/obinnajohnphill/ojp-model-releases/blob/main/MODEL_CARD.md), [compatibility notes](https://github.com/obinnajohnphill/ojp-model-releases/blob/main/COMPATIBILITY.md) and [security policy](https://github.com/obinnajohnphill/ojp-model-releases/blob/main/SECURITY.md) before use. Report security issues privately through GitHub Security Advisories.

OJP Model is a customisation of the Muse Glimmer 1.5 foundation. OJP Applications Ltd is not affiliated with Meta, PokeBench, Apple or Hugging Face. Upstream licences, attribution and the Muse Glimmer Usage Policy are preserved.

**OJP Model v0.3.0-RC3 — Initial Public Release.** Experimental. Not production-ready. Not comprehensively independently validated.
