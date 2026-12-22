# v0.4.0 research summary (not released)

OJP Model v0.4.0 is **ongoing internal research**. It is not a public release, not a verified product and not part of the v0.3.0-RC3 distribution. This summary is provided so that readers understand the boundary between the released RC3 artefact and continuing development. It does not present v0.4.0 results as RC3 evidence or as released capabilities.

## Why v0.4.0 is not released

The v0.4.0 work remains incomplete against OJP's own release criteria:

- Functional evaluation is incomplete and some trials show regressions or strict-success rates below internal thresholds.
- The standalone API has limited live testing and no production security review.
- Specialist data rights and independence review remain open. Unresolved material is quarantined and not distributed.
- Low-memory experiments reduce memory pressure but at latency unsuitable for interactive use.
- Fresh integrated regression and independent evaluation are outstanding.

Accordingly, no v0.4.0 dataset, checkpoint, adapter, API server or evaluation trace is included in the v0.3.0-RC3 release or published in the release repository.

## Research workstreams

### Low-memory evaluation and layer streaming

The development machine has 18 GiB unified memory and the quantised foundation is approximately 9.23 GiB. Earlier attempts to run additional workloads alongside the loaded model triggered macOS memory-pressure warnings. The v0.4.0 experiments explore layer-by-layer weight streaming and memory-aware evaluation controls.

Internal observations:

- Weight streaming allowed some trials to complete under tighter memory budgets.
- Latency was very high in early trials (minutes per request at low budgets), making the approach unsuitable for interactive local inference.
- A guarded extended pass was stopped after repeated system pressure warnings. No answer was saved or scored from that pass.
- The cause of machine-wide pressure warnings could not be attributed from the recorded measurements alone; the conservative response is to preserve pressure limits and avoid repeating that workload under the same conditions.

This line of work is exploratory. It is not part of RC3 and does not change RC3's memory requirements or performance.

### Memory-aware evaluation infrastructure

The research tree contains guarded runners and pressure checks to avoid destabilising the development machine. These are engineering controls, not a released product feature. Evaluation coverage, reproducibility and regression protection are still being improved.

### Standalone loopback API (not in RC3)

An experimental loopback-only gateway exists in the private development tree. It has been exercised with mocked tests and a small number of live smoke requests. It has not had broader live testing, a threat model, production hardening or an independent security review. It is not shipped in RC3, and users should not treat it as a production API. The supported RC3 interfaces are the local CLI and Python functions documented in the README.

### Specialist data review and training trials

The research tree contains small specialist pilot experiments and a review register for legacy material. Some legacy intake is quarantined pending rights and provenance review. The review is not complete and no unresolved data is distributed.

Internal small trials showed that specialist training does not automatically produce incremental exact-match gains, and some configurations regress general behaviour. The findings reinforce the release hold: a candidate must demonstrate measured improvement and no unexplained regression before it can be considered for release.

### Native tool reliability

v0.4.0 includes feasibility work on native tool reliability, longer sequential traces and parser edge cases. Early trials are small. One extended sequential diagnostic passed, but coverage is insufficient for broad claims. The RC3 native tool evidence remains the four-prompt smoke suite documented in [`BENCHMARKS.md`](BENCHMARKS.md).

## What remains unchanged for RC3 users

- v0.3.0-RC3 is the only public release and the supported baseline.
- The RC3 adapter, runtime, tool registry, ATEM parser and configurations are unchanged.
- RC3 remains MLX-only on Apple Silicon, experimental, not production-ready and not comprehensively independently validated.
- Foundation weights are not bundled. Training data is not distributed.
- Earlier Ollama builds (`ojp-model:0.2.0` and related tags) do not contain the RC3 adapter and are not RC3.

## Status

**Do not cite v0.4.0 research as a released capability, as RC3 evidence, or as validation of the model.** Future releases will be announced through the release repository with a new version, manifest and checksums when they meet the project's release criteria.
