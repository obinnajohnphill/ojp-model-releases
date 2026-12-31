#!/usr/bin/env python3
"""Package verified OJP Model release assets.

Creates:
  * ojp-runtime-macos-universal.zip
  * ojp-runtime-linux-x86_64.zip
  * ojp-runtime-windows-x86_64.zip
  * ojp-model-v<version>-public.zip (sanitised source/CLI package)
  * SHA256SUMS
  * packaged-assets.json (build evidence)

Runtime archives contain only runtime/<platform-key>/... and never include
foundation weights. All zips use fixed timestamps for reproducible output.
CPU runtime variants (baseline, x86-64-v2, x86-64-v3) and their metadata are
preserved under runtime/<platform-key>/variants/. The public source archive is
built from the sanitised private release tree and excludes weights and secrets.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import ojp_install  # noqa: E402
import ojp_platform as plat  # noqa: E402

PLATFORM_KEYS = ("macos-universal", "linux-x86_64", "windows-x86_64")
FIXED_ZIP_TIME = (1980, 1, 1, 0, 0, 0)
EXCLUDED_DIRS = {
    ".git",
    "__pycache__",
    ".venv",
    "weights",
    "datasets",
    "training/checkpoints",
    "dist",
    "runtime",
    "build",
    ".local-verification",
    ".pytest_cache",
    "work",
    "release-assets",
    "collected",
}
EXCLUDED_SUFFIXES = {
    ".gguf",
    ".safetensors",
    ".bin",
    ".pt",
    ".npz",
    ".zip",
    ".gz",
    ".tar",
    ".log",
    ".tmp",
    ".pyc",
    ".pyo",
}
EXCLUDED_NAMES = {
    ".DS_Store",
    "adapters.safetensors",
    "release-package.json",
    "packaged-assets.json",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _zip_add(zf: zipfile.ZipFile, arcname: str, data: bytes, mode: int) -> None:
    info = zipfile.ZipInfo(arcname, date_time=FIXED_ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (mode & 0xFFFF) << 16
    info.create_system = 3  # Unix metadata keeps executable bits meaningful
    zf.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def _zip_add_file(zf: zipfile.ZipFile, arcname: str, path: Path, mode: int) -> None:
    info = zipfile.ZipInfo(arcname, date_time=FIXED_ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (mode & 0xFFFF) << 16
    info.create_system = 3
    with path.open("rb") as source, zf.open(info, "w", force_zip64=True) as dest:
        # Stream prevents loading large binaries fully into memory.
        shutil.copyfileobj(source, dest, length=1024 * 1024)


def write_runtime_zip(runtime_dir: Path, platform_key: str, output: Path) -> dict:
    runtime_dir = runtime_dir.resolve()
    validation = ojp_install.validate_runtime_dir(
        runtime_dir, platform_key, execute_version=False
    )
    exe_name = validation["executable"]
    if not (runtime_dir / exe_name).is_file():
        raise RuntimeError(f"Runtime executable missing in {runtime_dir}")
    members = sorted(path for path in runtime_dir.rglob("*") if path.is_file())
    if not members:
        raise RuntimeError(f"No files found in runtime directory: {runtime_dir}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_name(output.name + ".tmp")
    with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in members:
            rel = path.relative_to(runtime_dir).as_posix()
            arcname = f"runtime/{platform_key}/{rel}"
            mode = 0o755 if path.name == exe_name else (path.stat().st_mode & 0o777) or 0o644
            if path.name == exe_name:
                mode = 0o755
            _zip_add_file(zf, arcname, path, mode)
    os.replace(temp, output)
    with zipfile.ZipFile(output) as check:
        bad = check.testzip()
        if bad is not None:
            raise RuntimeError(f"Corrupt member {bad} in {output}")
    return {
        "filename": output.name,
        "size": output.stat().st_size,
        "sha256": sha256_file(output),
        "platform_key": platform_key,
        "runtime_binary": exe_name,
        "runtime_binary_sha256": validation["binary_sha256"],
        "runtime_binary_bytes": validation["binary_bytes"],
        "runtime_format": validation["format"],
        "runtime_architectures": validation["architectures"],
        "runtime_variants": validation.get("variants", {}),
        "members": [f"runtime/{platform_key}/{p.relative_to(runtime_dir).as_posix()}" for p in members],
    }


def discover_runtime_dirs(
    search_dir: Path, keys: tuple[str, ...] | list[str] = PLATFORM_KEYS
) -> dict[str, Path]:
    """Find runtime/<key>/ directories under search_dir (recursively)."""
    found: dict[str, Path] = {}
    search_dir = Path(search_dir).resolve()
    for key in keys:
        exe = "llama-server.exe" if key == "windows-x86_64" else "llama-server"
        matches = [
            binary.parent
            for binary in search_dir.rglob(exe)
            if binary.is_file() and binary.parent.name == key
        ]
        unique = sorted({path.resolve() for path in matches})
        if not unique:
            raise RuntimeError(
                f"Runtime for {key} not found under {search_dir} "
                f"(expected .../{key}/{exe})"
            )
        if len(unique) > 1:
            raise RuntimeError(
                f"Multiple runtimes for {key} found under {search_dir}: {unique}"
            )
        found[key] = unique[0]
    return found


def _source_include(relative: Path) -> bool:
    parts = relative.parts
    if any(part in EXCLUDED_DIRS for part in parts):
        return False
    if parts and parts[0].startswith("transfer-"):
        return False
    if relative.as_posix() == "SHA256SUMS":
        # The public source archive gets its own generated checksum manifest.
        return False
    if relative.name in EXCLUDED_NAMES:
        return False
    if relative.suffix.lower() in EXCLUDED_SUFFIXES:
        return False
    if "__pycache__" in parts:
        return False
    return True


def write_public_source_zip(source_root: Path, output: Path, version: str, tag: str) -> dict:
    source_root = source_root.resolve()
    prefix = f"ojp-model-{tag}"
    files = []
    for path in sorted(source_root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(source_root)
        if not _source_include(relative):
            continue
        files.append((relative, path))
    if not files:
        raise RuntimeError(f"No source files found under {source_root}")
    sums_lines = []
    for relative, path in files:
        sums_lines.append(f"{sha256_file(path)}  {relative.as_posix()}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_name(output.name + ".tmp")
    with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for relative, path in files:
            arcname = f"{prefix}/{relative.as_posix()}"
            mode = 0o755 if relative.as_posix() in {
                "launchers/ojp-model",
                "scripts/ojp_cli.py",
                "scripts/ojp_install.py",
                "scripts/validate_public_repo.py",
            } else 0o644
            _zip_add_file(zf, arcname, path, mode)
        _zip_add(
            zf,
            f"{prefix}/SHA256SUMS",
            ("\n".join(sums_lines) + "\n").encode("utf-8"),
            0o644,
        )
    os.replace(temp, output)
    with zipfile.ZipFile(output) as check:
        bad = check.testzip()
        if bad is not None:
            raise RuntimeError(f"Corrupt member {bad} in {output}")
        names = check.namelist()
        if any(not name.startswith(prefix + "/") for name in names):
            raise RuntimeError("Public source archive contains unexpected path")
        if any(name.lower().endswith((".gguf", ".safetensors", ".bin", ".pt")) for name in names):
            raise RuntimeError("Public source archive contains forbidden weight files")
    return {
        "filename": output.name,
        "size": output.stat().st_size,
        "sha256": sha256_file(output),
        "version": version,
        "tag": tag,
        "file_count": len(files) + 1,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-root", help="Directory containing runtime/<platform-key>/")
    parser.add_argument(
        "--discover-runtimes",
        help="Recursively discover runtime/<platform-key>/ directories under this path",
    )
    parser.add_argument("--source-root", default=str(plat.package_root()))
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--version", default=plat.OJP_VERSION)
    parser.add_argument("--tag", default=plat.OJP_TAG)
    parser.add_argument(
        "--platforms",
        default=",".join(PLATFORM_KEYS),
        help="Comma-separated runtime platform keys to package (default: all)",
    )
    parser.add_argument(
        "--skip-source",
        action="store_true",
        help="Skip the public source archive (used when only runtime archives are staged)",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        output_dir = Path(args.output_dir).expanduser().resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        platforms = [item.strip() for item in args.platforms.split(",") if item.strip()]
        unknown = [item for item in platforms if item not in PLATFORM_KEYS]
        if not platforms or unknown:
            raise RuntimeError(f"Unsupported platforms: {unknown or args.platforms}")
        if args.discover_runtimes:
            runtimes = discover_runtime_dirs(Path(args.discover_runtimes), platforms)
        elif args.runtime_root:
            root = Path(args.runtime_root).expanduser().resolve()
            runtimes = {key: root / "runtime" / key for key in platforms}
            for key, path in runtimes.items():
                if not path.is_dir():
                    raise RuntimeError(f"Runtime directory not found: {path}")
        else:
            raise RuntimeError("Pass --runtime-root or --discover-runtimes")

        assets = []
        runtime_reports = {}
        for key in platforms:
            report = write_runtime_zip(
                runtimes[key], key, output_dir / f"ojp-runtime-{key}.zip"
            )
            runtime_reports[key] = report
            assets.append(report)
            print(
                f"Packaged {report['filename']} ({report['size']} bytes, "
                f"sha256 {report['sha256']})",
                flush=True,
            )

        if not args.skip_source:
            source_report = write_public_source_zip(
                Path(args.source_root),
                output_dir / f"ojp-model-{args.tag}-public.zip",
                args.version,
                args.tag,
            )
            assets.append(source_report)
            print(
                f"Packaged {source_report['filename']} ({source_report['size']} bytes, "
                f"sha256 {source_report['sha256']})",
                flush=True,
            )

        checksum_lines = [f"{asset['sha256']}  {asset['filename']}" for asset in assets]
        checksum_path = output_dir / "SHA256SUMS"
        checksum_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
        manifest = {
            "name": "OJP Model",
            "version": args.version,
            "tag": args.tag,
            "platforms": list(platforms),
            "llama_cpp": {
                "version": plat.LLAMA_CPP_VERSION,
                "build": plat.LLAMA_CPP_BUILD,
                "commit": plat.LLAMA_CPP_COMMIT,
                "source_url": plat.LLAMA_CPP_SOURCE_URL,
                "source_sha256": plat.LLAMA_CPP_SOURCE_SHA256,
            },
            "assets": assets,
            "checksums_file": "SHA256SUMS",
            "checksums_sha256": sha256_file(checksum_path),
            "published": False,
        }
        manifest_path = output_dir / "packaged-assets.json"
        manifest_path.write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(f"Wrote {checksum_path} and {manifest_path}")
        if args.json:
            print(json.dumps(manifest, indent=2, sort_keys=True))
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
