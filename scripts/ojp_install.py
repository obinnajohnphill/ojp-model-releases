#!/usr/bin/env python3
"""Install, inspect and cleanly uninstall the OJP Model CLI.

The installer is standard-library only. ``install`` stages the Python CLI,
OJP configuration templates and the selected platform's verified llama-server
runtime into ``$OJP_HOME/app`` and creates launchers in ``$OJP_HOME/bin``.
Downloaded weights, configuration, logs and caches in ``$OJP_HOME`` are kept on
upgrade and on ``uninstall`` unless ``--purge`` is given.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import inspect_binary  # noqa: E402
import ojp_models as models  # noqa: E402
import ojp_platform as plat  # noqa: E402

APP_SCRIPTS = [
    "ojp_cli.py",
    "ojp_backend.py",
    "ojp_cpu.py",
    "ojp_gpu.py",
    "ojp_models.py",
    "ojp_platform.py",
    "ojp_compute.py",
    "ojp_reasoning.py",
    "ojp_tool_policy.py",
    "ojp_tool_registry.py",
    "ojp_atem.py",
    "inspect_binary.py",
    "ojp_install.py",
    "smoke_backend.py",
    "benchmark_matrix.py",
]
APP_CONFIGS = [
    "ojp-chat-template.jinja",
    "system-prompt.txt",
    "backend-smoke-chat-template.jinja",
]
APP_DOCS = [
    "README.md",
    "INSTALLATION.md",
    "COMPATIBILITY.md",
    "MODEL_CARD.md",
    "CHANGELOG.md",
    "LICENSE",
    "NOTICE",
]
LAUNCHERS = ["ojp-model", "ojp-model.ps1", "ojp-model.cmd"]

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


class InstallError(RuntimeError):
    """Raised when installation or uninstallation fails."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _install_home(home: str | Path | None = None) -> Path:
    if home is not None:
        return Path(home).expanduser().resolve()
    env_home = os.environ.get("OJP_HOME")
    if env_home:
        return Path(env_home).expanduser().resolve()
    return (Path.home() / ".ojp-model").resolve()


def _parse_sha256sums(path: Path) -> dict[str, str]:
    entries = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            raise InstallError(f"Malformed checksum line in {path}")
        entries[parts[1].strip()] = parts[0].strip()
    return entries


