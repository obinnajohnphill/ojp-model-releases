#!/usr/bin/env python3
"""Build and verify the public OJP Model release package.

The package contains only release files listed by this script. It excludes
datasets, training checkpoints, virtual environments, caches and maintainer-only
build helpers. The script also validates the release manifest and checksums.

Usage:
  python scripts/build_release.py --version 0.3.0-rc3 --tag v0.3.0-rc3
  python scripts/build_release.py --update-checksums
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"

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
    "licenses",
    "scripts",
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
    lines = []
    for rel in files:
        lines.append(f"{sha256_file(ROOT / rel)}  {rel}\n")
    return "".join(lines)


def update_checksums(files: list[str]) -> None:
    text = checksum_text(files)
    (ROOT / "SHA256SUMS").write_text(text)


def verify_checksums(files: list[str]) -> None:
    checksum_path = ROOT / "SHA256SUMS"
    if not checksum_path.is_file():
        raise FileNotFoundError("SHA256SUMS is missing. Run with --update-checksums first.")
    expected = {}
    for line in checksum_path.read_text().splitlines():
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


def validate_manifest(version: str, tag: str) -> dict:
    path = ROOT / "RELEASE_MANIFEST.json"
    manifest = json.loads(path.read_text())
    if manifest["version"] != version:
        raise ValueError(f"Manifest version mismatch: {manifest['version']} != {version}")
    if manifest["tag"] != tag:
        raise ValueError(f"Manifest tag mismatch: {manifest['tag']} != {tag}")
    if manifest.get("classification") != "Experimental public pre-release":
        raise ValueError("Unexpected release classification")
    if manifest.get("production_approved") is not False:
        raise ValueError("Release must not be marked production approved")
    adapter = ROOT / manifest["adapter"]["path"]
    if sha256_file(adapter) != manifest["adapter"]["sha256"]:
        raise ValueError("Adapter checksum does not match RELEASE_MANIFEST.json")
    config = ROOT / manifest["adapter"]["config_path"]
    if sha256_file(config) != manifest["adapter"]["config_sha256"]:
        raise ValueError("Adapter config checksum does not match RELEASE_MANIFEST.json")
    return manifest


def build_zip(files: list[str], version: str, output: Path) -> None:
    prefix = f"ojp-model-v{version}"
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for rel in files + ["SHA256SUMS"]:
            source = ROOT / rel
            data = source.read_bytes()
            info = zipfile.ZipInfo(f"{prefix}/{rel}")
            info.create_system = 3
            info.date_time = (1980, 1, 1, 0, 0, 0)
            mode = 0o100755 if rel.endswith(".sh") or rel.endswith(".py") else 0o100644
            info.external_attr = mode << 16
            z.writestr(info, data)


def copy_assets(version: str) -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "RELEASE_MANIFEST.json", DIST / "RELEASE_MANIFEST.json")
    shutil.copy2(ROOT / "MODEL_CARD.md", DIST / "MODEL_CARD.md")
    shutil.copy2(ROOT / "LICENSE", DIST / "LICENSE")
    shutil.copy2(ROOT / "THIRD_PARTY_NOTICES.md", DIST / "THIRD_PARTY_NOTICES.md")
    shutil.copy2(
        ROOT / "adapters/ojp-model-v0.3.0-rc1/adapters.safetensors",
        DIST / f"ojp-model-v{version}-adapter.safetensors",
    )
    shutil.copy2(
        ROOT / "adapters/ojp-model-v0.3.0-rc1/adapter_config.json",
        DIST / "adapter_config.json",
    )
    shutil.copy2(ROOT / "assets/ojp-model-banner.png", DIST / "ojp-model-banner.png")


def write_dist_checksums(version: str) -> None:
    names = [
        f"ojp-model-v{version}-public.zip",
        "RELEASE_MANIFEST.json",
        "MODEL_CARD.md",
        "LICENSE",
        "THIRD_PARTY_NOTICES.md",
        f"ojp-model-v{version}-adapter.safetensors",
        "adapter_config.json",
        "ojp-model-banner.png",
    ]
    lines = []
    for name in names:
        path = DIST / name
        if not path.is_file():
            raise FileNotFoundError(path)
        lines.append(f"{sha256_file(path)}  {name}\n")
    (DIST / "SHA256SUMS").write_text("".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="0.3.0-rc3")
    parser.add_argument("--tag", default="v0.3.0-rc3")
    parser.add_argument(
        "--update-checksums",
        action="store_true",
        help="Regenerate SHA256SUMS from the release file set",
    )
    args = parser.parse_args()

    files = package_files()
    if args.update_checksums:
        update_checksums(files)
        print(f"Updated SHA256SUMS for {len(files)} files")
        return 0

    validate_manifest(args.version, args.tag)
    verify_checksums(files)
    build_zip(files, args.version, DIST / f"ojp-model-v{args.version}-public.zip")
    copy_assets(args.version)
    write_dist_checksums(args.version)
    print(f"Built dist/ojp-model-v{args.version}-public.zip with {len(files)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
