#!/usr/bin/env python3
"""Native llama-server backend smoke test.

Downloads (or reuses) the tiny, pinned ``stories15M-q4_0.gguf`` model and runs
a real llama-server process with a minimal chat template. The model is only a
backend transport smoke test: it has no relationship to the Muse Glimmer
architecture or OJP Model quality.

The smoke test exercises:
  * executable discovery and ``--version`` parsing
  * binary architecture inspection for the host runtime package
  * loopback server startup, ``/health`` and ``/v1/chat/completions``
  * a Unicode model/template directory path (including the Windows bridge)
  * optional CPU fallback (``--gpu-layers 0``)

Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import inspect_binary  # noqa: E402
import ojp_backend as backend  # noqa: E402
import ojp_platform as plat  # noqa: E402

TINY_MODEL_URL = (
    "https://huggingface.co/ggml-org/models-moved/resolve/main/"
    "tinyllamas/stories15M-q4_0.gguf"
)
TINY_MODEL_SHA256 = (
    "66967fbece6dbe97886593fdbb73589584927e29119ec31f08090732d1861739"
)
TINY_MODEL_SIZE = 19_077_344
TINY_MODEL_FILENAME = "stories15M-q4_0.gguf"

EXPECTED_ARCHITECTURES = {
    "macos-universal": {"arm64", "x86_64"},
    "linux-x86_64": {"x86_64"},
    "windows-x86_64": {"x86_64"},
}


def _configure_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_tiny_model(path: Path | None, cache_dir: Path, *, download: bool = True) -> Path:
    if path is not None:
        model = Path(path).expanduser()
        if not model.is_file():
            raise RuntimeError(f"Tiny model not found: {model}")
        actual = _sha256_file(model)
        if actual != TINY_MODEL_SHA256:
            raise RuntimeError(
                f"Tiny model checksum mismatch: expected {TINY_MODEL_SHA256}, got {actual}"
            )
        return model
    cache_dir.mkdir(parents=True, exist_ok=True)
    model = cache_dir / TINY_MODEL_FILENAME
    if model.is_file() and model.stat().st_size == TINY_MODEL_SIZE:
        if _sha256_file(model) == TINY_MODEL_SHA256:
            return model
    if not download:
        raise RuntimeError(f"Tiny model not present in {cache_dir}")
    part = model.with_name(model.name + ".part")
    try:
        request = urllib.request.Request(
            TINY_MODEL_URL,
            headers={"User-Agent": f"ojp-model-smoke/{plat.OJP_VERSION}"},
        )
        with urllib.request.urlopen(request, timeout=120) as response, part.open("wb") as out:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        size = part.stat().st_size
        digest = _sha256_file(part)
        if size != TINY_MODEL_SIZE or digest != TINY_MODEL_SHA256:
            raise RuntimeError(
                "Downloaded tiny model failed verification: "
                f"size={size} sha256={digest}"
            )
        os.replace(part, model)
    finally:
        if part.exists():
            try:
                part.unlink()
            except OSError:
                pass
    return model


def _prepare_unicode_paths(
    root: Path, model: Path, template: Path
) -> tuple[Path, Path]:
    unicode_dir = root / "OJP Ünicode 模型 日本語 العربية Δ"
    unicode_dir.mkdir(parents=True, exist_ok=True)
    model_target = unicode_dir / model.name
    template_target = unicode_dir / "smoke-template.jinja"
    if not model_target.exists():
        try:
            os.link(model, model_target)
        except OSError:
            shutil.copy2(model, model_target)
    shutil.copy2(template, template_target)
    return model_target, template_target


def _run_completion(
    *,
    binary: Path,
    model: Path,
    template: Path,
    ctx_size: int,
    gpu_layers,
    prompt: str,
    max_tokens: int,
    timeout: float,
    log_path: Path,
) -> dict:
    server = backend.LlamaServer(
        binary=binary,
        model_path=model,
        chat_template=template,
        ctx_size=ctx_size,
        gpu_layers=gpu_layers,
        startup_timeout=timeout,
        log_path=log_path,
    )
    try:
        server.start()
        result = server.chat(
            {
                "model": "ojp-model",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "temperature": 0.0,
                "seed": 42,
                "stream": False,
            },
            timeout=timeout,
        )
    finally:
        server.stop()
    return {
        "content": result.content,
        "reasoning": result.reasoning,
        "tool_calls": [call.name for call in result.tool_calls],
        "finish_reason": result.finish_reason,
        "usage": result.usage,
        "timings": result.timings,
        "load_seconds": round(server.load_seconds or 0.0, 3),
        "gpu_layers": gpu_layers,
        "model_argument": str(server.actual_model_path or model),
        "template_argument": str(server.actual_template_path or template),
        "log_path": str(log_path),
    }


def main(argv: list[str] | None = None) -> int:
    _configure_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-binary", help="Path to llama-server")
    parser.add_argument("--model", help="Path to a local stories15M-q4_0.gguf")
    parser.add_argument("--cache-dir", default=str(Path(tempfile.gettempdir()) / "ojp-smoke-model"))
    parser.add_argument("--template", help="Path to a minimal chat template")
    parser.add_argument("--ctx-size", type=int, default=512)
    parser.add_argument("--max-tokens", type=int, default=16)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--gpu-layers", default="auto")
    parser.add_argument(
        "--include-cpu-fallback",
        action="store_true",
        help="Also run a request with --gpu-layers 0",
    )
    parser.add_argument(
        "--skip-version-check",
        action="store_true",
        help="Allow a llama-server build other than the pinned release version",
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="Keep the temporary directory for debugging",
    )
    args = parser.parse_args(argv)

    report: dict = {
        "ok": False,
        "smoke_model": TINY_MODEL_FILENAME,
        "smoke_model_sha256": TINY_MODEL_SHA256,
        "platform": plat.platform_report(),
        "runtime": None,
        "checks": [],
    }

    def check(name: str, ok: bool, detail) -> None:
        report["checks"].append({"name": name, "ok": bool(ok), "detail": detail})

    temp_root = Path(tempfile.mkdtemp(prefix="ojp-smoke-"))
    try:
        if args.server_binary:
            binary = Path(args.server_binary).expanduser()
        else:
            binary, source = plat.discover_server_binary()
            if binary is None:
                raise RuntimeError(
                    "llama-server not found; pass --server-binary or set OJP_LLAMA_SERVER"
                )
        if not plat.is_executable(binary):
            raise RuntimeError(f"llama-server is not executable: {binary}")

        platform_key = plat.platform_key()
        binary_info = inspect_binary.inspect(binary)
        expected_arches = EXPECTED_ARCHITECTURES[platform_key]
        actual_arches = set(binary_info["architectures"])
        check(
            "binary-architecture",
            actual_arches == expected_arches,
            {"path": str(binary), **binary_info},
        )

        version = plat.server_version(binary)
        report["runtime"] = {
            "path": str(binary),
            "platform_key": platform_key,
            "version": version.get("version"),
            "build": version.get("build"),
            "commit": version.get("commit"),
            "target": version.get("target"),
            "architectures": binary_info["architectures"],
            "binary_format": binary_info["format"],
        }
        check("version", bool(version.get("ok")), version)
        if not args.skip_version_check:
            check(
                "pinned-version",
                version.get("version") == plat.LLAMA_CPP_VERSION
                and version.get("build") == plat.LLAMA_CPP_BUILD,
                {
                    "expected_version": plat.LLAMA_CPP_VERSION,
                    "expected_build": plat.LLAMA_CPP_BUILD,
                    "actual_version": version.get("version"),
                    "actual_build": version.get("build"),
                    "actual_commit": version.get("commit"),
                },
            )

        template = (
            Path(args.template).expanduser()
            if args.template
            else plat.package_root() / "configs" / "backend-smoke-chat-template.jinja"
        )
        if not template.is_file():
            raise RuntimeError(f"Smoke chat template not found: {template}")

        model = ensure_tiny_model(
            Path(args.model).expanduser() if args.model else None,
            Path(args.cache_dir).expanduser(),
        )
        check("tiny-model", model.stat().st_size == TINY_MODEL_SIZE, str(model))

        unicode_model, unicode_template = _prepare_unicode_paths(temp_root, model, template)
        check(
            "unicode-paths-prepared",
            any(ord(ch) > 127 for ch in str(unicode_model)),
            {"model": str(unicode_model), "template": str(unicode_template)},
        )

        gpu_layers: int | str = args.gpu_layers
        if isinstance(gpu_layers, str) and gpu_layers.lower() in ("cpu", "off", "0"):
            gpu_layers = 0
        elif isinstance(gpu_layers, str) and gpu_layers != "auto":
            gpu_layers = int(gpu_layers)

        log_path = temp_root / "llama-server.log"
        try:
            completion = _run_completion(
                binary=binary,
                model=unicode_model,
                template=unicode_template,
                ctx_size=args.ctx_size,
                gpu_layers=gpu_layers,
                prompt="Once upon a time",
                max_tokens=args.max_tokens,
                timeout=args.timeout,
                log_path=log_path,
            )
        except Exception as exc:
            tail = ""
            if log_path.is_file():
                tail = "\n".join(
                    log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-30:]
                )
            check("chat-completion", False, {"error": str(exc), "log_tail": tail})
            raise
        report["completion"] = completion
        check(
            "chat-completion",
            bool(completion["content"].strip())
            and completion["finish_reason"] in ("stop", "length"),
            {
                "content": completion["content"],
                "finish_reason": completion["finish_reason"],
                "usage": completion["usage"],
                "timings": completion["timings"],
                "unicode_model_path": str(unicode_model),
                "server_model_argument": completion["model_argument"],
            },
        )
        if binary_info["format"] == "Mach-O":
            check(
                "macos-universal-slices",
                set(binary_info["architectures"]) >= {"arm64", "x86_64"},
                binary_info,
            )

        if args.include_cpu_fallback:
            cpu_log = temp_root / "llama-server-cpu.log"
            cpu_completion = _run_completion(
                binary=binary,
                model=unicode_model,
                template=unicode_template,
                ctx_size=args.ctx_size,
                gpu_layers=0,
                prompt="The little robot said",
                max_tokens=args.max_tokens,
                timeout=args.timeout,
                log_path=cpu_log,
            )
            report["cpu_fallback"] = cpu_completion
            check(
                "cpu-fallback",
                bool(cpu_completion["content"].strip()),
                {
                    "content": cpu_completion["content"],
                    "finish_reason": cpu_completion["finish_reason"],
                    "gpu_layers": 0,
                },
            )

        report["ok"] = all(item["ok"] for item in report["checks"])
    except Exception as exc:
        report["error"] = str(exc)
        report["ok"] = False
    finally:
        if args.keep_temp:
            report["temp_dir"] = str(temp_root)
        else:
            shutil.rmtree(temp_root, ignore_errors=True)

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    else:
        print(f"Platform: {report.get('platform', {}).get('platform_key')}")
        if report.get("runtime"):
            rt = report["runtime"]
            print(
                f"Runtime: {rt['path']} ({rt['version']} build {rt['build']} "
                f"commit {rt['commit']}, {','.join(rt['architectures'])})"
            )
        for item in report["checks"]:
            marker = "ok" if item["ok"] else "FAIL"
            detail = item["detail"]
            if isinstance(detail, dict) and "log_tail" in detail:
                print(f"[{marker}] {item['name']}: {detail.get('error')}")
                if detail.get("log_tail"):
                    print(detail["log_tail"], file=sys.stderr)
            else:
                print(f"[{marker}] {item['name']}: {json.dumps(detail, ensure_ascii=True)}")
        if report.get("error"):
            print(f"Error: {report['error']}", file=sys.stderr)
        print(f"Backend smoke: {'PASSED' if report['ok'] else 'FAILED'}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