def validate_runtime_dir(
    runtime_dir: Path,
    platform_key: str,
    *,
    execute_version: bool = True,
) -> dict:
    """Validate the runtime directory format, architecture, checksums and version."""
    runtime_dir = Path(runtime_dir)
    exe_name = "llama-server.exe" if platform_key == "windows-x86_64" else "llama-server"
    binary = runtime_dir / exe_name
    if not binary.is_file():
        raise InstallError(f"Runtime executable not found: {binary}")
    if platform_key != "windows-x86_64" and not os.access(binary, os.X_OK):
        raise InstallError(f"Runtime executable is not executable: {binary}")
    sums_path = runtime_dir / "SHA256SUMS"
    if sums_path.is_file():
        entries = _parse_sha256sums(sums_path)
        if exe_name not in entries:
            raise InstallError(f"{sums_path} does not list {exe_name}")
        for name, expected in entries.items():
            candidate = runtime_dir / name
            if not candidate.is_file():
                raise InstallError(f"Runtime file listed in SHA256SUMS is missing: {name}")
            actual = sha256_file(candidate)
            if actual != expected:
                raise InstallError(
                    f"Runtime checksum mismatch for {name}: expected {expected}, got {actual}"
                )
    info = inspect_binary.inspect(binary)
    if info["format"] != EXPECTED_FORMATS[platform_key]:
        raise InstallError(
            f"Runtime format {info['format']} does not match expected "
            f"{EXPECTED_FORMATS[platform_key]} for {platform_key}"
        )
    expected_arches = EXPECTED_ARCHITECTURES[platform_key]
    actual_arches = set(info["architectures"])
    if actual_arches != expected_arches:
        raise InstallError(
            f"Runtime architectures {sorted(actual_arches)} do not match expected "
            f"{sorted(expected_arches)} for {platform_key}"
        )
    metadata_path = runtime_dir / "runtime.json"
    metadata = {}
    if metadata_path.is_file():
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise InstallError(f"Cannot read {metadata_path}: {exc}") from exc
        recorded_sha = metadata.get("binary_sha256")
        if recorded_sha and recorded_sha != sha256_file(binary):
            raise InstallError("runtime.json binary_sha256 does not match the executable")
        if metadata:
            if metadata.get("platform_key") not in (None, platform_key):
                raise InstallError("runtime.json platform_key does not match")
            if metadata.get("llama_cpp_version") not in (None, plat.LLAMA_CPP_VERSION):
                raise InstallError("runtime.json llama_cpp_version does not match pinned version")
            if str(metadata.get("llama_cpp_build")) not in ("None", str(plat.LLAMA_CPP_BUILD)):
                raise InstallError("runtime.json llama_cpp_build does not match pinned build")
            if metadata.get("llama_cpp_commit") not in (None, plat.LLAMA_CPP_COMMIT, plat.LLAMA_CPP_COMMIT_SHORT):
                raise InstallError("runtime.json llama_cpp_commit does not match pinned commit")
    variants_info = {}
    raw_variants = metadata.get("variants") if isinstance(metadata, dict) else None
    if isinstance(raw_variants, dict):
        for name, raw_spec in raw_variants.items():
            spec = {"path": raw_spec} if isinstance(raw_spec, str) else raw_spec
            if not isinstance(spec, dict):
                raise InstallError(f"Invalid runtime variant metadata for {name!r}")
            rel = str(spec.get("path") or exe_name).replace("\\", "/")
            candidate_path = (runtime_dir / rel).resolve()
            if runtime_dir.resolve() not in candidate_path.parents and candidate_path != runtime_dir.resolve():
                raise InstallError(f"Unsafe runtime variant path for {name!r}: {rel}")
            if not candidate_path.is_file():
                raise InstallError(f"Runtime variant {name!r} binary is missing: {rel}")
            variant_info = inspect_binary.inspect(candidate_path)
            if variant_info["format"] != EXPECTED_FORMATS[platform_key]:
                raise InstallError(
                    f"Runtime variant {name!r} format {variant_info['format']} does not match "
                    f"expected {EXPECTED_FORMATS[platform_key]}"
                )
            if set(variant_info["architectures"]) != EXPECTED_ARCHITECTURES[platform_key]:
                raise InstallError(
                    f"Runtime variant {name!r} architectures do not match expected "
                    f"{sorted(EXPECTED_ARCHITECTURES[platform_key])}"
                )
            recorded = spec.get("binary_sha256")
            if recorded and recorded != sha256_file(candidate_path):
                raise InstallError(
                    f"runtime.json variant {name!r} binary_sha256 does not match {rel}"
                )
            variants_info[str(name)] = {
                "path": rel,
                "binary_sha256": sha256_file(candidate_path),
                "binary_bytes": candidate_path.stat().st_size,
                "backend": str(spec.get("backend") or "cpu"),
                "requires": list(spec.get("requires") or []),
            }
    version = None
    if execute_version:
        version = plat.server_version(binary, timeout=60)
        if not version.get("ok"):
            raise InstallError(
                f"Cannot execute runtime {binary}: {version.get('error')}"
            )
        if version.get("version") != plat.LLAMA_CPP_VERSION:
            raise InstallError(
                f"Runtime version {version.get('version')!r} does not match pinned "
                f"llama.cpp {plat.LLAMA_CPP_VERSION!r}"
            )
        if str(version.get("build")) != str(plat.LLAMA_CPP_BUILD):
            raise InstallError(
                f"Runtime build {version.get('build')!r} does not match pinned build "
                f"{plat.LLAMA_CPP_BUILD!r}"
            )
        if version.get("commit") != plat.LLAMA_CPP_COMMIT_SHORT:
            raise InstallError(
                f"Runtime commit {version.get('commit')!r} does not match pinned commit "
                f"{plat.LLAMA_CPP_COMMIT_SHORT!r}"
            )
    return {
        "path": str(runtime_dir),
        "executable": exe_name,
        "binary": str(binary),
        "binary_sha256": sha256_file(binary),
        "binary_bytes": binary.stat().st_size,
        "format": info["format"],
        "architectures": sorted(info["architectures"]),
        "version": version,
        "metadata": metadata,
        "variants": variants_info,
    }


