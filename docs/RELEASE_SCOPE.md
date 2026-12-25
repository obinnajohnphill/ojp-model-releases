# Public release scope and exclusions

The public `ojp-model` repository and the `ojp-model-releases` repository contain
only material eligible for public distribution under the v0.3.0-rc3 experimental
pre-release. Internal development history, local dependencies and unresolved
research material are excluded.

## v0.3.2-rc1 cross-platform hardware expansion

The v0.3.2-rc1 experimental pre-release adds the following eligible public
materials while preserving the RC3 baseline and all historical v0.3.0/v0.3.1
release artefacts:

- CPU runtime variants and feature detection (baseline x86-64, x86-64-v2 and
  x86-64-v3/AVX2/FMA/F16C/BMI2 on Linux; build profiles for AVX/AVX-512) with
  conservative fallback and clear incompatibility diagnostics.
- Memory profiles (`low-memory`, `balanced`, `performance`, `gpu`), KV-cache
  type and batch controls, mmap/mlock/flash-attention controls.
- Streaming SSE response support, multi-turn/recovery reliability checks, a
  repeatable benchmark/reliability suite, and an internal security assessment.
- Expanded GGUF quantisation registry including the upstream Q6_K conversion;
  Q8_0 is documented as not published in the pinned upstream repository.
- Updated compatibility, evaluation, benchmark and limitations documentation.

GPU runtime builds (CUDA/Vulkan) are build-supported in `build_runtime.py` but
only published as verified when hardware and driver verification are available.
Windows x86_64 runtime remains the previously verified x86-64-v3 build; native
Windows 30B inference verification is hardware-dependent and explicitly not
claimed where untested. Linux x86_64 runtime packages include baseline,
x86-64-v2 and x86-64-v3 binaries; full 30B verification is reported separately
from tiny-model/transport verification. Native ARM64 distributions remain
unbuilt and unverified.

## v0.3.1 cross-platform additions

The v0.3.1 pre-release adds/promotes the following eligible public materials while
preserving the RC3 baseline:

- Cross-platform CLI source, launchers, tests, runtime build/verification and
  packaging scripts.
- Verified native runtime archives for macOS universal, Linux x86_64 and Windows
  x86_64, built from the pinned llama.cpp source tarball.
- Public source/CLI package zip, `SHA256SUMS`, release manifest and updated
  installation/compatibility/CLI documentation.

Still excluded or not published: foundation GGUF weights (download-on-demand,
including >2 GiB files), Windows ARM64/Linux ARM64 runtimes, CUDA/Vulkan builds,
GGUF LoRA adapters and MLX-to-GGUF conversion outputs. Internal v0.4.0 research,
checkpoints and datasets remain untouched and unreleased.

## Included

- OJP-authored source code, scripts, configuration templates and tests.
- OJP Model v0.3.0-rc1 adapter weights, configuration and manifest distributed as
  verified GitHub Release assets.
- Verified RC3 benchmark results and the 21-entry baseline checksum manifest.
- Public documentation, model card, release notes, branding and licenses.
- Upstream Muse Glimmer licence and usage policy notices.
- Free-tier GitHub Actions CI and release automation.

## Excluded from the public tree

| Excluded material | Reason |
|---|---|
| Foundation model weights, tokenizer files and upstream training data | Not redistributed; users obtain the foundation separately under upstream terms |
| `datasets/` and dataset-generation/quarantine scripts for v0.4.0 | Provenance and redistribution rights unresolved; internal research only |
| v0.4.0 adapters, checkpoints, evaluation results and release notes | v0.4.0 evaluation incomplete; not released |
| Local environments, checkpoints, training logs, backups and `.local-verification/` | Local dependencies and private workspace artefacts |
| Ollama/GGUF Modelfiles and conversion artefacts | No verified RC3 conversion parity; earlier Ollama runs are not RC3 evidence |
| Local absolute paths and private configuration | Confidentiality and hygiene |

## Preservation and history policy

All existing development branches, commits and checkpoints in the working
repository are preserved. No history has been rewritten and no force-push has been
used. The sanitized public `main` is a new commit on top of the existing initial
public history and contains only eligible files. Internal development commits that
contain unresolved datasets remain local/private pending rights clearance and are
not published as part of this release.

## Rights notes

- OJP-authored code, docs, branding and adapter weights are released under Apache
  2.0 with NOTICE attribution.
- The upstream foundation is Apache 2.0 with a separate Muse Glimmer Usage Policy;
  its weights are not bundled and users remain responsible for upstream compliance.
- No internal dataset is redistributed. Dataset rights review remains an open gate
  for any future curated-corpus release.
- Earlier internal release-readiness notes reflected the pre-publication state.
  This public scope publishes the verified RC3 baseline as an experimental
  pre-release with all unresolved material excluded and upstream terms preserved.

## Zero-cost constraint

The release uses only GitHub free-tier services and local computation on existing
hardware. No paid runners, paid storage, paid API credits or paid cloud compute are
used.
