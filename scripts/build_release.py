#!/usr/bin/env python3
"""Validate and stage OJP Model public release assets.

The v0.3.2-rc1 runtime archives and sanitised public source package are built
and verified locally from the private source repository and this release
repository's deterministic checks (no GitHub Actions dependency). This script
validates the public release manifest and tracked-file checksums, verifies the
preserved RC3 baseline hashes, and stages the verified packaged assets together
with release documentation and a final SHA256SUMS file.

Usage:
  python scripts/build_release.py --verify --version 0.3.2-rc1 --tag v0.3.2-rc1
  python scripts/build_release.py --update-checksums
  python scripts/build_release.py --stage /path/to/packaged-assets \
      --version 0.3.2-rc1 --tag v0.3.2-rc1
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
MAX_ASSET_BYTES = 2 * 1024 * 1024 * 1024  # GitHub release asset limit (2 GiB)

TOP_LEVEL = [
    "README.md",
    "DESIGN.md",
    "MODEL_CARD.md",
    "CHANGELOG.md",
    "ANNOUNCEMENT.md",
    "LICENSE",
    "NOTICE.md",
    "THIRD_PARTY_NOTICES.md",
    "INSTALLATION.md",
    "COMPATIBILITY.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "CITATION.cff",
    "requirements.txt",
    "requirements-lock.txt",
    "BASE.sha256",
    "verified-environment.txt",
    "RELEASE_MANIFEST.json",
]

DIRECTORIES = [
    "adapters",
    "assets",
    "benchmarks",
    "configs",
    "docs",
    "examples",
    "launchers",
    "licenses",
    "scripts",
    "tests",
]

EXCLUDED = {
    "scripts/build_release.py",
    "scripts/release.sh",
    "scripts/make_branding.py",
    "__pycache__",
    ".DS_Store",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def package_files() -> list[str]:
    files: list[str] = []
    for name in TOP_LEVEL:
        path = ROOT / name
        if not path.is_file():
            raise FileNotFoundError(f"Missing required release file: {name}")
        files.append(name)
    for directory in DIRECTORIES:
        base = ROOT / directory
        if not base.is_dir():
            if directory == "adapters":
                continue
            raise FileNotFoundError(f"Missing required release directory: {directory}")
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(ROOT).as_posix()
            if rel in EXCLUDED:
                continue
            if "__pycache__" in path.parts or path.name == ".DS_Store":
                continue
            files.append(rel)
    return sorted(set(files))


def checksum_text(files: list[str]) -> str:
    return "".join(f"{sha256_file(ROOT / rel)}  {rel}\n" for rel in files)


def update_checksums(files: list[str]) -> None:
    (ROOT / "SHA256SUMS").write_text(checksum_text(files), encoding="utf-8")


def verify_checksums(files: list[str]) -> None:
    checksum_path = ROOT / "SHA256SUMS"
    if not checksum_path.is_file():
        raise FileNotFoundError("SHA256SUMS is missing. Run with --update-checksums first.")
    expected = {}
    for line in checksum_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        expected[name] = digest
    actual_names = set(files)
    listed = set(expected)
    missing = actual_names - listed
    extra = listed - actual_names
    if missing or extra:
        raise ValueError(
            "SHA256SUMS does not match the release file set. "
            f"Missing: {sorted(missing)} Extra: {sorted(extra)}"
        )
    for rel in files:
        if sha256_file(ROOT / rel) != expected[rel]:
            raise ValueError(f"Checksum mismatch: {rel}")


def verify_rc3_baseline() -> None:
    baseline = ROOT / "releases/v0.3.0-rc3/SHA256SUMS"
    manifest_path = ROOT / "releases/v0.3.0-rc3/manifest.json"
    if not baseline.is_file() or not manifest_path.is_file():
        raise FileNotFoundError("Preserved RC3 baseline manifest/checksums are missing")
    entries = {}
    for line in baseline.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        entries[name] = digest
    if len(entries) != 21:
        raise ValueError(f"Expected 21 RC3 baseline entries, found {len(entries)}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("version") != "0.3.0-rc3":
        raise ValueError("RC3 baseline manifest version changed")
    if manifest.get("production_approved") is not False:
        raise ValueError("RC3 baseline manifest must state production_approved=false")
    if manifest.get("sha256") != entries:
        raise ValueError("RC3 baseline manifest hashes differ from baseline SHA256SUMS")
    for name, expected in sorted(entries.items()):
        path = ROOT / name
        if not path.is_file():
            # Adapter weights are a release asset for RC3, not committed tooling.
            if name == "adapters/ojp-model-v0.3.0-rc1/adapters.safetensors":
                continue
            raise FileNotFoundError(f"RC3 baseline file missing: {name}")
        actual = sha256_file(path)
        if actual != expected:
            raise ValueError(f"RC3 baseline hash mismatch: {name}")


def validate_manifest(version: str, tag: str) -> dict:
    path = ROOT / "RELEASE_MANIFEST.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest["version"] != version:
        raise ValueError(f"Manifest version mismatch: {manifest['version']} != {version}")
    if manifest["tag"] != tag:
        raise ValueError(f"Manifest tag mismatch: {manifest['tag']} != {tag}")
    if manifest.get("classification") != "Experimental public pre-release":
        raise ValueError("Unexpected release classification")
    if manifest.get("production_approved") is not False:
        raise ValueError("Release must not be marked production approved")
    if manifest.get("prerelease") is not True:
        raise ValueError("Release must be marked prerelease=true")
    adapter = manifest.get("adapter")
    if adapter:
        weights = ROOT / adapter["path"]
        if weights.is_file() and sha256_file(weights) != adapter["sha256"]:
            raise ValueError("Adapter checksum does not match RELEASE_MANIFEST.json")
        config = ROOT / adapter["config_path"]
        if not config.is_file():
            raise FileNotFoundError(f"Missing adapter config: {config}")
        if sha256_file(config) != adapter["config_sha256"]:
            raise ValueError("Adapter config checksum does not match RELEASE_MANIFEST.json")
    baseline = ROOT / "releases/v0.3.0-rc3/SHA256SUMS"
    if baseline.is_file():
        verify_rc3_baseline()
    return manifest


def stage_release(packaged_dir: Path, version: str, tag: str) -> None:
    validate_manifest(version, tag)
    packaged_dir = packaged_dir.resolve()
    zip_names = [
        "ojp-runtime-macos-universal.zip",
        "ojp-runtime-linux-x86_64.zip",
        "ojp-runtime-windows-x86_64.zip",
        f"ojp-model-v{version}-public.zip",
    ]
    for name in zip_names:
        path = packaged_dir / name
        if not path.is_file():
            raise FileNotFoundError(f"Missing packaged release asset: {name} in {packaged_dir}")
        if path.stat().st_size >= MAX_ASSET_BYTES:
            raise ValueError(f"Release asset exceeds 2 GiB limit: {name}")
    dist = DIST
    if dist.exists():
        shutil.rmtree(dist)
    dist.mkdir(parents=True)
    for name in zip_names:
        shutil.copy2(packaged_dir / name, dist / name)
    docs = [
        "RELEASE_MANIFEST.json",
        "MODEL_CARD.md",
        "LICENSE",
        "THIRD_PARTY_NOTICES.md",
        "assets/ojp-model-banner.png",
    ]
    for rel in docs:
        source = ROOT / rel
        if not source.is_file():
            raise FileNotFoundError(f"Missing release documentation asset: {rel}")
        shutil.copy2(source, dist / source.name)
    assets = sorted(
        p for p in dist.iterdir() if p.is_file() and p.name != "SHA256SUMS"
    )
    lines = [f"{sha256_file(p)}  {p.name}\n" for p in assets]
    (dist / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")
    for path in sorted(dist.iterdir()):
        print(f"Staged {path.name} ({path.stat().st_size} bytes)")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="0.3.2-rc1")
    parser.add_argument("--tag", default="v0.3.2-rc1")
    parser.add_argument("--update-checksums", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--stage", help="Directory containing verified packaged zip assets")
    args = parser.parse_args()

    if args.update_checksums:
        files = package_files()
        update_checksums(files)
        print(f"Updated SHA256SUMS for {len(files)} files")
        return 0
    if args.stage:
        stage_release(Path(args.stage), args.version, args.tag)
        return 0
    files = package_files()
    validate_manifest(args.version, args.tag)
    verify_checksums(files)
    print(
        f"Release verification passed for {args.version} ({args.tag}): "
        f"{len(files)} files, RC3 baseline and manifest valid"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
