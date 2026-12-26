"""Tests for the signed OJP ecosystem model registry."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import verify_ecosystem_registry as registry_tool  # noqa: E402


class EcosystemRegistryTests(unittest.TestCase):
    def test_signed_registry_verifies_and_policy_is_ojp_first(self):
        registry = registry_tool.verify(ROOT / 'registry' / 'v2' / 'ojp-model-registry.json')
        self.assertEqual(registry['schemaVersion'], '1.0')
        self.assertEqual(registry['policies']['defaultSelection'], 'ojp-auto')
        self.assertEqual(registry['policies']['defaultInferencePolicy'], 'ojp-only')
        self.assertFalse(registry['policies']['allowAutomaticExternalProviderSelection'])
        self.assertFalse(registry['policies']['allowAutomaticExternalFallback'])
        self.assertFalse(registry['policies']['externalProvidersEnabledByDefault'])
        ids = {m['id'] for m in registry['models']}
        self.assertEqual(ids, {'ojp-ai-model-0.8.0', 'ojp-model-v0.3.2-rc1', 'ojp-embedding-0.1.0', 'ojp-vision-0.1.0', 'ojp-reranker-0.1.0', 'ojp-mobile-0.6b-0.1.0', 'ojp-mobile-1.7b-0.1.0'})
        for model in registry['models']:
            self.assertEqual(model['family'], 'OJP Model')
            self.assertTrue(model['provenance']['classification'].startswith('ojp-'))
            self.assertTrue(model['provenance']['disclosure'])
        vision = registry['roles']['vision']
        self.assertFalse(vision.get('unavailable'))
        self.assertEqual(vision.get('preferredModels'), ['ojp-vision-0.1.0'])
        self.assertTrue(registry['policies']['visionCapabilityAvailable'])
        self.assertFalse(registry['policies']['ojpManagedRemoteInferenceDeployed'])
        by_id = {m['id']: m for m in registry['models']}
        self.assertTrue(by_id['ojp-vision-0.1.0']['capabilities']['vision']['verified'])
        self.assertTrue(by_id['ojp-reranker-0.1.0']['capabilities']['reranking']['verified'])
        self.assertFalse(by_id['ojp-mobile-0.6b-0.1.0']['provenance']['productionApproved'])
        self.assertEqual(by_id['ojp-model-v0.3.2-rc1']['provenance']['productionApproved'], False)

    def test_tampered_registry_fails_verification(self):
        path = ROOT / 'registry' / 'v2' / 'ojp-model-registry.json'
        payload = path.read_bytes()
        tampered = path.with_suffix('.tampered.json')
        tampered.write_bytes(payload + b' ')
        try:
            with self.assertRaises(SystemExit):
                registry_tool.verify(tampered, Path(str(path) + '.sig'))
        finally:
            tampered.unlink(missing_ok=True)

    def test_measured_evidence_records_both_models(self):
        registry = registry_tool.verify(ROOT / 'registry' / 'v2' / 'ojp-model-registry.json')
        by_id = {m['id']: m for m in registry['models']}
        for model_id in ('ojp-ai-model-0.8.0', 'ojp-model-v0.3.2-rc1'):
            bench = by_id[model_id]['measuredPerformance']['our_ollama_benchmark']
            self.assertEqual(bench['tool_calling']['tool_call_valid'], True)
            self.assertEqual(bench['structured']['structured_valid'], True)
            self.assertGreater(bench['general']['tokens_per_second'], 0)


if __name__ == '__main__':
    unittest.main()
