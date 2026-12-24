# Roadmap

This roadmap is directional. It records intended engineering priorities and the conditions for future releases. It does not promise dates, features or outcomes.

## Current: v0.3.1-RC1 — experimental cross-platform CLI pre-release

Status: **Experimental public pre-release**, published on 24 December 2026.

Focus:

- Distribute a cross-platform CLI runner (macOS universal, Linux x86_64 and Windows x86_64) backed by a pinned llama.cpp/GGUF runtime.
- Keep foundation weights download-on-demand with pinned SHA-256 verification and avoid duplicating weights per operating system.
- Preserve the RC3 MLX adapter, fine-tuning/quantisation configurations, benchmarks and research documents unchanged.
- Verify native runtime builds, tiny-model smoke including Unicode paths and CPU fallback, install/launchers/uninstall and doctor on all supported platforms.
- Distinguish clearly between native-verified platforms and untested configurations.

## Previous: v0.3.0-RC3 — experimental public pre-release

Status: **Experimental public pre-release**, published on 22 December 2026.

Focus:

- Publish the verified RC3 adapter, runtime, configuration and evidence with reproducible checksums.
- Distribute the supported MLX adapter format without bundling foundation weights.
- Preserve upstream licences, attribution and the Muse Glimmer Usage Policy.
- Collect developer feedback on installation, local inference, native tool calling and documentation.
- Keep the release narrow, honest about limitations and free to reproduce.

The 21 baseline checksums remain the integrity reference for RC3. Release files are not silently modified; fixes would be issued as a new pre-release or version with a new manifest.

## Next: v0.4.0 — internal research (unreleased)

Status: **Ongoing internal research. Not released. Not production-ready.**

Workstreams:

- **Low-memory experimentation:** continue layer-by-layer weight streaming and memory-aware evaluation. Early trials show memory pressure can be managed, but latency is high and results are incomplete. This is not suitable for interactive local inference yet.
- **Evaluation infrastructure:** improve pressure guards, regression coverage and reproducible comparisons. Define clear thresholds for any proposed candidate; a candidate must preserve the RC3 baseline behaviour and show measured improvement rather than regressions.
- **Standalone loopback API:** the private tree contains an experimental loopback-only gateway. It has had mocked tests and limited live smoke requests, but not production hardening, broader live testing or a security review. It is not part of RC3 and will only be documented and released if it is promoted after testing.
- **Tool reliability:** investigate longer sequential tool traces, parser edge cases and heuristic selection errors. Fresh integrated comparisons are outstanding.
- **Specialist data review:** continue rights, provenance and independence review of any specialist corpus. Unresolved material is quarantined and not distributed. Any data with uncleared rights stays out of public releases.
- **Native-tool feasibility:** small internal trials only; no released capability is claimed.

No v0.4.0 dataset, checkpoint, adapter or evaluation trace is published. Some v0.4.0 experiments show no incremental specialist gain or strict-success rates below project thresholds; these results remain internal and are not presented as a release.

## Conditions for a future public release

Any future public release candidate would need, at minimum:

1. **Integrity:** verified checksums, finite adapter tensors, valid configuration and a clean package with no datasets, secrets or foundation weights.
2. **Behavioural regression:** fresh integrated comparison against RC3, adequate general retention, and no unexplained regression.
3. **Evaluation:** defined capability, safety and tool-use suites with documented methodology, sample sizes and limitations. Independent evaluation is required before any v1.0.0 claim.
4. **Security:** threat model, security review and safe defaults for any network-facing component.
5. **Rights:** cleared redistribution rights and full provenance for every distributed artefact, with preserved upstream notices and usage policy.
6. **Documentation:** accurate model card, licence, compatibility, installation and limitations.
7. **Reproducible installation:** verified on a clean machine from the published artefacts, with no paid services.
8. **Resources:** completed within available local hardware and storage, with no additional financial expenditure approved.

## Towards v1.0.0

v1.0.0 is not scheduled. It would require:

- Independent evaluation on defined capability and safety suites.
- A documented security review and operational hardening.
- Cleared redistribution rights for all distributed artefacts.
- Reproducible packaging and installation on clean machines.
- Documented performance and hardware requirements.
- A stable interface and compatibility policy.
- Evidence that specialist improvements do not cause unexplained general regressions.

Until those conditions are met, OJP Model remains an experimental pre-release.
