# Benchmarks and evaluation evidence

## Cross-platform CLI v0.3.2-rc1 evidence

The cross-platform GGUF/llama.cpp CLI pre-release records its own repeatable
benchmark, reliability and quantisation-provenance evidence separately from the
preserved RC3 MLX baseline below:

- `benchmarks/platform-benchmark-macos-arm64-iq2m.json` — native Apple Silicon
  macOS arm64 (`IQ2_M`, `balanced` and `low-memory` profiles; prompt suite,
  streaming, multi-turn, invalid-input recovery, load/unload, peak process RSS).
- `benchmarks/platform-benchmark-macos-arm64-iq1m.json` — `IQ1_M` load/token
  generation diagnostic; OJP structured response parsing failed and the
  quantisation is not recommended.
- `benchmarks/platform-benchmark-linux-x86_64-iq1m-translated.json` —
  x86_64 Ubuntu container/Rosetta-translated evidence, explicitly **not** native
  x86_64 hardware verification.
- `benchmarks/quantisation_registry_audit.json` — upstream pinned size/SHA-256
  provenance audit and local full-hash verification for downloaded weights.

See [EVALUATION.md](EVALUATION.md) for the full verification matrix, hardware
dependencies and limitations.


This document records the evaluation evidence shipped with OJP Model v0.3.0-RC3. All results are **internal engineering evaluations with small samples**. They are published for auditability and reproducibility, not as evidence of general intelligence, comprehensive capability, safety or fitness for consequential decisions.

The evidence files are in [`../benchmarks/`](../benchmarks/). Commands below assume the repository root and an activated `.venv`.

## 1. Summary

| Suite | Result | Evidence file | Notes |
|---|---:|---|---|
| Integrated capability evaluation | 20/20 | `benchmarks/v0.3.0-rc3-optimised.json` | 20 prompts across five categories; average 15.02 s |
| Deterministic computational engine | 217/217 | `benchmarks/ojp-compute-test.json` | Exact unit checks |
| Tool registry validation | 24/24 | `benchmarks/ojp-tool-registry.json` | Schema, type and result checks for six tools |
| ATEM parser validation | 14/14 | `benchmarks/ojp-atem-parser.json` | Protocol parsing and rejection checks |
| Adaptive reasoning evaluation | 7/7 | `benchmarks/rc3-adaptive-reasoning.json` | Same seven prompts, fixed high vs adaptive auto |
| Native tool smoke tests | 4/4 | `benchmarks/v0.3.0-rc3-native-smoke.json` | Fresh re-run for this release |
| Successful native tool invocations | 5/5 | `benchmarks/v0.3.0-rc3-native-smoke.json` | One prompt required two sequential tools |
| Release integrity | 21/21 | `releases/v0.3.0-rc3/SHA256SUMS` (upstream baseline) | Baseline file checksums |

The 21 baseline checksums cover the 12 OJP runtime/configuration/script files, the adapter, the adapter config and the five original RC3 benchmark files. The public package adds documentation, notices, scripts and branding; the full public file set is covered by the package `SHA256SUMS`.

## 2. Environment

- **Machine:** Apple M3 Pro, 18 GiB unified memory, macOS arm64.
- **Python:** 3.12.7.
- **Libraries:** MLX 0.33.0, MLX Metal 0.33.0, MLX-LM 0.32.2, Transformers 5.27.1, Safetensors 0.8.0, NumPy 2.5.5.
- **Foundation:** `PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX`, verified against `BASE.sha256`.
- **Adapter:** `adapters/ojp-model-v0.3.0-rc1/adapters.safetensors`, strength 0.25.
- **Generation:** greedy, `temperature=0`; the CLI sets seed 42.

Latency depends on machine load, memory pressure, macOS state and whether the model has just loaded. Results from another machine are not directly comparable.

## 3. Integrated capability evaluation

Command (writes a fresh report over `benchmarks/v0.3.0-rc3-optimised.json`; back it up first if you want to preserve the released evidence):

```bash
.venv/bin/python scripts/evaluate_rc3_optimised.py
```

Results from the released report:

| Category | Passed | Total |
|---|---:|---:|
| Identity | 3 | 3 |
| British English | 5 | 5 |
| Reasoning | 4 | 4 |
| Technical knowledge | 6 | 6 |
| Instruction following | 2 | 2 |
| **Total** | **20** | **20** |

Average inference time: **15.02 seconds** per prompt.

### What this does and does not show

The suite is internally authored and uses rule-based scoring (exact match, contains, word complexity, JSON checks). It is small and was not independently designed. Passing 20/20 shows only that the model satisfied those 20 prompts under the recorded runtime settings. It does not establish general reasoning, technical accuracy or safety.

## 4. Deterministic computational engine

Command:

```bash
(cd /tmp && mkdir -p benchmarks && PYTHONPATH="$OLDPWD/scripts" "$OLDPWD/.venv/bin/python" "$OLDPWD/scripts/test_ojp_compute.py")
```

Released result: **217/217** checks passed. The suite covers exact arithmetic, operator precedence, unary operators, string reversal, character and word counting, percentage calculation, case conversion, routing patterns and rejection of malformed or unsafe expressions. The engine uses Python's AST with an explicit allow-list; it never evaluates arbitrary code. The tests do not load the model and do not require MLX.

