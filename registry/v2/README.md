# OJP Model ecosystem registry — version 2026.12.26.2

Signed schema-1.0 registry consumed by OJP Work, OJP IDE, OJP AI Platform and
OJP Model. Verify with:

```bash
python3 scripts/verify_ecosystem_registry.py registry/v2/ojp-model-registry.json
```

Changes from `2026.12.26.1`:

- Adds **OJP Vision 0.1.0** (`ojp-vision-0.1.0`, Qwen3-VL-2B-Instruct Apache-2.0
  distribution, Q4_K_M + F16 multimodal projector) with verified macOS arm64
  evaluation, Ollama manifest digest and fail-safe vision role.
- Adds **OJP Reranker 0.1.0** (`ojp-reranker-0.1.0`, BAAI bge-reranker-v2-m3
  Apache-2.0 Q4_K_M distribution) as an optional component. The deterministic
  hybrid embedding+lexical strategy remains default because the 12-query
  evaluation showed the reranker slower and lower on Recall@3/nDCG@5.
- Adds experimental **OJP Mobile 0.6B / 1.7B 0.1.0** Qwen3 Apache-2.0 Q4_K_M
  distributions with measured macOS arm64 llama.cpp evidence. Native Android/iOS
  runtime embedding, model manager UI and physical-device validation are not yet
  shipped; the models are published artefacts and do not enable on-device routing
  in existing mobile apps.
- Adds native Linux x86_64 CPU-only OJP Model 30B IQ2_M inference evidence
  (answer "ready", 207.9 s, max RSS 9.89M KiB, 0 swaps) alongside existing macOS
  arm64 Metal evidence; Windows/Linux GPU, 16 GiB and CUDA/Vulkan/ROCm remain
  unverified.
- Policies keep `ojp-auto` default, OJP-only automatic routing/fallback,
  explicit external consent, and `ojpManagedRemoteInferenceDeployed: false`
  (no OJP-managed hosted inference service is deployed).
- Capability-specific roles (`vision`, `embedding`, `reranker`) must never fall
  back to a text-only chat model.
