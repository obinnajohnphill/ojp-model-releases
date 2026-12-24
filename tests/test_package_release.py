"""Tests for release asset packaging and runtime discovery."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = str(ROOT / "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
TESTS = str(Path(__file__).resolve().parent)
if TESTS not in sys.path:
    sys.path.insert(0, TESTS)

import ojp_install  # noqa: E402
import ojp_platform as plat  # noqa: E402
import package_release as pr  # noqa: E402
from test_ojp_install import write_runtime_dir  # noqa: E402


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Packaging(unittest.TestCase):
    def test_runtime_zip_is_valid_and_extractable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for key in ("macos-universal", "linux-x86_64", "windows-x86_64"):
                runtime = write_runtime_dir(root / "runtime-src" / key, key)
                output = root / "out" / f"ojp-runtime-{key}.zip"
                report = pr.write_runtime_zip(runtime, key, output)
                self.assertTrue(output.is_file())
                self.assertEqual(report["platform_key"], key)
                self.assertEqual(report["sha256"], sha256_file(output))
                with zipfile.ZipFile(output) as zf:
                    self.assertIsNone(zf.testzip())
                    names = zf.namelist()
                    prefix = f"runtime/{key}/"
                    self.assertTrue(all(name.startswith(prefix) for name in names))
                    exe = "llama-server.exe" if key == "windows-x86_64" else "llama-server"
                    self.assertIn(prefix + exe, names)
                    self.assertIn(prefix + "LICENSE", names)
                    self.assertIn(prefix + "runtime.json", names)
                    info = zf.getinfo(prefix + exe)
                    if key != "windows-x86_64":
                        self.assertEqual((info.external_attr >> 16) & 0o777, 0o755)
                extracted = ojp_install.extract_runtime_archive(
                    output, key, root / "extracted" / key
                )
                validation = ojp_install.validate_runtime_dir(
                    extracted, key, execute_version=False
                )
                self.assertEqual(validation["binary_sha256"], report["runtime_binary_sha256"])

    def test_public_source_zip_filters_weights_and_is_deterministic(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src"
            (source / "scripts").mkdir(parents=True)
            (source / "launchers").mkdir()
            (source / "weights").mkdir()
            (source / "__pycache__").mkdir()
            (source / "README.md").write_text("# OJP Model\n", encoding="utf-8")
            (source / "SHA256SUMS").write_text("deadbeef  README.md\n", encoding="utf-8")
            (source / "scripts" / "ojp_cli.py").write_text("print('ok')\n", encoding="utf-8")
            (source / "launchers" / "ojp-model").write_text("#!/bin/sh\n", encoding="utf-8")
            (source / "weights" / "huge.gguf").write_bytes(b"GGUF")
            (source / "scripts" / "ignored.gguf").write_bytes(b"GGUF")
            (source / "scripts" / "ignored.safetensors").write_bytes(b"weights")
            (source / "scripts" / "__pycache__").mkdir()
            (source / "scripts" / "__pycache__" / "x.pyc").write_bytes(b"pyc")
            (source / ".DS_Store").write_text("x", encoding="utf-8")
            first = root / "a.zip"
            second = root / "b.zip"
            report1 = pr.write_public_source_zip(source, first, "0.3.1-rc1", "v0.3.1-rc1")
            report2 = pr.write_public_source_zip(source, second, "0.3.1-rc1", "v0.3.1-rc1")
            self.assertEqual(report1["sha256"], report2["sha256"])
            self.assertEqual(report1["sha256"], sha256_file(first))
            with zipfile.ZipFile(first) as zf:
                self.assertIsNone(zf.testzip())
                names = zf.namelist()
                prefix = "ojp-model-v0.3.1-rc1/"
                self.assertTrue(all(name.startswith(prefix) for name in names))
                self.assertIn(prefix + "README.md", names)
                self.assertIn(prefix + "scripts/ojp_cli.py", names)
                self.assertEqual(names.count(prefix + "SHA256SUMS"), 1)
                self.assertFalse(any("gguf" in name or "safetensors" in name for name in names))
                self.assertFalse(any("__pycache__" in name or ".DS_Store" in name for name in names))
                sums = zf.read(prefix + "SHA256SUMS").decode("utf-8")
                self.assertNotIn("deadbeef", sums)
                self.assertIn("README.md", sums)
                self.assertIn("scripts/ojp_cli.py", sums)

    def test_discover_runtimes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "collected"
            for key in ("macos-universal", "linux-x86_64", "windows-x86_64"):
                write_runtime_dir(
                    root / f"artifact-{key}" / "nested" / "runtime" / key, key
                )
            found = pr.discover_runtime_dirs(root)
            self.assertEqual(set(found), set(pr.PLATFORM_KEYS))
            with self.assertRaises(Exception):
                pr.discover_runtime_dirs(Path(temp) / "empty")
            # Duplicate runtime for one platform is rejected.
            write_runtime_dir(
                root / "duplicate" / "runtime" / "linux-x86_64", "linux-x86_64"
            )
            with self.assertRaises(Exception):
                pr.discover_runtime_dirs(root)

    def test_end_to_end_packaging_main(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime_root = root / "runtimes"
            for key in pr.PLATFORM_KEYS:
                write_runtime_dir(runtime_root / "runtime" / key, key)
            source = root / "src"
            (source / "scripts").mkdir(parents=True)
            (source / "README.md").write_text("# Source\n", encoding="utf-8")
            (source / "scripts" / "ojp_cli.py").write_text("# cli\n", encoding="utf-8")
            output = root / "release"
            rc = pr.main(
                [
                    "--runtime-root",
                    str(runtime_root),
                    "--source-root",
                    str(source),
                    "--output-dir",
                    str(output),
                ]
            )
            self.assertEqual(rc, 0)
            manifest = json.loads((output / "packaged-assets.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["version"], plat.OJP_VERSION)
            self.assertEqual(manifest["tag"], plat.OJP_TAG)
            self.assertEqual(len(manifest["assets"]), 4)
            checksums = (output / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(checksums), 4)
            for line, asset in zip(checksums, manifest["assets"]):
                digest, name = line.split("  ", 1)
                self.assertEqual(name, asset["filename"])
                self.assertEqual(digest, asset["sha256"])
                self.assertEqual(digest, sha256_file(output / name))
            self.assertTrue((output / f"ojp-model-{plat.OJP_TAG}-public.zip").is_file())
            for key in pr.PLATFORM_KEYS:
                self.assertTrue((output / f"ojp-runtime-{key}.zip").is_file())
            self.assertFalse(manifest["published"])


if __name__ == "__main__":
    unittest.main()
