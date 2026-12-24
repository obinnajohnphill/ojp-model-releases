"""Tests for runtime validation, install, uninstall and runtime archives."""

from __future__ import annotations

import hashlib
import json
import os
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = str(ROOT / "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import ojp_install  # noqa: E402
import ojp_platform as plat  # noqa: E402


def fake_macho_fat() -> bytes:
    data = struct.pack(">II", 0xCAFEBABE, 2)
    data += struct.pack(">IIIII", 0x01000007, 0, 0x1000, 0x1000, 12)
    data += struct.pack(">IIIII", 0x0100000C, 0, 0x2000, 0x1000, 12)
    return data


def fake_elf(machine: int = 62) -> bytes:
    header = bytearray(64)
    header[:4] = b"\x7fELF"
    header[4] = 2
    header[5] = 1
    header[6] = 1
    struct.pack_into("<H", header, 18, machine)
    return bytes(header)


def fake_pe(machine: int = 0x8664) -> bytes:
    data = bytearray(128)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x40)
    data[0x40:0x44] = b"PE\x00\x00"
    struct.pack_into("<H", data, 0x44, machine)
    struct.pack_into("<H", data, 0x58, 0x20B)
    return bytes(data)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_runtime_dir(
    directory: Path,
    platform_key: str = "linux-x86_64",
    *,
    binary_bytes: bytes | None = None,
    metadata_overrides: dict | None = None,
) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    exe = "llama-server.exe" if platform_key == "windows-x86_64" else "llama-server"
    if binary_bytes is None:
        if platform_key == "macos-universal":
            binary_bytes = fake_macho_fat()
        elif platform_key == "windows-x86_64":
            binary_bytes = fake_pe()
        else:
            binary_bytes = fake_elf()
    binary = directory / exe
    binary.write_bytes(binary_bytes)
    if os.name != "nt":
        binary.chmod(0o755)
    (directory / "LICENSE").write_text("MIT License\n", encoding="utf-8")
    metadata = {
        "schema": 1,
        "platform_key": platform_key,
        "executable": exe,
        "binary_sha256": sha256(binary_bytes),
        "binary_bytes": len(binary_bytes),
        "llama_cpp_version": plat.LLAMA_CPP_VERSION,
        "llama_cpp_build": plat.LLAMA_CPP_BUILD,
        "llama_cpp_commit": plat.LLAMA_CPP_COMMIT,
    }
    if metadata_overrides:
        metadata.update(metadata_overrides)
    (directory / "runtime.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    lines = []
    for name in sorted(["LICENSE", exe, "runtime.json"]):
        lines.append(f"{sha256((directory / name).read_bytes())}  {name}")
    (directory / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return directory


class RuntimeValidation(unittest.TestCase):
    def test_valid_runtime_all_platforms(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for key in ("macos-universal", "linux-x86_64", "windows-x86_64"):
                runtime = write_runtime_dir(root / key, key)
                result = ojp_install.validate_runtime_dir(
                    runtime, key, execute_version=False
                )
                self.assertEqual(result["executable"], "llama-server.exe" if key == "windows-x86_64" else "llama-server")
                self.assertEqual(result["binary_sha256"], sha256((runtime / result["executable"]).read_bytes()))
                if key == "macos-universal":
                    self.assertEqual(result["architectures"], ["arm64", "x86_64"])
                else:
                    self.assertEqual(result["architectures"], ["x86_64"])

    def test_invalid_runtime_detection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = write_runtime_dir(root / "linux", "linux-x86_64")
            (runtime / "llama-server").write_bytes(b"tampered")
            with self.assertRaises(ojp_install.InstallError) as ctx:
                ojp_install.validate_runtime_dir(runtime, "linux-x86_64", execute_version=False)
            self.assertIn("checksum mismatch", str(ctx.exception).lower())

            wrong_arch = write_runtime_dir(root / "wrong", "linux-x86_64", binary_bytes=fake_elf(183))
            with self.assertRaises(ojp_install.InstallError):
                ojp_install.validate_runtime_dir(wrong_arch, "linux-x86_64", execute_version=False)

            wrong_format = write_runtime_dir(root / "format", "linux-x86_64", binary_bytes=fake_pe())
            with self.assertRaises(ojp_install.InstallError):
                ojp_install.validate_runtime_dir(wrong_format, "linux-x86_64", execute_version=False)

            wrong_meta = write_runtime_dir(
                root / "meta",
                "linux-x86_64",
                metadata_overrides={"llama_cpp_build": "999"},
            )
            with self.assertRaises(ojp_install.InstallError):
                ojp_install.validate_runtime_dir(wrong_meta, "linux-x86_64", execute_version=False)

            with self.assertRaises(ojp_install.InstallError):
                ojp_install.validate_runtime_dir(root / "missing", "linux-x86_64", execute_version=False)

    def test_execute_version_checks_pinned_build(self):
        with tempfile.TemporaryDirectory() as temp:
            runtime = write_runtime_dir(Path(temp) / "linux", "linux-x86_64")
            good = {
                "ok": True,
                "version": plat.LLAMA_CPP_VERSION,
                "build": plat.LLAMA_CPP_BUILD,
                "commit": plat.LLAMA_CPP_COMMIT_SHORT,
            }
            with mock.patch("ojp_platform.server_version", return_value=good):
                result = ojp_install.validate_runtime_dir(runtime, "linux-x86_64")
                self.assertEqual(result["version"]["version"], plat.LLAMA_CPP_VERSION)
            for bad in (
                {**good, "ok": False, "error": "no exec"},
                {**good, "version": "other"},
                {**good, "build": "1"},
                {**good, "commit": "deadbeef"},
            ):
                with mock.patch("ojp_platform.server_version", return_value=bad):
                    with self.assertRaises(ojp_install.InstallError):
                        ojp_install.validate_runtime_dir(runtime, "linux-x86_64")


class RuntimeArchive(unittest.TestCase):
    def make_archive(self, path: Path, *, include_linux: bool = True) -> Path:
        with zipfile.ZipFile(path, "w") as zf:
            if include_linux:
                zf.writestr("runtime/linux-x86_64/llama-server", fake_elf())
                zf.writestr("runtime/linux-x86_64/LICENSE", "MIT\n")
            zf.writestr("runtime/windows-x86_64/llama-server.exe", fake_pe())
            zf.writestr("runtime/macos-universal/llama-server", fake_macho_fat())
        return path

    def test_extract_selected_platform_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = self.make_archive(root / "runtime.zip")
            destination = ojp_install.extract_runtime_archive(
                archive, "linux-x86_64", root / "extracted"
            )
            self.assertTrue((destination / "llama-server").is_file())
            self.assertFalse((destination / "llama-server.exe").exists())
            self.assertEqual((destination / "llama-server").read_bytes(), fake_elf())
            self.assertFalse((root / "extracted" / "runtime").exists())

    def test_extract_rejects_missing_prefix_and_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = self.make_archive(root / "runtime.zip", include_linux=False)
            with self.assertRaises(ojp_install.InstallError):
                ojp_install.extract_runtime_archive(
                    archive, "linux-x86_64", root / "extract"
                )
            bad = root / "bad.zip"
            with zipfile.ZipFile(bad, "w") as zf:
                zf.writestr("runtime/linux-x86_64/../evil", b"x")
            with self.assertRaises(ojp_install.InstallError):
                ojp_install.extract_runtime_archive(
                    bad, "linux-x86_64", root / "extract-bad"
                )
            corrupt = root / "corrupt.zip"
            corrupt.write_bytes(b"not a zip")
            with self.assertRaises(ojp_install.InstallError):
                ojp_install.extract_runtime_archive(
                    corrupt, "linux-x86_64", root / "extract-corrupt"
                )
            with self.assertRaises(ojp_install.InstallError):
                ojp_install.extract_runtime_archive(
                    root / "missing.zip", "linux-x86_64", root / "extract-missing"
                )

    def test_install_from_runtime_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = write_runtime_dir(root / "linux", "linux-x86_64")
            archive = root / "ojp-runtime-linux-x86_64.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                for path in sorted(runtime.rglob("*")):
                    if path.is_file():
                        zf.write(path, f"runtime/linux-x86_64/{path.relative_to(runtime).as_posix()}")
            home = root / "home"
            result = ojp_install.install(
                home=home,
                root=ROOT,
                platform_key="linux-x86_64",
                runtime_archive=str(archive),
                runtime_validate=False,
            )
            self.assertTrue(result["ok"])
            self.assertTrue(
                (home / "app" / "runtime" / "linux-x86_64" / "llama-server").is_file()
            )
            installed_meta = json.loads(
                (home / "app" / "runtime" / "linux-x86_64" / "runtime.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(installed_meta["platform_key"], "linux-x86_64")


class InstallLifecycle(unittest.TestCase):
    def test_install_status_uninstall_preserves_data(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            home = root / "høme-模型"
            runtime = write_runtime_dir(root / "runtime" / "linux-x86_64", "linux-x86_64")
            (home / "models").mkdir(parents=True)
            (home / "models" / "weights.gguf").write_bytes(b"preserve")
            (home / "config.json").write_text('{"model": "iq2_m"}\n', encoding="utf-8")

            result = ojp_install.install(
                home=home,
                root=ROOT,
                platform_key="linux-x86_64",
                runtime_dir=str(runtime),
                runtime_validate=False,
            )
            self.assertTrue(result["ok"])
            self.assertEqual(result["action"], "installed")
            record = json.loads((home / "app" / "install.json").read_text(encoding="utf-8"))
            self.assertEqual(record["version"], plat.OJP_VERSION)
            self.assertEqual(record["tag"], plat.OJP_TAG)
            self.assertEqual(record["platform_key"], "linux-x86_64")
            for name in ("ojp-model", "ojp-model.ps1", "ojp-model.cmd"):
                self.assertTrue((home / "bin" / name).is_file())
            if os.name != "nt":
                self.assertTrue(os.access(home / "bin" / "ojp-model", os.X_OK))
                self.assertTrue(
                    os.access(home / "app" / "runtime" / "linux-x86_64" / "llama-server", os.X_OK)
                )
            for relative, entry in record["files"].items():
                path = home / "app" / relative
                self.assertTrue(path.is_file(), relative)
                self.assertEqual(path.stat().st_size, entry["size"])
                if relative != "scripts/__pycache__":
                    self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), entry["sha256"])
            self.assertIn("scripts/ojp_cli.py", record["files"])
            self.assertIn("configs/ojp-chat-template.jinja", record["files"])
            self.assertIn("runtime/linux-x86_64/llama-server", record["files"])

            status = ojp_install.status(home=home)
            self.assertTrue(status["installed"])
            self.assertEqual(status["record"]["version"], plat.OJP_VERSION)

            removed = ojp_install.uninstall(home=home)
            self.assertTrue(removed["ok"])
            self.assertFalse((home / "app").exists())
            self.assertFalse((home / "bin" / "ojp-model").exists())
            self.assertTrue((home / "models" / "weights.gguf").is_file())
            self.assertTrue((home / "config.json").is_file())
            self.assertFalse(ojp_install.status(home=home)["installed"])

            # Reinstall and purge everything.
            ojp_install.install(
                home=home,
                root=ROOT,
                platform_key="linux-x86_64",
                runtime_dir=str(runtime),
                runtime_validate=False,
            )
            purged = ojp_install.uninstall(home=home, purge=True)
            self.assertTrue(purged["purged"])
            self.assertFalse(home.exists())
            self.assertTrue(ojp_install.uninstall(home=home)["ok"])

    def test_install_refuses_unmarked_app_without_force(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            home = root / "home"
            runtime = write_runtime_dir(root / "runtime", "linux-x86_64")
            (home / "app").mkdir(parents=True)
            (home / "app" / "keep.txt").write_text("user data", encoding="utf-8")
            with self.assertRaises(ojp_install.InstallError):
                ojp_install.install(
                    home=home,
                    root=ROOT,
                    platform_key="linux-x86_64",
                    runtime_dir=str(runtime),
                    runtime_validate=False,
                )
            self.assertTrue((home / "app" / "keep.txt").is_file())
            ojp_install.install(
                home=home,
                root=ROOT,
                platform_key="linux-x86_64",
                runtime_dir=str(runtime),
                runtime_validate=False,
                force=True,
            )
            self.assertTrue((home / "app" / "install.json").is_file())
            self.assertFalse((home / "app" / "keep.txt").exists())

    def test_install_missing_runtime_and_cli_main(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            home = root / "home"
            with self.assertRaises(ojp_install.InstallError):
                ojp_install.install(
                    home=home,
                    root=ROOT,
                    platform_key="linux-x86_64",
                    runtime_validate=False,
                )
            self.assertFalse(home.exists())
            self.assertEqual(ojp_install.main(["status", "--home", str(home), "--json"]), 1)
            runtime = write_runtime_dir(root / "runtime", "linux-x86_64")
            with mock.patch(
                "ojp_install.validate_runtime_dir",
                return_value=ojp_install.validate_runtime_dir(
                    runtime, "linux-x86_64", execute_version=False
                ),
            ):
                rc = ojp_install.main(
                    [
                        "install",
                        "--home",
                        str(home),
                        "--platform-key",
                        "linux-x86_64",
                        "--runtime-dir",
                        str(runtime),
                        "--json",
                    ]
                )
                self.assertEqual(rc, 0)
            self.assertEqual(ojp_install.main(["status", "--home", str(home)]), 0)
            self.assertEqual(ojp_install.main(["uninstall", "--home", str(home), "--purge"]), 0)
            self.assertFalse(home.exists())


if __name__ == "__main__":
    unittest.main()
