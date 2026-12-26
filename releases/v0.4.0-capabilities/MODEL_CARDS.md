# OJP Vision 0.1.0 — Model Card

**Status:** verified on macOS arm64 (limited evaluation; not a from-scratch OJP model)
**Family:** OJP Model (OJP-distributed foundation)
**Foundation:** Qwen3-VL-2B-Instruct (`Qwen/Qwen3-VL-2B-Instruct`), Apache-2.0
**GGUF source:** `unsloth/Qwen3-VL-2B-Instruct-GGUF` @ `8dcb98e52a1d1d02dce9249e5ab15bae8121c666`
**Quantisation:** Q4_K_M language model + F16 multimodal projector
**Runtime:** OJP AI Engine (Ollama 0.40.25 `llama.cpp` runner) and llama.cpp `llama-server` v1.2.0 build 13368

OJP Applications Ltd did not train the foundation model. This is an
OJP-distributed model with an OJP system prompt, Modelfile, registry entry,
quantisation/provenance records and local evaluation.

## Files

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `Qwen3-VL-2B-Instruct-Q4_K_M.gguf` | 1107410624 | `858fcf2a39dc73b26dd86592cb0a5f949b59d1edb365d1dea98e46b02e955e56` |
| `Qwen3-VL-2B-mmproj-F16.gguf` | 819395232 | `cd5a851d3928697fa1bd76d459d2cc409b6cf40c9d9682b2f5c8e7c6a9f9630f` |
| `ojp-vision.Modelfile` | 764 | `facf20d7aa131f1aa5b10a4a76c51a8094696ff1c38f66a561dea1d648af59e5` |

## Installation in OJP AI Engine

Download both GGUF files and `ojp-vision.Modelfile` into one directory, then:

```sh
ollama create ojp-vision:0.1.0 -f ojp-vision.Modelfile
ollama show ojp-vision:0.1.0
```

Verified Ollama manifest digest: `9beb7b31f18142fb7e7faad348162fc7971aba097cbf3baa792ad3bccccc4c02` (size 1,926,806,401 bytes).
Ollama reports capabilities `tools`, `completion`, `vision`.

## Verified evaluation (macOS arm64, 18 GiB unified memory, Metal, llama.cpp server)

| Task | Input | Result | Latency | Decode rate |
| --- | --- | --- | ---: | ---: |
| Chart interpretation | Synthetic quarterly revenue bar chart | Q4 = 240 GBP thousands, Q4 highest — correct | 2.46 s | 8.12 tok/s |
| UI error screenshot | Synthetic application error dialog | Read E4012, message, 14:32 UTC, Retry YES — correct | 1.89 s | 22.16 tok/s |
| Website screenshot | OJP Work product page | OJP Work 2.4.0, macOS/Windows/Linux and downloads — correct | 8.49 s | 7.30 tok/s |
| Table extraction | Synthetic support-ticket table | Full JSON table extraction correct (all 5 rows) with explicit prompt; first one-line prompt was partial | 3.4 s | n/a |
| Ollama end-to-end | Synthetic chart image via `/api/chat` | Correct Q4 revenue and highest quarter | 6.63 s (3.58 s load) | 60.4 tok/s decode |

Peak observed RSS (llama.cpp server with 8192 context): ~3.1 GiB on Apple Silicon
unified memory. Measured only on macOS arm64; Windows, Linux, CPU-only, Android
and iOS execution, low-memory devices, concurrency, and broad visual benchmarks
were not verified.

## Limitations

- Small evaluation (synthetic charts/tables/screenshots and one real webpage).
- No OCR replacement claim; deterministic Poppler/Tesseract extraction remains
  the default for document ingestion.
- Not yet wired into OJP Work or OJP IDE image-input UIs; OJP AI Platform
  supports OpenAI-compatible vision chat routing when `ojp-vision:0.1.0` is
  installed and allowed, and fails safely when it is unavailable.
