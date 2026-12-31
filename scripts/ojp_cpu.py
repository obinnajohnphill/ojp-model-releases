"""CPU feature detection and runtime variant selection for OJP Model.

The bundled llama.cpp runtimes may ship several CPU backend variants built for
different x86-64 instruction set levels (baseline x86-64, x86-64-v2, AVX,
x86-64-v3/AVX2 and AVX-512).  This module detects the host CPU features using
only the Python standard library and selects the best compatible binary without
executing unsupported instructions.

It also understands older single-binary runtime metadata that records
``features.cpu_isa_baseline`` (for example ``x86-64-v3 (AVX2/FMA/F16C/BMI2)``)
and refuses to launch a binary whose required instructions are unavailable,
producing a clear diagnostic instead of an illegal-instruction crash.
"""

from __future__ import annotations

import ctypes
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

VARIANT_ORDER = (
    "baseline",
    "x86-64-v2",
    "avx",
    "x86-64-v3",
    "avx512",
)

VARIANT_ALIASES = {
    "x64": "baseline",
    "generic": "baseline",
    "x86_64": "baseline",
    "sse2": "baseline",
    "v2": "x86-64-v2",
    "x86-64-v2": "x86-64-v2",
    "sse42": "x86-64-v2",
    "sse4.2": "x86-64-v2",
    "avx": "avx",
    "sandybridge": "avx",
    "v3": "x86-64-v3",
    "x86-64-v3": "x86-64-v3",
    "avx2": "x86-64-v3",
    "haswell": "x86-64-v3",
    "avx512": "avx512",
    "avx-512": "avx512",
    "skylakex": "avx512",
}

# Feature names are normalised to lower-case tokens without punctuation.
VARIANT_REQUIREMENTS: dict[str, tuple[str, ...]] = {
    "baseline": (),
    "x86-64-v2": ("ssse3", "sse4_1", "sse4_2", "popcnt"),
    "avx": ("ssse3", "sse4_1", "sse4_2", "popcnt", "avx"),
    "x86-64-v3": (
        "ssse3",
        "sse4_1",
        "sse4_2",
        "popcnt",
        "avx",
        "avx2",
        "fma",
        "f16c",
        "bmi2",
    ),
    "avx512": (
        "ssse3",
        "sse4_1",
        "sse4_2",
        "popcnt",
        "avx",
        "avx2",
        "fma",
        "f16c",
        "bmi2",
        "avx512f",
    ),
}

VARIANT_DESCRIPTIONS = {
    "baseline": "generic x86-64 (SSE2 baseline)",
    "x86-64-v2": "x86-64-v2 (SSSE3/SSE4.1/SSE4.2/POPCNT)",
    "avx": "x86-64 AVX (SSE4.2 + AVX)",
    "x86-64-v3": "x86-64-v3 (AVX2/FMA/F16C/BMI2)",
    "avx512": "x86-64 AVX-512 (AVX-512F + AVX2/FMA/F16C/BMI2)",
    "universal": "macOS universal (arm64 + x86_64)",
    "default": "default bundled runtime",
}

_LINUX_FLAG_ALIASES = {
    "sse4_1": "sse4_1",
    "sse4_2": "sse4_2",
    "ssse3": "ssse3",
    "popcnt": "popcnt",
    "avx": "avx",
    "avx2": "avx2",
    "fma": "fma",
    "f16c": "f16c",
    "bmi2": "bmi2",
    "avx512f": "avx512f",
}

_WINDOWS_FEATURE_IDS = {
    # Windows PROCESSOR_FEATURE_ID values (ntddk.h / winnt.h).
    "ssse3": 36,
    "sse4_1": 37,
    "sse4_2": 38,
    "avx": 39,
    "avx2": 40,
    "avx512f": 41,
}


class CpuSelectionError(RuntimeError):
    """Raised when no compatible CPU runtime variant can be selected."""


