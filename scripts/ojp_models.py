"""Model registry, configuration, GGUF validation and verified downloads.

Standard-library only. Foundation weights are never bundled: the CLI downloads
the pinned public GGUF quantisation to the user's OJP_HOME/models directory and
verifies its SHA-256 before use.
"""

from __future__ import annotations

import hashlib
import json
import os
import struct
import time
import urllib.error
import urllib.request
from pathlib import Path

from ojp_platform import OJP_VERSION

DEFAULT_MODEL = "iq2_m"

# Pinned GGUF quantisations from the public Apache-2.0 upstream quantisation
# repository. Sizes and SHA-256 values are the Hugging Face LFS object hashes.
# Only iq2_m has full inference evidence in this release; the others are pinned
# for download but must be treated as untested for performance and quality.
MODEL_REGISTRY: dict[str, dict] = {
    "iq1_m": {
        "quant": "IQ1_M",
        "filename": "Muse-Glimmer-1.5-30B.i1-IQ1_M.gguf",
        "size": 7_062_222_144,
        "sha256": "ac66b502395919ac248ac75fa1a29fff153e2e4b7caf9d452dfb408023bbdce5",
        "repo": "mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF",
        "url": "https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF/resolve/main/Muse-Glimmer-1.5-30B.i1-IQ1_M.gguf",
        "approx_bpw": 1.9,
        "min_memory_gib": 16,
        "verified_inference": False,
        "notes": "Smallest pinned quantisation; higher quality loss. Not inference-tested in this release.",
    },
    "iq2_xs": {
        "quant": "IQ2_XS",
        "filename": "Muse-Glimmer-1.5-30B.i1-IQ2_XS.gguf",
        "size": 8_713_868_608,
        "sha256": "ca2fb22680a267a3017d8877f47b97abaff1e8309e498bbbccb8e709aa2f6cd6",
        "repo": "mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF",
        "url": "https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF/resolve/main/Muse-Glimmer-1.5-30B.i1-IQ2_XS.gguf",
        "approx_bpw": 2.4,
        "min_memory_gib": 18,
        "verified_inference": False,
        "notes": "Smaller IQ2 variant; not inference-tested in this release.",
    },
    "iq2_s": {
        "quant": "IQ2_S",
        "filename": "Muse-Glimmer-1.5-30B.i1-IQ2_S.gguf",
        "size": 9_130_803_776,
        "sha256": "53e5327e52e2578bbd9cc45f1743485e1f00c6111b6900a061f8c68da215d04a",
        "repo": "mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF",
        "url": "https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF/resolve/main/Muse-Glimmer-1.5-30B.i1-IQ2_S.gguf",
        "approx_bpw": 2.5,
        "min_memory_gib": 18,
        "verified_inference": False,
        "notes": "Lower bit-rate IQ2 variant; not inference-tested in this release.",
    },
    "iq2_m": {
        "quant": "IQ2_M",
        "filename": "Muse-Glimmer-1.5-30B.i1-IQ2_M.gguf",
        "size": 9_845_178_944,
        "sha256": "3fe4635089eecfee05275f76d68f40507c670dfbc8fe1979a29c257e18b505bc",
        "repo": "mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF",
        "url": "https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF/resolve/main/Muse-Glimmer-1.5-30B.i1-IQ2_M.gguf",
        "approx_bpw": 2.7,
        "min_memory_gib": 18,
        "verified_inference": True,
        "notes": "Default. Verified on macOS arm64 (Metal and CPU fallback) with an 18 GiB host.",
    },
    "iq3_m": {
        "quant": "IQ3_M",
        "filename": "Muse-Glimmer-1.5-30B.i1-IQ3_M.gguf",
        "size": 12_818_297_664,
        "sha256": "7ae0a55ae05f4958ece13ad954602e2c79072c9b366c7734e8ac6a913c655eda",
        "repo": "mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF",
        "url": "https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF/resolve/main/Muse-Glimmer-1.5-30B.i1-IQ3_M.gguf",
        "approx_bpw": 3.5,
        "min_memory_gib": 20,
        "verified_inference": False,
        "notes": "Higher bit-rate IQ3 variant; not inference-tested in this release.",
    },
    "q3_k_m": {
        "quant": "Q3_K_M",
        "filename": "Muse-Glimmer-1.5-30B.i1-Q3_K_M.gguf",
        "size": 13_680_542_528,
        "sha256": "81b431e9bc9ab7b04b8d331fff5dd88f956467114521498bd7bdcc627bb0bb98",
        "repo": "mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF",
        "url": "https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF/resolve/main/Muse-Glimmer-1.5-30B.i1-Q3_K_M.gguf",
        "approx_bpw": 3.75,
        "min_memory_gib": 24,
        "verified_inference": False,
        "notes": "Larger K-quant variant; not inference-tested in this release.",
    },
    "q4_k_m": {
        "quant": "Q4_K_M",
        "filename": "Muse-Glimmer-1.5-30B.i1-Q4_K_M.gguf",
        "size": 16_935_316_544,
        "sha256": "649c142e889a0ad2a8fe52e9fe47617d1aa8d59c0286c956ec7b14bcd5f49a66",
        "repo": "mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF",
        "url": "https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF/resolve/main/Muse-Glimmer-1.5-30B.i1-Q4_K_M.gguf",
        "approx_bpw": 4.6,
        "min_memory_gib": 24,
        "verified_inference": False,
        "notes": "Recommended quality/size trade-off on larger-memory hosts; not inference-tested in this release.",
    },
    "q5_k_m": {
        "quant": "Q5_K_M",
        "filename": "Muse-Glimmer-1.5-30B.i1-Q5_K_M.gguf",
        "size": 19_811_400_768,
        "sha256": "b17a3df9479fd24c1d47f1597d8a2a3c4cdb284457091139f7edc920044df5d8",
        "repo": "mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF",
        "url": "https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF/resolve/main/Muse-Glimmer-1.5-30B.i1-Q5_K_M.gguf",
        "approx_bpw": 5.4,
        "min_memory_gib": 32,
        "verified_inference": False,
        "notes": "High-quality i1 quantisation; requires a larger-memory host and is not inference-tested in this release.",
    },
    "q6_k": {
        "quant": "Q6_K",
        "filename": "Muse-Glimmer-1.5-30B.i1-Q6_K.gguf",
        "size": 22_867_240_256,
        "sha256": "ba6bdca037647007a9d485a1cf0849b7b0b7a3f14f220620ad5052b8998c7d80",
        "repo": "mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF",
        "url": "https://huggingface.co/mradermacher/Muse-Glimmer-1.5-30B-i1-GGUF/resolve/main/Muse-Glimmer-1.5-30B.i1-Q6_K.gguf",
        "approx_bpw": 6.2,
        "min_memory_gib": 36,
        "verified_inference": False,
        "notes": "Published upstream Q6_K conversion; pinned for download/verification only and not inference-tested in this release. Q8_0 is not published in the pinned upstream repository.",
    },
}

