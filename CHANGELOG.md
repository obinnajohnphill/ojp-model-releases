# Changelog

All notable changes to OJP Model releases are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow a pre-release numbering scheme; v0.3.0-RC3 is an experimental public pre-release.

## [0.3.0-rc3] — 2026-12-22 — Initial public release

**Release title:** OJP Model v0.3.0-RC3 — Initial Public Release  
**Classification:** Experimental public pre-release  
**Tag:** `v0.3.0-rc3`

### Added

- First public release of the OJP Model rank-4 LoRA adapter and RC3 runtime.
- Verified MLX inference runtime (`scripts/ojp_runtime_rc3_optimised.py`).
- Adaptive reasoning policy with `auto`, `low`, `medium`, `high` and `xhigh` levels and escalation on incomplete generations.
- Native ATEM tool-calling protocol with six registered tools and sequential tool execution.
- Deterministic computational engine with bounded AST arithmetic and string operations.
- Adapter configuration and 503,808-parameter adapter weights.
- British English chat template and system prompt.
- Reproducible installation, foundation download and verification scripts.
- Pinned direct dependency manifest and full verified environment record.
- Public model card, compatibility matrix, security policy, contribution guidelines and upstream notices.
- SHA-256 checksum manifest for the release files and foundation checkpoint.
- Release manifest and automated local/CI release packaging script.
- OJP Model branding assets (banner and icon) derived from the OJP Applications Ltd mark.
- Re-verified native tool smoke suite: 4/4 prompts and 5/5 tool invocations, recorded in `benchmarks/v0.3.0-rc3-native-smoke.json`.
- v0.4.0 research summary (not released) in `docs/RESEARCH_v0.4.0.md`.

### Verified evidence

- Integrated capability evaluation: 20/20, average 15.02 seconds.
- Deterministic computational engine: 217/217.
- Tool registry validation: 24/24.
- ATEM parser validation: 14/14.
- Adaptive reasoning evaluation: 7/7; 35.59% latency reduction against fixed high reasoning.
- Native tool smoke tests: 4/4; 5/5 successful tool invocations; average 56.95 seconds per prompt.
- Release integrity: 21/21 baseline SHA-256 entries verified.
- Clean environment installation and deterministic tests verified.

### Changed

- Published the previously local-only adapter kit after verifying upstream Apache 2.0 redistribution terms and preserving upstream attribution.
- Updated the native tool evidence to a machine-readable JSON record; the earlier 4/4 Ollama smoke result was from `ojp-model:0.2.0` and is not used as RC3 evidence.
- Clarified that the earlier Ollama builds contain the customised quantised foundation, not the RC3 LoRA adapter.
- Clarified that foundation weights are not bundled and are downloaded from the authorised upstream source.
- Clarified that the RC3 release has no production API; the experimental loopback API is v0.4.0 research.
- Clarified that v0.4.0 is internal research and is not released.

### Security

- Added a security policy and private vulnerability reporting process.
- Documented prompt injection, tool execution, memory pressure and supply-chain risks.
- Preserved the bounded computational engine and argument validation.
- No production security audit has been performed.

### Known issues and limitations

- Internal, small-sample evaluation only; no independent comprehensive evaluation.
- Not production-ready.
- Native tool calling is slow and evaluated on four hand-written prompts.
- Rank-4, single-layer adapter with limited capacity.
- Synthetic training data not distributed; redistribution review remains open.
- No model merging, GGUF conversion or verified Ollama RC3 artefact.
- MLX-only; Apple Silicon only; memory pressure risk on 16 GiB machines.
- Prompt injection remains possible.
- v0.4.0 research is incomplete and not released.

### Not included

- Foundation weights.
- v0.4.0 datasets, checkpoints and evaluation traces.
- Training datasets and legacy specialist drafts.
- A production API server.
- Earlier Ollama builds as RC3.
- GGUF or merged model weights.

## [0.3.0-rc2] — 2026-12-22 — Internal

### Added

- Integrated runtime and evaluation work.
- Additional RC2 capability and reasoning evaluation.

### Changed

- Refined runtime and tool policies.

### Notes

- Internal release candidate. Not publicly distributed.
- Superseded by v0.3.0-RC3 for public release.

## [0.3.0-rc1] — 2026-12-21 — Internal

### Added

- Rank-4 LoRA adapter (503,808 parameters) trained with Apple MLX.
- Held-out predictive evaluation against the foundation and earlier checkpoints.
- RC1 runtime and initial deterministic computational engine.
- Native tool protocol and registry foundations.

### Notes

- Held-out test loss 2.0064499378 and perplexity 7.4368690809 on the synthetic corpus.
- Functional capability evaluation was pending at this stage.
- Internal release candidate. Not publicly distributed.

## [0.3.0-beta] — 2026-12-21 — Internal

### Added

- Synthetic beta corpus: 500 training, 100 validation and 100 held-out test examples.
- Beta LoRA training and checkpoint comparison (50, 100, 150 and 500 iterations).
- Checkpoint 100 selected following comparative evaluation.
- Initial reasoning and context evaluations.

### Notes

- Synthetic, template-based data; not independently validated.
- Internal experiment. Not publicly distributed.

## [0.3.0-alpha] — 2026-12-21 — Internal

### Added

- Pilot LoRA fine-tuning experiment.
- Initial comparison of pilot and beta checkpoints.
- Early context and reasoning evaluations.

### Notes

- Internal pilot. Not publicly distributed.

## [0.2.0] — 2026-12-20 — Earlier local build

### Added

- Earlier customised quantised foundation with an OJP system prompt.
- Local Ollama packaging (`ojp-model:0.2.0` and related tags).
- Early tool-selection smoke tests using the Ollama API.

### Notes

- This build does **not** contain the RC3 LoRA adapter.
- It must not be presented as RC3 or as containing the RC3 fine-tuning improvements.
- Not published as part of the v0.3.0-RC3 release.

## [0.4.0] — Ongoing — Internal research (unreleased)

### In progress

- Layer-by-layer weight streaming for low-memory training and evaluation.
- Memory-aware evaluation infrastructure and pressure guards.
- Standalone loopback API.
- Specialist data review and small specialist training experiments.
- Native tool reliability and feasibility trials.
- Fresh regression and independent evaluation planning.

### Status

- Not released. Functional evaluation, redistribution review and release requirements remain incomplete.
- Some experiments show no incremental gain or strict-success rates below project thresholds.
- Datasets and checkpoints remain private pending redistribution review.
- No v0.4.0 artefact is published.

See [`docs/RESEARCH_v0.4.0.md`](docs/RESEARCH_v0.4.0.md) for a summary.