- No automatic download or installation; no OJP-managed hosted vision service.


---

# OJP Reranker 0.1.0 — Model Card

**Status:** verified optional retrieval reranker; existing hybrid retrieval
remains the default because measured results did not justify replacement.
**Family:** OJP Model (OJP-distributed foundation)
**Foundation:** BAAI bge-reranker-v2-m3, Apache-2.0
**GGUF source:** `gpustack/bge-reranker-v2-m3-GGUF` @ `3093af03b1a635e67b084b1d8c03c5f5e020fd05`
**Quantisation:** Q4_K_M

OJP Applications Ltd did not train the foundation model. This is an
OJP-distributed GGUF quantisation with provenance, registry entry, benchmark and
optional OJP AI Platform integration. It is not enabled by default.

## File

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `bge-reranker-v2-m3-Q4_K_M.gguf` | 438376864 | `e186a244ed455b4ab66ec64339ce7427a6ae13f5c0b5e544de96e50f0f8b3673` |

## Local serving

```sh
llama-server -m bge-reranker-v2-m3-Q4_K_M.gguf --rerank --pooling rank --host 127.0.0.1 --port 19092
```

The server exposes `/v1/rerank` and `/rerank`. The OJP AI Platform can use it
only when `OJP_RERANK_URL` and `OJP_RERANK_MODEL=ojp-reranker:0.1.0` are
explicitly configured; otherwise, or on any reranker error, deterministic
`ojp-embedding-lexical-v1` reranking is used.

## Measured evaluation (12 queries, 25 passages, macOS arm64 M3 Pro)

| Strategy | MRR | Recall@3 | Precision@3 | nDCG@5 | nDCG@10 | Mean latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Existing OJP hybrid (bge-m3 cosine + lexical) | 1.0 | 0.6458 | 0.6944 | 0.8754 | 0.9045 | 0.036 s |
| OJP Reranker 0.1.0 (bge-reranker-v2-m3 Q4_K_M) | 1.0 | 0.5625 | 0.6111 | 0.8391 | 0.8929 | 0.629 s |

The dedicated reranker was slower and did not improve ranking metrics on this
small corpus; retaining the reliable hybrid strategy is the measured,
evidence-based default. The reranker remains an optional explicitly enabled
component for workloads where later evaluation demonstrates benefit.

## Limitations

- Small synthetic corpus (12 queries / 25 short passages); not a broad IR benchmark.
- Only macOS arm64 Metal verified; CPU-only and other platforms unverified.
- No Ollama runtime endpoint for reranking; requires a llama.cpp-compatible server.


---

# OJP Mobile 0.6B 0.1.0 — Model Card

**Status:** experimental OJP-distributed lightweight model for mobile-class
deployments. Not bundled in mobile applications yet; native Android/iOS runtime
integration and physical-device performance/battery/thermal verification remain outstanding.
**Foundation:** Qwen3 0.6B (`Qwen/Qwen3-0.6B-GGUF`), Apache-2.0
**OJP adaptation:** quantised by OJP from the official Q8_0 GGUF to Q4_K_M, with
OJP system prompt and packaging. OJP did not train or fine-tune the foundation model.
**File:** `OJP-Mobile-0.6B-Q4_K_M.gguf` — 396,710,272 bytes — SHA-256 `73d9417070fa43e6f24f227b2f178409b1d780da75dc1a77005596b20defdc92`

## Verified evaluation (macOS arm64, llama.cpp server v1.2.0 build 13368, Metal, 8192 context)

