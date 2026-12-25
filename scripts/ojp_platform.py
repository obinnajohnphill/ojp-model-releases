"""Platform discovery and llama.cpp runtime helpers for the OJP Model CLI.

This module uses only the Python standard library so the cross-platform runner
can start with no third-party Python packages.
"""

from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

import ojp_cpu
import ojp_gpu

OJP_NAME = "OJP Model"
OJP_VERSION = "0.3.2-rc1"
OJP_TAG = "v0.3.2-rc1"

LLAMA_CPP_VERSION = "1.2.0"
LLAMA_CPP_BUILD = "13368"
LLAMA_CPP_COMMIT = "7b923e60af99239b876f33c192b736623ab573cf"
LLAMA_CPP_COMMIT_SHORT = "7b923e60a"
LLAMA_CPP_SOURCE_URL = (
    "https://github.com/ggml-org/llama.cpp/archive/"
    "7b923e60af99239b876f33c192b736623ab573cf.tar.gz"
)
LLAMA_CPP_SOURCE_SHA256 = (
    "f9de435f3b356d0be32198a3db551c100dcf2f6a4c85afb9c0f69a986a422fc0"
)
LLAMA_CPP_LICENSE_URL = (
    "https://raw.githubusercontent.com/ggml-org/llama.cpp/"
    "7b923e60af99239b876f33c192b736623ab573cf/LICENSE"
)

SUPPORTED_PLATFORM_KEYS = (
    "macos-universal",
    "linux-x86_64",
    "windows-x86_64",
)

PLATFORM_DESCRIPTIONS = {
    "macos-universal": "macOS 12+ universal (arm64 + x86_64; Metal on Apple Silicon)",
    "linux-x86_64": "Linux x86_64 (baseline x86-64 through AVX-512 variants where bundled)",
    "windows-x86_64": "Windows 10/11 x86_64",
}


class PlatformError(RuntimeError):
    """Raised when the host platform is not supported by the bundled runtime."""


def package_root() -> Path:
    """Return the package/repository root containing scripts/ and configs/."""
    return Path(__file__).resolve().parents[1]


def normalise_arch(machine: str | None = None) -> str:
    value = (machine or platform.machine() or "").strip().lower()
    if value in ("x86_64", "x64", "amd64"):
        return "x86_64"
    if value in ("arm64", "aarch64", "armv8", "armv8l"):
        return "arm64"
    if value in ("i386", "i686", "x86"):
        return "x86"
    return value or "unknown"


def platform_key(system: str | None = None, machine: str | None = None) -> str:
    """Map host OS/architecture to the bundled runtime directory key."""
    system_name = system if system is not None else platform.system()
    arch = normalise_arch(machine)
    system_lower = system_name.strip().lower()
    if system_lower == "darwin":
        if arch in ("arm64", "x86_64"):
            return "macos-universal"
        raise PlatformError(
            f"Unsupported macOS architecture: {arch or 'unknown'}. "
            "Only arm64 and x86_64 are supported."
        )
    if system_lower == "linux":
        if arch == "x86_64":
            return "linux-x86_64"
        raise PlatformError(
            f"Unsupported Linux architecture: {arch or 'unknown'}. "
            "This release ships x86_64 only; Linux arm64 is not built or verified."
        )
    if system_lower == "windows":
        if arch == "x86_64":
            return "windows-x86_64"
        raise PlatformError(
            f"Unsupported Windows architecture: {arch or 'unknown'}. "
            "This release ships x86_64 only; Windows arm64 is not built or verified."
        )
    raise PlatformError(
        f"Unsupported operating system: {system_name or 'unknown'}. "
        "Supported platforms: macOS arm64/x86_64, Linux x86_64 and Windows x86_64."
    )


def server_executable_name(system: str | None = None) -> str:
    system_name = (system or platform.system()).strip().lower()
    return "llama-server.exe" if system_name == "windows" else "llama-server"


def is_executable(path: Path) -> bool:
    if not path.is_file():
        return False
    if os.name == "nt":
        return True
    return os.access(path, os.X_OK)


def runtime_candidates(
    key: str | None = None,
    root: Path | None = None,
    home: Path | None = None,
    system: str | None = None,
) -> list[tuple[Path, str]]:
    """Return ordered candidate llama-server paths and their source labels."""
    root = root or package_root()
    exe = server_executable_name(system)
    key = key or platform_key(system=system)
    candidates: list[tuple[Path, str]] = []
    if home is not None:
        candidates.append((home / "app" / "runtime" / key / exe, "installed runtime"))
        candidates.append((home / "app" / "runtime" / exe, "installed runtime"))
        candidates.append((home / "runtime" / key / exe, "user runtime"))
    candidates.extend(
        [
            (root / "runtime" / key / exe, "bundled runtime"),
            (root / "runtime" / exe, "bundled runtime"),
        ]
    )
    return candidates


def _runtime_override(config: dict, env: dict) -> str | None:
    return env.get("OJP_CPU_VARIANT") or config.get("cpu_variant")


