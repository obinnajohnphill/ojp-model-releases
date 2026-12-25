#!/usr/bin/env python3
"""Build the pinned llama.cpp llama-server runtime for an OJP platform.

The build uses the pinned llama.cpp source tarball, static/shared=OFF,
portable CPU flags (AVX2 on x86_64, Metal embedded on macOS), and records the
resulting binary architecture, SHA-256 and version metadata alongside the
executable under ``<output-dir>/runtime/<platform-key>/``.

Only the Python standard library, CMake and a native C/C++ toolchain are
required. Run this script natively on each target platform (or on macOS for the
universal slice).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import platform as std_platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import inspect_binary  # noqa: E402
import ojp_cpu  # noqa: E402
import ojp_platform as plat  # noqa: E402

LLAMA_CPP_TARBALL_SHA256 = (
    "f9de435f3b356d0be32198a3db551c100dcf2f6a4c85afb9c0f69a986a422fc0"
)
LLAMA_CPP_TARBALL_SIZE = 41_303_644
EXPECTED_ARCHITECTURES = {
    "macos-universal": {"arm64", "x86_64"},
    "linux-x86_64": {"x86_64"},
    "windows-x86_64": {"x86_64"},
}
EXPECTED_FORMATS = {
    "macos-universal": "Mach-O",
    "linux-x86_64": "ELF",
    "windows-x86_64": "PE",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run(command: list[str], *, cwd: Path | None = None, check: bool = True) -> int:
    print("+", " ".join(str(part) for part in command), flush=True)
    completed = subprocess.run(command, cwd=cwd, check=False)
    if check and completed.returncode != 0:
        raise RuntimeError(
            f"Command failed with exit code {completed.returncode}: {command[0]}"
        )
    return completed.returncode


def download_source_tarball(destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file():
        if (
            destination.stat().st_size == LLAMA_CPP_TARBALL_SIZE
            and sha256_file(destination) == LLAMA_CPP_TARBALL_SHA256
        ):
            return destination
        destination.unlink()
    part = destination.with_name(destination.name + ".part")
    if part.exists():
        part.unlink()
    request = urllib.request.Request(
        plat.LLAMA_CPP_SOURCE_URL,
        headers={"User-Agent": f"ojp-model-build/{plat.OJP_VERSION}"},
    )
    print(f"Downloading llama.cpp source: {plat.LLAMA_CPP_SOURCE_URL}", flush=True)
    try:
        with urllib.request.urlopen(request, timeout=120) as response, part.open("wb") as out:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        size = part.stat().st_size
        digest = sha256_file(part)
        if size != LLAMA_CPP_TARBALL_SIZE or digest != LLAMA_CPP_TARBALL_SHA256:
            raise RuntimeError(
                "llama.cpp source archive failed verification: "
                f"expected size={LLAMA_CPP_TARBALL_SIZE} sha256={LLAMA_CPP_TARBALL_SHA256}, "
                f"got size={size} sha256={digest}"
            )
        os.replace(part, destination)
    finally:
        if part.exists():
            try:
                part.unlink()
            except OSError:
                pass
    return destination


def _safe_extract_tarball(tarball: Path, destination: Path) -> Path:
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    root_name = None
    with tarfile.open(tarball, "r:gz") as archive:
        for member in archive.getmembers():
            name = member.name
            parts = Path(name).parts
            if name.startswith("/") or ".." in parts:
                raise RuntimeError(f"Unsafe tar member path: {name!r}")
            if root_name is None and parts:
                root_name = parts[0]
            if member.isdir():
                (destination / name).mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target = destination / name
                target.parent.mkdir(parents=True, exist_ok=True)
                source = archive.extractfile(member)
                if source is None:
                    continue
                with source, target.open("wb") as out:
                    shutil.copyfileobj(source, out)
                try:
                    os.chmod(target, member.mode & 0o777)
                except OSError:
                    pass
            elif member.issym() or member.islnk():
                # The pinned upstream archive contains no symlinks/hardlinks.
                raise RuntimeError(f"Unexpected link in source archive: {name!r}")
    if not root_name:
        raise RuntimeError("Source archive is empty")
    root = destination / root_name
    if not (root / "CMakeLists.txt").is_file():
        raise RuntimeError(f"Extracted source is missing CMakeLists.txt: {root}")
    return root


_VS_GENERATORS = {
    18: "Visual Studio 18 2026",
    17: "Visual Studio 17 2022",
    16: "Visual Studio 16 2019",
}


def _installed_vs_generator() -> str | None:
    """Pick a CMake Visual Studio generator matching the installed VS instance."""
    program_files = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    vswhere = Path(program_files) / "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
    if not vswhere.is_file():
        return None
    try:
        completed = subprocess.run(
            [
                str(vswhere),
                "-latest",
                "-products",
                "*",
                "-requires",
                "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                "-property",
                "installationVersion",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    version = (completed.stdout or "").strip().splitlines()
    if not version:
        return None
    major_text = version[0].strip().split(".", 1)[0]
    if major_text.isdigit():
        return _VS_GENERATORS.get(int(major_text))
    return None


def _windows_generator() -> list[str]:
    installed = _installed_vs_generator()
    if installed:
        return ["-G", installed, "-A", "x64"]
    completed = subprocess.run(
        ["cmake", "--help"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    generators = []
    for line in (completed.stdout or "").splitlines():
        stripped = line.strip()
        if stripped.startswith("Visual Studio"):
            generators.append(stripped.split("=", 1)[0].strip())
    for preferred in (
        "Visual Studio 18 2026",
        "Visual Studio 17 2022",
        "Visual Studio 16 2019",
    ):
        if preferred in generators:
            return ["-G", preferred, "-A", "x64"]
    for generator in generators:
        return ["-G", generator, "-A", "x64"]
    return []


CPU_VARIANT_REQUIREMENTS = {
    name: list(requirements)
    for name, requirements in ojp_cpu.VARIANT_REQUIREMENTS.items()
}


def _cpu_variant_flags(variant: str, platform_key: str) -> list[str]:
    if platform_key == "macos-universal":
        return []
    if variant not in CPU_VARIANT_REQUIREMENTS:
        raise RuntimeError(f"Unsupported CPU variant: {variant}")
    features = {
        "sse42": False,
        "avx": False,
        "avx2": False,
        "bmi2": False,
        "fma": False,
        "f16c": False,
        "avx512": False,
    }
    if variant == "x86-64-v2":
        features["sse42"] = True
    elif variant == "avx":
        features.update({"sse42": True, "avx": True})
    elif variant == "x86-64-v3":
        features.update(
            {"sse42": True, "avx": True, "avx2": True, "bmi2": True, "fma": True, "f16c": True}
        )
    elif variant == "avx512":
        features.update(
            {
                "sse42": True,
                "avx": True,
                "avx2": True,
                "bmi2": True,
                "fma": True,
                "f16c": True,
                "avx512": True,
            }
        )
    flags = [
        f"-DGGML_SSE42={'ON' if features['sse42'] else 'OFF'}",
        f"-DGGML_AVX={'ON' if features['avx'] else 'OFF'}",
        f"-DGGML_AVX2={'ON' if features['avx2'] else 'OFF'}",
        f"-DGGML_BMI2={'ON' if features['bmi2'] else 'OFF'}",
        f"-DGGML_AVX512={'ON' if features['avx512'] else 'OFF'}",
    ]
    if platform_key != "windows-x86_64":
        # MSVC enables FMA/F16C implicitly with AVX2; other toolchains need
        # explicit flags and baseline/v2/avx builds must keep them disabled.
        flags.extend(
            [
                f"-DGGML_FMA={'ON' if features['fma'] else 'OFF'}",
                f"-DGGML_F16C={'ON' if features['f16c'] else 'OFF'}",
            ]
        )
    return flags


def cmake_options(
    platform_key: str,
    *,
    cpu_variant: str | None = None,
    backend: str | None = None,
) -> list[str]:
    if cpu_variant is None:
        cpu_variant = "x86-64-v3" if platform_key != "macos-universal" else "universal"
    if backend is None:
        backend = "metal" if platform_key == "macos-universal" else "cpu"
    if backend not in ("cpu", "metal", "cuda", "vulkan"):
        raise RuntimeError(f"Unsupported backend: {backend}")
    if platform_key == "macos-universal" and backend not in ("metal", "cpu"):
        raise RuntimeError("macOS runtime supports the Metal embedded backend or CPU")
    if backend == "metal" and platform_key != "macos-universal":
        raise RuntimeError("Metal backend is only available on macOS")
    options = [
        "-DCMAKE_BUILD_TYPE=Release",
        "-DLLAMA_BUILD_TESTS=OFF",
        "-DLLAMA_BUILD_EXAMPLES=OFF",
        "-DLLAMA_BUILD_TOOLS=ON",
        "-DLLAMA_BUILD_SERVER=ON",
        "-DLLAMA_OPENSSL=OFF",
        "-DLLAMA_BUILD_IS_DEV=OFF",
        f"-DLLAMA_BUILD_NUMBER={plat.LLAMA_CPP_BUILD}",
        f"-DLLAMA_BUILD_COMMIT={plat.LLAMA_CPP_COMMIT_SHORT}",
        "-DBUILD_SHARED_LIBS=OFF",
        "-DGGML_NATIVE=OFF",
        "-DGGML_OPENMP=OFF",
        "-DGGML_BACKEND_DL=OFF",
        "-DGGML_CPU_ALL_VARIANTS=OFF",
        "-DGGML_AVX_VNNI=OFF",
    ]
    options.extend(_cpu_variant_flags(cpu_variant, platform_key))
    if platform_key == "macos-universal":
        options.extend(
            [
                "-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64",
                "-DCMAKE_OSX_DEPLOYMENT_TARGET=12.0",
                f"-DGGML_METAL={'ON' if backend == 'metal' else 'OFF'}",
                "-DGGML_METAL_EMBED_LIBRARY=ON",
            ]
        )
    elif platform_key == "windows-x86_64":
        options.append("-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded")
    if platform_key != "macos-universal":
        options.extend(
            [
                f"-DGGML_VULKAN={'ON' if backend == 'vulkan' else 'OFF'}",
                f"-DGGML_CUDA={'ON' if backend == 'cuda' else 'OFF'}",
            ]
        )
    if platform_key not in ("windows-x86_64", "linux-x86_64", "macos-universal"):
        raise RuntimeError(f"Unsupported platform key: {platform_key}")
    return options


def locate_built_binary(build_dir: Path, platform_key: str) -> Path:
    exe = "llama-server.exe" if platform_key == "windows-x86_64" else "llama-server"
    candidates = [
        build_dir / "bin" / "Release" / exe,
        build_dir / "bin" / exe,
        build_dir / "bin" / "RelWithDebInfo" / exe,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    matches = sorted(build_dir.rglob(exe))
    if matches:
        return matches[0]
    raise RuntimeError(f"Built llama-server executable not found under {build_dir}")


def build_runtime(args) -> dict:
    platform_key = args.platform_key or plat.platform_key()
    if platform_key not in EXPECTED_ARCHITECTURES:
        raise RuntimeError(f"Unsupported platform key: {platform_key}")
    cpu_variant = getattr(args, "cpu_variant", None)
    if not cpu_variant:
        cpu_variant = "universal" if platform_key == "macos-universal" else "x86-64-v3"
    if platform_key == "macos-universal":
        if cpu_variant != "universal":
            raise RuntimeError("macOS universal build requires --cpu-variant universal")
    elif cpu_variant not in CPU_VARIANT_REQUIREMENTS:
        raise RuntimeError(f"Unsupported CPU variant for {platform_key}: {cpu_variant}")
    backend = getattr(args, "backend", None) or (
        "metal" if platform_key == "macos-universal" else "cpu"
    )
    variant_name = getattr(args, "variant_name", None)
    if variant_name is None:
        variant_name = cpu_variant
    if args.output_dir:
        output_root = Path(args.output_dir).expanduser().resolve()
    else:
        output_root = plat.package_root() / "dist"
    work_dir = (
        Path(args.work_dir).expanduser().resolve()
        if args.work_dir
        else Path(tempfile.mkdtemp(prefix="ojp-llama-build-"))
    )
    work_dir.mkdir(parents=True, exist_ok=True)
    print(f"Platform: {platform_key}")
    print(f"CPU variant: {cpu_variant} (name: {variant_name}); backend: {backend}")
    print(f"Work directory: {work_dir}")

    if args.source_dir:
        source_root = Path(args.source_dir).expanduser().resolve()
        if not (source_root / "CMakeLists.txt").is_file():
            raise RuntimeError(f"--source-dir is not a llama.cpp checkout: {source_root}")
    else:
        tarball = download_source_tarball(
            work_dir / f"llama.cpp-{plat.LLAMA_CPP_COMMIT}.tar.gz"
        )
        source_root = _safe_extract_tarball(tarball, work_dir / "src")

    build_dir = work_dir / (f"build-{variant_name}" if getattr(args, "variant_name", None) else "build")
    if build_dir.exists() and args.clean:
        shutil.rmtree(build_dir)
    configure = ["cmake", "-S", str(source_root), "-B", str(build_dir)]
    if platform_key == "windows-x86_64":
        configure.extend(_windows_generator())
    options = cmake_options(platform_key, cpu_variant=cpu_variant, backend=backend)
    configure.extend(options)
    _run(configure)

    jobs = str(args.jobs or os.cpu_count() or 4)
    _run(
        [
            "cmake",
            "--build",
            str(build_dir),
            "--target",
            "llama-server",
            "--config",
            "Release",
            "--parallel",
            jobs,
        ]
    )

    binary = locate_built_binary(build_dir, platform_key)
    binary_info = inspect_binary.inspect(binary)
    expected_arches = EXPECTED_ARCHITECTURES[platform_key]
    actual_arches = set(binary_info["architectures"])
    if actual_arches != expected_arches:
        raise RuntimeError(
            f"Built binary architectures {sorted(actual_arches)} do not match expected "
            f"{sorted(expected_arches)}"
        )
    if binary_info["format"] != EXPECTED_FORMATS[platform_key]:
        raise RuntimeError(
            f"Built binary format {binary_info['format']} does not match expected "
            f"{EXPECTED_FORMATS[platform_key]}"
        )

    version = plat.server_version(binary, timeout=60)
    if not version.get("ok"):
        raise RuntimeError(f"Built llama-server could not be executed: {version.get('error')}")
    if version.get("version") != plat.LLAMA_CPP_VERSION:
        raise RuntimeError(
            f"Built llama.cpp version {version.get('version')!r} != {plat.LLAMA_CPP_VERSION!r}"
        )
    if str(version.get("build")) != str(plat.LLAMA_CPP_BUILD):
        raise RuntimeError(
            f"Built llama.cpp build {version.get('build')!r} != {plat.LLAMA_CPP_BUILD!r}"
        )
    if version.get("commit") != plat.LLAMA_CPP_COMMIT_SHORT:
        raise RuntimeError(
            f"Built llama.cpp commit {version.get('commit')!r} != {plat.LLAMA_CPP_COMMIT_SHORT!r}"
        )

    destination = output_root / "runtime" / platform_key
    adding_variant = bool(getattr(args, "variant_name", None))
    if adding_variant:
        if not (destination / ("llama-server.exe" if platform_key == "windows-x86_64" else "llama-server")).is_file():
            raise RuntimeError(
                "Cannot add a variant to an empty runtime directory; build the default "
                "variant first (omit --variant-name)."
            )
        destination.mkdir(parents=True, exist_ok=True)
    else:
        if destination.exists():
            shutil.rmtree(destination)
        destination.mkdir(parents=True)
    exe_name = "llama-server.exe" if platform_key == "windows-x86_64" else "llama-server"
    if adding_variant:
        staged_binary = destination / "variants" / variant_name / exe_name
        staged_binary.parent.mkdir(parents=True, exist_ok=True)
        relative_binary = staged_binary.relative_to(destination).as_posix()
    else:
        staged_binary = destination / exe_name
        relative_binary = exe_name
    shutil.copy2(binary, staged_binary)
    if platform_key != "windows-x86_64":
        staged_binary.chmod(0o755)
    license_source = source_root / "LICENSE"
    if not license_source.is_file():
        raise RuntimeError(f"llama.cpp LICENSE not found in source tree: {license_source}")
    shutil.copy2(license_source, destination / "LICENSE")

    binary_sha = sha256_file(staged_binary)
    existing_metadata = {}
    metadata_path = destination / "runtime.json"
    if adding_variant and metadata_path.is_file():
        try:
            existing_metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            existing_metadata = {}
    variants = dict(existing_metadata.get("variants") or {}) if adding_variant else {}
    variant_entry = {
        "path": relative_binary,
        "backend": backend,
        "requires": CPU_VARIANT_REQUIREMENTS.get(cpu_variant, []),
        "cpu_isa_baseline": ojp_cpu.variant_description(cpu_variant),
        "binary_format": binary_info["format"],
        "binary_kind": binary_info["kind"],
        "architectures": sorted(binary_info["architectures"]),
        "binary_bytes": staged_binary.stat().st_size,
        "binary_sha256": binary_sha,
    }
    variants[variant_name] = variant_entry
    if adding_variant:
        metadata = dict(existing_metadata)
        metadata["variants"] = variants
        metadata.setdefault("default_variant", next(iter(variants)))
    else:
        metadata = {
            "schema": 1,
            "name": "OJP Model llama.cpp runtime",
            "version": plat.OJP_VERSION,
            "tag": plat.OJP_TAG,
            "platform_key": platform_key,
            "platform_description": plat.PLATFORM_DESCRIPTIONS[platform_key],
            "executable": exe_name,
            "default_variant": variant_name,
            "variants": variants,
            "binary_format": binary_info["format"],
            "binary_kind": binary_info["kind"],
            "architectures": sorted(binary_info["architectures"]),
            "binary_bytes": staged_binary.stat().st_size,
            "binary_sha256": binary_sha,
            "llama_cpp_version": version["version"],
            "llama_cpp_build": version["build"],
            "llama_cpp_commit": plat.LLAMA_CPP_COMMIT,
            "llama_cpp_commit_short": plat.LLAMA_CPP_COMMIT_SHORT,
            "llama_cpp_source_url": plat.LLAMA_CPP_SOURCE_URL,
            "llama_cpp_source_sha256": LLAMA_CPP_TARBALL_SHA256,
            "target": version.get("target"),
            "built_with": version.get("raw", "").splitlines()[1]
            if len(version.get("raw", "").splitlines()) > 1
            else None,
            "cmake_options": options,
            "built_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "built_on_host": {
                "system": std_platform.system(),
                "machine": std_platform.machine(),
                "platform": std_platform.platform(),
            },
            "licence": "MIT (llama.cpp); see LICENSE",
            "features": {
                "metal": backend == "metal",
                "cuda": backend == "cuda",
                "vulkan": backend == "vulkan",
                "cpu_fallback": True,
                "cpu_isa_baseline": ojp_cpu.variant_description(cpu_variant),
            },
        }
    metadata["variants"] = variants
    metadata_path.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    lines = []
    for file_path in sorted(destination.rglob("*")):
        if not file_path.is_file():
            continue
        relative = file_path.relative_to(destination).as_posix()
        if relative == "SHA256SUMS":
            continue
        lines.append(f"{sha256_file(file_path)}  {relative}")
    (destination / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")

    report = {
        "ok": True,
        "platform_key": platform_key,
        "cpu_variant": cpu_variant,
        "variant_name": variant_name,
        "backend": backend,
        "runtime_dir": str(destination),
        "binary": str(staged_binary),
        "binary_sha256": binary_sha,
        "metadata": metadata,
        "sha256sums": (destination / "SHA256SUMS").read_text(encoding="utf-8"),
    }
    if args.manifest:
        manifest_path = Path(args.manifest).expanduser()
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    print(json.dumps(report, indent=2, sort_keys=True))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform-key", choices=sorted(EXPECTED_ARCHITECTURES))
    parser.add_argument(
        "--cpu-variant",
        choices=("universal",) + tuple(sorted(CPU_VARIANT_REQUIREMENTS)),
        help="CPU ISA variant to build (baseline, x86-64-v2, avx, x86-64-v3, avx512 or universal on macOS)",
    )
    parser.add_argument(
        "--variant-name",
        help="Optional additional variant name to add under variants/<name>/ in an existing runtime",
    )
    parser.add_argument(
        "--backend",
        choices=("cpu", "metal", "cuda", "vulkan"),
        help="Acceleration backend (default: metal on macOS, cpu elsewhere)",
    )
    parser.add_argument("--source-dir", help="Existing pinned llama.cpp source tree")
    parser.add_argument("--work-dir", help="Work directory for source download/build")
    parser.add_argument(
        "--output-dir",
        help="Base output directory (runtime is written to <output-dir>/runtime/<platform-key>)",
    )
    parser.add_argument("--manifest", help="Write a JSON build report to this path")
    parser.add_argument("--jobs", type=int, help="Parallel build jobs")
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Remove a previous build directory before configuring",
    )
    args = parser.parse_args(argv)
    try:
        build_runtime(args)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