MUSE_ARCHITECTURE = "muse-glimmer"

DEFAULT_CONFIG = {
    "model": DEFAULT_MODEL,
    "model_path": None,
    "profile": "balanced",
    "ctx_size": 8192,
    "max_tokens": 2048,
    "batch_size": None,
    "ubatch_size": None,
    "cache_type_k": "f16",
    "cache_type_v": "f16",
    "gpu_layers": "auto",
    "backend": "auto",
    "cpu_variant": None,
    "threads": None,
    "mmap": True,
    "mlock": False,
    "flash_attn": "auto",
    "temperature": 0.0,
    "seed": 42,
    "reasoning": "auto",
    "tool_policy": "auto",
    "fast_path": True,
    "request_timeout": 1800,
    "startup_timeout": 300,
    "server_binary": None,
}

PROFILE_CHOICES = ("low-memory", "balanced", "performance", "gpu")
CACHE_TYPE_CHOICES = ("f32", "f16", "bf16", "q8_0", "q4_0", "q4_1", "iq4_nl")
BACKEND_CHOICES = ("auto", "cpu", "cuda", "vulkan", "metal", "rocm")
FLASH_ATTN_CHOICES = ("auto", "on", "off")
CPU_VARIANT_CHOICES = (
    "baseline",
    "x86-64-v2",
    "avx",
    "x86-64-v3",
    "avx512",
)

