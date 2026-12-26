# OJP Sovereign Capabilities Models — v0.4.0-capabilities

Released 26 December 2026 by OJP Applications Ltd.

This release publishes four verified OJP Model-family distributions, their model
cards, licences, OJP Mobile system prompt and SHA-256 checksums. It does not
overwrite earlier immutable OJP Model releases.

## Assets

| Model | Files | Status |
| --- | --- | --- |
| OJP Vision 0.1.0 | `Qwen3-VL-2B-Instruct-Q4_K_M.gguf`, `Qwen3-VL-2B-mmproj-F16.gguf`, `ojp-vision.Modelfile` | Verified on macOS arm64; OJP AI Engine digest `9beb7b31f18142fb7e7faad348162fc7971aba097cbf3baa792ad3bccccc4c02` |
| OJP Reranker 0.1.0 | `bge-reranker-v2-m3-Q4_K_M.gguf` | Verified optional reranker; hybrid retrieval remains default (measured benchmark) |
| OJP Mobile 1.7B 0.1.0 | `OJP-Mobile-1.7B-Q4_K_M.gguf` | Experimental; macOS arm64 llama.cpp verified; mobile runtime integration outstanding |
| OJP Mobile 0.6B 0.1.0 | `OJP-Mobile-0.6B-Q4_K_M.gguf` | Experimental; fast but failed instruction/reasoning checks |

All foundation models are Apache-2.0 (Qwen3, Qwen3-VL, BAAI bge-reranker-v2-m3).
OJP did not train these foundations; provenance and limitations are recorded in
each model card and the signed OJP ecosystem registry.

## Verification

Verify downloaded files against `SHA256SUMS`:

```sh
shasum -a 256 -c SHA256SUMS
```

Install OJP Vision in OJP AI Engine:

```sh
ollama create ojp-vision:0.1.0 -f ojp-vision.Modelfile
```

The signed ecosystem registry is published at
<https://ojpapps.com/ojp-model/registry.json> with detached Ed25519 signature
`.sig`. Consumers verify the signature before using any model entry.
