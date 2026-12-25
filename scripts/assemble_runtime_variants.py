#!/usr/bin/env python3
"""Register additional CPU runtime binaries in an existing runtime directory.

Used to combine the verified v0.3.1 x86-64-v3 top-level binary with newly built
baseline and x86-64-v2 variants without rebuilding the default binary. Updates
runtime.json, copies variant binaries under variants/<name>/, and regenerates
SHA256SUMS over every runtime file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import inspect_binary  # noqa: E402
import ojp_cpu  # noqa: E402
import ojp_platform as plat  # noqa: E402


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-dir", required=True)
    parser.add_argument("--platform-key", required=True)
    parser.add_argument("--default-variant", required=True)
    parser.add_argument(
        "--add-variant",
        action="append",
        default=[],
        metavar="NAME=BINARY_PATH",
        help="Additional CPU variant binary to register under variants/<name>/",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    runtime_dir = Path(args.runtime_dir).expanduser().resolve()
    platform_key = args.platform_key
    if platform_key not in plat.SUPPORTED_PLATFORM_KEYS:
        raise SystemExit(f"Unsupported platform key: {platform_key}")
    exe_name = "llama-server.exe" if platform_key == "windows-x86_64" else "llama-server"
    top_level = runtime_dir / exe_name
    if not top_level.is_file():
        raise SystemExit(f"Top-level binary missing: {top_level}")
    metadata_path = runtime_dir / "runtime.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.is_file() else {}
    metadata["version"] = plat.OJP_VERSION
    metadata["tag"] = plat.OJP_TAG
    metadata["platform_key"] = platform_key
    metadata["executable"] = exe_name
    top_info = inspect_binary.inspect(top_level)
    metadata["binary_format"] = top_info["format"]
    metadata["binary_kind"] = top_info["kind"]
    metadata["architectures"] = sorted(top_info["architectures"])
    metadata["binary_bytes"] = top_level.stat().st_size
    metadata["binary_sha256"] = sha256_file(top_level)
    variants = dict(metadata.get("variants") or {})
    default_variant = args.default_variant
    if default_variant not in variants:
        variants[default_variant] = {
            "path": exe_name,
            "backend": "metal"
            if platform_key == "macos-universal"
            else str(metadata.get("features", {}).get("backend", "cpu") or "cpu"),
            "requires": list(ojp_cpu.VARIANT_REQUIREMENTS.get(default_variant, [])),
            "cpu_isa_baseline": ojp_cpu.variant_description(default_variant),
            "binary_format": top_info["format"],
            "binary_kind": top_info["kind"],
            "architectures": sorted(top_info["architectures"]),
            "binary_bytes": top_level.stat().st_size,
            "binary_sha256": metadata["binary_sha256"],
        }
    for spec in args.add_variant:
        if "=" not in spec:
            raise SystemExit(f"Expected NAME=BINARY_PATH, got: {spec}")
        name, source_text = spec.split("=", 1)
        name = name.strip()
        source = Path(source_text).expanduser().resolve()
        if not source.is_file():
            raise SystemExit(f"Variant binary not found: {source}")
        if name not in ojp_cpu.VARIANT_REQUIREMENTS:
            raise SystemExit(f"Unknown CPU variant name: {name}")
        target = runtime_dir / "variants" / name / exe_name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        if platform_key != "windows-x86_64":
            target.chmod(0o755)
        info = inspect_binary.inspect(target)
        if info["format"] != ({"macos-universal": "Mach-O", "linux-x86_64": "ELF", "windows-x86_64": "PE"}[platform_key]):
            raise SystemExit(f"Variant {name} format mismatch: {info}")
        variants[name] = {
            "path": target.relative_to(runtime_dir).as_posix(),
            "backend": "cpu",
            "requires": list(ojp_cpu.VARIANT_REQUIREMENTS[name]),
            "cpu_isa_baseline": ojp_cpu.variant_description(name),
            "binary_format": info["format"],
            "binary_kind": info["kind"],
            "architectures": sorted(info["architectures"]),
            "binary_bytes": target.stat().st_size,
            "binary_sha256": sha256_file(target),
        }
    metadata["variants"] = variants
    metadata["default_variant"] = default_variant
    metadata.setdefault("features", {})
    metadata["features"].update(
        {
            "metal": platform_key == "macos-universal",
            "cuda": False,
            "vulkan": False,
            "cpu_fallback": True,
            "cpu_isa_baseline": ojp_cpu.variant_description(default_variant),
            "cpu_variants": sorted(variants),
        }
    )
    metadata_path.write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = []
    for path in sorted(runtime_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(runtime_dir).as_posix()
        if rel == "SHA256SUMS":
            continue
        lines.append(f"{sha256_file(path)}  {rel}")
    (runtime_dir / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
    report = {
        "ok": True,
        "runtime_dir": str(runtime_dir),
        "platform_key": platform_key,
        "default_variant": default_variant,
        "variants": variants,
        "sha256sums": (runtime_dir / "SHA256SUMS").read_text(encoding="utf-8"),
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
