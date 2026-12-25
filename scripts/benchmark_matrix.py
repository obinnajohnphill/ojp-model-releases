#!/usr/bin/env python3
"""Repeatable cross-platform OJP Model 30B benchmark and reliability suite.

This script uses the real GGUF model through the bundled llama.cpp runtime and
records host, CPU/GPU, profile, load time, time-to-first-token, prompt/generation
speeds, peak RSS, multi-turn context, streaming, invalid-input recovery and
unload behaviour. It never substitutes a smaller model for the requested one.

Example:
  python scripts/benchmark_matrix.py \
    --model-path /path/to/Muse-Glimmer-1.5-30B.i1-IQ2_M.gguf \
    --profiles low-memory balanced performance \
    --max-tokens 24 --runs 1 --output benchmarks/cross-platform-iq2m.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import ojp_backend as backend  # noqa: E402
import ojp_cpu  # noqa: E402
import ojp_gpu  # noqa: E402
import ojp_models as models  # noqa: E402
import ojp_platform as plat  # noqa: E402

PROMPT_SUITE = {
    "reasoning": {
        "prompt": (
            "A bat and ball cost £1.10 in total. The bat costs £1.00 more than the ball. "
            "How much does the ball cost? Reply with the amount only."
        ),
        "check": lambda text: any(token in text.lower() for token in ("0.05", "5p", "five pence")),
    },
    "coding": {
        "prompt": (
            "Write a Python function add(a, b) that returns the sum of two integers. "
            "Return only the code."
        ),
        "check": lambda text: "def add" in text and "return" in text,
    },
    "summarisation": {
        "prompt": (
            "Summarise in one sentence: Verified software builds pin dependencies and check "
            "hashes before release."
        ),
        "check": lambda text: bool(text.strip()) and any(
            word in text.lower() for word in ("build", "hash", "verify", "dependenc")
        ),
    },
    "instruction_following": {
        "prompt": "Reply with exactly the uppercase word READY and nothing else.",
        "check": lambda text: text.strip() == "READY",
    },
}


def host_memory_bytes() -> int | None:
    try:
        if sys.platform == "darwin":
            out = subprocess.run(
                ["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=5
            ).stdout.strip()
            return int(out) if out.isdigit() else None
        if sys.platform.startswith("linux"):
            for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) * 1024
        if os.name == "nt":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                return int(stat.ullTotalPhys)
    except Exception:
        return None
    return None


def cpu_model_name() -> str:
    try:
        system = platform.system().lower()
        if system == "darwin":
            out = subprocess.run(
                ["sysctl", "-n", "machdep.cpu.brand_string"],
                capture_output=True,
                text=True,
                timeout=5,
            ).stdout.strip()
            if out:
                return out
        if system == "linux":
            for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
            for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
                if line.lower().startswith("vendor_id"):
                    return "Vendor: " + line.split(":", 1)[1].strip()
        if system == "windows":
            return os.environ.get("PROCESSOR_IDENTIFIER") or platform.processor() or ""
    except Exception:
        pass
    return platform.processor() or platform.machine()


def virtualization_hint() -> str | None:
    try:
        if platform.system().lower() == "linux":
            cpuinfo = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
            if "VirtualApple" in cpuinfo:
                return (
                    "x86_64 Linux userspace running under Rosetta translation on Apple "
                    "Silicon (not native x86_64 hardware)"
                )
            if "hypervisor" in cpuinfo.lower() or "qemu" in cpuinfo.lower():
                return "virtualised x86_64 Linux environment (not bare-metal x86_64 hardware)"
        if platform.system().lower() == "darwin" and "arm64" in platform.machine().lower():
            return "macOS arm64 (native Apple Silicon)"
    except Exception:
        pass
    return None


class RssSampler:
    def __init__(self, pid: int | None, interval: float = 0.25):
        self.pid = pid
        self.interval = interval
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None
        self.peak_kib = 0
        self.samples = 0

    def _read_rss_kib(self) -> int:
        if self.pid is None:
            return 0
        if Path(f"/proc/{self.pid}/status").is_file():
            try:
                for line in Path(f"/proc/{self.pid}/status").read_text(
                    encoding="utf-8", errors="replace"
                ).splitlines():
                    if line.startswith("VmHWM:"):
                        return int(line.split()[1])
                for line in Path(f"/proc/{self.pid}/status").read_text(
                    encoding="utf-8", errors="replace"
                ).splitlines():
                    if line.startswith("VmRSS:"):
                        return int(line.split()[1])
            except Exception:
                return 0
        try:
            completed = subprocess.run(
                ["ps", "-o", "rss=", "-p", str(self.pid)],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            text = completed.stdout.strip()
            return int(text) if text.isdigit() else 0
        except Exception:
            return 0

    def _run(self) -> None:
        while not self.stop_event.is_set():
            rss = self._read_rss_kib()
            if rss:
                self.peak_kib = max(self.peak_kib, rss)
                self.samples += 1
            self.stop_event.wait(self.interval)

    def start(self) -> "RssSampler":
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        return self

    def stop(self) -> dict:
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=2)
        rss = self._read_rss_kib()
        if rss:
            self.peak_kib = max(self.peak_kib, rss)
        return {
            "peak_rss_mib": round(self.peak_kib / 1024.0, 1) if self.peak_kib else None,
            "samples": self.samples,
        }


def build_config(profile: str, args, ctx_override: int | None = None) -> dict:
    config = dict(models.DEFAULT_CONFIG)
    config.update(models.PROFILE_PRESETS.get(profile, {}))
    config["profile"] = profile
    if ctx_override:
        config["ctx_size"] = ctx_override
    if args.max_tokens is not None:
        config["max_tokens"] = args.max_tokens
    config["temperature"] = 0.0
    config["seed"] = 42
    config["reasoning"] = "low"
    config["tool_policy"] = "never"
    config["fast_path"] = False
    config["backend"] = args.backend
    if args.cpu_variant:
        config["cpu_variant"] = args.cpu_variant
    if args.gpu_layers is not None:
        config["gpu_layers"] = models.parse_config_value("gpu_layers", args.gpu_layers)
    if args.threads is not None:
        config["threads"] = args.threads
    if args.cache_type_k:
        config["cache_type_k"] = args.cache_type_k
    if args.cache_type_v:
        config["cache_type_v"] = args.cache_type_v
    return models.validate_config(config)


def chat_payload(messages: list[dict], config: dict, *, stream: bool = False) -> dict:
    return {
        "model": "ojp-model",
        "messages": messages,
        "max_tokens": config["max_tokens"],
        "temperature": config["temperature"],
        "seed": config["seed"],
        "stream": stream,
        "reasoning_effort": config["reasoning"],
        "parallel_tool_calls": False,
    }


def run_one_prompt(server: backend.LlamaServer, config: dict, system_prompt: str, prompt: str) -> dict:
    started = time.perf_counter()
    result = server.chat(
        chat_payload(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            config,
        ),
        timeout=float(config["request_timeout"]),
    )
    elapsed = time.perf_counter() - started
    timings = result.timings or {}
    usage = result.usage or {}
    completion_tokens = usage.get("completion_tokens") or timings.get("predicted_n") or 0
    prompt_tokens = usage.get("prompt_tokens") or timings.get("prompt_n") or 0
    return {
        "elapsed_seconds": round(elapsed, 3),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "prompt_per_second": round(timings.get("prompt_per_second", 0.0), 2)
        if timings.get("prompt_per_second")
        else None,
        "generation_per_second": round(timings.get("predicted_per_second", 0.0), 2)
        if timings.get("predicted_per_second")
        else None,
        "finish_reason": result.finish_reason,
        "answer": result.content,
        "usage": usage,
        "timings": timings,
    }


def run_profile(args, profile: str, binary: Path) -> dict:
    config = build_config(profile, args)
    template = backend.resolve_template_path(plat.package_root())
    system_prompt = backend.resolve_system_prompt(plat.package_root())
    model_path = Path(args.model_path).expanduser().resolve()
    if not model_path.is_file():
        raise SystemExit(f"Model file not found: {model_path}")
    if not args.model_path.endswith(".gguf"):
        raise SystemExit("--model-path must point to a GGUF model file")
    server = backend.LlamaServer(
        binary=binary,
        model_path=model_path,
        chat_template=template,
        platform=plat.platform_key(),
        ctx_size=config["ctx_size"],
        gpu_layers=config["gpu_layers"],
        threads=config["threads"],
        batch_size=config.get("batch_size"),
        ubatch_size=config.get("ubatch_size"),
        cache_type_k=config.get("cache_type_k"),
        cache_type_v=config.get("cache_type_v"),
        mmap=config.get("mmap", True),
        mlock=config.get("mlock", False),
        flash_attn=config.get("flash_attn", "auto"),
        startup_timeout=config["startup_timeout"],
        log_path=Path(args.log_dir).expanduser() / f"llama-server-{profile}.log"
        if args.log_dir
        else None,
    )
    report = {
        "profile": profile,
        "config": {
            key: config.get(key)
            for key in (
                "ctx_size",
                "max_tokens",
                "batch_size",
                "ubatch_size",
                "cache_type_k",
                "cache_type_v",
                "gpu_layers",
                "backend",
                "cpu_variant",
                "threads",
                "mmap",
                "mlock",
                "flash_attn",
            )
        },
        "load_seconds": None,
        "unload_seconds": None,
        "peak_rss": None,
        "prompts": {},
        "multi_turn": {},
        "streaming": {},
        "invalid_input_recovery": {},
        "stability": {},
    }
    sampler: RssSampler | None = None
    started_load = time.perf_counter()
    try:
        server.start()
        report["load_seconds"] = round(server.load_seconds or (time.perf_counter() - started_load), 3)
        sampler = RssSampler(server.process.pid if server.process else None).start()
        category_results = {}
        categories = (
            list(PROMPT_SUITE)
            if not args.quick
            else ["reasoning", "instruction_following"]
        )
        for name in categories:
            spec = PROMPT_SUITE[name]
            outcome = run_one_prompt(server, config, system_prompt, spec["prompt"])
            outcome["prompt"] = spec["prompt"]
            outcome["check_passed"] = bool(spec["check"](outcome["answer"] or ""))
            category_results[name] = outcome
        report["prompts"] = category_results

        if not args.quick:
            try:
                first = run_one_prompt(
                    server,
                    config,
                    system_prompt,
                    "Remember the codeword HORIZON. Reply with OK only.",
                )
                second_started = time.perf_counter()
                second = server.chat(
                    chat_payload(
                        [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": "Remember the codeword HORIZON. Reply with OK only."},
                            {"role": "assistant", "content": first["answer"]},
                            {"role": "user", "content": "What was the codeword? Reply with the word only."},
                        ],
                        config,
                    ),
                    timeout=float(config["request_timeout"]),
                )
                report["multi_turn"] = {
                    "turn1_answer": first["answer"],
                    "turn2_answer": second.content,
                    "turn2_elapsed_seconds": round(time.perf_counter() - second_started, 3),
                    "turn2_prompt_tokens": (second.usage or {}).get("prompt_tokens"),
                    "check_passed": "horizon" in (second.content or "").lower(),
                }
            except Exception as exc:
                report["multi_turn"] = {"ok": False, "error": str(exc)}

            try:
                stream_started = time.perf_counter()
                first_token_at = {"value": None}
                chunks = {"count": 0}

                def on_event(event):
                    for choice in event.get("choices") or []:
                        delta = choice.get("delta") or {}
                        if isinstance(delta, dict) and delta.get("content"):
                            chunks["count"] += 1
                            if first_token_at["value"] is None:
                                first_token_at["value"] = time.perf_counter() - stream_started

                stream_result = server.chat_stream(
                    chat_payload(
                        [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": "Reply with exactly three short sentences about local inference."},
                        ],
                        config,
                        stream=True,
                    ),
                    timeout=float(config["request_timeout"]),
                    on_event=on_event,
                )
                report["streaming"] = {
                    "ok": True,
                    "chunks": chunks["count"],
                    "time_to_first_token_seconds": round(first_token_at["value"], 3)
                    if first_token_at["value"] is not None
                    else None,
                    "elapsed_seconds": round(time.perf_counter() - stream_started, 3),
                    "finish_reason": stream_result.finish_reason,
                    "answer": stream_result.content,
                }
            except Exception as exc:
                report["streaming"] = {"ok": False, "error": str(exc)}

            try:
                invalid_raised = False
                try:
                    backend.chat_completion(
                        server.base_url,
                        {"model": "ojp-model", "messages": "invalid-messages-type"},
                        timeout=15,
                    )
                except backend.BackendError as exc:
                    invalid_raised = True
                    invalid_error = str(exc)
                healthy_after = backend.health_check(server.base_url, timeout=5)
                recovery = run_one_prompt(
                    server, config, system_prompt, "Reply with the single word READY."
                )
                report["invalid_input_recovery"] = {
                    "invalid_request_rejected": invalid_raised,
                    "error": invalid_error if invalid_raised else None,
                    "healthy_after": healthy_after,
                    "recovered_answer": recovery["answer"],
                    "recovered_ok": bool((recovery["answer"] or "").strip()),
                }
            except Exception as exc:
                report["invalid_input_recovery"] = {"ok": False, "error": str(exc)}

        unload_started = time.perf_counter()
        server.stop()
        report["unload_seconds"] = round(time.perf_counter() - unload_started, 3)
        if sampler is not None:
            report["peak_rss"] = sampler.stop()
        report["stability"] = {
            "server_stopped": server.process is None,
            "errors": [],
        }
        return report
    except Exception as exc:
        report["errors"] = [str(exc)]
        if sampler is not None:
            report["peak_rss"] = sampler.stop()
        try:
            server.stop()
        except Exception:
            pass
        return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-path", required=True)
    parser.add_argument("--model", default="iq2_m", choices=sorted(models.MODEL_REGISTRY))
    parser.add_argument("--server-binary", required=True)
    parser.add_argument("--profiles", nargs="+", default=["balanced"], choices=models.PROFILE_CHOICES)
    parser.add_argument("--max-tokens", type=int, default=24)
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--output")
    parser.add_argument("--log-dir")
    parser.add_argument("--backend", default="auto", choices=models.BACKEND_CHOICES)
    parser.add_argument("--cpu-variant", choices=("auto",) + models.CPU_VARIANT_CHOICES)
    parser.add_argument("--gpu-layers", default=None)
    parser.add_argument("--threads", type=int, default=None)
    parser.add_argument("--cache-type-k", default=None, choices=models.CACHE_TYPE_CHOICES)
    parser.add_argument("--cache-type-v", default=None, choices=models.CACHE_TYPE_CHOICES)
    parser.add_argument("--ctx-size", type=int, default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.cpu_variant == "auto":
        args.cpu_variant = None
    binary = Path(args.server_binary).expanduser().resolve()
    if not binary.is_file():
        print(f"llama-server binary not found: {binary}", file=sys.stderr)
        return 2
    model_path = Path(args.model_path).expanduser().resolve()
    model_size = model_path.stat().st_size
    model_sha = None
    if args.model in models.MODEL_REGISTRY:
        entry = models.MODEL_REGISTRY[args.model]
        if entry.get("size") == model_size:
            model_sha = entry.get("sha256")
    gpu_info = ojp_gpu.detect_gpus(binary)
    host = {
        "system": platform.system(),
        "machine": platform.machine(),
        "platform": platform.platform(),
        "cpu_model": cpu_model_name(),
        "memory_bytes": host_memory_bytes(),
        "memory_gib": round((host_memory_bytes() or 0) / (1024 ** 3), 2) if host_memory_bytes() else None,
        "virtualization_note": virtualization_hint(),
    }
    version = plat.server_version(binary)
    runs = []
    for profile in args.profiles:
        for run_index in range(max(1, args.runs)):
            report = run_profile(args, profile, binary)
            report["run"] = run_index + 1
            runs.append(report)
            if args.runs > 1:
                print(f"Completed {profile} run {run_index + 1}/{args.runs}", file=sys.stderr)
    output = {
        "schema": 1,
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "version": plat.OJP_VERSION,
        "host": host,
        "cpu_features": ojp_cpu.detect_cpu_features(),
        "gpu": gpu_info,
        "runtime": {
            "binary": str(binary),
            "version": version.get("version"),
            "build": version.get("build"),
            "commit": version.get("commit"),
        },
        "model": {
            "key": args.model,
            "quant": models.MODEL_REGISTRY.get(args.model, {}).get("quant"),
            "path": str(model_path),
            "size": model_size,
            "sha256": model_sha,
        },
        "runs": runs,
    }
    text = json.dumps(output, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        out_path = Path(args.output).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
    if args.json or not args.output:
        print(text, end="")
    else:
        print(f"Benchmark report written to {args.output}")
    return 0 if all(not run.get("errors") for run in runs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
