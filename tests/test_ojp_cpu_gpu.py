"""Tests for CPU feature detection, runtime variants, GPU selection and profiles."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = str(ROOT / "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import ojp_cpu  # noqa: E402
import ojp_gpu  # noqa: E402
import ojp_models as models  # noqa: E402
import ojp_platform as plat  # noqa: E402
import ojp_install  # noqa: E402


class CpuDetection(unittest.TestCase):
    def test_linux_flags_and_variant_selection(self):
        text = "vendor_id : VirtualApple\nflags : fpu sse sse2 ssse3 sse4_1 sse4_2 popcnt\n"
        features = ojp_cpu.detect_cpu_features("Linux", "x86_64", cpuinfo_text=text)
        self.assertEqual(features["architecture"], "x86_64")
        self.assertTrue(features["feature_map"]["sse4_2"])
        self.assertFalse(features["feature_map"]["avx2"])
        self.assertEqual(
            ojp_cpu.parse_linux_cpuinfo(text),
            {"ssse3", "sse4_1", "sse4_2", "popcnt"},
        )

        with tempfile.TemporaryDirectory() as temp:
            runtime = Path(temp) / "runtime" / "linux-x86_64"
            runtime.mkdir(parents=True)
            exe = runtime / "llama-server"
            exe.write_bytes(b"x")
            os.chmod(exe, 0o755)
            for name in ("baseline", "x86-64-v2", "x86-64-v3"):
                if name == "x86-64-v3":
                    path = "llama-server"
                else:
                    path = f"variants/{name}/llama-server"
                    target = runtime / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(b"x")
                    os.chmod(target, 0o755)
            metadata = {
                "platform_key": "linux-x86_64",
                "executable": "llama-server",
                "variants": {
                    "baseline": {"path": "variants/baseline/llama-server", "requires": [], "backend": "cpu"},
                    "x86-64-v2": {
                        "path": "variants/x86-64-v2/llama-server",
                        "requires": ["ssse3", "sse4_1", "sse4_2", "popcnt"],
                        "backend": "cpu",
                    },
                    "x86-64-v3": {
                        "path": "llama-server",
                        "requires": ["avx", "avx2", "fma", "f16c", "bmi2"],
                        "backend": "cpu",
                    },
                },
            }
            (runtime / "runtime.json").write_text(json.dumps(metadata), encoding="utf-8")
            variant, binary, spec = ojp_cpu.select_runtime_variant(
                runtime, "linux-x86_64", features=features
            )
            self.assertEqual(variant, "x86-64-v2")
            self.assertEqual(binary.resolve(), (runtime / "variants/x86-64-v2/llama-server").resolve())

            # AVX2-capable host picks the optimised top-level variant.
            avx2 = ojp_cpu.detect_cpu_features(
                "Linux",
                "x86_64",
                cpuinfo_text="flags : ssse3 sse4_1 sse4_2 popcnt avx avx2 fma f16c bmi2\n",
            )
            variant, binary, _ = ojp_cpu.select_runtime_variant(
                runtime, "linux-x86_64", features=avx2
            )
            self.assertEqual(variant, "x86-64-v3")
            self.assertEqual(binary.resolve(), exe.resolve())

            # Extremely old baseline-only CPU still gets a baseline binary.
            old = ojp_cpu.detect_cpu_features("Linux", "x86_64", cpuinfo_text="flags : fpu sse sse2\n")
            variant, binary, _ = ojp_cpu.select_runtime_variant(
                runtime, "linux-x86_64", features=old
            )
            self.assertEqual(variant, "baseline")
            self.assertEqual(binary.resolve(), (runtime / "variants/baseline/llama-server").resolve())

    def test_legacy_runtime_rejects_unsupported_cpu(self):
        with tempfile.TemporaryDirectory() as temp:
            runtime = Path(temp) / "runtime" / "linux-x86_64"
            runtime.mkdir(parents=True)
            exe = runtime / "llama-server"
            exe.write_bytes(b"x")
            os.chmod(exe, 0o755)
            (runtime / "runtime.json").write_text(
                json.dumps(
                    {
                        "platform_key": "linux-x86_64",
                        "features": {"cpu_isa_baseline": "x86-64-v3 (AVX2/FMA/F16C/BMI2)"},
                    }
                ),
                encoding="utf-8",
            )
            old = ojp_cpu.detect_cpu_features("Linux", "x86_64", cpuinfo_text="flags : sse4_2\n")
            with self.assertRaises(ojp_cpu.CpuSelectionError) as ctx:
                ojp_cpu.select_runtime_variant(runtime, "linux-x86_64", features=old)
            self.assertIn("No compatible llama.cpp runtime variant", str(ctx.exception))
            self.assertIn("x86-64-v3", str(ctx.exception))

    def test_macos_sysctl_parse_and_windows_feature_map(self):
        features = ojp_cpu.detect_cpu_features(
            "Darwin", "x86_64", sysctl_text="SSE4.1 SSE4.2 AVX1.0 AVX2 FMA F16C BMI2"
        )
        self.assertTrue(features["feature_map"]["avx512f"] is False)
        self.assertTrue(features["feature_map"]["avx2"])
        self.assertFalse(features["feature_map"]["avx512f"])
        win = ojp_cpu.detect_cpu_features(
            "Windows", "AMD64", windows_features={"sse4_2", "avx", "avx2", "fma", "f16c", "bmi2"}
        )
        self.assertEqual(win["architecture"], "x86_64")
        self.assertTrue(win["feature_map"]["avx2"])

    def test_override_and_missing_variant_message(self):
        with tempfile.TemporaryDirectory() as temp:
            runtime = Path(temp) / "runtime" / "linux-x86_64"
            runtime.mkdir(parents=True)
            exe = runtime / "llama-server"
            exe.write_bytes(b"x")
            os.chmod(exe, 0o755)
            metadata = {
                "platform_key": "linux-x86_64",
                "variants": {
                    "baseline": {"path": "llama-server", "requires": [], "backend": "cpu"}
                },
            }
            (runtime / "runtime.json").write_text(json.dumps(metadata), encoding="utf-8")
            with self.assertRaises(ojp_cpu.CpuSelectionError) as ctx:
                ojp_cpu.select_runtime_variant(
                    runtime, "linux-x86_64", override="x86-64-v3"
                )
            self.assertIn("not available", str(ctx.exception))
            variant, path, _ = ojp_cpu.select_runtime_variant(
                runtime, "linux-x86_64", override="baseline"
            )
            self.assertEqual(variant, "baseline")
            self.assertEqual(path.resolve(), exe.resolve())


class GpuDetection(unittest.TestCase):
    def test_parse_devices_and_backend_selection(self):
        output = """Available devices:
  MTL0: Apple M3 Pro (13639 MiB, 13639 MiB free)
  CUDA0: NVIDIA RTX 4090 (24564 MiB, 22000 MiB free)
  Vulkan0: AMD Radeon (16384 MiB, 15000 MiB free)
  BLAS: Accelerate (0 MiB, 0 MiB free)