def _select_binary_in_runtime_dir(
    runtime_dir: Path,
    key: str,
    exe: str,
    *,
    config: dict,
    env: dict,
    features: dict | None = None,
) -> Path:
    """Select the best compatible binary (CPU or GPU backend) in a runtime dir."""
    metadata = ojp_cpu.read_runtime_metadata(runtime_dir)
    variants = ojp_cpu.runtime_variants(runtime_dir, key)
    if not metadata:
        # Test/legacy directories may contain only the executable and no
        # runtime.json; retain the historical direct lookup.
        direct = runtime_dir / exe
        if is_executable(direct):
            return direct
        raise ojp_cpu.CpuSelectionError(f"Runtime executable not found: {direct}")
    if features is None:
        features = ojp_cpu.detect_cpu_features()
    override = _runtime_override(config, env)
    requested_backend = (
        env.get("OJP_BACKEND") or config.get("backend") or "auto"
    ).strip().lower()
    gpu_variants = {
        name: spec
        for name, spec in variants.items()
        if str(spec.get("backend") or "cpu").lower() in ("cuda", "vulkan", "metal", "rocm", "sycl")
    }
    cpu_variants = {
        name: spec
        for name, spec in variants.items()
        if str(spec.get("backend") or "cpu").lower() in ("cpu", "metal")
    }
    if override:
        _variant_name, binary, _spec = ojp_cpu.select_runtime_variant(
            runtime_dir,
            key,
            override=override,
            features=features,
        )
        return binary
    if requested_backend in ("cuda", "vulkan", "rocm", "sycl"):
        matching = {
            name: spec
            for name, spec in gpu_variants.items()
            if str(spec.get("backend")).lower() == requested_backend
        }
        if not matching:
            raise PlatformError(
                f"Requested GPU backend {requested_backend!r} is not present in this "
                f"runtime package. Available variants: {', '.join(sorted(variants))}"
            )
        for name, spec in sorted(matching.items()):
            probe = ojp_gpu.probe_devices(spec["path"])
            if probe.get("ok") and probe.get("accelerators"):
                _variant_name, binary, _meta = ojp_cpu.select_runtime_variant(
                    runtime_dir, key, override=name, features=features
                )
                return binary
        raise PlatformError(
            f"Requested GPU backend {requested_backend!r} did not detect an accelerator "
            "device. Use --backend auto/cpu or check GPU drivers."
        )
    if requested_backend == "auto" and gpu_variants:
        # Prefer a GPU backend variant only if llama.cpp actually reports an
        # accelerator device for that binary. Otherwise fall back to CPU.
        for name, spec in sorted(gpu_variants.items()):
            probe = ojp_gpu.probe_devices(spec["path"])
            if probe.get("ok") and probe.get("accelerators"):
                _variant_name, binary, _meta = ojp_cpu.select_runtime_variant(
                    runtime_dir, key, override=name, features=features
                )
                return binary
    if requested_backend == "cpu" and cpu_variants:
        # Explicit CPU selection ignores GPU variants.
        pass
    if platform_key_matches_metal(key, variants) and requested_backend in ("auto", "metal"):
        name = next(iter(variants))
        _variant_name, binary, _meta = ojp_cpu.select_runtime_variant(
            runtime_dir, key, override=name if name == "universal" else None, features=features
        )
        return binary
    _variant_name, binary, _meta = ojp_cpu.select_runtime_variant(
        runtime_dir, key, features=features, backend="cpu" if key != "macos-universal" else None
    )
    return binary


def platform_key_matches_metal(platform_key: str, variants: dict) -> bool:
    return platform_key == "macos-universal" and any(
        str(spec.get("backend") or "").lower() == "metal" or name == "universal"
        for name, spec in variants.items()
    )


def select_runtime_binary_in_dir(
    runtime_dir: Path,
    key: str,
    *,
    config: dict | None = None,
    env: dict | None = None,
) -> tuple[Path, str, dict]:
    """Public helper for doctor/tests: select variant and return metadata."""
    config = config or {}
    env = env if env is not None else os.environ
    features = ojp_cpu.detect_cpu_features()
    exe = server_executable_name("Windows" if key.startswith("windows") else "Linux" if key.startswith("linux") else "Darwin")
    binary = _select_binary_in_runtime_dir(
        Path(runtime_dir), key, exe, config=config, env=env, features=features
    )
    variants = ojp_cpu.runtime_variants(Path(runtime_dir), key)
    variant_name = "default"
    for name, spec in variants.items():
        if Path(spec["path"]) == binary:
            variant_name = name
            break
    return binary, variant_name, {**variants.get(variant_name, {}), "features": features}


def runtime_root_for_binary(binary: Path | None) -> Path | None:
    if binary is None:
        return None
    binary = Path(binary).resolve()
    for parent in [binary.parent, *binary.parent.parents]:
        if (parent / "runtime.json").is_file():
            return parent
    return None