| Task | Result | Latency | Rate |
| --- | --- | ---: | ---: |
| General QA (capital of France) | `Paris.` | 0.07 s | 40.82 tok/s |
| Instruction (three primary colours) | `a, b, c` — fail (returned placeholders) | 0.07 s | 84.3 tok/s |
| Summarisation | `OJP Work organizes customer data and routes requests to verified models.` | 0.13 s | 119.44 tok/s |
| Structured JSON | valid JSON `{
  "city": "Paris",
  "country": "France"
}` | 0.14 s | 146.98 tok/s |
| Arithmetic reasoning (bat and ball) | incorrect £0.10 | 0.7 s | 138.08 tok/s |
| Coding (second_largest) | returned Python code; logic errors on short/duplicate inputs | 0.34 s | 135.86 tok/s |
| Tool calling | valid `get_weather(city="London")` call | 0.22 s | 90.53 tok/s |

Server loading: 1.04 s; observed RSS 1426 MiB (Metal
unified memory buffers included; CPU-only and mobile RAM use not measured).
Load via `llama-server -m OJP-Mobile-0.6B-Q4_K_M.gguf --jinja --reasoning off` or an equivalent
llama.cpp mobile binding.

## Limitations

- Android/iOS applications do not yet include an on-device llama.cpp runtime or
  model download/manager UI; this release publishes the verified model artefact only.
- Single-run small evaluation; 0.6B failed primary-colour instruction and arithmetic reasoning, so it is only suitable for low-stakes fast completions.
- Physical-device memory, battery, thermal behaviour, download/update flows and
  cross-platform mobile execution are unverified. No OJP-managed hosted inference
  or automatic external fallback is provided.


---

# OJP Mobile 1.7B 0.1.0 — Model Card

**Status:** experimental OJP-distributed lightweight model for mobile-class
deployments. Not bundled in mobile applications yet; native Android/iOS runtime
integration and physical-device performance/battery/thermal verification remain outstanding.
**Foundation:** Qwen3 1.7B (`Qwen/Qwen3-1.7B-GGUF`), Apache-2.0
**OJP adaptation:** quantised by OJP from the official Q8_0 GGUF to Q4_K_M, with
OJP system prompt and packaging. OJP did not train or fine-tune the foundation model.
**File:** `OJP-Mobile-1.7B-Q4_K_M.gguf` — 1,107,414,400 bytes — SHA-256 `84500429af78adae9a189577ff3a62a7433a7bfb70db5ca53e65320aa3c45062`

## Verified evaluation (macOS arm64, llama.cpp server v1.2.0 build 13368, Metal, 8192 context)

| Task | Result | Latency | Rate |
| --- | --- | ---: | ---: |
| General QA (capital of France) | `Paris` | 0.12 s | 17.21 tok/s |
| Instruction (three primary colours) | `red,blue,green` — pass | 0.1 s | 59.26 tok/s |
| Summarisation | `OJP Work keeps documents and history on device, routes requests to verified models.` | 0.27 s | 63.64 tok/s |
| Structured JSON | valid JSON `{"city": "Paris", "country": "France"}` | 0.19 s | 69.25 tok/s |
| Arithmetic reasoning (bat and ball) | correct £0.05 | 1.58 s | 75.91 tok/s |
| Coding (second_largest) | returned Python code; basic case correct, duplicate edge case not handled | 0.73 s | 73.74 tok/s |
| Tool calling | valid `get_weather(city="London")` call | 0.44 s | 45.62 tok/s |

Server loading: 1.3 s; observed RSS 2097 MiB (Metal
unified memory buffers included; CPU-only and mobile RAM use not measured).
Load via `llama-server -m OJP-Mobile-1.7B-Q4_K_M.gguf --jinja --reasoning off` or an equivalent
llama.cpp mobile binding.

## Limitations

- Android/iOS applications do not yet include an on-device llama.cpp runtime or
  model download/manager UI; this release publishes the verified model artefact only.
- Single-run small evaluation; 1.7B passed general, instruction, concise summarisation, structured JSON, arithmetic reasoning and tool calling; duplicate-input edge case remains in coding.
- Physical-device memory, battery, thermal behaviour, download/update flows and
  cross-platform mobile execution are unverified. No OJP-managed hosted inference
  or automatic external fallback is provided.
