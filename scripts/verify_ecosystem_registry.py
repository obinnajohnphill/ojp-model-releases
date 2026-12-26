#!/usr/bin/env python3
"""Verify the signed OJP ecosystem model registry (v1)."""
from __future__ import annotations
import base64
import json
import sys
from pathlib import Path

PUBLIC_KEY_B64 = 'lVs/G3GoZLr1EoE6v6iG+MxjHMqS2cCIOeRSPzw3R04='


def verify(path: Path, signature_path: Path | None = None) -> dict:
    signature_path = signature_path or Path(str(path) + '.sig')
    payload = path.read_bytes()
    signature = base64.b64decode(signature_path.read_text().strip())
    if len(signature) != 64:
        raise SystemExit('Invalid registry signature length')
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except Exception as exc:  # pragma: no cover
        raise SystemExit(f'cryptography is required to verify signatures: {exc}')
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY_B64)).verify(signature, payload)
    except Exception as exc:
        raise SystemExit(f'Registry signature verification failed: {exc}') from exc
    registry = json.loads(payload)
    if registry.get('schemaVersion') != '1.0':
        raise SystemExit('Unsupported registry schema')
    policies = registry.get('policies') or {}
    for key in ('allowAutomaticExternalProviderSelection', 'allowAutomaticExternalFallback'):
        if policies.get(key) is not False:
            raise SystemExit(f'Registry policy {key} must be false')
    if policies.get('defaultSelection') != 'ojp-auto':
        raise SystemExit('Registry default selection must be ojp-auto')
    for model in registry.get('models') or []:
        if model.get('family') != 'OJP Model':
            raise SystemExit(f"Non-OJP model in registry: {model.get('id')}")
        provenance = model.get('provenance') or {}
        if not str(provenance.get('classification', '')).startswith('ojp-'):
            raise SystemExit(f"Missing OJP provenance classification: {model.get('id')}")
        if not provenance.get('disclosure'):
            raise SystemExit(f"Missing provenance disclosure: {model.get('id')}")
    return registry


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else 'registry/v1/ojp-model-registry.json')
    registry = verify(path)
    print(f"Verified signed OJP registry {registry['registryVersion']} with {len(registry['models'])} OJP Model entries")
    for model in registry['models']:
        print(f"  - {model['id']} ({model['provenance']['classification']}): {model['displayName']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
