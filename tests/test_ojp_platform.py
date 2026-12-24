"""Unit tests for platform discovery, binary inspection and version parsing."""

from __future__ import annotations

import contextlib
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = str(ROOT / "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import inspect_binary  # noqa: E402
import ojp_platform as plat  # noqa: E402


def fake_macho_fat(*cputypes: int) -> bytes:
    data = struct.pack(">II", 0xCAFEBABE, len(cputypes))
    for index, cputype in enumerate(cputypes):
        data += struct.pack(">IIIII", cputype, 0, 0x1000 + index * 0x1000, 0x1000, 12)
    return data


def fake_macho_thin(cputype: int) -> bytes:
    return struct.pack("<IIIIIIII", 0xFEEDFACF, cputype, 0, 2, 0, 0, 0, 0) + b"\0" * 32


def fake_elf(machine: int = 62, bits: int = 64) -> bytes:
    header = bytearray(64)
    header[:4] = b"\x7fELF"
    header[4] = 2 if bits == 64 else 1
    header[5] = 1  # little endian
    header[6] = 1
    struct.pack_into("<H", header, 18, machine)
    return bytes(header)


def fake_pe(machine: int = 0x8664, pe64: bool = True) -> bytes:
    data = bytearray(128)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x40)
    data[0x40:0x44] = b"PE\x00\x00"
    struct.pack_into("<H", data, 0x44, machine)
    struct.pack_into("<H", data, 0x58, 0x20B if pe64 else 0x10B)
    return bytes(data)


class PlatformMapping(unittest.TestCase):
    def test_platform_keys(self):
        self.assertEqual(plat.platform_key("Darwin", "arm64"), "macos-universal")
        self.assertEqual(plat.platform_key("Darwin", "x86_64"), "macos-universal")
        self.assertEqual(plat.platform_key("Linux", "x86_64"), "linux-x86_64")
        self.assertEqual(plat.platform_key("Windows", "AMD64"), "windows-x86_64")
        self.assertEqual(plat.platform_key("Windows", "x64"), "windows-x86_64")

    def test_unsupported_platforms(self):
        with self.assertRaises(plat.PlatformError):
            plat.platform_key("Linux", "aarch64")
        with self.assertRaises(plat.PlatformError):
            plat.platform_key("Windows", "ARM64")
        with self.assertRaises(plat.PlatformError):
            plat.platform_key("FreeBSD", "x86_64")
        with self.assertRaises(plat.PlatformError):
            plat.platform_key("Darwin", "ppc")

    def test_normalise_arch_and_descriptions(self):
        self.assertEqual(plat.normalise_arch("x86_64"), "x86_64")
        self.assertEqual(plat.normalise_arch("AMD64"), "x86_64")
        self.assertEqual(plat.normalise_arch("aarch64"), "arm64")
        self.assertEqual(plat.normalise_arch("i686"), "x86")
        for key in plat.SUPPORTED_PLATFORM_KEYS:
            self.assertIn(key, plat.PLATFORM_DESCRIPTIONS)

    def test_server_version_parser(self):
        parsed = plat.parse_server_version_output(
            "version: 1.2.0 (build 13368, commit 7b923e60a)\n"
            "built with AppleClang 21.0.0 for Darwin arm64\n"
        )
        self.assertEqual(parsed["version"], "1.2.0")
        self.assertEqual(parsed["build"], "13368")
        self.assertEqual(parsed["commit"], "7b923e60a")
        self.assertEqual(parsed["target"], "Darwin arm64")
        self.assertEqual(parsed["arch"], "arm64")

        windows = plat.parse_server_version_output(
            "version: 1.2.0 (build 13368, commit 7b923e60a)\n"
            "built with MSVC 19.44 for Windows AMD64\n"
        )
        self.assertEqual(windows["version"], "1.2.0")
        self.assertEqual(windows["target"], "Windows AMD64")

        dev = plat.parse_server_version_output(
            "version: 1.2.0-dev (build 1, commit abcdef)\n"
        )
        self.assertEqual(dev["version"], "1.2.0-dev")
        self.assertEqual(dev["commit"], "abcdef")

    def test_server_version_subprocess_handling(self):
        fake = subprocess.CompletedProcess(
            ["llama-server", "--version"],
            0,
            stdout=(
                "version: 1.2.0 (build 13368, commit 7b923e60a)\n"
                "built with GCC 11.4.0 for Linux x86_64\n"
            ),
            stderr="",
        )
        with mock.patch("ojp_platform.subprocess.run", return_value=fake):
            result = plat.server_version(Path("/fake/llama-server"))
        self.assertTrue(result["ok"])
        self.assertEqual(result["build"], "13368")
        self.assertEqual(result["arch"], "x86_64")

        failed = subprocess.CompletedProcess([], 2, stdout="", stderr="boom")
        with mock.patch("ojp_platform.subprocess.run", return_value=failed):
            result = plat.server_version(Path("/fake/llama-server"))
        self.assertFalse(result["ok"])
        self.assertIn("exited with 2", result["error"])

        with mock.patch("ojp_platform.subprocess.run", side_effect=OSError("no exec")):
            result = plat.server_version(Path("/fake/llama-server"))
        self.assertFalse(result["ok"])
        self.assertIn("no exec", result["error"])

    def test_runtime_discovery_precedence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "root"
            home = Path(temp) / "home"
            key = plat.platform_key()
            exe = plat.server_executable_name()
            bundled = root / "runtime" / key / exe
            bundled.parent.mkdir(parents=True)
            bundled.write_bytes(b"bundled")
            os.chmod(bundled, 0o755)
            found, source = plat.discover_server_binary(
                env={}, root=root, home=home
            )
            self.assertEqual(found, bundled)
            self.assertEqual(source, "bundled runtime")

            installed = home / "app" / "runtime" / key / exe
            installed.parent.mkdir(parents=True)
            installed.write_bytes(b"installed")
            os.chmod(installed, 0o755)
            found, source = plat.discover_server_binary(
                env={}, root=root, home=home
            )
            self.assertEqual(found, installed)
            self.assertEqual(source, "installed runtime")

            configured = Path(temp) / "custom-server"
            configured.write_bytes(b"custom")
            os.chmod(configured, 0o755)
            found, source = plat.discover_server_binary(
                env={"OJP_LLAMA_SERVER": str(configured)}, root=root, home=home
            )
            self.assertEqual(found, configured)
            self.assertEqual(source, "configured")

            with self.assertRaises(plat.PlatformError):
                plat.discover_server_binary(
                    env={"OJP_LLAMA_SERVER": str(Path(temp) / "missing")},
                    root=root,
                    home=home,
                )

    def test_runtime_discovery_unicode_path_and_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "róót-模型"
            home = Path(temp) / "høme"
            root.mkdir()
            config = {"server_binary": None}
            with mock.patch("ojp_platform.shutil.which", return_value=None):
                found, source = plat.discover_server_binary(
                    config=config, env={}, root=root, home=home
                )
            self.assertIsNone(found)
            self.assertEqual(source, "not found")
            key = plat.platform_key()
            exe = plat.server_executable_name()
            unicode_binary = root / "runtime" / key / exe
            unicode_binary.parent.mkdir(parents=True)
            unicode_binary.write_bytes(b"x")
            os.chmod(unicode_binary, 0o755)
            found, source = plat.discover_server_binary(
                config=config, env={}, root=root, home=home
            )
            self.assertEqual(found, unicode_binary)
            self.assertEqual(source, "bundled runtime")

    def test_platform_report(self):
        report = plat.platform_report("Darwin", "arm64")
        self.assertEqual(report["platform_key"], "macos-universal")
        self.assertEqual(report["architecture"], "arm64")
        bad = plat.platform_report("Plan9", "x86_64")
        self.assertIsNone(bad["platform_key"])
        self.assertIn("Unsupported operating system", bad["platform_error"])