def select_cpu_fallback(
    binary: Path | None,
    *,
    config: dict | None = None,
    env: dict | None = None,
    system: str | None = None,
) -> Path | None:
    """Return a CPU fallback binary when *binary* is a GPU backend variant."""
    if binary is None:
        return None
    binary = Path(binary).resolve()
    runtime_root = runtime_root_for_binary(binary)
    if runtime_root is None:
        return None
    try:
        key = platform_key(system=system)
    except PlatformError:
        return None
    try:
        variants = ojp_cpu.runtime_variants(runtime_root, key)
    except Exception:
        return None
    current = None
    for name, spec in variants.items():
        if Path(spec["path"]).resolve() == binary:
            current = spec
            break
    if current is None:
        return None
    if str(current.get("backend") or "cpu").lower() not in ("cuda", "vulkan", "rocm", "sycl"):
        return None
    features = ojp_cpu.detect_cpu_features(system=system)
    try:
        _name, fallback, _spec = ojp_cpu.select_runtime_variant(
            runtime_root, key, features=features, backend="cpu"
        )
    except Exception:
        return None
    if fallback.resolve() == binary:
        return None
    return fallback


def discover_server_binary(
    config: dict | None = None,
    env: dict | None = None,
    root: Path | None = None,
    home: Path | None = None,
    system: str | None = None,
) -> tuple[Path | None, str]:
    """Locate llama-server using explicit paths, bundled runtime or PATH."""
    env = env if env is not None else os.environ
    config = config or {}
    explicit = env.get("OJP_LLAMA_SERVER") or config.get("server_binary")
    if explicit:
        path = Path(explicit).expanduser()
        if is_executable(path):
            return path, "configured"
        raise PlatformError(
            f"Configured llama-server binary was not found or is not executable: {path}"
        )

    try:
        key = platform_key(system=system)
    except PlatformError:
        key = None
    if key is not None:
        features = ojp_cpu.detect_cpu_features(system=system)
        for path, source in runtime_candidates(key=key, root=root, home=home, system=system):
            runtime_dir = path.parent
            if not runtime_dir.is_dir():
                continue
            if not is_executable(path) and not (runtime_dir / "runtime.json").is_file():
                continue
            try:
                selected = _select_binary_in_runtime_dir(
                    runtime_dir,
                    key,
                    path.name,
                    config=config,
                    env=env,
                    features=features,
                )
            except ojp_cpu.CpuSelectionError as exc:
                raise PlatformError(str(exc)) from exc
            if is_executable(selected):
                return selected, source

    found = shutil.which("llama-server")
    if found:
        path = Path(found)
        if is_executable(path):
            return path, "system PATH"
    return None, "not found"


def parse_server_version_output(output: str) -> dict:
    """Parse the human-readable output of ``llama-server --version``."""
    info = {
        "version": None,
        "build": None,
        "commit": None,
        "arch": None,
        "target": None,
    }
    text = (output or "").strip()
    first = text.splitlines()[0] if text else ""
    match = re.search(
        r"version:\s*([^\s]+)(?:\s+\(build\s+([^,\s]+)(?:,\s*commit\s+([^)]+))?\))?",
        first,
    )
    if match:
        info["version"] = match.group(1)
        info["build"] = match.group(2)
        info["commit"] = match.group(3)
    target_match = re.search(r"for\s+([A-Za-z0-9_]+)\s+(\S+)", text)
    if target_match:
        info["target"] = f"{target_match.group(1)} {target_match.group(2)}"
        info["arch"] = target_match.group(2)
    return info


def server_version(binary: Path, timeout: float = 20.0) -> dict:
    """Query llama-server --version and parse the build metadata."""
    result: dict = {
        "path": str(binary),
        "raw": "",
        "version": None,
        "build": None,
        "commit": None,
        "arch": None,
        "target": None,
        "ok": False,
        "error": None,
    }
    try:
        completed = subprocess.run(
            [str(binary), "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except OSError as exc:
        result["error"] = str(exc)
        return result
    except subprocess.TimeoutExpired:
        result["error"] = "llama-server --version timed out"
        return result
    output = ((completed.stdout or "") + "\n" + (completed.stderr or "")).strip()
    result["raw"] = output
    result["returncode"] = completed.returncode
    if completed.returncode != 0:
        result["error"] = f"llama-server --version exited with {completed.returncode}"
        return result
    result.update(parse_server_version_output(output))
    result["ok"] = True
    return result


def platform_report(system: str | None = None, machine: str | None = None) -> dict:
    system_name = system if system is not None else platform.system()
    raw_machine = machine if machine is not None else platform.machine()
    cpu = ojp_cpu.detect_cpu_features(system=system_name, machine=raw_machine)
    report = {
        "system": system_name,
        "machine": raw_machine,
        "architecture": normalise_arch(raw_machine),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "python_executable": sys.executable,
        "cpu": cpu,
    }
    try:
        report["platform_key"] = platform_key(system=system_name, machine=raw_machine)
    except PlatformError as exc:
        report["platform_key"] = None
        report["platform_error"] = str(exc)
    return report