# Runtime profiles only set baseline defaults; explicit config/env/CLI values
# always override them.
PROFILE_PRESETS = {
    "low-memory": {
        "ctx_size": 2048,
        "batch_size": 256,
        "ubatch_size": 128,
        "cache_type_k": "q4_0",
        "cache_type_v": "q4_0",
        "flash_attn": "auto",
    },
    "balanced": {
        "ctx_size": 8192,
        "batch_size": None,
        "ubatch_size": None,
        "cache_type_k": "f16",
        "cache_type_v": "f16",
        "flash_attn": "auto",
    },
    "performance": {
        "ctx_size": 16384,
        "batch_size": 2048,
        "ubatch_size": 512,
        "cache_type_k": "f16",
        "cache_type_v": "f16",
        "flash_attn": "auto",
    },
    "gpu": {
        "ctx_size": 8192,
        "batch_size": 2048,
        "ubatch_size": 512,
        "cache_type_k": "f16",
        "cache_type_v": "f16",
        "flash_attn": "auto",
    },
}

ENV_CONFIG_MAP = {
    "OJP_MODEL": "model",
    "OJP_MODEL_PATH": "model_path",
    "OJP_PROFILE": "profile",
    "OJP_CTX_SIZE": "ctx_size",
    "OJP_MAX_TOKENS": "max_tokens",
    "OJP_BATCH_SIZE": "batch_size",
    "OJP_UBATCH_SIZE": "ubatch_size",
    "OJP_CACHE_TYPE_K": "cache_type_k",
    "OJP_CACHE_TYPE_V": "cache_type_v",
    "OJP_GPU_LAYERS": "gpu_layers",
    "OJP_BACKEND": "backend",
    "OJP_CPU_VARIANT": "cpu_variant",
    "OJP_THREADS": "threads",
    "OJP_MMAP": "mmap",
    "OJP_MLOCK": "mlock",
    "OJP_FLASH_ATTN": "flash_attn",
    "OJP_TEMPERATURE": "temperature",
    "OJP_SEED": "seed",
    "OJP_REASONING": "reasoning",
    "OJP_TOOL_POLICY": "tool_policy",
    "OJP_FAST_PATH": "fast_path",
    "OJP_REQUEST_TIMEOUT": "request_timeout",
    "OJP_STARTUP_TIMEOUT": "startup_timeout",
    "OJP_LLAMA_SERVER": "server_binary",
}

CONFIG_KEYS = tuple(DEFAULT_CONFIG)

REASONING_CHOICES = ("auto", "low", "medium", "high", "xhigh")


class ModelError(RuntimeError):
    """Raised for model, configuration or verification errors."""