"""
        devices = ojp_gpu.parse_devices_output(output)
        self.assertEqual(len(devices), 4)
        self.assertEqual(devices[0]["backend"], "metal")
        self.assertEqual(devices[1]["backend"], "cuda")
        self.assertTrue(devices[1]["accelerator"])
        self.assertFalse(devices[3]["accelerator"])
        variants = {
            "cpu-v3": {"backend": "cpu"},
            "cuda": {"backend": "cuda"},
            "vulkan": {"backend": "vulkan"},
        }
        self.assertEqual(
            ojp_gpu.choose_backend("auto", available_variants=variants, platform_key="linux-x86_64", devices=devices),
            "cuda",
        )
        self.assertEqual(
            ojp_gpu.choose_backend("cpu", available_variants=variants, platform_key="linux-x86_64", devices=devices),
            "cpu",
        )

    def test_probe_devices_error_and_tool_detection(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing"
            report = ojp_gpu.probe_devices(missing)
            self.assertFalse(report["ok"])
            self.assertIn("No such file", report["error"])
        with mock.patch("ojp_gpu.shutil.which", return_value=None), mock.patch(
            "ojp_gpu.os.name", "posix"
        ):
            tools = ojp_gpu.detect_host_gpu_tools()
            self.assertTrue(tools["ok"])
        with mock.patch("ojp_gpu.probe_devices", return_value={"ok": True, "accelerators": [{"name": "X", "backend": "cuda", "total_mib": 1, "free_mib": 1}]}), mock.patch(
            "ojp_gpu.detect_host_gpu_tools", return_value={"ok": True, "gpus": [], "backends": []}
        ):
            summary = ojp_gpu.detect_gpus(Path("/fake"))
            self.assertTrue(summary["has_accelerator"])
            self.assertIn("cuda", summary["backends"])


class BuildOptions(unittest.TestCase):
    def test_cmake_cpu_variants_and_backends(self):
        import build_runtime

        baseline = build_runtime.cmake_options("linux-x86_64", cpu_variant="baseline", backend="cpu")
        self.assertIn("-DGGML_SSE42=OFF", baseline)
        self.assertIn("-DGGML_AVX=OFF", baseline)
        self.assertIn("-DGGML_AVX2=OFF", baseline)
        v2 = build_runtime.cmake_options("linux-x86_64", cpu_variant="x86-64-v2", backend="cpu")
        self.assertIn("-DGGML_SSE42=ON", v2)
        self.assertIn("-DGGML_AVX2=OFF", v2)
        v3 = build_runtime.cmake_options("linux-x86_64", cpu_variant="x86-64-v3", backend="cpu")
        self.assertIn("-DGGML_AVX2=ON", v3)
        self.assertIn("-DGGML_BMI2=ON", v3)
        self.assertIn("-DGGML_FMA=ON", v3)
        avx512 = build_runtime.cmake_options("linux-x86_64", cpu_variant="avx512", backend="cpu")
        self.assertIn("-DGGML_AVX512=ON", avx512)
        cuda = build_runtime.cmake_options("linux-x86_64", cpu_variant="x86-64-v3", backend="cuda")
        self.assertIn("-DGGML_CUDA=ON", cuda)
        self.assertIn("-DGGML_VULKAN=OFF", cuda)
        vulkan = build_runtime.cmake_options("windows-x86_64", cpu_variant="x86-64-v3", backend="vulkan")
        self.assertIn("-DGGML_VULKAN=ON", vulkan)
        self.assertIn("-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded", vulkan)
        mac = build_runtime.cmake_options("macos-universal")
        self.assertIn("-DGGML_METAL=ON", mac)
        self.assertIn("-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64", mac)
        with self.assertRaises(RuntimeError):
            build_runtime.cmake_options("linux-x86_64", cpu_variant="baseline", backend="metal")


class ProfilesAndRuntime(unittest.TestCase):
    def test_profiles_apply_with_explicit_overrides(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = models.paths_for(home=Path(temp))
            config = models.effective_config(paths, env={}, stored={})
            self.assertEqual(config["profile"], "balanced")
            self.assertEqual(config["ctx_size"], 8192)
            low = models.effective_config(paths, env={"OJP_PROFILE": "low-memory"}, stored={})
            self.assertEqual(low["ctx_size"], 2048)
            self.assertEqual(low["cache_type_k"], "q4_0")
            self.assertEqual(low["ubatch_size"], 128)
            overridden = models.effective_config(
                paths,
                env={"OJP_PROFILE": "low-memory"},
                stored={"ctx_size": 4096},
            )
            self.assertEqual(overridden["ctx_size"], 4096)
            self.assertEqual(overridden["profile"], "low-memory")
            perf = models.effective_config(paths, env={"OJP_PROFILE": "performance"}, stored={})
            self.assertEqual(perf["ctx_size"], 16384)
            self.assertEqual(perf["batch_size"], 2048)
            with self.assertRaises(models.ModelError):
                models.parse_config_value("profile", "impossible")
            with self.assertRaises(models.ModelError):
                models.parse_config_value("cache_type_k", "invalid")
            self.assertIsNone(models.parse_config_value("cpu_variant", "auto"))
            self.assertEqual(models.parse_config_value("cpu_variant", "avx2"), "x86-64-v3")
            self.assertEqual(models.parse_config_value("backend", "CPU"), "cpu")

    def test_runtime_variants_validated_by_installer(self):
        def fake_elf():
            header = bytearray(64)
            header[:4] = b"\x7fELF"
            header[4] = 2
            header[5] = 1
            header[6] = 1
            struct = __import__("struct")
            struct.pack_into("<H", header, 18, 62)
            return bytes(header)

        import hashlib

        with tempfile.TemporaryDirectory() as temp:
            runtime = Path(temp) / "runtime" / "linux-x86_64"
            (runtime / "variants" / "baseline").mkdir(parents=True)
            exe = runtime / "llama-server"
            exe.write_bytes(fake_elf())
            os.chmod(exe, 0o755)
            baseline = runtime / "variants" / "baseline" / "llama-server"
            baseline.write_bytes(fake_elf())
            os.chmod(baseline, 0o755)
            (runtime / "LICENSE").write_text("MIT\n", encoding="utf-8")
            metadata = {
                "platform_key": "linux-x86_64",
                "executable": "llama-server",
                "binary_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
                "binary_bytes": exe.stat().st_size,
                "llama_cpp_version": plat.LLAMA_CPP_VERSION,
                "llama_cpp_build": plat.LLAMA_CPP_BUILD,
                "llama_cpp_commit": plat.LLAMA_CPP_COMMIT,
                "variants": {
                    "x86-64-v3": {
                        "path": "llama-server",
                        "backend": "cpu",
                        "requires": ["avx2"],
                        "binary_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
                    },
                    "baseline": {
                        "path": "variants/baseline/llama-server",
                        "backend": "cpu",
                        "requires": [],
                        "binary_sha256": hashlib.sha256(baseline.read_bytes()).hexdigest(),
                    },
                },
            }
            (runtime / "runtime.json").write_text(json.dumps(metadata), encoding="utf-8")
            sums = []
            for rel in ("LICENSE", "llama-server", "runtime.json", "variants/baseline/llama-server"):
                sums.append(
                    f"{hashlib.sha256((runtime / rel).read_bytes()).hexdigest()}  {rel}"
                )
            (runtime / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
            info = ojp_install.validate_runtime_dir(runtime, "linux-x86_64", execute_version=False)
            self.assertEqual(set(info["variants"]), {"x86-64-v3", "baseline"})
            # Corrupt variant hash metadata must fail.
            metadata["variants"]["baseline"]["binary_sha256"] = "0" * 64
            (runtime / "runtime.json").write_text(json.dumps(metadata), encoding="utf-8")
            # Checksums also need refreshing for the modified metadata before testing variant hash.
            (runtime / "SHA256SUMS").write_text(
                "\n".join(
                    f"{hashlib.sha256((runtime / rel).read_bytes()).hexdigest()}  {rel}"
                    for rel in ("LICENSE", "llama-server", "runtime.json", "variants/baseline/llama-server")
                )
                + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(ojp_install.InstallError):
                ojp_install.validate_runtime_dir(runtime, "linux-x86_64", execute_version=False)


if __name__ == "__main__":
    unittest.main()
