"""Tests for configuration handling, GGUF validation and model verification."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = str(ROOT / "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import ojp_models as models  # noqa: E402


def gguf_string(text: str) -> bytes:
    raw = text.encode("utf-8")
    return len(raw).to_bytes(8, "little") + raw


def gguf_value(value, value_type: int) -> bytes:
    if value_type == 8:
        return gguf_string(str(value))
    if value_type == 4:
        return int(value).to_bytes(4, "little")
    raise ValueError(value_type)


def make_gguf(
    architecture: str = "muse-glimmer",
    name: str = "Synthetic Muse Glimmer",
    file_type: int = 4,
    version: int = 3,
) -> bytes:
    entries = [
        ("general.architecture", 8, architecture),
        ("general.name", 8, name),
        ("general.file_type", 4, file_type),
    ]
    data = b"GGUF"
    data += version.to_bytes(4, "little")
    data += (0).to_bytes(8, "little")  # tensor count
    data += len(entries).to_bytes(8, "little")
    for key, value_type, value in entries:
        data += gguf_string(key)
        data += value_type.to_bytes(4, "little")
        data += gguf_value(value, value_type)
    return data


class Configuration(unittest.TestCase):
    def test_defaults_and_value_validation(self):
        self.assertEqual(models.DEFAULT_CONFIG["model"], "iq2_m")
        self.assertEqual(models.DEFAULT_CONFIG["ctx_size"], 8192)
        self.assertEqual(models.parse_config_value("model", "IQ2_M"), "iq2_m")
        self.assertEqual(models.parse_config_value("gpu_layers", "CPU"), 0)
        self.assertEqual(models.parse_config_value("gpu_layers", "12"), 12)
        self.assertEqual(models.parse_config_value("gpu_layers", "auto"), "auto")
        self.assertTrue(models.parse_config_value("fast_path", "yes"))
        self.assertFalse(models.parse_config_value("fast_path", "off"))
        self.assertEqual(models.parse_config_value("tool_policy", "never"), "never")
        self.assertEqual(models.parse_config_value("max_tokens", "16"), 16)
        self.assertEqual(models.parse_config_value("model_path", None), None)
        with self.assertRaises(models.ModelError):
            models.parse_config_value("model", "q9_unknown")
        with self.assertRaises(models.ModelError):
            models.parse_config_value("ctx_size", 32)
        with self.assertRaises(models.ModelError):
            models.parse_config_value("gpu_layers", -1)
        with self.assertRaises(models.ModelError):
            models.parse_config_value("fast_path", "maybe")
        with self.assertRaises(models.ModelError):
            models.parse_config_value("tool_policy", "sometimes")
        with self.assertRaises(models.ModelError):
            models.parse_config_value("unknown_key", "x")

    def test_paths_and_env_overrides(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp) / "høme-模型"
            env = {"OJP_HOME": str(home), "OJP_CTX_SIZE": "2048", "OJP_TOOL_POLICY": "always"}
            paths = models.paths_for(env=env)
            self.assertEqual(paths["home"], home)
            self.assertEqual(paths["config"], home / "config.json")
            self.assertEqual(paths["models"], home / "models")
            config = models.effective_config(paths, env=env, stored={})
            self.assertEqual(config["ctx_size"], 2048)
            self.assertEqual(config["tool_policy"], "always")

            custom_config = Path(temp) / "custom-配置.json"
            env2 = {
                "OJP_HOME": str(home),
                "OJP_CONFIG": str(custom_config),
                "OJP_MODELS_DIR": str(Path(temp) / "models-模型"),
            }
            paths2 = models.paths_for(env=env2)
            self.assertEqual(paths2["config"], custom_config)
            self.assertEqual(paths2["models"], Path(temp) / "models-模型")

    def test_stored_config_roundtrip_and_overrides(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = models.paths_for(home=Path(temp), env={})
            models.save_stored_config(paths, {"model": "iq2_s", "ctx_size": 1024})
            stored = models.load_stored_config(paths)
            self.assertEqual(stored["model"], "iq2_s")
            self.assertEqual(stored["ctx_size"], 1024)
            effective = models.effective_config(
                paths, env={"OJP_MODEL": "iq2_m"}, overrides={"max_tokens": 32}, stored=stored
            )
            self.assertEqual(effective["model"], "iq2_m")
            self.assertEqual(effective["max_tokens"], 32)
            self.assertEqual(effective["ctx_size"], 1024)
            self.assertEqual(effective["ctx_size"], 1024)
            paths["config"].write_text('{"bad_key": 1}', encoding="utf-8")
            with self.assertRaises(models.ModelError):
                models.load_stored_config(paths)

    def test_invalid_environment_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = models.paths_for(home=Path(temp), env={})
            with self.assertRaises(models.ModelError):
                models.effective_config(paths, env={"OJP_CTX_SIZE": "not-a-number"}, stored={})


class GGUFAndVerification(unittest.TestCase):
    def test_read_gguf_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "model.gguf"
            path.write_bytes(make_gguf())
            info = models.read_gguf_info(path)
            self.assertEqual(info["version"], 3)
            self.assertEqual(info["architecture"], "muse-glimmer")
            self.assertEqual(info["metadata"]["general.name"], "Synthetic Muse Glimmer")
            self.assertEqual(info["size"], path.stat().st_size)
            self.assertEqual(models.validate_local_model(path)["architecture"], "muse-glimmer")

    def test_bad_gguf_files_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            wrong_magic = Path(temp) / "wrong.gguf"
            wrong_magic.write_bytes(b"BAD!" + make_gguf()[4:])
            with self.assertRaises(models.GGUFError):
                models.read_gguf_info(wrong_magic)
            wrong_arch = Path(temp) / "other.gguf"
            wrong_arch.write_bytes(make_gguf(architecture="llama"))
            with self.assertRaises(models.VerificationError):
                models.validate_local_model(wrong_arch)
            truncated = Path(temp) / "truncated.gguf"
            truncated.write_bytes(b"GGUF\x03\x00\x00\x00")
            with self.assertRaises(models.GGUFError):
                models.read_gguf_info(truncated)
            with self.assertRaises(models.ModelError):
                models.read_gguf_info(Path(temp) / "missing.gguf")

    def test_verify_model_file_unicode_path(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Dossier-模型-Δ" / "modele.gguf"
            path.parent.mkdir()
            data = make_gguf()
            path.write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
            result = models.verify_model_file(
                path,
                expected_sha256=digest,
                expected_size=len(data),
                expected_arch="muse-glimmer",
                full_hash=True,
            )
            self.assertTrue(result["ok"])
            self.assertEqual(result["sha256"], digest)
            with self.assertRaises(models.VerificationError):
                models.verify_model_file(path, expected_sha256="0" * 64)
            with self.assertRaises(models.VerificationError):
                models.verify_model_file(path, expected_size=len(data) + 1)
            with self.assertRaises(models.VerificationError):
                models.verify_model_file(path, expected_arch="llama")

    def test_managed_model_sidecar_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Muse-Glimmer-test.gguf"
            data = make_gguf()
            path.write_bytes(data)
            entry = {
                "quant": "IQ2_M",
                "filename": path.name,
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            first = models.verify_managed_model(path, entry)
            self.assertFalse(first["cached"])
            self.assertEqual(models.sha256_file(path), entry["sha256"])
            self.assertTrue(models.sidecar_path(path).is_file())
            second = models.verify_managed_model(path, entry)
            self.assertTrue(second["cached"])
            # Changing content/size invalidates the cached sidecar.
            path.write_bytes(data + b"\0")
            with self.assertRaises(models.VerificationError):
                models.verify_managed_model(path, entry)
            with self.assertRaises(models.VerificationError):
                models.verify_managed_model(path, entry, full_hash=True)

    def test_managed_model_wrong_architecture(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "other.gguf"
            data = make_gguf(architecture="llama")
            path.write_bytes(data)
            entry = {
                "quant": "IQ2_M",
                "filename": path.name,
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            with self.assertRaises(models.VerificationError):
                models.verify_managed_model(path, entry)

    def test_registry_entries_and_selection(self):
        self.assertEqual(len(models.MODEL_REGISTRY), 9)
        verified = [k for k, v in models.MODEL_REGISTRY.items() if v["verified_inference"]]
        self.assertEqual(verified, ["iq2_m"])
        for entry in models.MODEL_REGISTRY.values():
            self.assertEqual(entry["repo"], "mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF")
            self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$")
            self.assertGreater(entry["size"], 7_000_000_000)
        with tempfile.TemporaryDirectory() as temp:
            paths = models.paths_for(home=Path(temp), env={})
            config = models.effective_config(paths, env={}, stored={})
            info = models.selected_model_info(config, paths)
            self.assertEqual(info["kind"], "registry")
            self.assertEqual(info["key"], "iq2_m")
            config["model_path"] = str(Path(temp) / "custom.gguf")
            info = models.selected_model_info(config, paths)
            self.assertEqual(info["kind"], "local")


if __name__ == "__main__":
    unittest.main()