def extract_runtime_archive(archive: Path, platform_key: str, destination: Path) -> Path:
    """Safely extract ``runtime/<platform-key>/`` from a runtime zip archive."""
    archive = Path(archive)
    if not archive.is_file():
        raise InstallError(f"Runtime archive not found: {archive}")
    destination = Path(destination)
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    prefix = f"runtime/{platform_key}/"
    extracted = 0
    try:
        with zipfile.ZipFile(archive) as zf:
            for info in zf.infolist():
                name = info.filename.replace("\\", "/")
                if not name.startswith(prefix) or name.endswith("/"):
                    continue
                relative = name[len(prefix) :]
                if not relative or relative.startswith("/"):
                    raise InstallError(f"Unsafe member path in runtime archive: {info.filename}")
                parts = Path(relative).parts
                if ".." in parts:
                    raise InstallError(f"Unsafe member path in runtime archive: {info.filename}")
                target = destination / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as source, target.open("wb") as out:
                    shutil.copyfileobj(source, out)
                mode = (info.external_attr >> 16) & 0o777
                if mode and os.name != "nt":
                    try:
                        os.chmod(target, mode)
                    except OSError:
                        pass
                extracted += 1
    except zipfile.BadZipFile as exc:
        raise InstallError(f"Invalid runtime zip archive {archive}: {exc}") from exc
    if extracted == 0:
        raise InstallError(
            f"Runtime archive {archive} does not contain runtime/{platform_key}/ files"
        )
    return destination


def _locate_runtime_source(
    *,
    root: Path,
    platform_key: str,
    runtime_dir: str | None,
    runtime_archive: str | None,
    temp_root: Path,
) -> Path:
    if runtime_dir:
        path = Path(runtime_dir).expanduser().resolve()
        if not path.is_dir():
            raise InstallError(f"Runtime directory not found: {path}")
        return path
    if runtime_archive:
        return extract_runtime_archive(
            Path(runtime_archive).expanduser().resolve(),
            platform_key,
            temp_root / "runtime-extracted",
        )
    bundled = root / "runtime" / platform_key
    if bundled.is_dir():
        return bundled
    raise InstallError(
        "No runtime found for this platform.\n"
        f"Expected {bundled} or pass --runtime-archive ojp-runtime-{platform_key}.zip "
        "or --runtime-dir PATH."
    )


def _copy_tree(source: Path, destination: Path) -> None:
    for item in sorted(source.rglob("*")):
        relative = item.relative_to(source)
        target = destination / relative
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif item.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


def _write_launchers(root: Path, bin_dir: Path) -> list[Path]:
    source_dir = root / "launchers"
    missing = [name for name in LAUNCHERS if not (source_dir / name).is_file()]
    if missing:
        raise InstallError(f"Launcher template(s) missing under {source_dir}: {missing}")
    bin_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name in LAUNCHERS:
        target = bin_dir / name
        shutil.copy2(source_dir / name, target)
        if os.name != "nt" and name == "ojp-model":
            target.chmod(0o755)
        written.append(target)
    return written