class BinaryInspection(unittest.TestCase):
    def inspect_bytes(self, data: bytes, name: str = "binary") -> dict:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / name
            path.write_bytes(data)
            return inspect_binary.inspect(path)

    def test_macho_universal_and_thin(self):
        info = self.inspect_bytes(
            fake_macho_fat(0x01000007, 0x0100000C), "llama-server"
        )
        self.assertEqual(info["format"], "Mach-O")
        self.assertEqual(info["kind"], "universal")
        self.assertEqual(set(info["architectures"]), {"x86_64", "arm64"})
        self.assertEqual(info["bits"], 64)
        thin = self.inspect_bytes(fake_macho_thin(0x0100000C), "thin")
        self.assertEqual(thin["kind"], "thin")
        self.assertEqual(thin["architectures"], ["arm64"])

    def test_elf_and_pe_architectures(self):
        elf = self.inspect_bytes(fake_elf(62), "llama-server")
        self.assertEqual(elf["format"], "ELF")
        self.assertEqual(elf["architectures"], ["x86_64"])
        self.assertEqual(elf["bits"], 64)
        arm = self.inspect_bytes(fake_elf(183), "arm")
        self.assertEqual(arm["architectures"], ["arm64"])

        pe = self.inspect_bytes(fake_pe(0x8664), "llama-server.exe")
        self.assertEqual(pe["format"], "PE")
        self.assertEqual(pe["architectures"], ["x86_64"])
        self.assertEqual(pe["bits"], 64)
        arm_pe = self.inspect_bytes(fake_pe(0xAA64), "arm.exe")
        self.assertEqual(arm_pe["architectures"], ["arm64"])

    def test_invalid_binaries_raise(self):
        with self.assertRaises(ValueError):
            self.inspect_bytes(b"short")
        with self.assertRaises(ValueError):
            self.inspect_bytes(b"not an executable at all")
        with self.assertRaises(ValueError):
            self.inspect_bytes(b"MZ" + b"\0" * 30)

    def test_cli_expectations(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "llama-server"
            path.write_bytes(fake_macho_fat(0x01000007, 0x0100000C))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = inspect_binary.main(
                    [str(path), "--expect-format", "macho", "--expect-arch", "arm64",
                     "--expect-arch", "x86_64", "--json"]
                )
            self.assertEqual(rc, 0)
            payload = json.loads(out.getvalue())
            self.assertTrue(payload["ok"])
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = inspect_binary.main([str(path), "--expect-arch", "arm64"])
            self.assertEqual(rc, 1)
            self.assertIn("architectures", err.getvalue())
            rc = inspect_binary.main([str(Path(temp) / "missing")])
            self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