## 5. Tool registry validation

Command:

```bash
(cd /tmp && mkdir -p benchmarks && PYTHONPATH="$OLDPWD/scripts" "$OLDPWD/.venv/bin/python" "$OLDPWD/scripts/test_ojp_tool_registry.py")
```

Released result: **24/24** checks passed. The suite covers all six registered tools — `calculate`, `calculate_percentage`, `reverse_string`, `count_characters`, `count_words` and `convert_case` — including valid inputs, type errors, unknown tools, unknown arguments, length limits and schema exposure.

## 6. ATEM parser validation

Command:

```bash
(cd /tmp && mkdir -p benchmarks && PYTHONPATH="$OLDPWD/scripts" "$OLDPWD/.venv/bin/python" "$OLDPWD/scripts/test_ojp_atem.py")
```

Released result: **14/14** checks passed. The suite verifies parsing of native tool invocations and parameters, recipient handling, final answers and rejection of malformed or ambiguous protocol output.

## 7. Adaptive reasoning evaluation

Command:

```bash
.venv/bin/python scripts/benchmark_rc3_reasoning.py
```

Released results:

| Configuration | Passed | Average seconds |
|---|---:|---:|
| Fixed `high` | 7/7 | 18.88 |
| Adaptive `auto` | 7/7 | 12.16 |

Observed latency reduction: **35.59%** on this seven-prompt suite (`(18.88 − 12.16) / 18.88`).

The adaptive policy uses regular expressions and keyword heuristics, not a learned controller. The seven prompts are small and not independently authored. A latency reduction on this suite does not imply general efficiency, better reasoning or lower latency on other workloads.

## 8. Native tool smoke suite

The released file `benchmarks/v0.3.0-rc3-native-smoke.json` was produced for this release by re-running four hand-written prompts against the verified RC3 adapter at strength 0.25, reasoning `low`, `max_tokens` 256, fast path disabled, tools enabled. The script used was `scripts/smoke_rc3_native.py` in the private development tree; the prompts and outputs are reproduced in the JSON evidence.

| Test | Prompt intent | Expected tool(s) | Answer | Seconds |
|---|---|---|---|---:|
| `calculate` | Compute 17 * 23 | `calculate` | `391` | 53.02 |
| `reverse` | Reverse `OJP` | `reverse_string` | `PJO` | 49.44 |
| `count` | Count characters in a word (11) | `count_characters` | `11` | 47.92 |
| `sequential` | Reverse `abc`, then uppercase | `reverse_string`, then `convert_case` | `CBA` | 77.41 |

Results: **4/4** prompts passed, **5/5** expected tool invocations succeeded, average **56.95 seconds** per prompt, total elapsed **232.23 seconds**.

Each prompt explicitly names the tool (or describes the tool action). This makes selection easier than open-ended tool use. The suite is a smoke test of the protocol and runtime, not a tool-calling benchmark. It also shows that native tool inference is slow on the development machine.

The earlier internal 4/4 native smoke claim recorded in `benchmarks/tool-benchmark.json` was produced against the older `ojp-model:0.2.0` Ollama build, not the RC3 adapter. It is not used as RC3 evidence and the Ollama build is not presented as RC3.

## 9. Predictive evaluation (RC1 checkpoint)

The held-out predictive evaluation measured fit to the synthetic held-out corpus:

| Model | Held-out loss | Perplexity |
|---|---:|---:|
| Foundation | 3.4393525124 | 31.1667715344 |
| RC1 adapter, checkpoint 100 | 2.0064499378 | 7.4368690809 |

This measures fit to a synthetic, template-based corpus split by template family. It does not measure general capability and should not be read as a quality guarantee.

## 10. Release integrity

The 21 baseline SHA-256 entries in `releases/v0.3.0-rc3/SHA256SUMS` (private development tree) were verified. In the public package, the same 21 files are preserved byte-for-byte; the adapter checksum is repeated in `RELEASE_MANIFEST.json`. Run `./scripts/verify.sh` to check every public file against `SHA256SUMS` and (if present) the foundation against `BASE.sha256`.

## 11. v0.4.0 research (not released)

The v0.4.0 work is ongoing research and not part of this release. It includes layer-by-layer weight streaming, memory-aware evaluation, a standalone loopback API, specialist review and small native-tool feasibility trials. Some experiments show incomplete results, no incremental specialist gain or strict-success rates below project thresholds. See [`RESEARCH_v0.4.0.md`](RESEARCH_v0.4.0.md). None of it should be cited as RC3 evidence or as a released capability.

## 12. Reporting and reproductions

If you reproduce a result and get a different answer or timing, include:

- macOS version, chip and unified memory.
- Python, MLX, MLX-LM, Transformers and NumPy versions.
- Foundation checksum verification (`shasum -a 256 -c BASE.sha256`).
- Adapter checksum and strength.
- Reasoning level, maximum tokens, fast-path and tool settings.
- The exact prompt and raw output.

Do not compare runs with different settings. Open an issue in the release repository with reproducible results or documentation corrections.
