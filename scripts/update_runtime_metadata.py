#!/usr/bin/env python3
"""Refresh runtime metadata and checksums after post-build Authenticode signing.

`build_runtime.py` records the SHA-256 and byte size of the freshly built
`llama-server` executable and every bundled CPU variant. Azure Artifact Signing
modifies the PE file after that point, so the recorded digests and the runtime
``SHA256SUMS`` manifest must be regenerated from the signed artefacts before
the runtime is smoke-tested, packaged or published.

Only the Python standard library is required. Run on the native build host
after the signing step and before packaging.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import ojp_platform as plat  # noqa: E402

EXPECTED_EXECUTABLES = {
    "macos-universal": "llama-server",
    "linux-x86_64": "llama-server",
    "windows-x86_64": "llama-server.exe",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def refresh(platform_key: str, runtime_dir: Path, signing_status: str, publisher: str) -> dict:
    if platform_key not in EXPECTED_EXECUTABLES:
        raise RuntimeError(f"Unsupported platform key: {platform_key}")
    runtime_dir = runtime_dir.resolve()
    executable = runtime_dir / EXPECTED_EXECUTABLES[platform_key]
    metadata_path = runtime_dir / "runtime.json"
    if not executable.is_file():
        raise RuntimeError(f"Runtime executable not found: {executable}")
    if not metadata_path.is_file():
        raise RuntimeError(f"Runtime metadata not found: {metadata_path}")

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    binary_bytes = executable.stat().st_size
    binary_sha256 = sha256_file(executable)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    metadata["binary_bytes"] = binary_bytes
    metadata["binary_sha256"] = binary_sha256
    metadata["executable"] = executable.name
    metadata["version"] = plat.OJP_VERSION
    metadata["tag"] = plat.OJP_TAG
    variants = metadata.get("variants")
    if isinstance(variants, dict):
        refreshed_variants = {}
        for name, raw_spec in variants.items():
            spec = dict(raw_spec)
            rel = str(spec.get("path") or executable.name).replace("\\", "/")
            candidate = (runtime_dir / rel).resolve()
            if runtime_dir not in candidate.parents and candidate != runtime_dir:
                raise RuntimeError(f"Unsafe runtime variant path for {name!r}: {rel}")
            if not candidate.is_file():
                raise RuntimeError(f"Runtime variant binary is missing: {rel}")
            spec["binary_bytes"] = candidate.stat().st_size
            spec["binary_sha256"] = sha256_file(candidate)
            if platform_key == "windows-x86_64":
                spec["signing"] = {
                    "status": signing_status,
                    "publisher": publisher,
                    "service": "Azure Artifact Signing",
                    "certificate_profile": "ojp-public-trust",
                    "file_digest": "SHA256",
                    "timestamp_rfc3161": "http://timestamp.acs.microsoft.com",
                    "timestamp_digest": "SHA256",
                }
            refreshed_variants[name] = spec
        metadata["variants"] = refreshed_variants

    if platform_key == "windows-x86_64":
        metadata["signing"] = {
            "status": signing_status,
            "publisher": publisher,
            "service": "Azure Artifact Signing",
            "certificate_profile": "ojp-public-trust",
            "file_digest": "SHA256",
            "timestamp_rfc3161": "http://timestamp.acs.microsoft.com",
            "timestamp_digest": "SHA256",
            "verified_at_utc": now,
        }
    metadata_path.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    lines = []
    for path in sorted(runtime_dir.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(runtime_dir).as_posix()
        if relative == "SHA256SUMS":
            continue
        lines.append(f"{sha256_file(path)}  {relative}")
    (runtime_dir / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")

    report = {
        "ok": True,
        "platform_key": platform_key,
        "runtime_dir": str(runtime_dir),
        "binary": str(executable),
        "binary_bytes": binary_bytes,
        "binary_sha256": binary_sha256,
        "metadata": metadata,
        "sha256sums": (runtime_dir / "SHA256SUMS").read_text(encoding="utf-8"),
    }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform-key", required=True, choices=sorted(EXPECTED_EXECUTABLES))
    parser.add_argument("--runtime-dir", required=True)
    parser.add_argument("--manifest", help="Update this build manifest JSON report in place")
    parser.add_argument(
        "--signing-status",
        default="Authenticode signed and verified (Azure Artifact Signing Public Trust)",
    )
    parser.add_argument("--publisher", default="OJP Applications Ltd")
    args = parser.parse_args(argv)
    try:
        report = refresh(
            args.platform_key,
            Path(args.runtime_dir),
            args.signing_status,
            args.publisher,
        )
        if args.manifest:
            manifest_path = Path(args.manifest)
            existing = {}
            if manifest_path.is_file():
                try:
                    existing = json.loads(manifest_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    existing = {}
            existing.update(report)
            manifest_path.parent.mkdir(parents=True, exist_ok=True)
            manifest_path.write_text(
                json.dumps(existing, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        print(json.dumps(report, indent=2, sort_keys=True))
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
