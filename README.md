<p align="center">
  <img src="assets/branding/ojp-model-lockup.svg" alt="OJP Model — Experimental local AI by OJP Applications Ltd" width="760">
</p>

# OJP Model

**Source and development (private):** <https://github.com/obinnajohnphill/ojp-model>  
**Signed ecosystem registry:** `registry/v2/ojp-model-registry.json` (`2026.12.26.2`, Ed25519 signature + verifier).
**Official releases and downloads (public):** <https://github.com/obinnajohnphill/ojp-model-releases>  
**Company:** [OJP Applications Ltd](https://ojpapps.com/)

OJP Model is an experimental local AI assistant customised by OJP Applications Ltd.
It combines an OJP-authored LoRA adapter for the Meta Muse Glimmer 1.5 30B
foundation with a deterministic tool runtime, adaptive reasoning selection and
British English defaults. The preserved public baseline is the experimental
**OJP Model v0.3.0-RC3**; the latest cross-platform CLI pre-release is
**OJP Model v0.3.2-rc2**.

> **Status: experimental pre-release.** Not production-approved. The foundation
> weights are **not** included and must be obtained separately. The v0.4.0
> research programme is incomplete and is **not** released.

## Windows Authenticode-signed pre-release: v0.3.2-rc2

The experimental **OJP Model v0.3.2-rc2** pre-release adds authenticated Windows
code signing to the cross-platform command-line runner. The Windows x86_64
`llama-server.exe` runtime is built natively from the pinned llama.cpp source
and Authenticode signed by OJP Applications Ltd using Azure Artifact Signing
(Public Trust certificate profile `ojp-public-trust`), SHA-256 digests and an
RFC 3161 timestamp. Signatures are verified with SignTool and PowerShell
`Get-AuthenticodeSignature` before packaging, and runtime metadata and
checksums are regenerated from the signed executable. The macOS and Linux
runtime archives are preserved from v0.3.2-rc1; the Windows runtime and the
public source package are updated.

**Release page:** <https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.2-rc2>

> **Status: experimental pre-release.** Digital signing does not change model
> readiness: this release remains **not production-approved**, the experimental
> 30B model is not promoted to stable, and foundation weights are not included.
> Windows ARM64, Linux ARM64, CUDA, Vulkan, native Windows 30B inference and
> government accreditation are not claimed.

## Cross-platform CLI pre-release: v0.3.2-rc1

The experimental **OJP Model v0.3.2-rc1** pre-release extends the
cross-platform command-line runner backed by a pinned llama.cpp/GGUF runtime
while preserving the RC3 baseline, adapter, fine-tuning configurations,
benchmarks and licences unchanged. It adds CPU runtime variants and feature
detection, memory profiles, streaming output, benchmark/reliability tooling and
an internal security assessment. It is not production-approved and is not a
desktop application.

**Release page:** <https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.2-rc1>

| Platform | Runtime asset | Minimum requirements | Verification status |
|---|---|---|---|
| macOS arm64 + x86_64 | `ojp-runtime-macos-universal.zip` | macOS 12+, Universal Mach-O, Metal on Apple Silicon; CPU or available acceleration on Intel | arm64 verified locally on Apple M3 Pro (Metal, CPU fallback, full 30B IQ2_M inference, profiles, streaming, multi-turn, recovery; IQ1_M model load/token generation tested but OJP structured response parsing failed); x86_64 universal binary inherited from the v0.3.1 build-verified runtime; native Intel 30B inference not verified |
| Linux x86_64 | `ojp-runtime-linux-x86_64.zip` | Ubuntu 22.04/24.04 or compatible (glibc 2.35 build baseline), x86_64 CPU; bundled baseline, x86-64-v2 and x86-64-v3/AVX2 variants selected automatically | Built in Ubuntu 22.04 (glibc 2.35); variant selection/doctor/Unicode/tiny smoke verified in x86_64 containers; full 30B evidence is labelled separately from native x86_64 hardware verification in [docs/EVALUATION.md](docs/EVALUATION.md) |
| Windows x86_64 | `ojp-runtime-windows-x86_64.zip` | Windows 10/11 x86_64, x86-64-v3 CPU, PowerShell or CMD | x86-64-v3 runtime inherited from the verified v0.3.1 build (build/tiny-model smoke/launcher checks); native Windows 30B inference not verified |

The public source package (`ojp-model-v0.3.2-rc1-public.zip`), runtime archives,
release manifest, documentation and `SHA256SUMS` are published on the release
page. Foundation weights are **not** bundled: `ojp-model download iq2_m`
downloads the pinned ~9.2 GiB GGUF from the upstream quantisation repository and
verifies its SHA-256. The registry now includes nine pinned quantisations
(including upstream `Q6_K`); `Q8_0` is not published upstream. Only
quantisations explicitly marked inference-verified in
[docs/EVALUATION.md](docs/EVALUATION.md) have full 30B evidence. Windows ARM64,
Linux ARM64, CUDA and Vulkan are not published as verified runtimes; CUDA and
Vulkan build profiles exist in `scripts/build_runtime.py` but require GPU
hardware/driver verification before being advertised as supported.

Quick start after verifying and extracting the public package and platform
runtime archive:

```sh
python3.12 scripts/ojp_install.py install --runtime-archive /path/to/ojp-runtime-<platform>.zip
export PATH="$HOME/.ojp-model/bin:$PATH"
ojp-model --version
ojp-model download iq2_m
ojp-model doctor
ojp-model ask --stream "In one sentence, what is OJP Model?"
ojp-model ask --profile low-memory "Reply with the single word READY."
```

See [INSTALLATION.md](INSTALLATION.md), [COMPATIBILITY.md](COMPATIBILITY.md), [docs/WINDOWS_CODE_SIGNING.md](docs/WINDOWS_CODE_SIGNING.md) and
[docs/CROSS_PLATFORM_CLI.md](docs/CROSS_PLATFORM_CLI.md) for the CLI reference,
CPU variant selection, profiles, GPU discovery/fallback, configuration,
Unicode-path handling, installation and clean uninstall, and the distinction
between native-verified and untested platforms. The RC3 MLX baseline remains
documented below; no RC3 baseline file was altered and v0.4.0 remains unreleased.

## Download v0.3.0-RC3

All release files are published in the dedicated releases repository:

**Release page:** <https://github.com/obinnajohnphill/ojp-model-releases/releases/tag/v0.3.0-rc3>

| Artefact | Direct download |
|---|---|
| Complete public package (source, docs, runtime, configs, benchmarks, licences, adapter weights) | [`ojp-model-v0.3.0-rc3-public.zip`](https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/ojp-model-v0.3.0-rc3-public.zip) |
| LoRA adapter weights only | [`ojp-model-v0.3.0-rc3-adapter.safetensors`](https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/ojp-model-v0.3.0-rc3-adapter.safetensors) |
| Adapter configuration | [`adapter_config.json`](https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/adapter_config.json) |
| Model card | [`MODEL_CARD.md`](https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/MODEL_CARD.md) |
| Licence | [`LICENSE`](https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/LICENSE) |
| Third-party notices | [`THIRD_PARTY_NOTICES.md`](https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/THIRD_PARTY_NOTICES.md) |
| Release manifest | [`RELEASE_MANIFEST.json`](https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/RELEASE_MANIFEST.json) |
| Branding banner | [`ojp-model-banner.png`](https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/ojp-model-banner.png) |
| SHA-256 checksum manifest | [`SHA256SUMS`](https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/SHA256SUMS) |

Release documentation: [Installation](INSTALLATION.md) ·
[Compatibility](COMPATIBILITY.md) · [Model card](MODEL_CARD.md) ·
[Changelog](CHANGELOG.md) · [Security](SECURITY.md) · [Roadmap](ROADMAP.md)

## What RC3 contains

- **LoRA adapter** — OJP Model v0.3.0-rc1 adapter at RC3 runtime strength `0.25`.
  Rank 4, one adapted layer, 503,808 trainable parameters. The adapter weights are
  distributed through GitHub Releases, not committed to Git.
- **MLX runtime** — `scripts/ojp_runtime_rc3_optimised.py`, native tool policy and
  ATEM tool-call parser for Apple Silicon.
- **Deterministic compute and tools** — `scripts/ojp_compute.py`,
  `scripts/ojp_tool_registry.py`, `scripts/ojp_tool_policy.py` and
  `scripts/ojp_reasoning.py`.
- **Templates** — OJP chat template, system prompt and runtime configuration.
- **Experimental loopback API** — `scripts/ojp_api.py`, with request validation,
  local-only binding and mock-tested safety boundaries.
- **Evaluation scripts and verified RC3 results** — repeatable deterministic suites
  and recorded benchmark evidence in `benchmarks/`.
- **Licensing and attribution** — Apache 2.0 for OJP work, plus upstream Muse
  Glimmer notices and usage policy. Foundation weights are not redistributed.

## Verified RC3 evidence

| Suite | Result | Notes |
|---|---:|---|
| Integrated recovery | 20/20 | Average 15.02 s on the recorded host |
| Adaptive reasoning | 7/7 | 18.88 s fixed-high → 12.16 s adaptive (35.59% reduction) |
| Deterministic compute engine | 217/217 | Local deterministic suite |
| Tool registry | 24/24 | Local deterministic suite |
| ATEM parser | 14/14 | Local deterministic suite |
| Native tool smoke | 4/4 | Five tool invocations including one sequential pair |

These are small, non-independent checks on an 18 GiB Apple M3 Pro host. They do
not establish general accuracy, security or suitability for consequential use.
See [docs/EVALUATION.md](docs/EVALUATION.md) and
[docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).

## Requirements

- macOS on Apple Silicon with Metal (tested on an Apple M3 Pro, 18 GiB unified
  memory).
- Python 3.12.
- A separately obtained MLX checkpoint of Muse Glimmer 1.5 30B in the community
  `oQe` mixed-precision text quantisation. The exact upstream source and notices
  are in [NOTICE](NOTICE) and [third_party/](third_party/).
- No paid cloud computing is required.

Read [INSTALLATION.md](INSTALLATION.md) and [COMPATIBILITY.md](COMPATIBILITY.md)
before loading weights. The base checkpoint is roughly 9.2 GiB and inference can
trigger memory pressure when other applications are active.

## Quick start

```sh
# 1. Download the public package and checksum manifest from the release page,
#    then verify:
curl -L -O https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/ojp-model-v0.3.0-rc3-public.zip
curl -L -O https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3/SHA256SUMS
shasum -a 256 -c SHA256SUMS
unzip ojp-model-v0.3.0-rc3-public.zip
cd ojp-model-v0.3.0-rc3

# 2. Install into a Python 3.12 venv. This also downloads and verifies the
#    authorised foundation checkpoint unless --skip-foundation is passed:
./scripts/install.sh

# 3. Run the deterministic checks and a short smoke prompt:
.venv/bin/python scripts/test_ojp_compute.py
.venv/bin/python scripts/test_ojp_tool_registry.py
.venv/bin/python scripts/test_ojp_atem.py
.venv/bin/python scripts/ojp_runtime_rc3_optimised.py "Calculate 4 * 7" --max-tokens 96
```

## Repository layout

| Path | Purpose |
|---|---|
| `scripts/` | RC3 runtime, deterministic tools, API, evaluation and training utilities |
| `configs/` | Chat template, system prompt, LoRA training configurations and roadmap |
| `adapters/ojp-model-v0.3.0-rc1/` | Adapter configuration and manifest (weights in Releases) |
| `benchmarks/` | Verified RC3 result files |
| `tests/` | API safety tests, MLX paging test and release manifest checks |
| `releases/v0.3.0-rc3/` | Baseline manifest and 21-entry SHA-256 checksum list |
| `docs/` | Architecture, evaluation, training, API, limitations and release scope |
| `third_party/` | Upstream Muse Glimmer licence and usage policy notices |
| `assets/branding/` | OJP Model mark, lockup and banner |
| `.github/workflows/` | Free GitHub Actions CI quality gates |
| `DESIGN.md` | OJP Model visual identity derived from the OJP Applications system |

## Development

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/validate_public_repo.py
python scripts/test_ojp_compute.py
python scripts/test_ojp_tool_registry.py
python scripts/test_ojp_atem.py
python -m unittest tests.test_api tests.test_api_safety
python -m unittest tests.test_paged   # Apple Silicon with MLX only
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution rules and
[docs/RELEASE_SCOPE.md](docs/RELEASE_SCOPE.md) for what is intentionally excluded
from the public source tree.

## Licensing

OJP Model source, documentation, branding and OJP-authored adapter weights are
licensed under the Apache License, Version 2.0 (see [LICENSE](LICENSE) and
[NOTICE](NOTICE)). The upstream Muse Glimmer 1.5 30B foundation is separately
licensed under Apache 2.0 with a Muse Glimmer Usage Policy; its weights and
training data are not bundled. See [third_party/](third_party/) for the recorded
upstream notices.

Maintained by [OJP Applications Ltd](https://ojpapps.com/).