def normalise_variant(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    if not text or text in ("auto", "default"):
        return None
    return VARIANT_ALIASES.get(text, text)


def _round_trip_variant_name(name: str) -> str:
    normal = normalise_variant(name)
    if normal in VARIANT_REQUIREMENTS or normal == "universal":
        return normal
    return name


def parse_flag_tokens(text: str) -> set[str]:
    """Extract normalised x86 feature names from a flags line or sysctl text."""
    tokens = set()
    for raw in re.split(r"[\s,]+", text.strip().lower()):
        token = raw.replace("-", "_").replace(".", "_")
        if token in _LINUX_FLAG_ALIASES:
            tokens.add(_LINUX_FLAG_ALIASES[token])
        elif token in ("sse4_2", "sse42"):
            tokens.add("sse4_2")
    return tokens


def parse_linux_cpuinfo(text: str) -> set[str]:
    features: set[str] = set()
    for line in text.splitlines():
        if line.lower().startswith(("flags", "features")) and ":" in line:
            features |= parse_flag_tokens(line.split(":", 1)[1])
    return features


def parse_macos_sysctl(text: str) -> set[str]:
    features: set[str] = set()
    normalised = (
        text.replace("SSE4.2", "sse4_2")
        .replace("SSE4.1", "sse4_1")
        .replace("SSSE3", "ssse3")
        .replace("POPCNT", "popcnt")
        .replace("AVX512F", "avx512f")
        .replace("AVX512", "avx512f")
        .replace("AVX2", "avx2")
        .replace("AVX1.0", "avx")
        .replace("AVX", "avx")
        .replace("FMA", "fma")
        .replace("F16C", "f16c")
        .replace("BMI2", "bmi2")
    )
    features |= parse_flag_tokens(normalised)
    return features


def _windows_features(platform_module=platform) -> set[str]:
    features: set[str] = set()
    if platform_module.system().lower() != "windows":
        return features
    try:
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        kernel32.IsProcessorFeaturePresent.argtypes = [ctypes.c_uint32]
        kernel32.IsProcessorFeaturePresent.restype = ctypes.c_bool
    except Exception:
        return features
    for name, feature_id in _WINDOWS_FEATURE_IDS.items():
        try:
            if kernel32.IsProcessorFeaturePresent(feature_id):
                features.add(name)
        except Exception:
            pass
    # Windows does not expose a separate IsProcessorFeaturePresent value for
    # FMA/F16C/BMI2.  All mainstream AVX2 x86-64 CPUs implement these, but keep
    # the assumption explicit and conservative: only infer them from AVX2.
    if "sse4_2" in features:
        # Windows has no separate IsProcessorFeaturePresent value for POPCNT;
        # every x86-64 CPU exposing SSE4.2 in practice implements POPCNT.
        features.add("popcnt")
    if "avx2" in features:
        features.update({"fma", "f16c", "bmi2"})
    return features


def detect_cpu_features(
    system: str | None = None,
    machine: str | None = None,
    *,
    cpuinfo_text: str | None = None,
    sysctl_text: str | None = None,
    windows_features: set[str] | None = None,
) -> dict:
    """Return normalised CPU feature information for the host."""
    system_name = (system if system is not None else platform.system()) or ""
    machine_name = (machine if machine is not None else platform.machine()) or ""
    arch = machine_name.strip().lower()
    if arch in ("amd64", "x64", "x86_64"):
        arch = "x86_64"
    elif arch in ("arm64", "aarch64", "armv8", "armv8l"):
        arch = "arm64"
    result = {
        "system": system_name,
        "machine": machine_name,
        "architecture": arch,
        "features": [],
        "feature_map": {},
        "source": "unknown",
    }
    if arch == "arm64":
        result["features"] = ["arm64"]
        result["feature_map"] = {"arm64": True}
        result["source"] = "architecture"
        return result
    if arch != "x86_64":
        result["source"] = "unsupported-architecture"
        return result

    features: set[str] = set()
    source = "unknown"
    if windows_features is not None:
        features = set(windows_features)
        source = "windows-api"
    elif system_name.lower() == "windows":
        features = _windows_features()
        source = "windows-api"
    elif system_name.lower() == "linux":
        if cpuinfo_text is None:
            try:
                cpuinfo_text = Path("/proc/cpuinfo").read_text(
                    encoding="utf-8", errors="replace"
                )
            except OSError:
                cpuinfo_text = ""
        features = parse_linux_cpuinfo(cpuinfo_text)
        source = "/proc/cpuinfo"
    elif system_name.lower() == "darwin":
        if sysctl_text is None:
            parts = []
            for key in ("machdep.cpu.features", "machdep.cpu.leaf7_features"):
                try:
                    completed = subprocess.run(
                        ["sysctl", "-n", key],
                        capture_output=True,
                        text=True,
                        timeout=5,
                        check=False,
                    )
                    parts.append(completed.stdout or "")
                except (OSError, subprocess.TimeoutExpired):
                    pass
            sysctl_text = "\n".join(parts)
        features = parse_macos_sysctl(sysctl_text)
        source = "sysctl"
    # Normalise features to a deterministic sorted list.
    known = set(VARIANT_REQUIREMENTS["avx512"])
    feature_map = {name: (name in features) for name in sorted(known)}
    result["feature_map"] = feature_map
    result["features"] = sorted(name for name, enabled in feature_map.items() if enabled)
    result["source"] = source
    return result


def features_satisfy(feature_map: dict, requirements) -> tuple[bool, list[str]]:
    missing = [name for name in requirements if not feature_map.get(name)]
    return not missing, missing


def normalise_requirements(requirements) -> tuple[str, ...]:
    if requirements is None:
        return ()
    if isinstance(requirements, str):
        requirements = [requirements]
    normalised = []
    for item in requirements:
        text = str(item).strip().lower().replace("-", "_").replace(".", "_")
        if text:
            normalised.append(text)
    return tuple(dict.fromkeys(normalised))


def _legacy_variant_from_metadata(platform_key: str, metadata: dict) -> dict:
    exe = "llama-server.exe" if platform_key == "windows-x86_64" else "llama-server"
    if platform_key == "macos-universal":
        return {
            "name": "universal",
            "path": exe,
            "requirements": (),
            "backend": "metal" if metadata.get("features", {}).get("metal") else "cpu",
        }
    baseline = str(
        metadata.get("features", {}).get("cpu_isa_baseline")
        or metadata.get("cpu_isa_baseline")
        or ""
    ).lower()
    if "v3" in baseline or "avx2" in baseline:
        name = "x86-64-v3"
    elif "avx" in baseline:
        name = "avx"
    elif "v2" in baseline or "sse4" in baseline:
        name = "x86-64-v2"
    else:
        # No recorded ISA requirement: retain historical single-binary
        # behaviour for runtimes created before CPU variants were introduced.
        name = "default"
    return {
        "name": name,
        "path": exe,
        "requirements": VARIANT_REQUIREMENTS.get(name, ()),
        "backend": "cpu",
    }


def read_runtime_metadata(runtime_dir: Path) -> dict:
    metadata_path = Path(runtime_dir) / "runtime.json"
    if not metadata_path.is_file():
        return {}
    try:
        import json

        data = json.loads(metadata_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def runtime_variants(runtime_dir: Path, platform_key: str) -> dict[str, dict]:
    """Return a mapping of variant name to metadata for a runtime directory."""
    runtime_dir = Path(runtime_dir)
    metadata = read_runtime_metadata(runtime_dir)
    exe = "llama-server.exe" if platform_key == "windows-x86_64" else "llama-server"
    raw_variants = metadata.get("variants")
    variants: dict[str, dict] = {}
    if isinstance(raw_variants, dict) and raw_variants:
        for raw_name, raw_spec in raw_variants.items():
            name = _round_trip_variant_name(str(raw_name))
            if isinstance(raw_spec, str):
                spec = {"path": raw_spec}
            elif isinstance(raw_spec, dict):
                spec = dict(raw_spec)
            else:
                continue
            relative = str(spec.get("path") or exe).replace("\\", "/")
            path = (runtime_dir / relative).resolve()
            requirements = normalise_requirements(
                spec.get("requires", VARIANT_REQUIREMENTS.get(name, ()))
            )
            variants[name] = {
                "name": name,
                "path": path,
                "relative_path": relative,
                "requirements": requirements,
                "backend": str(spec.get("backend") or "cpu").lower(),
                "binary_sha256": spec.get("binary_sha256"),
                "binary_bytes": spec.get("binary_bytes"),
            }
        if variants:
            return variants
    if not metadata:
        default_path = (runtime_dir / exe).resolve()
        return {
            "default": {
                "name": "default",
                "path": default_path,
                "relative_path": exe,
                "requirements": (),
                "backend": "cpu",
                "binary_sha256": None,
                "binary_bytes": None,
            }
        }
    legacy = _legacy_variant_from_metadata(platform_key, metadata)
    default_path = (runtime_dir / legacy["path"]).resolve()
    legacy["path"] = default_path
    legacy["relative_path"] = str(legacy["path"].name)
    legacy["binary_sha256"] = metadata.get("binary_sha256")
    legacy["binary_bytes"] = metadata.get("binary_bytes")
    return {legacy["name"]: legacy}


def rank_variant(name: str, spec: dict) -> tuple[int, int, str]:
    requirements = tuple(spec.get("requirements", ()))
    if name in VARIANT_ORDER:
        rank = VARIANT_ORDER.index(name)
    else:
        rank = len(VARIANT_ORDER) + len(requirements)
    return (rank, len(requirements), name)


def select_runtime_variant(
    runtime_dir: Path,
    platform_key: str,
    *,
    override: str | None = None,
    features: dict | None = None,
    backend: str | None = None,
) -> tuple[str, Path, dict]:
    """Choose the best compatible runtime binary and return metadata."""
    runtime_dir = Path(runtime_dir)
    variants = runtime_variants(runtime_dir, platform_key)
    if backend and backend not in ("auto",):
        wanted = backend.lower()
        filtered = {
            name: spec
            for name, spec in variants.items()
            if str(spec.get("backend") or "cpu").lower() == wanted
            or (wanted == "metal" and str(spec.get("backend") or "").lower() == "metal")
        }
        if filtered:
            variants = filtered
    override_name = normalise_variant(override)
    if override_name:
        if override_name not in variants:
            available = ", ".join(sorted(variants))
            raise CpuSelectionError(
                f"Requested CPU runtime variant {override!r} is not available in "
                f"{runtime_dir}. Available variants: {available}"
            )
        chosen_name = override_name
        spec = variants[chosen_name]
    else:
        chosen_name = None
        spec = None
        # macOS universal has a single binary that works on both architectures.
        if platform_key == "macos-universal":
            for candidate in ("universal", "default"):
                if candidate in variants:
                    chosen_name, spec = candidate, variants[candidate]
                    break
        if spec is None:
            if features is None:
                features = detect_cpu_features()
            feature_map = features.get("feature_map", {})
            if features.get("architecture") != "x86_64":
                # Non-x86_64 hosts should only receive single-binary macOS
                # universal runtimes; refuse x86_64-only variants.
                for candidate in sorted(variants, key=lambda n: rank_variant(n, variants[n])):
                    if not variants[candidate].get("requirements"):
                        chosen_name, spec = candidate, variants[candidate]
                        break
            if spec is None:
                compatible = []
                for name, candidate in variants.items():
                    ok, _missing = features_satisfy(
                        feature_map, candidate.get("requirements", ())
                    )
                    if ok:
                        compatible.append((rank_variant(name, candidate), name, candidate))
                if compatible:
                    compatible.sort(key=lambda item: item[0])
                    _rank, chosen_name, spec = compatible[-1]
        if spec is None:
            if features is None:
                features = detect_cpu_features()
            missing_by_variant = []
            for name, candidate in sorted(variants.items()):
                ok, missing = features_satisfy(
                    features.get("feature_map", {}), candidate.get("requirements", ())
                )
                missing_by_variant.append(
                    f"{name}: requires {', '.join(candidate.get('requirements', ())) or 'none'}"
                )
            raise CpuSelectionError(
                "No compatible llama.cpp runtime variant is available for this CPU.\n"
                f"Detected features: {', '.join(features.get('features', [])) or 'none'}\n"
                + "\n".join(missing_by_variant)
                + "\nInstall a runtime package with a baseline x86-64 variant or "
                "rebuild a compatible runtime with scripts/build_runtime.py --cpu-variant baseline."
            )
    binary = Path(spec["path"])
    if not binary.is_file():
        raise CpuSelectionError(
            f"Runtime variant {chosen_name!r} binary is missing: {binary}"
        )
    if features is None and platform_key != "macos-universal":
        features = detect_cpu_features()
    if features is not None and platform_key != "macos-universal":
        ok, missing = features_satisfy(
            features.get("feature_map", {}), spec.get("requirements", ())
        )
        if not ok and override:
            raise CpuSelectionError(
                f"CPU runtime variant {chosen_name!r} requires unsupported instructions: "
                f"{', '.join(missing)}. Detected: {', '.join(features.get('features', []))}."
            )
    result = dict(spec)
    result["features"] = features or detect_cpu_features()
    return chosen_name, binary, result


def select_runtime_binary(
    runtime_dir: Path,
    platform_key: str,
    *,
    override: str | None = None,
    features: dict | None = None,
) -> tuple[Path, str, dict]:
    """Backward-friendly helper returning (binary path, variant name, metadata)."""
    variant, binary, spec = select_runtime_variant(
        runtime_dir,
        platform_key,
        override=override,
        features=features,
    )
    return binary, variant, spec


def variant_description(name: str) -> str:
    return VARIANT_DESCRIPTIONS.get(name, name)


def describe_cpu(features: dict | None = None) -> str:
    features = features or detect_cpu_features()
    return (
        f"{features.get('architecture', 'unknown')} "
        f"({features.get('system', 'unknown')}; features: "
        f"{', '.join(features.get('features', [])) or 'none'}; "
        f"source: {features.get('source', 'unknown')})"
    )