class GGUFError(ValueError):
    """Raised when a file is not a readable GGUF file."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_bool(value, key: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("1", "true", "yes", "on"):
            return True
        if lowered in ("0", "false", "no", "off"):
            return False
    raise ModelError(f"Invalid boolean for {key}: {value!r}")


def _parse_gpu_layers(value) -> int | str:
    if isinstance(value, bool):
        raise ModelError("Invalid gpu_layers value")
    if isinstance(value, int):
        if value < 0:
            raise ModelError("gpu_layers must be 'auto' or a non-negative integer")
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered == "auto":
            return "auto"
        if lowered in ("cpu", "off", "0"):
            return 0
        try:
            parsed = int(lowered)
        except ValueError as exc:
            raise ModelError("gpu_layers must be 'auto' or a non-negative integer") from exc
        if parsed < 0:
            raise ModelError("gpu_layers must be non-negative")
        return parsed
    raise ModelError("gpu_layers must be 'auto' or a non-negative integer")


def parse_config_value(key: str, raw):
    """Validate and normalise a configuration value."""
    if key not in DEFAULT_CONFIG:
        raise ModelError(
            f"Unknown configuration key: {key}. Valid keys: {', '.join(CONFIG_KEYS)}"
        )
    if key == "model":
        if isinstance(raw, str):
            candidate = raw.strip().lower()
            if candidate in MODEL_REGISTRY:
                return candidate
            for model_key, entry in MODEL_REGISTRY.items():
                if candidate in (entry["quant"].lower(), entry["filename"].lower()):
                    return model_key
        raise ModelError(
            f"Unknown model quantisation: {raw!r}. Available: {', '.join(MODEL_REGISTRY)}"
        )
    if key == "model_path":
        if raw is None or raw == "":
            return None
        if not isinstance(raw, str):
            raise ModelError("model_path must be a path string or null")
        return raw
    if key == "profile":
        if raw not in PROFILE_CHOICES:
            raise ModelError(f"profile must be one of: {', '.join(PROFILE_CHOICES)}")
        return raw
    if key == "ctx_size":
        try:
            value = int(raw)
        except (TypeError, ValueError) as exc:
            raise ModelError("ctx_size must be an integer") from exc
        if isinstance(raw, bool) or not 256 <= value <= 1_048_576:
            raise ModelError("ctx_size must be between 256 and 1048576")
        return value
    if key in ("batch_size", "ubatch_size"):
        if raw is None or raw == "" or (isinstance(raw, str) and raw.strip().lower() in ("auto", "none")):
            return None
        try:
            value = int(raw)
        except (TypeError, ValueError) as exc:
            raise ModelError(f"{key} must be null/auto or an integer") from exc
        if isinstance(raw, bool) or not 1 <= value <= 131_072:
            raise ModelError(f"{key} must be between 1 and 131072")
        return value
    if key in ("cache_type_k", "cache_type_v"):
        text = str(raw).strip().lower()
        if text not in CACHE_TYPE_CHOICES:
            raise ModelError(
                f"{key} must be one of: {', '.join(CACHE_TYPE_CHOICES)}"
            )
        return text
    if key == "backend":
        text = str(raw).strip().lower()
        if text not in BACKEND_CHOICES:
            raise ModelError(f"backend must be one of: {', '.join(BACKEND_CHOICES)}")
        return text
    if key == "cpu_variant":
        if raw is None or raw == "" or str(raw).strip().lower() == "auto":
            return None
        text = str(raw).strip().lower()
        aliases = {
            "x64": "baseline",
            "sse42": "x86-64-v2",
            "avx2": "x86-64-v3",
            "haswell": "x86-64-v3",
        }
        text = aliases.get(text, text)
        if text not in CPU_VARIANT_CHOICES:
            raise ModelError(
                f"cpu_variant must be auto/null or one of: {', '.join(CPU_VARIANT_CHOICES)}"
            )
        return text
    if key in ("mmap", "mlock"):
        return _parse_bool(raw, key)
    if key == "flash_attn":
        text = str(raw).strip().lower()
        if text not in FLASH_ATTN_CHOICES:
            raise ModelError(
                f"flash_attn must be one of: {', '.join(FLASH_ATTN_CHOICES)}"
            )
        return text
    if key == "max_tokens":
        try:
            value = int(raw)
        except (TypeError, ValueError) as exc:
            raise ModelError("max_tokens must be an integer") from exc
        if isinstance(raw, bool) or not 1 <= value <= 131_072:
            raise ModelError("max_tokens must be between 1 and 131072")
        return value
    if key == "gpu_layers":
        return _parse_gpu_layers(raw)
    if key == "threads":
        if raw is None or raw == "":
            return None
        try:
            value = int(raw)
        except (TypeError, ValueError) as exc:
            raise ModelError("threads must be null or a positive integer") from exc
        if isinstance(raw, bool) or not 1 <= value <= 1024:
            raise ModelError("threads must be between 1 and 1024")
        return value
    if key == "temperature":
        try:
            value = float(raw)
        except (TypeError, ValueError) as exc:
            raise ModelError("temperature must be a number") from exc
        if isinstance(raw, bool) or not 0.0 <= value <= 2.0:
            raise ModelError("temperature must be between 0 and 2")
        return value
    if key in ("seed",):
        try:
            value = int(raw)
        except (TypeError, ValueError) as exc:
            raise ModelError(f"{key} must be an integer") from exc
        if isinstance(raw, bool):
            raise ModelError(f"{key} must be an integer")
        return value
    if key == "reasoning":
        if raw not in REASONING_CHOICES:
            raise ModelError(f"reasoning must be one of: {', '.join(REASONING_CHOICES)}")
        return raw
    if key == "tool_policy":
        if raw not in ("auto", "always", "never"):
            raise ModelError("tool_policy must be one of: auto, always, never")
        return raw
    if key == "fast_path":
        return _parse_bool(raw, key)
    if key in ("request_timeout", "startup_timeout"):
        try:
            value = int(raw)
        except (TypeError, ValueError) as exc:
            raise ModelError(f"{key} must be an integer number of seconds") from exc
        if isinstance(raw, bool) or not 5 <= value <= 86_400:
            raise ModelError(f"{key} must be between 5 and 86400 seconds")
        return value
    if key == "server_binary":
        if raw is None or raw == "":
            return None
        if not isinstance(raw, str):
            raise ModelError("server_binary must be a path string or null")
        return raw
    raise ModelError(f"Unhandled configuration key: {key}")


def validate_config(config: dict) -> dict:
    validated = {}
    for key in CONFIG_KEYS:
        if key in config:
            validated[key] = parse_config_value(key, config[key])
    for key in config:
        if key not in DEFAULT_CONFIG:
            raise ModelError(
                f"Unknown configuration key: {key}. Valid keys: {', '.join(CONFIG_KEYS)}"
            )
    return validated


def paths_for(home: str | Path | None = None, env: dict | None = None) -> dict[str, Path]:
    env = env if env is not None else os.environ
    if home is None:
        home = env.get("OJP_HOME") or (Path.home() / ".ojp-model")
    home_path = Path(home).expanduser()
    config_path = Path(env.get("OJP_CONFIG", home_path / "config.json")).expanduser()
    models_dir = Path(env.get("OJP_MODELS_DIR", home_path / "models")).expanduser()
    return {
        "home": home_path,
        "config": config_path,
        "models": models_dir,
        "cache": home_path / "cache",
        "logs": home_path / "logs",
        "app": home_path / "app",
        "bin": Path(env.get("OJP_BIN_DIR", home_path / "bin")).expanduser(),
    }


def load_stored_config(paths: dict[str, Path]) -> dict:
    path = paths["config"]
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ModelError(f"Cannot read configuration file {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ModelError(f"Configuration file {path} must contain a JSON object")
    return validate_config(data)


def save_stored_config(paths: dict[str, Path], values: dict) -> None:
    validated = validate_config(values)
    path = paths["config"]
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(validated, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temp, path)


def effective_config(
    paths: dict[str, Path],
    env: dict | None = None,
    overrides: dict | None = None,
    stored: dict | None = None,
) -> dict:
    env = env if env is not None else os.environ
    if stored is None:
        stored = load_stored_config(paths)
    # Resolve the profile first so profile defaults are applied before explicit
    # stored/env/CLI overrides.
    profile = DEFAULT_CONFIG["profile"]
    if "profile" in stored:
        profile = parse_config_value("profile", stored["profile"])
    if env.get("OJP_PROFILE"):
        profile = parse_config_value("profile", env["OJP_PROFILE"])
    if overrides and overrides.get("profile") is not None:
        profile = parse_config_value("profile", overrides["profile"])
    config = dict(DEFAULT_CONFIG)
    config.update(PROFILE_PRESETS.get(profile, {}))
    config["profile"] = profile
    config.update(stored)
    for env_name, key in ENV_CONFIG_MAP.items():
        if env_name in env and env[env_name] != "":
            config[key] = parse_config_value(key, env[env_name])
    if overrides:
        for key, value in overrides.items():
            if value is not None:
                config[key] = parse_config_value(key, value)
    config["profile"] = profile
    return validate_config(config)


# ---------------------------------------------------------------------------
# Minimal GGUF reader
# ---------------------------------------------------------------------------

_GGUF_SCALAR_SIZES = {
    0: 1,   # UINT8
    1: 1,   # INT8
    2: 2,   # UINT16
    3: 2,   # INT16
    4: 4,   # UINT32
    5: 4,   # INT32
    6: 4,   # FLOAT32
    7: 1,   # BOOL
    10: 8,  # UINT64
    11: 8,  # INT64
    12: 8,  # FLOAT64
}


def _read_exact(handle, size: int) -> bytes:
    data = handle.read(size)
    if len(data) != size:
        raise GGUFError("Unexpected end of GGUF file")
    return data


def _read_gguf_string(handle, limit: int = 64 * 1024 * 1024) -> str:
    length = struct.unpack("<Q", _read_exact(handle, 8))[0]
    if length > limit:
        raise GGUFError(f"GGUF string length is unreasonable: {length}")
    return _read_exact(handle, length).decode("utf-8", errors="replace")


def _read_gguf_value(handle, value_type: int, depth: int = 0):
    if depth > 4:
        raise GGUFError("GGUF metadata nesting is too deep")
    if value_type in _GGUF_SCALAR_SIZES:
        raw = _read_exact(handle, _GGUF_SCALAR_SIZES[value_type])
        if value_type == 0:
            return raw[0]
        if value_type == 1:
            return struct.unpack("<b", raw)[0]
        if value_type == 2:
            return struct.unpack("<H", raw)[0]
        if value_type == 3:
            return struct.unpack("<h", raw)[0]
        if value_type == 4:
            return struct.unpack("<I", raw)[0]
        if value_type == 5:
            return struct.unpack("<i", raw)[0]
        if value_type == 6:
            return struct.unpack("<f", raw)[0]
        if value_type == 7:
            return bool(raw[0])
        if value_type == 10:
            return struct.unpack("<Q", raw)[0]
        if value_type == 11:
            return struct.unpack("<q", raw)[0]
        return struct.unpack("<d", raw)[0]
    if value_type == 8:
        return _read_gguf_string(handle)
    if value_type == 9:
        element_type = struct.unpack("<I", _read_exact(handle, 4))[0]
        count = struct.unpack("<Q", _read_exact(handle, 8))[0]
        if count > 50_000_000:
            raise GGUFError(f"GGUF array length is unreasonable: {count}")
        if element_type in _GGUF_SCALAR_SIZES:
            handle.seek(count * _GGUF_SCALAR_SIZES[element_type], os.SEEK_CUR)
            return None
        if element_type == 8:
            # Token vocabularies can contain hundreds of thousands of strings.
            # Skip the payload without decoding it; the caller does not need it.
            for _ in range(count):
                length = struct.unpack("<Q", _read_exact(handle, 8))[0]
                if length > 64 * 1024 * 1024:
                    raise GGUFError("GGUF string in array is unreasonable")
                handle.seek(length, os.SEEK_CUR)
            return None
        if element_type == 9:
            for _ in range(count):
                _read_gguf_value(handle, 9, depth + 1)
            return None
        raise GGUFError(f"Unsupported GGUF array element type: {element_type}")
    raise GGUFError(f"Unsupported GGUF metadata value type: {value_type}")


def read_gguf_info(path: str | Path, max_kv: int = 4096) -> dict:
    """Read GGUF header and selected metadata without third-party packages."""
    model_path = Path(path)
    if not model_path.is_file():
        raise ModelError(f"Model file not found: {model_path}")
    wanted = {
        "general.architecture",
        "general.name",
        "general.file_type",
        "general.quantization_version",
        "general.parameter_count",
        "tokenizer.ggml.model",
        "muse-glimmer.context_length",
    }
    metadata: dict = {}
    try:
        with model_path.open("rb") as handle:
            magic = _read_exact(handle, 4)
            if magic != b"GGUF":
                raise GGUFError(
                    f"Not a GGUF file (expected magic GGUF, found {magic!r}): {model_path}"
                )
            version = struct.unpack("<I", _read_exact(handle, 4))[0]
            if version not in (2, 3):
                raise GGUFError(
                    f"Unsupported GGUF version {version} (expected 2 or 3): {model_path}"
                )
            tensor_count, kv_count = struct.unpack("<QQ", _read_exact(handle, 16))
            scanned = 0
            for _ in range(min(kv_count, max_kv)):
                key = _read_gguf_string(handle)
                value_type = struct.unpack("<I", _read_exact(handle, 4))[0]
                value = _read_gguf_value(handle, value_type)
                scanned += 1
                if key in wanted or key.startswith("muse-glimmer."):
                    if value is not None:
                        metadata[key] = value
                if (
                    "general.architecture" in metadata
                    and "general.file_type" in metadata
                    and "general.name" in metadata
                ):
                    break
    except GGUFError:
        raise
    except OSError as exc:
        raise ModelError(f"Cannot read model file {model_path}: {exc}") from exc

    return {
        "path": str(model_path),
        "size": model_path.stat().st_size,
        "version": version,
        "tensor_count": tensor_count,
        "kv_count": kv_count,
        "scanned_kv": scanned,
        "architecture": metadata.get("general.architecture"),
        "metadata": metadata,
    }


# ---------------------------------------------------------------------------
# Verification and download
# ---------------------------------------------------------------------------


class VerificationError(ModelError):
    """Raised when a model fails integrity or format checks."""


def sidecar_path(model_path: Path) -> Path:
    return model_path.with_name(model_path.name + ".verified.json")


def _load_valid_sidecar(model_path: Path, expected_sha: str) -> dict | None:
    sidecar = sidecar_path(model_path)
    if not sidecar.is_file():
        return None
    try:
        data = json.loads(sidecar.read_text(encoding="utf-8"))
        stat = model_path.stat()
    except (OSError, ValueError):
        return None
    if (
        isinstance(data, dict)
        and data.get("sha256") == expected_sha
        and data.get("size") == stat.st_size
        and data.get("mtime_ns") == stat.st_mtime_ns
    ):
        return data
    return None


def _write_sidecar(model_path: Path, sha256: str) -> None:
    stat = model_path.stat()
    data = {
        "sha256": sha256,
        "size": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
        "algorithm": "sha256",
    }
    sidecar = sidecar_path(model_path)
    temp = sidecar.with_name(sidecar.name + ".tmp")
    temp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, sidecar)


def verify_managed_model(
    model_path: Path,
    entry: dict,
    full_hash: bool = False,
    expected_arch: str = MUSE_ARCHITECTURE,
) -> dict:
    """Verify a registry-managed GGUF model against pinned size and SHA-256."""
    model_path = Path(model_path)
    if not model_path.is_file():
        raise VerificationError(
            f"Model file not found: {model_path}. Run 'ojp-model download {entry['quant'].lower()}'."
        )
    stat = model_path.stat()
    if stat.st_size != entry["size"]:
        raise VerificationError(
            f"Size mismatch for {model_path.name}: expected {entry['size']} bytes, "
            f"found {stat.st_size} bytes"
        )
    info = read_gguf_info(model_path)
    if expected_arch and info.get("architecture") != expected_arch:
        raise VerificationError(
            f"Unexpected GGUF architecture for {model_path.name}: "
            f"{info.get('architecture')!r} (expected {expected_arch!r})"
        )
    if not full_hash:
        cached = _load_valid_sidecar(model_path, entry["sha256"])
        if cached:
            return {
                "ok": True,
                "path": str(model_path),
                "sha256": entry["sha256"],
                "size": stat.st_size,
                "cached": True,
                "metadata": info,
                "registry": entry["quant"],
            }
    actual = sha256_file(model_path)
    if actual != entry["sha256"]:
        raise VerificationError(
            f"SHA-256 mismatch for {model_path.name}:\n"
            f"  expected {entry['sha256']}\n"
            f"  actual   {actual}\n"
            "Refusing to use this file. Remove it and download again."
        )
    _write_sidecar(model_path, actual)
    return {
        "ok": True,
        "path": str(model_path),
        "sha256": actual,
        "size": stat.st_size,
        "cached": False,
        "metadata": info,
        "registry": entry["quant"],
    }


def verify_model_file(
    model_path: Path,
    expected_sha256: str | None = None,
    expected_size: int | None = None,
    expected_arch: str | None = None,
    full_hash: bool = True,
) -> dict:
    """Validate an arbitrary GGUF model path (header, metadata, optional SHA-256)."""
    model_path = Path(model_path)
    info = read_gguf_info(model_path)
    size = model_path.stat().st_size
    if expected_size is not None and size != expected_size:
        raise VerificationError(
            f"Size mismatch for {model_path}: expected {expected_size}, found {size}"
        )
    if expected_arch and info.get("architecture") != expected_arch:
        raise VerificationError(
            f"Unexpected GGUF architecture: {info.get('architecture')!r} "
            f"(expected {expected_arch!r})"
        )
    actual_sha = sha256_file(model_path) if full_hash else None
    if expected_sha256 is not None:
        if actual_sha is None:
            actual_sha = sha256_file(model_path)
        if actual_sha != expected_sha256:
            raise VerificationError(
                f"SHA-256 mismatch for {model_path}:\n"
                f"  expected {expected_sha256}\n"
                f"  actual   {actual_sha}"
            )
    return {
        "ok": True,
        "path": str(model_path),
        "sha256": actual_sha,
        "size": size,
        "metadata": info,
    }


def validate_local_model(model_path: Path, allow_any_arch: bool = False) -> dict:
    """Quick header/metadata validation used before inference."""
    info = read_gguf_info(model_path)
    if not allow_any_arch and info.get("architecture") != MUSE_ARCHITECTURE:
        raise VerificationError(
            f"Model architecture is {info.get('architecture')!r}, but the OJP chat runtime "
            f"requires {MUSE_ARCHITECTURE!r}. Use a verified Muse Glimmer 1.5 GGUF file."
        )
    return info


def resolve_managed_path(entry: dict, paths: dict[str, Path]) -> Path:
    return paths["models"] / entry["filename"]


def download_model(
    entry: dict,
    paths: dict[str, Path],
    force: bool = False,
    progress=None,
) -> dict:
    """Download and verify a pinned GGUF quantisation into OJP_HOME/models."""
    paths["models"].mkdir(parents=True, exist_ok=True)
    dest = resolve_managed_path(entry, paths)
    if dest.is_file():
        try:
            result = verify_managed_model(dest, entry, full_hash=True)
            if not force:
                result["downloaded"] = False
                return result
        except VerificationError:
            if not force:
                raise VerificationError(
                    f"Existing model file failed verification: {dest}. "
                    "It was not overwritten. Move it aside or pass --force to replace it."
                )
    part = dest.with_name(dest.name + ".part")
    if part.exists():
        part.unlink()
    request = urllib.request.Request(
        entry["url"],
        headers={"User-Agent": f"ojp-model/{OJP_VERSION}"},
    )
    digest = hashlib.sha256()
    downloaded = 0
    total = entry["size"]
    last_report = 0.0
    try:
        response = urllib.request.urlopen(request, timeout=60)
    except (urllib.error.URLError, OSError) as exc:
        raise ModelError(f"Failed to start download from {entry['url']}: {exc}") from exc
    try:
        with response, part.open("wb") as handle:
            while True:
                chunk = response.read(4 * 1024 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
                digest.update(chunk)
                downloaded += len(chunk)
                now = time.monotonic()
                if progress and (now - last_report >= 1.0 or downloaded >= total):
                    progress(downloaded, total)
                    last_report = now
        actual = digest.hexdigest()
        if downloaded != entry["size"]:
            raise VerificationError(
                f"Downloaded size mismatch for {entry['filename']}: "
                f"expected {entry['size']} bytes, got {downloaded} bytes"
            )
        if actual != entry["sha256"]:
            raise VerificationError(
                f"SHA-256 mismatch for downloaded {entry['filename']}:\n"
                f"  expected {entry['sha256']}\n"
                f"  actual   {actual}"
            )
        os.replace(part, dest)
    except Exception:
        try:
            part.unlink()
        except OSError:
            pass
        raise
    _write_sidecar(dest, entry["sha256"])
    return {
        "ok": True,
        "downloaded": True,
        "path": str(dest),
        "sha256": entry["sha256"],
        "size": entry["size"],
        "metadata": read_gguf_info(dest),
        "registry": entry["quant"],
    }


def selected_model_info(config: dict, paths: dict[str, Path]) -> dict:
    """Resolve the configured model to a path and registry metadata."""
    if config.get("model_path"):
        path = Path(config["model_path"]).expanduser()
        return {
            "kind": "local",
            "quant": None,
            "path": path,
            "entry": None,
            "exists": path.is_file(),
        }
    key = config["model"]
    entry = MODEL_REGISTRY[key]
    path = resolve_managed_path(entry, paths)
    return {
        "kind": "registry",
        "quant": entry["quant"],
        "key": key,
        "path": path,
        "entry": entry,
        "exists": path.is_file(),
    }