def install(
    *,
    home: str | Path | None = None,
    root: str | Path | None = None,
    platform_key: str | None = None,
    runtime_dir: str | None = None,
    runtime_archive: str | None = None,
    runtime_validate: bool = True,
    force: bool = False,
) -> dict:
    """Install the CLI package into home; preserves models, config and logs."""
    package_root = Path(root).resolve() if root else plat.package_root()
    key = platform_key or plat.platform_key()
    if key not in EXPECTED_ARCHITECTURES:
        raise InstallError(f"Unsupported platform key: {key}")
    home_path = _install_home(home)
    app_dir = home_path / "app"
    bin_dir = home_path / "bin"

    if app_dir.exists() and not force:
        marker = app_dir / "install.json"
        if not marker.is_file():
            raise InstallError(
                f"Refusing to replace {app_dir}: it exists without an OJP install.json marker. "
                "Use --force to replace it."
            )
    for required in (
        package_root / "scripts" / "ojp_cli.py",
        package_root / "scripts" / "ojp_platform.py",
        package_root / "configs" / "ojp-chat-template.jinja",
        package_root / "configs" / "system-prompt.txt",
        package_root / "launchers" / "ojp-model",
    ):
        if not required.is_file():
            raise InstallError(f"Package is missing required file: {required}")

    temp_root = Path(tempfile.mkdtemp(prefix="ojp-install-"))
    staging = home_path / f"app.tmp-{os.getpid()}"
    backup = home_path / f"app.old-{os.getpid()}"
    try:
        runtime_source = _locate_runtime_source(
            root=package_root,
            platform_key=key,
            runtime_dir=runtime_dir,
            runtime_archive=runtime_archive,
            temp_root=temp_root,
        )
        runtime_info = validate_runtime_dir(
            runtime_source, key, execute_version=runtime_validate
        )

        home_path.mkdir(parents=True, exist_ok=True)
        if staging.exists():
            shutil.rmtree(staging)
        (staging / "scripts").mkdir(parents=True)
        (staging / "configs").mkdir(parents=True)
        for name in APP_SCRIPTS:
            source = package_root / "scripts" / name
            if not source.is_file():
                raise InstallError(f"Package script missing: {source}")
            shutil.copy2(source, staging / "scripts" / name)
        for name in APP_CONFIGS:
            source = package_root / "configs" / name
            if not source.is_file():
                raise InstallError(f"Package config missing: {source}")
            shutil.copy2(source, staging / "configs" / name)
        for name in APP_DOCS:
            source = package_root / name
            if source.is_file():
                shutil.copy2(source, staging / name)
        runtime_dest = staging / "runtime" / key
        _copy_tree(runtime_source, runtime_dest)
        exe_name = runtime_info["executable"]
        if os.name != "nt":
            (runtime_dest / exe_name).chmod(0o755)
        if not os.access(runtime_dest / exe_name, os.X_OK) and os.name != "nt":
            raise InstallError(f"Installed runtime is not executable: {runtime_dest / exe_name}")

        files = {}
        for item in sorted(staging.rglob("*")):
            if item.is_file():
                rel = item.relative_to(staging).as_posix()
                files[rel] = {
                    "size": item.stat().st_size,
                    "sha256": sha256_file(item),
                }
        install_record = {
            "schema": 1,
            "name": plat.OJP_NAME,
            "version": plat.OJP_VERSION,
            "tag": plat.OJP_TAG,
            "platform_key": key,
            "platform_description": plat.PLATFORM_DESCRIPTIONS[key],
            "installed_at_utc": dt.datetime.now(dt.timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
            "python": sys.executable,
            "python_version": sys.version.split()[0],
            "runtime": {
                "executable": f"runtime/{key}/{exe_name}",
                "binary_sha256": runtime_info["binary_sha256"],
                "binary_bytes": runtime_info["binary_bytes"],
                "format": runtime_info["format"],
                "architectures": runtime_info["architectures"],
                "llama_cpp_version": plat.LLAMA_CPP_VERSION,
                "llama_cpp_build": plat.LLAMA_CPP_BUILD,
                "llama_cpp_commit": plat.LLAMA_CPP_COMMIT,
                "variants": sorted(runtime_info.get("variants", {})),
            },
            "launchers": [f"bin/{name}" for name in LAUNCHERS],
            "files": files,
        }
        (staging / "install.json").write_text(
            json.dumps(install_record, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        if backup.exists():
            shutil.rmtree(backup)
        if app_dir.exists():
            os.replace(app_dir, backup)
        os.replace(staging, app_dir)
        if backup.exists():
            shutil.rmtree(backup)
        launchers = _write_launchers(package_root, bin_dir)
    except Exception:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        if backup.exists() and not app_dir.exists():
            try:
                os.replace(backup, app_dir)
            except OSError:
                pass
        raise
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)

    return {
        "ok": True,
        "action": "installed",
        "home": str(home_path),
        "app": str(app_dir),
        "bin": str(bin_dir),
        "launchers": [str(path) for path in launchers],
        "install_record": install_record,
        "path_hint": f"Add {bin_dir} to PATH to run 'ojp-model' from any directory.",
        "next_steps": [
            f"Add {bin_dir} to PATH (optional).",
            "Run 'ojp-model doctor' and 'ojp-model download iq2_m'.",
        ],
    }


def uninstall(*, home: str | Path | None = None, purge: bool = False) -> dict:
    """Remove installed app and launchers; preserve models/config unless purge."""
    home_path = _install_home(home)
    removed: list[str] = []
    if not home_path.exists():
        return {
            "ok": True,
            "action": "uninstalled",
            "home": str(home_path),
            "purged": purge,
            "removed": removed,
            "preserved": [],
            "note": "OJP home did not exist; nothing to remove.",
        }
    app_dir = home_path / "app"
    bin_dir = home_path / "bin"
    if purge:
        shutil.rmtree(home_path)
        removed.append(str(home_path))
        return {
            "ok": True,
            "action": "uninstalled",
            "home": str(home_path),
            "purged": True,
            "removed": removed,
            "preserved": [],
        }
    if app_dir.exists():
        shutil.rmtree(app_dir)
        removed.append(str(app_dir))
    if bin_dir.is_dir():
        for name in LAUNCHERS:
            path = bin_dir / name
            if path.is_file():
                path.unlink()
                removed.append(str(path))
        try:
            if not any(bin_dir.iterdir()):
                bin_dir.rmdir()
                removed.append(str(bin_dir))
        except OSError:
            pass
    preserved = []
    for name in ("models", "config.json", "logs", "cache"):
        path = home_path / name
        if path.exists():
            preserved.append(str(path))
    return {
        "ok": True,
        "action": "uninstalled",
        "home": str(home_path),
        "purged": False,
        "removed": removed,
        "preserved": preserved,
        "note": "Models, configuration and logs were preserved. Use --purge to remove everything.",
    }


def status(*, home: str | Path | None = None) -> dict:
    home_path = _install_home(home)
    marker = home_path / "app" / "install.json"
    if not marker.is_file():
        return {
            "ok": False,
            "installed": False,
            "home": str(home_path),
            "error": "OJP Model CLI is not installed in this home",
        }
    try:
        record = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {
            "ok": False,
            "installed": False,
            "home": str(home_path),
            "error": f"Cannot read {marker}: {exc}",
        }
    return {
        "ok": True,
        "installed": True,
        "home": str(home_path),
        "record": record,
    }


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_install = sub.add_parser("install", help="Install or upgrade the CLI package")
    p_install.add_argument("--home", help="OJP home directory (default: OJP_HOME or ~/.ojp-model)")
    p_install.add_argument("--runtime-archive", help="Platform runtime zip archive")
    p_install.add_argument("--runtime-dir", help="Already extracted platform runtime directory")
    p_install.add_argument(
        "--platform-key",
        choices=sorted(EXPECTED_ARCHITECTURES),
        help="Override detected platform key (for testing/offline installs)",
    )
    p_install.add_argument("--force", action="store_true", help="Replace an unmarked app directory")
    p_install.add_argument("--json", action="store_true")

    p_uninstall = sub.add_parser("uninstall", help="Remove the installed CLI and launchers")
    p_uninstall.add_argument("--home", help="OJP home directory")
    p_uninstall.add_argument(
        "--purge",
        action="store_true",
        help="Also delete models, configuration, caches and logs",
    )
    p_uninstall.add_argument("--json", action="store_true")

    p_status = sub.add_parser("status", help="Show installation status")
    p_status.add_argument("--home", help="OJP home directory")
    p_status.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "install":
            payload = install(
                home=args.home,
                platform_key=args.platform_key,
                runtime_dir=args.runtime_dir,
                runtime_archive=args.runtime_archive,
                force=args.force,
            )
            if args.json:
                print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
            else:
                record = payload["install_record"]
                print(
                    f"Installed OJP Model {record['version']} "
                    f"({record['platform_key']}) to {payload['home']}"
                )
                print(f"  Launchers: {', '.join(payload['launchers'])}")
                print(f"  Runtime: {payload['app']}/{record['runtime']['executable']}")
                print(f"  {payload['path_hint']}")
                print("  Next: ojp-model doctor && ojp-model download iq2_m")
            return 0
        if args.command == "uninstall":
            payload = uninstall(home=args.home, purge=args.purge)
            if args.json:
                print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
            else:
                print(f"Uninstalled OJP Model CLI from {payload['home']}")
                if payload.get("note"):
                    print(payload["note"])
                if payload.get("preserved"):
                    print("Preserved: " + ", ".join(payload["preserved"]))
            return 0
        if args.command == "status":
            payload = status(home=args.home)
            if args.json:
                print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
            elif payload["installed"]:
                record = payload["record"]
                print(
                    f"Installed: OJP Model {record['version']} "
                    f"({record['platform_key']}) in {payload['home']}"
                )
            else:
                print(payload.get("error", "Not installed"))
            return 0 if payload["installed"] else 1
    except (InstallError, plat.PlatformError, models.ModelError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
