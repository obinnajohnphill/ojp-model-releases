# Roadmap

OJP Model follows an evidence-gated research roadmap maintained by OJP
Applications Ltd. Thresholds are recorded in `configs/development-roadmap.json`.
The preserved public baseline is the experimental `v0.3.0-rc3` pre-release.
The experimental cross-platform GGUF/llama.cpp CLI pre-release `v0.3.2-rc1`
supersedes `v0.3.1` without changing RC3 weights, configs or benchmarks.

| Workstream | Current state | Gate for promotion |
|---|---|---|
| RC3 experimental baseline | Published as `v0.3.0-rc3` pre-release | Preserve all 21 baseline hashes and deterministic suites |
| Cross-platform GGUF CLI | `v0.3.2-rc1` pre-release: CPU variants (baseline/v2/v3) with automatic selection, low-memory/balanced/performance/gpu profiles, streaming, benchmark/security suites; IQ2_M and IQ1_M evidence on Apple Silicon macOS; Linux x86_64 variants built on Ubuntu 22.04 glibc 2.35 and exercised in x86_64 Ubuntu containers | Native Linux x86_64 and Windows 10/11 30B hardware verification, verified CUDA/Vulkan hardware testing, 16 GiB empirical validation, independent evaluation |
| v0.4.0 research | Incomplete; not released | Independent evaluation, measured specialist gain over RC3 and no unexplained general regression |
| Dataset rights and independence | Internal v0.4.0 data quarantined pending review | Documented provenance, licence/rights clearance and curated splits |
| Native tool reliability | Four smoke tests, slow latency | Broader independent tool evaluation and latency work |
| Standalone loopback API | Mock tests and one live smoke | Broader live testing, safety review and clear local-only deployment guidance |
| Low-memory streaming | Research diagnostics that resolved some memory pressure but are slow | Interactive latency and full-model parity evidence |
| Packaging and conversion | Unfused MLX adapter only | Parity-tested conversion before any GGUF/Ollama distribution |
| Release engineering | Public CI and free GitHub Actions release automation | Version validation, tests, checksums, manifest, scans and reproducible packaging |

## Explicit non-goals for the RC3 release

- No production approval or safety certification.
- No v0.4.0 release or v0.4.0 benchmark claim.
- No foundation weight redistribution.
- No distribution of internal datasets with unresolved rights.
- No paid infrastructure, paid runners or paid model hosting.
