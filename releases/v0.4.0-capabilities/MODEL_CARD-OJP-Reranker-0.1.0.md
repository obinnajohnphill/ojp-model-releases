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
